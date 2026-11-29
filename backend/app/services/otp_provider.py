"""
Pluggable OTP Provider & Verification Service
=============================================
- Generates 6-digit codes via cryptographically secure RNG (`secrets.randbelow`)
- Stores only SHA-256 hash (`hash_token`), expires in 10 min, max 5 attempts
- Providers:
  * ConsoleOTPProvider (development/local only)
  * SMTPEmailOTPProvider (SMTP TLS when configured)
  * SMSProviderStub (Twilio / MSG91 env-configured stub)
- In production without SMS configured, falls back to email OTP; if neither is
  configured, raises OTPDeliveryUnavailableError rather than silently skipping.
"""

import datetime
import logging
import secrets
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import constant_time_equals, hash_token
from app.models.models import OTPToken

logger = logging.getLogger("kisanverify.otp")


class OTPDeliveryUnavailableError(Exception):
    """Raised in production when neither SMS nor SMTP email provider is configured."""


class OTPProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send_otp(self, target: str, code: str, purpose: str) -> Tuple[bool, str]:
        """Deliver OTP to target. Returns (success, provider_name)."""


class ConsoleOTPProvider(OTPProvider):
    name = "console"

    def send_otp(self, target: str, code: str, purpose: str) -> Tuple[bool, str]:
        if settings.ENVIRONMENT.lower() == "production":
            raise OTPDeliveryUnavailableError("Console OTP provider is disabled in production.")
        masked = target[:3] + "****" + target[-3:] if len(target) > 6 else "***"
        print(f"[DEV OTP] purpose={purpose} target={masked} code={code}")
        return True, self.name


class SMTPEmailOTPProvider(OTPProvider):
    name = "smtp"

    def is_configured(self) -> bool:
        return bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)

    def send_otp(self, target: str, code: str, purpose: str) -> Tuple[bool, str]:
        if not self.is_configured():
            raise OTPDeliveryUnavailableError("SMTP email provider is not configured.")
        msg = EmailMessage()
        msg["Subject"] = "KisanVerify Verification Code"
        msg["From"] = settings.SMTP_FROM
        msg["To"] = target
        msg.set_content(
            f"Your KisanVerify verification code is: {code}\n\n"
            f"This code expires in {settings.OTP_EXPIRE_MINUTES} minutes. "
            "Do not share this code with anyone."
        )
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True, self.name


class SMSProviderStub(OTPProvider):
    name = "sms"

    def is_configured(self) -> bool:
        if settings.SMS_PROVIDER.lower() == "twilio":
            return bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_FROM_NUMBER)
        if settings.SMS_PROVIDER.lower() == "msg91":
            return bool(settings.MSG91_AUTH_KEY and settings.MSG91_TEMPLATE_ID)
        return False

    def send_otp(self, target: str, code: str, purpose: str) -> Tuple[bool, str]:
        if not self.is_configured():
            raise OTPDeliveryUnavailableError("SMS provider is not configured.")
        # Production SMS integration point (Twilio / MSG91 HTTP call)
        import httpx

        if settings.SMS_PROVIDER.lower() == "twilio":
            url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
            resp = httpx.post(
                url,
                auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                data={
                    "From": settings.TWILIO_FROM_NUMBER,
                    "To": target,
                    "Body": f"Your KisanVerify OTP is {code}. Valid for {settings.OTP_EXPIRE_MINUTES} min.",
                },
                timeout=10.0,
            )
            resp.raise_for_status()
            return True, "twilio"

        if settings.SMS_PROVIDER.lower() == "msg91":
            resp = httpx.post(
                "https://control.msg91.com/api/v5/otp",
                headers={"authkey": settings.MSG91_AUTH_KEY},
                json={
                    "template_id": settings.MSG91_TEMPLATE_ID,
                    "mobile": target.lstrip("+"),
                    "otp": code,
                },
                timeout=10.0,
            )
            resp.raise_for_status()
            return True, "msg91"

        raise OTPDeliveryUnavailableError("Unsupported SMS provider.")


def generate_otp_code() -> str:
    """Generate a 6-digit numeric OTP using a cryptographically secure RNG."""
    return f"{secrets.randbelow(1_000_000):06d}"


def dispatch_otp(
    db: Session,
    user_id: Optional[int],
    channel: str,
    target: str,
    purpose: str,
    fallback_email: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Create, store (hashed), and deliver a 6-digit OTP.
    Returns (active_channel, provider_used).
    Raises OTPDeliveryUnavailableError in production if no provider is configured.
    """
    code = generate_otp_code()
    now = datetime.datetime.utcnow()

    sms_provider = SMSProviderStub()
    smtp_provider = SMTPEmailOTPProvider()
    console_provider = ConsoleOTPProvider()

    active_channel = channel
    active_target = target
    is_prod = settings.ENVIRONMENT.lower() == "production"
    mode = settings.OTP_PROVIDER.lower()

    # Determine provider
    if channel == "mobile":
        if mode == "sms" or (mode == "auto" and sms_provider.is_configured()):
            provider: OTPProvider = sms_provider
        elif is_prod:
            # Production without SMS configured: fall back to email OTP if available & SMTP configured
            if fallback_email and smtp_provider.is_configured():
                active_channel = "email"
                active_target = fallback_email
                provider = smtp_provider
            else:
                raise OTPDeliveryUnavailableError(
                    "SMS verification is not configured on this server. Please configure an SMS or SMTP email provider."
                )
        else:
            provider = console_provider
    else:
        # Email channel
        if mode == "smtp" or (mode == "auto" and smtp_provider.is_configured()):
            provider = smtp_provider
        elif is_prod:
            raise OTPDeliveryUnavailableError(
                "Email verification is not configured on this server. Please configure SMTP settings."
            )
        else:
            provider = console_provider

    # Invalidate prior unused OTPs for the same target & purpose
    db.query(OTPToken).filter(
        OTPToken.target == active_target,
        OTPToken.purpose == purpose,
        OTPToken.used_at.is_(None),
    ).update({"used_at": now})

    otp_row = OTPToken(
        user_id=user_id,
        target=active_target,
        channel=active_channel,
        purpose=purpose,
        code_hash=hash_token(code),
        attempts=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        expires_at=now + datetime.timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
    )
    db.add(otp_row)
    db.commit()

    _, provider_name = provider.send_otp(active_target, code, purpose)
    return active_channel, provider_name


def verify_otp_code(
    db: Session,
    target: str,
    purpose: str,
    code: str,
) -> Tuple[bool, str, Optional[OTPToken]]:
    """
    Verify an OTP code against the latest active OTPToken for target + purpose.
    Enforces expiry (10 min) and attempt limit (5 attempts).
    Returns (ok, error_message, otp_row).
    """
    now = datetime.datetime.utcnow()
    otp_row = (
        db.query(OTPToken)
        .filter(
            OTPToken.target == target,
            OTPToken.purpose == purpose,
            OTPToken.used_at.is_(None),
        )
        .order_by(OTPToken.id.desc())
        .first()
    )

    if not otp_row:
        return False, "No active verification code found. Please request a new code.", None

    if otp_row.expires_at < now:
        otp_row.used_at = now
        db.commit()
        return False, "Verification code has expired. Please request a new code.", None

    if otp_row.attempts >= otp_row.max_attempts:
        otp_row.used_at = now
        db.commit()
        return False, "Maximum verification attempts exceeded. Please request a new code.", None

    otp_row.attempts += 1
    candidate_hash = hash_token(code.strip())
    if not constant_time_equals(candidate_hash, otp_row.code_hash):
        remaining = max(0, otp_row.max_attempts - otp_row.attempts)
        if remaining == 0:
            otp_row.used_at = now
        db.commit()
        if remaining == 0:
            return False, "Maximum verification attempts exceeded. Please request a new code.", None
        return False, f"Invalid verification code. {remaining} attempt(s) remaining.", None

    otp_row.used_at = now
    db.commit()
    return True, "Verified", otp_row
