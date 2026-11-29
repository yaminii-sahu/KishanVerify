"""
Comprehensive Auth, Security, OTP, RBAC & Route Enumeration Tests
===================================================================
"""

import datetime
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import Base, engine, SessionLocal
from app.core.migrations import run_migrations
from app.core.seed import seed_database
from app.core.security import hash_password, hash_token, rate_limiter
from app.models.models import Farmer, Grievance, OTPToken, User


# Explicit allowlist of intentionally public routes
PUBLIC_ROUTE_ALLOWLIST = {
    ("GET", "/"),
    ("GET", "/{full_path:path}"),
    ("GET", "/health"),
    ("GET", "/docs"),
    ("GET", "/redoc"),
    ("GET", "/openapi.json"),
    # Auth public endpoints
    ("POST", "/api/v1/auth/signup"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/demo-login"),
    ("POST", "/api/v1/auth/refresh"),
    ("POST", "/api/v1/auth/logout"),
    ("POST", "/api/v1/auth/verify-mobile"),
    ("POST", "/api/v1/auth/verify-email"),
    ("POST", "/api/v1/auth/resend-otp"),
    ("POST", "/api/v1/auth/forgot-password"),
    ("POST", "/api/v1/auth/reset-password"),
    ("POST", "/api/v1/auth/accept-invite"),
    # Public info & contact endpoints
    ("GET", "/api/v1/contact/helplines"),
    ("POST", "/api/v1/contact/submit"),
}

PUBLIC_PREFIX_ALLOWLIST = (
    "/api/v1/schemes",
    "/api/v1/mandi",
    "/api/v1/weather",
    "/api/v1/offices",
)


def _route_has_auth_dependency(route: APIRoute) -> bool:
    """Inspect route & router dependencies to verify `get_current_user` or `require_role` is attached."""
    def _walk(dependant) -> bool:
        call_name = getattr(dependant.call, "__name__", "")
        if call_name in ("get_current_user", "_role_checker"):
            return True
        for sub in dependant.dependencies:
            if _walk(sub):
                return True
        return False

    return _walk(route.dependant)


def setup_module():
    Base.metadata.create_all(bind=engine)
    run_migrations()
    seed_database()
    rate_limiter.reset()


def test_every_non_public_route_has_auth_dependency():
    """Enumerate all FastAPI routes and fail if any non-allowlisted route lacks auth."""
    unprotected = []
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        path = route.path
        if any(path.startswith(prefix) for prefix in PUBLIC_PREFIX_ALLOWLIST):
            continue
        for method in route.methods or []:
            if method in ("HEAD", "OPTIONS"):
                continue
            if (method, path) in PUBLIC_ROUTE_ALLOWLIST:
                continue
            if not _route_has_auth_dependency(route):
                unprotected.append(f"{method} {path}")

    assert not unprotected, f"Unprotected endpoints found without auth dependency: {unprotected}"


def test_unauthenticated_requests_return_401():
    client = TestClient(app)
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/loans/me").status_code == 401
    assert client.get("/api/v1/farmers/me/profile").status_code == 401
    assert client.get("/api/v1/admin/stats").status_code == 401
    assert client.get("/api/v1/grievances/").status_code == 401


def test_signup_otp_login_refresh_logout_and_password_hashing():
    rate_limiter.reset()
    client = TestClient(app)
    mobile = "+919800112233"

    # Clean up if leftover from previous run
    db = SessionLocal()
    existing_u = db.query(User).filter(User.mobile == mobile).first()
    if existing_u:
        if existing_u.farmer_ref:
            f = db.query(Farmer).filter(Farmer.farmer_id == existing_u.farmer_ref).first()
            if f:
                db.delete(f)
        db.delete(existing_u)
        db.commit()
    db.close()

    # 1. Weak password rejected
    res_weak = client.post("/api/v1/auth/signup", json={
        "full_name": "Test Kisan",
        "mobile": "9800112233",
        "password": "password123",
        "accepted_terms": True,
    })
    assert res_weak.status_code == 400

    # 2. Valid signup (even if client tries to pass role="admin", server ignores/sets farmer)
    res = client.post("/api/v1/auth/signup", json={
        "full_name": "Test Kisan",
        "mobile": "9800112233",
        "email": "test.kisan@example.com",
        "password": "StrongFarmerPassword!99",
        "preferred_language": "hi",
        "state": "Chhattisgarh",
        "district": "Raipur",
        "role": "admin",
        "accepted_terms": True,
    })
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["status"] == "otp_required"
    farmer_ref = data["farmer_ref"]

    # 3. Verify password is Argon2id hashed (not plaintext)
    db = SessionLocal()
    u = db.query(User).filter(User.mobile == mobile).first()
    assert u is not None
    assert u.role == "farmer"
    assert u.hashed_password.startswith("$argon2id$")
    assert "StrongFarmerPassword!99" not in u.hashed_password

    # Replace OTP code with known test code hash to test verification & attempt limits
    otp_row = db.query(OTPToken).filter(OTPToken.target == mobile, OTPToken.used_at.is_(None)).first()
    assert otp_row is not None
    otp_row.code_hash = hash_token("654321")
    db.commit()
    db.close()

    # 4. Duplicate mobile rejected
    res_dup = client.post("/api/v1/auth/signup", json={
        "full_name": "Other",
        "mobile": "9800112233",
        "password": "StrongFarmerPassword!99",
        "accepted_terms": True,
    })
    assert res_dup.status_code == 409

    # 5. Unverified login rejected with ACCOUNT_UNVERIFIED
    res_unverified = client.post("/api/v1/auth/login", json={
        "identifier": "9800112233",
        "password": "StrongFarmerPassword!99",
    })
    assert res_unverified.status_code == 403
    assert res_unverified.json()["detail"]["code"] == "ACCOUNT_UNVERIFIED"

    # 6. Wrong OTP decrements attempts, right OTP succeeds and sets refresh cookie
    res_bad_otp = client.post("/api/v1/auth/verify-mobile", json={"target": mobile, "code": "000000"})
    assert res_bad_otp.status_code == 400
    assert "4 attempt(s) remaining" in res_bad_otp.json()["detail"]

    res_ok_otp = client.post("/api/v1/auth/verify-mobile", json={"target": mobile, "code": "654321"})
    assert res_ok_otp.status_code == 200
    tokens = res_ok_otp.json()
    assert tokens["access_token"]
    assert tokens["user"]["role"] == "farmer"
    assert tokens["user"]["farmer_ref"] == farmer_ref

    # 7. Refresh rotates cookie and issues new token
    res_refresh = client.post("/api/v1/auth/refresh")
    assert res_refresh.status_code == 200
    new_token = res_refresh.json()["access_token"]
    assert new_token

    # 8. Farmer cannot read another farmer's records (403)
    res_other = client.get(
        "/api/v1/farmers/me/profile?farmer_id=FV12345",
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert res_other.status_code == 403

    # 9. Farmer cannot access admin endpoints (403)
    res_admin = client.get(
        "/api/v1/admin/stats",
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert res_admin.status_code == 403

    # 10. Logout revokes session
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_neutral_login_errors_and_lockout():
    rate_limiter.reset()
    client = TestClient(app)

    res_unknown = client.post("/api/v1/auth/login", json={
        "identifier": "+919999988888",
        "password": "WrongPassword123",
    })
    assert res_unknown.status_code == 401
    assert res_unknown.json()["detail"] == "Invalid mobile/email or password."

    # Wrong password on demo farmer 5 times triggers lockout (423)
    for _ in range(4):
        r = client.post("/api/v1/auth/login", json={
            "identifier": "+919876543210",
            "password": "WrongPassword123",
        })
        assert r.status_code == 401
        assert r.json()["detail"] == "Invalid mobile/email or password."

    r_locked = client.post("/api/v1/auth/login", json={
        "identifier": "+919876543210",
        "password": "WrongPassword123",
    })
    assert r_locked.status_code == 423
    assert "locked_until" in r_locked.json()["detail"]

    # Reset lock for subsequent tests
    db = SessionLocal()
    ramesh = db.query(User).filter(User.username == "ramesh").first()
    if ramesh:
        ramesh.failed_login_count = 0
        ramesh.locked_until = None
        db.commit()
    db.close()


def test_bank_officer_scoping_and_invites():
    rate_limiter.reset()
    client = TestClient(app)

    # Admin demo login
    admin_res = client.post("/api/v1/auth/demo-login", json={"role": "admin"})
    assert admin_res.status_code == 200
    admin_token = admin_res.json()["access_token"]

    # Admin creates bank_officer invite for CRGB
    invite_email = "officer.crgb.test@example.com"
    db = SessionLocal()
    old_u = db.query(User).filter(User.email == invite_email).first()
    if old_u:
        db.delete(old_u)
        db.commit()
    db.close()

    inv_res = client.post(
        "/api/v1/auth/invites",
        json={"email": invite_email, "role": "bank_officer", "bank_id": "Chhattisgarh Rajya Gramin Bank"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert inv_res.status_code == 201
    inv_token = inv_res.json()["invite_token"]

    # Accept invite -> creates bank_officer bound to CRGB
    acc_res = client.post("/api/v1/auth/accept-invite", json={
        "token": inv_token,
        "full_name": "CRGB Officer",
        "password": "OfficerPassword!99",
    })
    assert acc_res.status_code == 200
    crgb_token = acc_res.json()["access_token"]
    assert acc_res.json()["user"]["role"] == "bank_officer"
    assert acc_res.json()["user"]["bank_id"] == "Chhattisgarh Rajya Gramin Bank"

    # Single-use enforced
    reuse_res = client.post("/api/v1/auth/accept-invite", json={
        "token": inv_token,
        "full_name": "CRGB Officer 2",
        "password": "OfficerPassword!99",
    })
    assert reuse_res.status_code == 400

    # CRGB officer cannot act on SBI grievance (403)
    db = SessionLocal()
    sbi_grv = db.query(Grievance).filter(Grievance.bank_name.ilike("%State Bank%")).first()
    db.close()
    if sbi_grv:
        act_res = client.post(
            f"/api/v1/grievances/{sbi_grv.id}/action",
            json={"action": "acknowledge", "note": "Test"},
            headers={"Authorization": f"Bearer {crgb_token}"},
        )
        assert act_res.status_code == 403
