import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_or_create_report_idempotent():
    # 1. Get or create for Loan
    res1 = client.post("/api/v1/reports/get-or-create", json={
        "farmer_id": "FV12345",
        "record_type": "loan",
        "record_ref": "LN-2024-8812"
    })
    assert res1.status_code == 200
    data1 = res1.json()
    assert "report_ref" in data1
    assert data1["record_type"] == "Loan"
    report_ref = data1["report_ref"]

    # 2. Call again with same ref -> returns same report
    res2 = client.post("/api/v1/reports/get-or-create", json={
        "farmer_id": "FV12345",
        "record_type": "loan",
        "record_ref": "LN-2024-8812"
    })
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["report_ref"] == report_ref

    # 3. Retrieve exact report detail
    detail_res = client.get(f"/api/v1/reports/detail/{report_ref}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["report_ref"] == report_ref
    assert "figures" in detail
    assert "sources" in detail
    assert detail["figures"]["approved_amount"] > 0

def test_get_report_detail_by_record_ref_deep_link():
    # Deep-link directly using loan_ref
    res = client.get("/api/v1/reports/detail/LN-2024-8812")
    assert res.status_code == 200
    data = res.json()
    assert "figures" in data
    assert data["figures"]["approved_amount"] > 0
