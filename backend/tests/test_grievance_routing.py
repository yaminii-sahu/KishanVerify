import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_grievance_creation_auto_routes_to_bank():
    res = client.post("/api/v1/grievances/", json={
        "farmer_id": "FV12345",
        "issue_type": "Loan Discrepancy",
        "record_type": "Loan",
        "record_ref": "LN-2024-8812",
        "difference_amount": 10000.0,
        "description": "Approved loan ₹80,000 but only ₹70,000 disbursed. ₹5,000 unitemized fee.",
        "attachment_name": "Sanction_Letter.pdf"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["grievance_ref"].startswith("GRV-2025-")
    assert data["status"] == "Raised"
    assert data["bank_name"] == "State Bank of India"
    assert len(data["timeline"]) >= 1
    assert data["timeline"][0]["action"] == "created"
    
    g_id = data["id"]
    
    # Check bank can see it in admin queue
    list_res = client.get(f"/api/v1/grievances/?bank_name=State Bank of India")
    assert list_res.status_code == 200
    items = list_res.json()
    assert any(item["id"] == g_id for item in items)
    
    # Bank officer acknowledges
    ack_res = client.post(f"/api/v1/grievances/{g_id}/action", json={
        "action": "acknowledge",
        "actor_name": "Vikas Sharma (SBI Patan)",
        "actor_role": "bank",
        "note": "Case assigned for loan ledger audit."
    })
    assert ack_res.status_code == 200
    ack_data = ack_res.json()
    assert ack_data["status"] == "Under Investigation"
    assert len(ack_data["timeline"]) >= 2
    
    # Bank officer requests info
    req_res = client.post(f"/api/v1/grievances/{g_id}/action", json={
        "action": "request_info",
        "actor_name": "Vikas Sharma (SBI Patan)",
        "actor_role": "bank",
        "note": "Please upload passbook entry showing disbursement."
    })
    assert req_res.status_code == 200
    assert req_res.json()["status"] == "Awaiting Farmer Info"
    
    # Farmer replies with info
    reply_res = client.post(f"/api/v1/grievances/{g_id}/reply", json={
        "farmer_id": "FV12345",
        "message": "Passbook entry uploaded. Shows credit of ₹70,000 on 20 Jan 2024.",
        "attachment_name": "Passbook_Disbursement_Page.pdf"
    })
    assert reply_res.status_code == 200
    assert reply_res.json()["status"] == "Under Investigation"
    
    # Bank resolves
    resolve_res = client.post(f"/api/v1/grievances/{g_id}/action", json={
        "action": "resolve",
        "actor_name": "Vikas Sharma (SBI Patan)",
        "actor_role": "bank",
        "note": "Reversal of ₹5,000 administrative charge initiated per RBI guidelines."
    })
    assert resolve_res.status_code == 200
    res_data = resolve_res.json()
    assert res_data["status"] == "Resolved"
    assert "Reversal of ₹5,000" in res_data["resolution_notes"]
