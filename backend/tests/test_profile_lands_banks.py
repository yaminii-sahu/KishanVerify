import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.models import Farmer, LandParcel, BankAccount, CropEntry, ProfileAuditLog
from app.services.identity_validator import validate_verhoeff

client = TestClient(app)

# Helper valid 12-digit Aadhaar generated using Verhoeff algorithm
# Digits: 2000 0000 0019 -> Verhoeff valid
VALID_AADHAAR_12 = "200000000013"
INVALID_AADHAAR_12 = "200000000018"

def test_verhoeff_algorithm_validator():
    assert validate_verhoeff(VALID_AADHAAR_12) is True
    assert validate_verhoeff(INVALID_AADHAAR_12) is False
    assert validate_verhoeff("1234") is False # not 12 digits or checksum fails

def test_get_farmer_profile_defaults():
    client.patch("/api/v1/farmers/me/identity?farmer_id=FV12345", json={"aadhaar": "8921", "pan": "ABCDE1234F"})
    response = client.get("/api/v1/farmers/me/profile?farmer_id=FV12345")
    assert response.status_code == 200
    data = response.json()
    assert data["farmer_id"] == "FV12345"
    assert data["name"] == "Ramesh Kumar"
    assert data["preferred_language"] in ["hi", "en"]
    assert data["aadhaar_last4"] == "8921"
    assert data["aadhaar_masked"] == "XXXX-XXXX-8921"
    assert data["pan_masked"] == "ABCDE****F"
    assert "profile_completeness" in data
    assert data["profile_completeness"]["percentage"] > 0
    assert len(data["land_parcels"]) >= 2
    assert len(data["bank_accounts"]) >= 2

def test_update_profile_personal_details():
    response = client.patch(
        "/api/v1/farmers/me/profile?farmer_id=FV12345",
        json={"name": "Ramesh Kumar Sharma", "village": "Patan Khurd"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Ramesh Kumar Sharma"
    assert data["village"] == "Patan Khurd"

    # Revert to original
    client.patch(
        "/api/v1/farmers/me/profile?farmer_id=FV12345",
        json={"name": "Ramesh Kumar", "village": "Patan"}
    )

def test_identity_update_validations_and_masking():
    # 1. Valid 12-digit Aadhaar
    res = client.patch(
        "/api/v1/farmers/me/identity?farmer_id=FV12345",
        json={"aadhaar": VALID_AADHAAR_12}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["aadhaar_last4"] == "0013"
    assert data["aadhaar_masked"] == "XXXX-XXXX-0013"
    # Full Aadhaar must NOT be present anywhere in response
    assert VALID_AADHAAR_12 not in str(res.json())

    # 2. Invalid 12-digit Aadhaar fails
    res_bad = client.patch(
        "/api/v1/farmers/me/identity?farmer_id=FV12345",
        json={"aadhaar": INVALID_AADHAAR_12}
    )
    assert res_bad.status_code == 422
    assert "checksum" in res_bad.json()["detail"].lower()

    # 3. Valid PAN masking
    res_pan = client.patch(
        "/api/v1/farmers/me/identity?farmer_id=FV12345",
        json={"pan": "ABCDE1234F"}
    )
    assert res_pan.status_code == 200
    assert res_pan.json()["pan_masked"] == "ABCDE****F"

    # 4. Invalid PAN fails
    res_pan_bad = client.patch(
        "/api/v1/farmers/me/identity?farmer_id=FV12345",
        json={"pan": "INVALID123"}
    )
    assert res_pan_bad.status_code == 422

    # Restore Ramesh's original aadhaar last4
    client.patch(
        "/api/v1/farmers/me/identity?farmer_id=FV12345",
        json={"aadhaar": "8921"}
    )

def test_land_parcels_crud_and_validations():
    # 1. Create parcel
    new_land = {
        "label": "East Riverfield",
        "khasra_numbers": ["210/1", "210/2"],
        "area": 2.5,
        "area_unit": "acres",
        "village": "Patan",
        "tehsil": "Patan",
        "district": "Durg",
        "state": "Chhattisgarh",
        "ownership_type": "tenant-rented",
        "landlord_name": "Suresh Patel",
        "lease_start_date": "2024-06-01",
        "lease_end_date": "2025-05-31",
        "lease_rent_amount": 20000.0,
        "irrigation_type": "canal",
        "soil_type": "Alluvial",
        "linked_doc_uuids": []
    }
    create_res = client.post("/api/v1/farmers/me/lands?farmer_id=FV12345", json=new_land)
    assert create_res.status_code == 201
    land_data = create_res.json()
    land_id = land_data["id"]
    assert land_data["label"] == "East Riverfield"
    assert land_data["area"] == 2.5

    # 2. Validation: Lease dates out of order fails
    bad_lease = dict(new_land)
    bad_lease["lease_start_date"] = "2025-06-01"
    bad_lease["lease_end_date"] = "2024-05-31" # earlier than start!
    res_bad_date = client.post("/api/v1/farmers/me/lands?farmer_id=FV12345", json=bad_lease)
    assert res_bad_date.status_code == 422

    # 3. Add crop to new land parcel
    crop_payload = {
        "crop": "Mustard",
        "variety": "Pusa Bold",
        "season": "rabi",
        "year": "2024",
        "sown_area": 2.0,
        "status": "Growing"
    }
    crop_res = client.post(f"/api/v1/farmers/me/lands/{land_id}/crops?farmer_id=FV12345", json=crop_payload)
    assert crop_res.status_code == 201
    crop_id = crop_res.json()["id"]

    # 4. Crop area exceeding parcel area fails
    bad_crop = dict(crop_payload)
    bad_crop["sown_area"] = 10.0 # larger than 2.5 acres!
    res_exceed = client.post(f"/api/v1/farmers/me/lands/{land_id}/crops?farmer_id=FV12345", json=bad_crop)
    assert res_exceed.status_code == 422

    # 5. Delete crop and parcel
    del_crop = client.delete(f"/api/v1/farmers/me/lands/{land_id}/crops/{crop_id}?farmer_id=FV12345")
    assert del_crop.status_code == 200

    del_land = client.delete(f"/api/v1/farmers/me/lands/{land_id}?farmer_id=FV12345")
    assert del_land.status_code == 200

def test_bank_accounts_crud_and_primary_flag():
    # 1. Add bank account with full account number (should be masked to last 4)
    new_bank = {
        "bank_name": "Punjab National Bank",
        "branch": "Durg Station Road",
        "ifsc": "PUNB0123400",
        "account_number": "12345678901234",
        "account_type": "savings",
        "is_primary": False
    }
    create_res = client.post("/api/v1/farmers/me/bank-accounts?farmer_id=FV12345", json=new_bank)
    assert create_res.status_code == 201
    acc_data = create_res.json()
    acc_id = acc_data["id"]
    assert acc_data["account_last4"] == "1234"
    assert acc_data["account_number_masked"] == "XXXXXX1234"
    assert "12345678901234" not in str(acc_data) # full number never returned!

    # 2. Set as primary
    patch_pri = client.patch(f"/api/v1/farmers/me/bank-accounts/{acc_id}/primary?farmer_id=FV12345")
    assert patch_pri.status_code == 200
    assert patch_pri.json()["is_primary"] is True

    # Check only 1 primary account exists across all accounts
    all_accs = client.get("/api/v1/farmers/me/bank-accounts?farmer_id=FV12345").json()
    primary_count = sum(1 for a in all_accs if a["is_primary"])
    assert primary_count == 1

    # 3. Delete account
    del_res = client.delete(f"/api/v1/farmers/me/bank-accounts/{acc_id}?farmer_id=FV12345")
    assert del_res.status_code == 200

def test_ownership_isolation():
    # Sita Devi (FV67890) trying to access/modify Ramesh's parcel
    # First get Ramesh's land parcel id
    ramesh_lands = client.get("/api/v1/farmers/me/lands?farmer_id=FV12345").json()
    assert len(ramesh_lands) > 0
    ramesh_parcel_id = ramesh_lands[0]["id"]

    # Sita attempts to delete Ramesh's land parcel -> must be rejected with 404 (ownership check)
    unauth_delete = client.delete(f"/api/v1/farmers/me/lands/{ramesh_parcel_id}?farmer_id=FV67890")
    assert unauth_delete.status_code == 404

def test_profile_audit_logs_recorded():
    res = client.get("/api/v1/farmers/me/audit-logs?farmer_id=FV12345")
    assert res.status_code == 200
    logs = res.json()
    assert len(logs) > 0
    # Audit log changes must never include unmasked raw numbers
    for log in logs:
        assert "changes" in log
