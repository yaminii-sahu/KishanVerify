"""
FastAPI Authentication & Authorization Dependencies
====================================================
Provides `get_current_user`, `get_optional_user`, `require_role(...)`,
and record-ownership / bank-scoping helpers.
"""

from typing import Callable, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.models import User

_bearer_scheme = HTTPBearer(auto_error=False)

BANK_ALIASES = {
    "sbi": "state bank of india",
    "state bank of india": "state bank of india",
    "crgb": "chhattisgarh rajya gramin bank",
    "chhattisgarh rajya gramin bank": "chhattisgarh rajya gramin bank",
    "gramin bank": "chhattisgarh rajya gramin bank",
    "coop": "district central coop bank",
    "district central coop bank": "district central coop bank",
}


def canonical_bank(name: Optional[str]) -> str:
    if not name:
        return ""
    norm = name.strip().lower()
    return BANK_ALIASES.get(norm, norm)


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Validate Bearer access token and return the active User.
    Raises 401 if unauthenticated, expired, or inactive.
    """
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive or not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_optional_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Return current user if a valid Bearer token is present, otherwise None."""
    if not credentials or credentials.scheme.lower() != "bearer":
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        return None
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        return None
    return user


def require_role(*allowed_roles: str) -> Callable:
    """
    Dependency factory enforcing that `current_user.role` is in `allowed_roles`.
    Returns 401 if unauthenticated, 403 if forbidden.
    """
    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )
        return current_user

    return _role_checker


def assert_farmer_access(current_user: User, target_farmer_ref: Optional[str]) -> str:
    """
    Ensure a farmer can only access their own records.
    Returns the resolved farmer_ref to query.
    """
    if current_user.role == "farmer":
        if not current_user.farmer_ref:
            raise HTTPException(status_code=403, detail="Farmer profile not linked to this account.")
        if target_farmer_ref and target_farmer_ref != current_user.farmer_ref:
            raise HTTPException(status_code=403, detail="You can only access your own farmer records.")
        return current_user.farmer_ref

    if current_user.role in ("admin", "bank_officer"):
        return target_farmer_ref or ""

    raise HTTPException(status_code=403, detail="Forbidden.")


def assert_bank_access(current_user: User, target_bank_name: Optional[str]) -> None:
    """
    Ensure a bank_officer can only act on records belonging to their assigned bank.
    Admins have full access across all banks.
    """
    if current_user.role == "admin":
        return
    if current_user.role == "bank_officer":
        officer_bank = canonical_bank(current_user.bank_id)
        record_bank = canonical_bank(target_bank_name)
        if not officer_bank or (record_bank and officer_bank != record_bank):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bank officers can only access records assigned to their own bank.",
            )
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden.")
