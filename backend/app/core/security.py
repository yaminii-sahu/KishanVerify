"""
Security & Cryptography Utilities for KisanVerify Auth
======================================================
- Password hashing via Argon2id (argon2-cffi)
- Password policy validation (min 8 chars + common-password blocklist)
- JWT access tokens (short-lived, ~15 min)
- Opaque refresh/reset/invite tokens hashed with SHA-256
- Constant-time comparisons, E.164 mobile normalization, and sliding-window rate limiting
"""

import datetime
import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Any, Dict, Optional, Tuple

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from jose import JWTError, jwt

from app.core.config import settings

# Argon2id hasher with secure defaults (time_cost=3, memory_cost=65536, parallelism=4)
_argon2_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)

ALGORITHM = "HS256"

# Small blocklist of ultra-common weak passwords (lowercase comparison)
COMMON_PASSWORD_BLOCKLIST = {
    "password", "password123", "12345678", "123456789", "1234567890",
    "qwerty123", "abc12345", "iloveyou", "admin123", "welcome1",
    "kisan123", "farmer123", "india123", "00000000", "11111111",
    "9876543210", "letmein1", "passw0rd",
}


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _argon2_hasher.hash(password)


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    if not plain_password or not stored_hash:
        return False
    try:
        return _argon2_hasher.verify(stored_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError, Exception):
        return False


def validate_password_policy(password: str) -> Tuple[bool, Optional[str]]:
    """
    Validate password strength without awkward composition rules:
    - Minimum 8 characters, maximum 128 characters
    - Not in the common-password blocklist
    """
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    if password.strip().lower() in COMMON_PASSWORD_BLOCKLIST:
        return False, "This password is too common. Please choose a stronger password."
    return True, None


def generate_opaque_token(nbytes: int = 48) -> str:
    """Generate a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    """Hash a token/OTP using SHA-256 for safe database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    """Constant-time string comparison to prevent timing side channels."""
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def normalize_mobile(raw_mobile: str) -> Optional[str]:
    """
    Normalize a mobile number to E.164 format (+91XXXXXXXXXX for Indian numbers).
    Returns None if invalid.
    """
    if not raw_mobile:
        return None
    cleaned = re.sub(r"[\s\-().]", "", raw_mobile.strip())
    if re.fullmatch(r"[6-9]\d{9}", cleaned):
        return f"+91{cleaned}"
    if re.fullmatch(r"91[6-9]\d{9}", cleaned):
        return f"+{cleaned}"
    if re.fullmatch(r"\+91[6-9]\d{9}", cleaned):
        return cleaned
    # General E.164 fallback (+ followed by 8-15 digits)
    if re.fullmatch(r"\+[1-9]\d{7,14}", cleaned):
        return cleaned
    return None


def create_access_token(
    user_id: int,
    role: str,
    farmer_ref: Optional[str] = None,
    bank_id: Optional[str] = None,
    session_id: Optional[str] = None,
    is_demo: bool = False,
    expires_delta: Optional[datetime.timedelta] = None,
) -> str:
    """Create a short-lived signed JWT access token."""
    now = datetime.datetime.now(datetime.timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else datetime.timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "farmer_ref": farmer_ref,
        "bank_id": bank_id,
        "sid": session_id,
        "is_demo": is_demo,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT access token. Returns claims or None if invalid/expired."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access" or not payload.get("sub"):
            return None
        return payload
    except JWTError:
        return None


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by arbitrary string (IP/account)."""

    def __init__(self):
        self._buckets: Dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, int]:
        """
        Check if a request is allowed under the rate limit.
        Returns (allowed, retry_after_seconds).
        """
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1, int(q[0] + window_seconds - now) + 1)
                return False, retry_after
            q.append(now)
            return True, 0

    def reset(self, key: Optional[str] = None):
        with self._lock:
            if key is None:
                self._buckets.clear()
            else:
                self._buckets.pop(key, None)


rate_limiter = SlidingWindowRateLimiter()
