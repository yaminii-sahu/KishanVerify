import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.models import Farmer, LoanApplication, LandParcel, BankAccount

client = TestClient(app)

def test_loan_applications_endpoint():
    response = client.get("/api/v1/loans/applications/me?farmer_id=FV12345")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    
    app1 = data[0]
    assert app1["application_ref"] == "APP-LN-2025-01"
    assert app1["status"] == "Not sanctioned"
    assert "MISSING_MANDATORY_DOCS" in app1["reason_codes"]
    assert len(app1["checklist"]) >= 3
    assert app1["total_required_documents_count"] >= 3
    assert app1["provided_documents_count"] <= app1["total_required_documents_count"]
    
    # Check lifecycle stages
    stages = app1["lifecycle_stages"]
    assert len(stages) == 4
    stage_names = [s["stage"] for s in stages]
    assert stage_names == ["Applied", "Under review", "Sanctioned", "Disbursed"]
    assert stages[0]["status"] == "completed"
    assert stages[1]["status"] == "current"
    assert stages[2]["status"] == "failed"

def test_my_loans_includes_applications():
    response = client.get("/api/v1/loans/me?farmer_id=FV12345")
    assert response.status_code == 200
    data = response.json()
    assert "applications" in data
    assert len(data["applications"]) >= 1
    app1 = data["applications"][0]
    assert app1["application_ref"] == "APP-LN-2025-01"
    assert app1["status"] == "Not sanctioned"
    assert app1["land_parcel_label"] is not None
