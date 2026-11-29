"""
Authentication, Registration, Session, OTP & Invite API Router
==============================================================
All endpoints under /api/v1/auth:
- POST /signup (farmer self-registration only)
- POST /login (mobile or email + password, neutral errors, lockout)
- POST /demo-login (clearly labelled demo mode accounts)
- POST /logout (revokes refresh session & clears cookies)
- POST /refresh (rotating httpOnly refresh cookie -> new Bearer access token)
- GET  /me (current authenticated user)
- POST /verify-mobile, POST /verify-email, POST /resend-otp
- POST /forgot-password, POST /reset-password
- POST /change-password
- GET  /sessions, DELETE /sessions
- POST /invites, GET /invites, DELETE /invites/{invite_id}, POST /accept-invite
- DELETE /me (delete own account & personal data with password confirmation)
"""

import datetime
import secrets
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth_deps import get_current_user, require_role
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    normalize_mobile,
    rate_limiter,
    validate_password_policy,
    verify_password,
)
from app.models.models import (
    AuthAuditLog,
    Farmer,
    InviteToken,
    PasswordResetToken,
    RefreshSession,
    User,
)
from app.services.otp_provider import (
    OTPDeliveryUnavailableError,
    dispatch_otp,
    verify_otp_code,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ==============================================================================
# Pydantic Schemas
# ==============================================================================

class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    mobile: str = Field(..., min_length=10, max_length=20)
    email: Optional[str] = Field(default=None, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: str = Field(default="hi", max_length=20)
    state: Optional[str] = Field(default="Chhattisgarh", max_length=100)
    district: Optional[str] = Field(default="Durg", max_length=100)
    accepted_terms: bool = Field(...)


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=120) # mobile or email
    password: str = Field(..., min_length=1, max_length=128)
    remember_me: bool = Field(default=False)


class DemoLoginRequest(BaseModel):
    role: str = Field(default="farmer", pattern="^(farmer|bank_officer|admin)$")


class VerifyOTPRequest(BaseModel):
    target: str = Field(..., min_length=3, max_length=120)
    code: str = Field(..., min_length=4, max_length=10)
    purpose: Optional[str] = Field(default=None)


class ResendOTPRequest(BaseModel):
    target: str = Field(..., min_length=3, max_length=120)
    channel: str = Field(default="mobile", pattern="^(mobile|email)$")
    purpose: str = Field(default="verify_mobile")


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=120)


class ResetPasswordRequest(BaseModel):
    identifier: Optional[str] = Field(default=None, max_length=120)
    otp_code: Optional[str] = Field(default=None, max_length=10)
    reset_token: Optional[str] = Field(default=None, max_length=200)
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class CreateInviteRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    role: str = Field(..., pattern="^(bank_officer|admin)$")
    bank_id: Optional[str] = Field(default=None, max_length=100)


class AcceptInviteRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=200)
    full_name: str = Field(..., min_length=2, max_length=100)
    mobile: Optional[str] = Field(default=None, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: str = Field(default="en", max_length=20)


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


# ==============================================================================
# Helpers
# ==============================================================================

def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return (request.client.host if request.client else "unknown")[:64]


def _user_agent(request: Request) -> str:
    return (request.headers.get("user-agent") or "unknown")[:255]


def _enforce_rate_limit(key: str, max_requests: int, window_seconds: int):
    allowed, retry_after = rate_limiter.is_allowed(key, max_requests, window_seconds)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many requests. Please try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )


def _audit(
    db: Session,
    action: str,
    request: Request,
    user_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
):
    log = AuthAuditLog(
        user_id=user_id,
        action=action,
        ip_address=_client_ip(request),
        user_agent=_user_agent(request),
        details=details or {},
    )
    db.add(log)
    db.commit()


def _serialize_user(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "full_name": user.full_name or user.username or "",
        "mobile": user.mobile,
        "email": user.email,
        "role": user.role,
        "bank_id": user.bank_id,
        "preferred_language": user.preferred_language or "hi",
        "farmer_ref": user.farmer_ref,
        "is_demo": bool(user.is_demo),
        "mobile_verified": user.mobile_verified_at is not None,
        "email_verified": user.email_verified_at is not None,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _set_refresh_cookie(response: Response, raw_refresh: str, max_age_seconds: int):
    samesite = settings.effective_cookie_samesite
    secure = settings.effective_cookie_secure
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=raw_refresh,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=max_age_seconds,
        path="/",
    )
    # Double-submit CSRF token cookie (readable by frontend JS if needed)
    csrf_val = generate_opaque_token(24)
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_val,
        httponly=False,
        secure=secure,
        samesite=samesite,
        max_age=max_age_seconds,
        path="/",
    )


def _clear_auth_cookies(response: Response):
    samesite = settings.effective_cookie_samesite
    secure = settings.effective_cookie_secure
    response.delete_cookie(key=settings.REFRESH_COOKIE_NAME, path="/", samesite=samesite, secure=secure)
    response.delete_cookie(key=settings.CSRF_COOKIE_NAME, path="/", samesite=samesite, secure=secure)


def _issue_session(
    db: Session,
    user: User,
    request: Request,
    response: Response,
    remember_me: bool = False,
) -> Dict[str, Any]:
    days = settings.REMEMBER_ME_REFRESH_DAYS if remember_me else settings.REFRESH_TOKEN_EXPIRE_DAYS
    now = datetime.datetime.utcnow()
    expires_at = now + datetime.timedelta(days=days)
    raw_refresh = generate_opaque_token(48)
    session_id = generate_opaque_token(16)

    session = RefreshSession(
        session_id=session_id,
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        user_agent=_user_agent(request),
        ip_address=_client_ip(request),
        remember_me=remember_me,
        expires_at=expires_at,
    )
    db.add(session)
    user.last_login_at = now
    db.commit()

    access_token = create_access_token(
        user_id=user.id,
        role=user.role,
        farmer_ref=user.farmer_ref,
        bank_id=user.bank_id,
        session_id=session_id,
        is_demo=bool(user.is_demo),
    )
    _set_refresh_cookie(response, raw_refresh, max_age_seconds=days * 86400)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": _serialize_user(user),
    }


def _find_user_by_identifier(db: Session, identifier: str) -> Optional[User]:
    cleaned = identifier.strip()
    if "@" in cleaned:
        return db.query(User).filter(User.email == cleaned.lower()).first()
    norm_mobile = normalize_mobile(cleaned)
    if norm_mobile:
        u = db.query(User).filter(User.mobile == norm_mobile).first()
        if u:
            return u
    return db.query(User).filter(User.username == cleaned).first()


def _mask_target(target: str) -> str:
    if "@" in target:
        local, dom = target.split("@", 1)
        return f"{local[:2]}***@{dom}"
    if len(target) >= 6:
        return f"{target[:3]}****{target[-4:]}"
    return "****"


# ==============================================================================
# Endpoints
# ==============================================================================

@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, request: Request, db: Session = Depends(get_db)):
    """Farmer self-registration. Role is strictly fixed to 'farmer'."""
    ip = _client_ip(request)
    _enforce_rate_limit(f"signup:ip:{ip}", max_requests=10, window_seconds=900)

    if not payload.accepted_terms:
        raise HTTPException(status_code=400, detail="You must agree to the Terms & Conditions and Privacy Policy.")

    norm_mobile = normalize_mobile(payload.mobile)
    if not norm_mobile:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit Indian mobile number (+91).")

    email_norm = payload.email.strip().lower() if payload.email and payload.email.strip() else None
    if email_norm and "@" not in email_norm:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    ok_pw, pw_err = validate_password_policy(payload.password)
    if not ok_pw:
        raise HTTPException(status_code=400, detail=pw_err)

    if db.query(User).filter(User.mobile == norm_mobile).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This mobile number is already registered. Log in instead?",
        )

    if email_norm and db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email address is already registered. Log in instead?",
        )

    # Create linked Farmer profile record
    farmer_ref = f"FV{secrets.randbelow(90000) + 10000}"
    while db.query(Farmer).filter(Farmer.farmer_id == farmer_ref).first():
        farmer_ref = f"FV{secrets.randbelow(90000) + 10000}"

    farmer = Farmer(
        farmer_id=farmer_ref,
        name=payload.full_name.strip(),
        phone=norm_mobile,
        preferred_language=payload.preferred_language or "hi",
        village="",
        district=(payload.district or "Durg").strip(),
        state=(payload.state or "Chhattisgarh").strip(),
        land_area_acres=0.0,
        crop="Paddy",
        category="Small Farmer",
        bank_name="Not linked yet",
        account_number_masked="Pending",
        kcc_active=False,
    )
    db.add(farmer)
    db.flush()

    user = User(
        username=norm_mobile,
        full_name=payload.full_name.strip(),
        mobile=norm_mobile,
        email=email_norm,
        hashed_password=hash_password(payload.password),
        role="farmer", # Strict server-side role assignment
        preferred_language=payload.preferred_language or "hi",
        is_active=True,
        is_demo=False,
        farmer_ref=farmer_ref,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    _audit(db, "signup", request, user_id=user.id, details={"role": "farmer", "farmer_ref": farmer_ref})

    try:
        active_channel, provider_name = dispatch_otp(
            db=db,
            user_id=user.id,
            channel="mobile",
            target=norm_mobile,
            purpose="verify_mobile",
            fallback_email=email_norm,
        )
    except OTPDeliveryUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    _audit(db, "otp_sent", request, user_id=user.id, details={"channel": active_channel, "purpose": "verify_mobile"})

    return {
        "status": "otp_required",
        "message": "Account created. Please verify the 6-digit code sent to you.",
        "channel": active_channel,
        "provider": provider_name,
        "target_masked": _mask_target(email_norm if active_channel == "email" and email_norm else norm_mobile),
        "farmer_ref": farmer_ref,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    """Authenticate using mobile/email and password with neutral error messages & lockout."""
    ip = _client_ip(request)
    ident_key = payload.identifier.strip().lower()
    _enforce_rate_limit(f"login:ip:{ip}", max_requests=20, window_seconds=300)
    _enforce_rate_limit(f"login:acct:{ident_key}", max_requests=10, window_seconds=300)

    user = _find_user_by_identifier(db, payload.identifier)
    now = datetime.datetime.utcnow()

    if not user:
        _audit(db, "login_failed", request, details={"reason": "unknown_account"})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid mobile/email or password.")

    if user.locked_until and user.locked_until > now:
        _audit(db, "login_failed", request, user_id=user.id, details={"reason": "locked"})
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail={
                "message": "Too many failed login attempts. Your account is temporarily locked.",
                "locked_until": user.locked_until.isoformat() + "Z",
            },
        )

    if not verify_password(payload.password, user.hashed_password):
        user.failed_login_count = (user.failed_login_count or 0) + 1
        if user.failed_login_count >= settings.LOGIN_MAX_FAILURES:
            user.locked_until = now + datetime.timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            user.failed_login_count = 0
        db.commit()
        _audit(db, "login_failed", request, user_id=user.id, details={"reason": "bad_password"})
        if user.locked_until and user.locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail={
                    "message": "Too many failed login attempts. Your account is temporarily locked.",
                    "locked_until": user.locked_until.isoformat() + "Z",
                },
            )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid mobile/email or password.")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    # Non-demo accounts must have verified mobile or email
    if not user.is_demo and user.mobile_verified_at is None and user.email_verified_at is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "ACCOUNT_UNVERIFIED",
                "message": "Please verify your mobile number or email before logging in.",
                "target": user.mobile or user.email,
                "target_masked": _mask_target(user.mobile or user.email or ""),
                "channel": "mobile" if user.mobile else "email",
            },
        )

    # Reset failure counters on successful login
    user.failed_login_count = 0
    user.locked_until = None
    db.commit()

    session_data = _issue_session(db, user, request, response, remember_me=payload.remember_me)
    _audit(db, "login_success", request, user_id=user.id, details={"role": user.role})
    return session_data


@router.post("/demo-login")
def demo_login(payload: DemoLoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    """Log into a clearly labelled synthetic Demo Mode account (exempt from OTP)."""
    username_map = {
        "farmer": "ramesh",
        "bank_officer": "officer_sbi",
        "admin": "admin_kv",
    }
    target_username = username_map[payload.role]
    user = db.query(User).filter(User.username == target_username, User.is_demo.is_(True)).first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo account not initialized.")

    session_data = _issue_session(db, user, request, response, remember_me=False)
    _audit(db, "demo_login", request, user_id=user.id, details={"role": user.role})
    return session_data


@router.post("/refresh")
def refresh_session(request: Request, response: Response, db: Session = Depends(get_db)):
    """Rotate refresh cookie and return a new short-lived Bearer access token."""
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not raw_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh session missing.")

    token_h = hash_token(raw_refresh)
    session = db.query(RefreshSession).filter(RefreshSession.token_hash == token_h).first()
    now = datetime.datetime.utcnow()

    if not session:
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh session.")

    # Reuse detection: if an already-revoked refresh token is presented, revoke all user sessions
    if session.revoked_at is not None:
        db.query(RefreshSession).filter(
            RefreshSession.user_id == session.user_id,
            RefreshSession.revoked_at.is_(None),
        ).update({"revoked_at": now})
        db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked due to token reuse.")

    if session.expires_at < now:
        session.revoked_at = now
        db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please log in again.")

    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active:
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive.")

    # Rotate refresh session
    days = settings.REMEMBER_ME_REFRESH_DAYS if session.remember_me else settings.REFRESH_TOKEN_EXPIRE_DAYS
    new_raw = generate_opaque_token(48)
    new_sid = generate_opaque_token(16)
    session.revoked_at = now
    session.replaced_by_session_id = new_sid

    new_session = RefreshSession(
        session_id=new_sid,
        user_id=user.id,
        token_hash=hash_token(new_raw),
        user_agent=_user_agent(request),
        ip_address=_client_ip(request),
        remember_me=session.remember_me,
        expires_at=now + datetime.timedelta(days=days),
    )
    db.add(new_session)
    db.commit()

    access_token = create_access_token(
        user_id=user.id,
        role=user.role,
        farmer_ref=user.farmer_ref,
        bank_id=user.bank_id,
        session_id=new_sid,
        is_demo=bool(user.is_demo),
    )
    _set_refresh_cookie(response, new_raw, max_age_seconds=days * 86400)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": _serialize_user(user),
    }


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    """Revoke the active refresh session and clear cookies."""
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    user_id = None
    if raw_refresh:
        token_h = hash_token(raw_refresh)
        session = db.query(RefreshSession).filter(RefreshSession.token_hash == token_h).first()
        if session and session.revoked_at is None:
            session.revoked_at = datetime.datetime.utcnow()
            user_id = session.user_id
            db.commit()
    _clear_auth_cookies(response)
    _audit(db, "logout", request, user_id=user_id)
    return {"status": "logged_out"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile and role."""
    return {"user": _serialize_user(current_user)}


@router.post("/verify-mobile")
def verify_mobile(payload: VerifyOTPRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    """Verify a mobile OTP and activate session."""
    norm = normalize_mobile(payload.target) or payload.target.strip()
    purpose = payload.purpose or "verify_mobile"
    ok, msg, otp_row = verify_otp_code(db, target=norm, purpose=purpose, code=payload.code)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    user = None
    if otp_row and otp_row.user_id:
        user = db.query(User).filter(User.id == otp_row.user_id).first()
    if not user:
        user = _find_user_by_identifier(db, norm)

    if user:
        user.mobile_verified_at = datetime.datetime.utcnow()
        db.commit()
        _audit(db, "otp_verified", request, user_id=user.id, details={"channel": "mobile"})
        return _issue_session(db, user, request, response, remember_me=False)

    return {"status": "verified", "message": "Mobile verified."}


@router.post("/verify-email")
def verify_email(payload: VerifyOTPRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    """Verify an email OTP."""
    target = payload.target.strip().lower()
    purpose = payload.purpose or "verify_email"
    ok, msg, otp_row = verify_otp_code(db, target=target, purpose=purpose, code=payload.code)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    user = None
    if otp_row and otp_row.user_id:
        user = db.query(User).filter(User.id == otp_row.user_id).first()
    if not user:
        user = db.query(User).filter(User.email == target).first()

    if user:
        user.email_verified_at = datetime.datetime.utcnow()
        if purpose == "verify_mobile":
            user.mobile_verified_at = user.mobile_verified_at or datetime.datetime.utcnow()
        db.commit()
        _audit(db, "otp_verified", request, user_id=user.id, details={"channel": "email"})
        return _issue_session(db, user, request, response, remember_me=False)

    return {"status": "verified", "message": "Email verified."}


@router.post("/resend-otp")
def resend_otp(payload: ResendOTPRequest, request: Request, db: Session = Depends(get_db)):
    """Rate-limited OTP resend."""
    ip = _client_ip(request)
    _enforce_rate_limit(f"otp:ip:{ip}", max_requests=8, window_seconds=300)
    _enforce_rate_limit(f"otp:target:{payload.target.strip().lower()}", max_requests=3, window_seconds=120)

    user = _find_user_by_identifier(db, payload.target)
    if not user:
        # Neutral response so account existence isn't leaked
        return {"status": "sent", "message": "If an account matches, a new verification code has been sent."}

    target = user.email if payload.channel == "email" and user.email else (user.mobile or payload.target)
    try:
        active_channel, provider_name = dispatch_otp(
            db=db,
            user_id=user.id,
            channel=payload.channel,
            target=target,
            purpose=payload.purpose,
            fallback_email=user.email,
        )
    except OTPDeliveryUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    _audit(db, "otp_sent", request, user_id=user.id, details={"channel": active_channel, "purpose": payload.purpose})
    return {
        "status": "sent",
        "message": "Verification code sent.",
        "channel": active_channel,
        "provider": provider_name,
        "target_masked": _mask_target(target),
    }


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    """Initiate password reset via OTP / expiring token. Always returns a neutral message."""
    ip = _client_ip(request)
    _enforce_rate_limit(f"forgot:ip:{ip}", max_requests=8, window_seconds=300)
    _enforce_rate_limit(f"forgot:ident:{payload.identifier.strip().lower()}", max_requests=4, window_seconds=300)

    neutral_msg = "If an account exists, we've sent a verification code or reset link."
    user = _find_user_by_identifier(db, payload.identifier)
    if not user or user.is_demo:
        return {"status": "ok", "message": neutral_msg}

    now = datetime.datetime.utcnow()
    raw_reset = generate_opaque_token(32)
    reset_row = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_reset),
        expires_at=now + datetime.timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
    )
    db.add(reset_row)
    db.commit()

    channel = "email" if ("@" in payload.identifier and user.email) else "mobile"
    target = user.email if channel == "email" and user.email else (user.mobile or user.email)
    if target:
        try:
            dispatch_otp(
                db=db,
                user_id=user.id,
                channel=channel,
                target=target,
                purpose="forgot_password",
                fallback_email=user.email,
            )
        except OTPDeliveryUnavailableError:
            pass

    if settings.ENVIRONMENT.lower() != "production":
        print(f"[DEV RESET TOKEN] user_id={user.id} token={raw_reset}")

    _audit(db, "password_reset_requested", request, user_id=user.id)
    return {"status": "ok", "message": neutral_msg}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    """Complete password reset using OTP code or reset token, and revoke all existing sessions."""
    ip = _client_ip(request)
    _enforce_rate_limit(f"reset:ip:{ip}", max_requests=10, window_seconds=300)

    ok_pw, pw_err = validate_password_policy(payload.new_password)
    if not ok_pw:
        raise HTTPException(status_code=400, detail=pw_err)

    now = datetime.datetime.utcnow()
    user: Optional[User] = None

    if payload.reset_token:
        t_hash = hash_token(payload.reset_token.strip())
        row = (
            db.query(PasswordResetToken)
            .filter(PasswordResetToken.token_hash == t_hash, PasswordResetToken.used_at.is_(None))
            .first()
        )
        if not row or row.expires_at < now:
            raise HTTPException(status_code=400, detail="Invalid or expired password reset link.")
        row.used_at = now
        user = db.query(User).filter(User.id == row.user_id).first()
    elif payload.identifier and payload.otp_code:
        user = _find_user_by_identifier(db, payload.identifier)
        if not user:
            raise HTTPException(status_code=400, detail="Invalid verification code or identifier.")
        target = user.email if ("@" in payload.identifier and user.email) else (user.mobile or user.email or "")
        ok, msg, _ = verify_otp_code(db, target=target, purpose="forgot_password", code=payload.otp_code)
        if not ok:
            raise HTTPException(status_code=400, detail=msg)
    else:
        raise HTTPException(status_code=400, detail="Provide either a reset token or identifier with OTP code.")

    if not user:
        raise HTTPException(status_code=400, detail="Unable to reset password.")

    user.hashed_password = hash_password(payload.new_password)
    user.failed_login_count = 0
    user.locked_until = None
    # Revoke ALL existing sessions after password reset
    db.query(RefreshSession).filter(
        RefreshSession.user_id == user.id,
        RefreshSession.revoked_at.is_(None),
    ).update({"revoked_at": now})
    db.commit()

    _clear_auth_cookies(response)
    _audit(db, "password_reset", request, user_id=user.id)
    return {"status": "password_reset", "message": "Password has been reset. Please log in with your new password."}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change password for authenticated user and revoke all other sessions."""
    if current_user.is_demo:
        raise HTTPException(status_code=400, detail="Demo account passwords cannot be changed.")

    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")

    ok_pw, pw_err = validate_password_policy(payload.new_password)
    if not ok_pw:
        raise HTTPException(status_code=400, detail=pw_err)

    now = datetime.datetime.utcnow()
    current_user.hashed_password = hash_password(payload.new_password)

    # Revoke all other active sessions
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    current_hash = hash_token(raw_refresh) if raw_refresh else None
    q = db.query(RefreshSession).filter(
        RefreshSession.user_id == current_user.id,
        RefreshSession.revoked_at.is_(None),
    )
    if current_hash:
        q = q.filter(RefreshSession.token_hash != current_hash)
    q.update({"revoked_at": now})
    db.commit()

    _audit(db, "password_changed", request, user_id=current_user.id)
    return {"status": "updated", "message": "Password changed successfully. Other sessions have been logged out."}


@router.get("/sessions")
def list_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List active refresh sessions for the current user."""
    now = datetime.datetime.utcnow()
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    current_hash = hash_token(raw_refresh) if raw_refresh else None

    rows = (
        db.query(RefreshSession)
        .filter(
            RefreshSession.user_id == current_user.id,
            RefreshSession.revoked_at.is_(None),
            RefreshSession.expires_at > now,
        )
        .order_by(RefreshSession.created_at.desc())
        .all()
    )

    return {
        "sessions": [
            {
                "session_id": s.session_id,
                "user_agent": s.user_agent,
                "ip_address": s.ip_address,
                "remember_me": s.remember_me,
                "is_current": bool(current_hash and s.token_hash == current_hash),
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "expires_at": s.expires_at.isoformat() if s.expires_at else None,
            }
            for s in rows
        ]
    }


@router.delete("/sessions")
def revoke_other_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Log out all other devices/sessions except the current cookie."""
    now = datetime.datetime.utcnow()
    raw_refresh = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    current_hash = hash_token(raw_refresh) if raw_refresh else None

    q = db.query(RefreshSession).filter(
        RefreshSession.user_id == current_user.id,
        RefreshSession.revoked_at.is_(None),
    )
    if current_hash:
        q = q.filter(RefreshSession.token_hash != current_hash)
    revoked_count = q.update({"revoked_at": now})
    db.commit()

    return {"status": "revoked", "revoked_count": revoked_count}


@router.post("/invites", status_code=status.HTTP_201_CREATED)
def create_invite(
    payload: CreateInviteRequest,
    request: Request,
    admin_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Admin-only: invite a bank_officer (linked to one bank) or admin via 48h single-use token."""
    email_norm = payload.email.strip().lower()
    if payload.role == "bank_officer" and not (payload.bank_id and payload.bank_id.strip()):
        raise HTTPException(status_code=400, detail="bank_id is required when inviting a bank officer.")

    raw_token = generate_opaque_token(32)
    invite_id = f"INV-{secrets.token_hex(4).upper()}"
    now = datetime.datetime.utcnow()

    invite = InviteToken(
        invite_id=invite_id,
        email=email_norm,
        role=payload.role,
        bank_id=payload.bank_id.strip() if payload.bank_id else None,
        token_hash=hash_token(raw_token),
        invited_by_user_id=admin_user.id,
        expires_at=now + datetime.timedelta(hours=settings.INVITE_EXPIRE_HOURS),
    )
    db.add(invite)
    db.commit()

    _audit(db, "invite_created", request, user_id=admin_user.id, details={"role": payload.role, "bank_id": invite.bank_id})

    result: Dict[str, Any] = {
        "invite_id": invite.invite_id,
        "email": invite.email,
        "role": invite.role,
        "bank_id": invite.bank_id,
        "expires_at": invite.expires_at.isoformat() + "Z",
        "invite_token": raw_token, # Shown once to admin to share securely
    }
    return result


@router.get("/invites")
def list_invites(
    admin_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Admin-only: list created officer/admin invites."""
    invites = db.query(InviteToken).order_by(InviteToken.created_at.desc()).limit(50).all()
    now = datetime.datetime.utcnow()
    return {
        "invites": [
            {
                "invite_id": i.invite_id,
                "email": i.email,
                "role": i.role,
                "bank_id": i.bank_id,
                "status": (
                    "revoked" if i.revoked_at
                    else "accepted" if i.accepted_at
                    else "expired" if i.expires_at < now
                    else "pending"
                ),
                "expires_at": i.expires_at.isoformat() + "Z",
                "created_at": i.created_at.isoformat() + "Z" if i.created_at else None,
            }
            for i in invites
        ]
    }


@router.delete("/invites/{invite_id}")
def revoke_invite(
    invite_id: str,
    request: Request,
    admin_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Admin-only: revoke a pending invite."""
    invite = db.query(InviteToken).filter(InviteToken.invite_id == invite_id).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invite not found.")
    if invite.accepted_at:
        raise HTTPException(status_code=400, detail="Cannot revoke an already-accepted invite.")
    invite.revoked_at = datetime.datetime.utcnow()
    db.commit()
    _audit(db, "invite_revoked", request, user_id=admin_user.id, details={"invite_id": invite_id})
    return {"status": "revoked", "invite_id": invite_id}


@router.post("/accept-invite")
def accept_invite(
    payload: AcceptInviteRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Accept a role-bound, single-use, expiring invite to create a bank_officer or admin account."""
    ok_pw, pw_err = validate_password_policy(payload.password)
    if not ok_pw:
        raise HTTPException(status_code=400, detail=pw_err)

    now = datetime.datetime.utcnow()
    t_hash = hash_token(payload.token.strip())
    invite = db.query(InviteToken).filter(InviteToken.token_hash == t_hash).first()

    if not invite or invite.revoked_at or invite.accepted_at or invite.expires_at < now:
        raise HTTPException(status_code=400, detail="This invite link is invalid, expired, or has already been used.")

    if db.query(User).filter(User.email == invite.email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    norm_mobile = normalize_mobile(payload.mobile) if payload.mobile else None
    if norm_mobile and db.query(User).filter(User.mobile == norm_mobile).first():
        raise HTTPException(status_code=409, detail="This mobile number is already registered.")

    user = User(
        username=invite.email,
        full_name=payload.full_name.strip(),
        mobile=norm_mobile,
        email=invite.email,
        hashed_password=hash_password(payload.password),
        role=invite.role, # Bound strictly to the invite's role
        bank_id=invite.bank_id, # Bound strictly to the invite's bank
        preferred_language=payload.preferred_language or "en",
        is_active=True,
        is_demo=False,
        email_verified_at=now,
    )
    db.add(user)
    invite.accepted_at = now
    db.commit()
    db.refresh(user)

    _audit(db, "invite_accepted", request, user_id=user.id, details={"invite_id": invite.invite_id, "role": user.role})
    return _issue_session(db, user, request, response, remember_me=False)


@router.delete("/me")
def delete_my_account(
    payload: DeleteAccountRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete the authenticated user's account and personal data after password confirmation."""
    if current_user.is_demo:
        raise HTTPException(status_code=400, detail="Demo accounts cannot be deleted.")

    if not verify_password(payload.password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Password confirmation is incorrect.")

    user_id = current_user.id
    farmer_ref = current_user.farmer_ref

    if farmer_ref:
        farmer = db.query(Farmer).filter(Farmer.farmer_id == farmer_ref).first()
        if farmer:
            db.delete(farmer)

    db.delete(current_user)
    db.commit()

    _clear_auth_cookies(response)
    _audit(db, "account_deleted", request, user_id=user_id)
    return {"status": "deleted", "message": "Your account and associated personal records have been deleted."}
