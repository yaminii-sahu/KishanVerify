import random
import datetime
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.auth_deps import assert_bank_access, assert_farmer_access, canonical_bank, get_current_user, require_role
from app.core.database import get_db
from app.models.models import Grievance, GrievanceEvent, Farmer, Loan, LoanApplication, MSPRecord, InsuranceRecord, BankAccount, User

router = APIRouter(
    prefix="/grievances",
    tags=["Grievances & Complaints"],
    dependencies=[Depends(get_current_user)],
)

class GrievanceCreateRequest(BaseModel):
    farmer_id: str = "FV12345"
    issue_type: str = "Loan Discrepancy"
    description: str
    attachment_name: Optional[str] = None
    bank_name: Optional[str] = None
    branch_name: Optional[str] = None
    record_type: Optional[str] = None # "Loan", "MSP", "Insurance", "Scheme", "General"
    record_ref: Optional[str] = None
    account_last4: Optional[str] = None
    difference_amount: Optional[float] = 0.0

class GrievanceStatusUpdateRequest(BaseModel):
    status: str # "In Progress", "Resolved", "Escalated", "Under Investigation", "Awaiting Farmer Info"
    resolution_notes: Optional[str] = None

class GrievanceOfficerActionRequest(BaseModel):
    action: str # "acknowledge", "request_info", "respond", "resolve", "escalate"
    actor_name: str = "Vikas Sharma (SBI Patan)"
    actor_role: str = "bank" # "bank", "admin"
    note: str
    new_status: Optional[str] = None
    escalate_to: Optional[str] = None

class GrievanceFarmerReplyRequest(BaseModel):
    farmer_id: Optional[str] = "FV12345"
    message: str
    attachment_name: Optional[str] = None

def serialize_grievance(g: Grievance) -> Dict[str, Any]:
    events = []
    if g.events:
        for ev in g.events:
            events.append({
                "id": ev.id,
                "action": ev.action,
                "actor_role": ev.actor_role,
                "actor_name": ev.actor_name,
                "note": ev.note,
                "timestamp": ev.timestamp.isoformat() if ev.timestamp else "",
            })
    elif g.timeline:
        events = list(g.timeline)

    return {
        "id": g.id,
        "grievance_ref": g.grievance_ref,
        "farmer_id": g.farmer.farmer_id if g.farmer else "FV12345",
        "farmer_name": g.farmer_name,
        "bank_name": g.bank_name or "State Bank of India",
        "branch_name": getattr(g, "branch_name", None) or "Patan Branch",
        "record_type": g.record_type or "Loan",
        "record_ref": g.record_ref,
        "account_last4": g.account_last4 or "1234",
        "difference_amount": float(g.difference_amount or 0.0),
        "issue_type": g.issue_type,
        "category": g.category or g.issue_type,
        "description": g.description,
        "status": g.status,
        "attachment_name": g.attachment_name,
        "resolution_notes": g.resolution_notes,
        "timeline": events,
        "date": g.created_at.strftime("%d %b %Y") if g.created_at else "N/A",
        "created_at": g.created_at.isoformat() if g.created_at else None,
        "updated_at": g.updated_at.isoformat() if hasattr(g, "updated_at") and g.updated_at else None,
    }

@router.get("/")
def list_all_grievances(
    status: Optional[str] = None,
    issue_type: Optional[str] = None,
    bank_name: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_role("bank_officer", "admin")),
    db: Session = Depends(get_db)
):
    """
    List all grievances with filtering for bank admin console and grievance dashboard.
    Bank officers only see grievances routed to their assigned bank.
    """
    query = db.query(Grievance)
    
    if status and status.lower() != "all":
        query = query.filter(Grievance.status.ilike(status.strip()))
    if issue_type and issue_type.lower() != "all":
        query = query.filter(Grievance.issue_type.ilike(issue_type.strip()))
    if bank_name and bank_name.lower() != "all":
        query = query.filter(Grievance.bank_name.ilike(f"%{bank_name.strip()}%"))
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Grievance.grievance_ref.ilike(term),
                Grievance.farmer_name.ilike(term),
                Grievance.description.ilike(term),
                Grievance.record_ref.ilike(term)
            )
        )

    records = query.order_by(Grievance.id.desc()).all()
    if current_user.role == "bank_officer":
        officer_bank = canonical_bank(current_user.bank_id)
        records = [g for g in records if canonical_bank(g.bank_name) == officer_bank]
    return [serialize_grievance(g) for g in records]

@router.get("/farmer/{farmer_id}")
def list_farmer_grievances(
    farmer_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns all grievances for a specific farmer with complete event timelines.
    """
    resolved_ref = assert_farmer_access(current_user, farmer_id)
    farmer = db.query(Farmer).filter_by(farmer_id=resolved_ref).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    records = db.query(Grievance).filter_by(farmer_id=farmer.id).order_by(Grievance.id.desc()).all()
    return [serialize_grievance(g) for g in records]

@router.get("/{grievance_id}")
def get_grievance_detail(
    grievance_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get a single grievance by ID.
    """
    g = db.query(Grievance).filter_by(id=grievance_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Grievance not found")
    if current_user.role == "farmer":
        farmer = db.query(Farmer).filter_by(id=g.farmer_id).first()
        assert_farmer_access(current_user, farmer.farmer_id if farmer else None)
    elif current_user.role == "bank_officer":
        assert_bank_access(current_user, g.bank_name)
    return serialize_grievance(g)

@router.post("/")
def create_grievance(
    req: GrievanceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Creates a new grievance and deterministically routes it to the correct bank queue.
    """
    resolved_ref = assert_farmer_access(current_user, req.farmer_id)
    farmer = db.query(Farmer).filter_by(farmer_id=resolved_ref).first()
    if not farmer:
        farmer = db.query(Farmer).first()

    # Determine bank routing
    bank_name = req.bank_name
    if not bank_name or bank_name.lower() == "unassigned":
        if req.record_type == "Loan" and req.record_ref:
            loan = db.query(Loan).filter_by(loan_ref=req.record_ref).first()
            if loan:
                bank_name = loan.bank_name
            else:
                loan_app = db.query(LoanApplication).filter_by(application_ref=req.record_ref).first()
                if loan_app and loan_app.bank_name:
                    bank_name = loan_app.bank_name
        if not bank_name and farmer:
            primary_acc = db.query(BankAccount).filter_by(farmer_id=farmer.id, is_primary=True).first()
            if primary_acc:
                bank_name = primary_acc.bank_name
            elif farmer.bank_name:
                bank_name = farmer.bank_name
        if not bank_name:
            bank_name = "State Bank of India"

    ref_num = random.randint(1000, 9999)
    grievance_ref = f"GRV-2025-{ref_num}"
    now_dt = datetime.datetime.utcnow()

    initial_event = {
        "action": "created",
        "actor_role": "farmer",
        "actor_name": farmer.name if farmer else "Ramesh Kumar",
        "note": f"Grievance submitted and routed to {bank_name} queue.",
        "timestamp": now_dt.isoformat(),
    }

    new_g = Grievance(
        grievance_ref=grievance_ref,
        farmer_id=farmer.id if farmer else 1,
        farmer_name=farmer.name if farmer else "Ramesh Kumar",
        bank_name=bank_name,
        bank_id="SBI_DURG" if "State Bank" in bank_name else "COOP_DURG",
        record_type=req.record_type or "Loan",
        record_ref=req.record_ref,
        account_last4=req.account_last4 or (farmer.account_number_masked[-4:] if farmer and farmer.account_number_masked else "1234"),
        difference_amount=float(req.difference_amount or 0.0),
        category=req.issue_type,
        issue_type=req.issue_type,
        description=req.description[:1000],
        status="Raised",
        attachment_name=req.attachment_name or "Loan_Sanction.pdf",
        resolution_notes=f"Routed to {bank_name} Patan Branch officer queue for ledger reconciliation.",
        timeline=[initial_event],
        created_at=now_dt,
        updated_at=now_dt,
    )

    db.add(new_g)
    db.flush()

    # Add DB GrievanceEvent
    event_row = GrievanceEvent(
        grievance_id=new_g.id,
        action="created",
        actor_role="farmer",
        actor_name=farmer.name if farmer else "Ramesh Kumar",
        note=f"Grievance submitted and routed to {bank_name} queue.",
        timestamp=now_dt,
    )
    db.add(event_row)
    db.commit()
    db.refresh(new_g)

    return serialize_grievance(new_g)

@router.post("/{grievance_id}/action")
def officer_action_on_grievance(
    grievance_id: int,
    req: GrievanceOfficerActionRequest,
    current_user: User = Depends(require_role("bank_officer", "admin")),
    db: Session = Depends(get_db)
):
    """
    Bank officer actions: acknowledge, request_info, respond, resolve, escalate.
    """
    g = db.query(Grievance).filter_by(id=grievance_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Grievance not found")
    assert_bank_access(current_user, g.bank_name)

    action = req.action.lower()
    now_dt = datetime.datetime.utcnow()

    if action == "acknowledge":
        g.status = "Under Investigation"
        event_note = req.note or "Complaint acknowledged by Bank Branch Officer. Assigned for ledger and sanction verification."
    elif action == "request_info":
        g.status = "Awaiting Farmer Info"
        event_note = req.note or "Additional documents or passbook clarification requested from farmer."
    elif action == "respond":
        g.status = "In Progress"
        event_note = req.note or "Bank officer response posted."
    elif action == "resolve":
        g.status = "Resolved"
        g.resolution_notes = req.note
        event_note = f"Resolution: {req.note}"
    elif action == "escalate":
        g.status = "Escalated"
        target = req.escalate_to or "District Lead Bank Manager / Banking Ombudsman"
        event_note = f"Escalated to {target}: {req.note}"
    else:
        if req.new_status:
            g.status = req.new_status
        event_note = req.note

    g.updated_at = now_dt

    # Append to timeline JSON
    timeline = list(g.timeline or [])
    timeline.append({
        "action": action,
        "actor_role": req.actor_role,
        "actor_name": req.actor_name,
        "note": event_note,
        "timestamp": now_dt.isoformat(),
    })
    g.timeline = timeline

    # Also persist to GrievanceEvent table
    ev_row = GrievanceEvent(
        grievance_id=g.id,
        action=action,
        actor_role=req.actor_role,
        actor_name=req.actor_name,
        note=event_note,
        timestamp=now_dt,
    )
    db.add(ev_row)
    db.commit()
    db.refresh(g)

    return serialize_grievance(g)

@router.post("/{grievance_id}/reply")
def farmer_reply_to_grievance(
    grievance_id: int,
    req: GrievanceFarmerReplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Farmer provides requested info or document response back to the bank.
    """
    g = db.query(Grievance).filter_by(id=grievance_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Grievance not found")
    if current_user.role == "farmer":
        farmer = db.query(Farmer).filter_by(id=g.farmer_id).first()
        assert_farmer_access(current_user, farmer.farmer_id if farmer else None)

    now_dt = datetime.datetime.utcnow()
    farmer_name = g.farmer_name or "Ramesh Kumar"

    g.status = "Under Investigation"
    if req.attachment_name:
        g.attachment_name = req.attachment_name
    g.updated_at = now_dt

    timeline = list(g.timeline or [])
    reply_note = req.message
    if req.attachment_name:
        reply_note += f" [Attached: {req.attachment_name}]"

    timeline.append({
        "action": "farmer_reply",
        "actor_role": "farmer",
        "actor_name": farmer_name,
        "note": reply_note,
        "timestamp": now_dt.isoformat(),
    })
    g.timeline = timeline

    ev_row = GrievanceEvent(
        grievance_id=g.id,
        action="farmer_reply",
        actor_role="farmer",
        actor_name=farmer_name,
        note=reply_note,
        timestamp=now_dt,
    )
    db.add(ev_row)
    db.commit()
    db.refresh(g)

    return serialize_grievance(g)

@router.patch("/{grievance_id}/status")
def update_grievance_status(
    grievance_id: int,
    req: GrievanceStatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Legacy patch status endpoint updated with timeline persistence.
    """
    g = db.query(Grievance).filter_by(id=grievance_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Grievance not found")

    g.status = req.status
    if req.resolution_notes:
        g.resolution_notes = req.resolution_notes

    now_dt = datetime.datetime.utcnow()
    g.updated_at = now_dt

    timeline = list(g.timeline or [])
    timeline.append({
        "action": "status_update",
        "actor_role": "admin",
        "actor_name": "Admin Console",
        "note": f"Status updated to {req.status}. {req.resolution_notes or ''}".strip(),
        "timestamp": now_dt.isoformat(),
    })
    g.timeline = timeline

    db.commit()
    db.refresh(g)
    return serialize_grievance(g)
