import datetime
import random
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session

from app.core.auth_deps import assert_farmer_access, get_current_user
from app.core.database import get_db
from app.models.models import (
    Farmer,
    Loan,
    MSPRecord,
    InsuranceRecord,
    LandParcel,
    CropEntry,
    BankAccount,
    ProfileAuditLog,
    User,
)
from app.services.identity_validator import (
    process_aadhaar_input,
    process_pan_input,
    validate_ifsc,
    process_account_number_input,
    compute_profile_completeness,
)

router = APIRouter(
    prefix="/farmers",
    tags=["Farmer Profile, Lands & Bank Accounts"],
    dependencies=[Depends(get_current_user)],
)

# ---------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------

class AttentionItem(BaseModel):
    record_type: str
    record_ref: str
    title: str
    title_hi: Optional[str] = None
    difference: float
    status: str
    link: str
    date: Optional[str] = None
    reasons: Optional[List[str]] = []

class AttentionResponse(BaseModel):
    farmer_id: str
    farmer_name: str
    count: int
    items: List[AttentionItem]
    has_discrepancies: bool

class CropEntrySchema(BaseModel):
    id: int
    crop_entry_ref: str
    land_parcel_id: int
    crop: str
    variety: Optional[str] = None
    season: str
    year: str
    sown_area: float
    sowing_date: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    status: str

    class Config:
        from_attributes = True

class CropCreateUpdateRequest(BaseModel):
    crop: str = Field(..., min_length=1, max_length=50)
    variety: Optional[str] = Field(None, max_length=100)
    season: str = Field("kharif", pattern="^(kharif|rabi|zaid)$")
    year: str = Field("2024", pattern="^20[0-9]{2}$")
    sown_area: float = Field(..., gt=0, description="Area in acres or hectares")
    sowing_date: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    status: Optional[str] = "Growing"

class LandParcelSchema(BaseModel):
    id: int
    parcel_ref: str
    farmer_id: int
    label: str
    khasra_numbers: List[str]
    area: float
    area_unit: str
    village: str
    tehsil: Optional[str] = None
    district: str
    state: str
    ownership_type: str
    ownership_other_text: Optional[str] = None
    landlord_name: Optional[str] = None
    lease_start_date: Optional[str] = None
    lease_end_date: Optional[str] = None
    lease_rent_amount: Optional[float] = None
    irrigation_type: str
    soil_type: Optional[str] = None
    linked_doc_uuids: List[str]
    crops: List[CropEntrySchema] = []

    class Config:
        from_attributes = True

class LandCreateUpdateRequest(BaseModel):
    label: str = Field(..., min_length=2, max_length=100)
    khasra_numbers: List[str] = Field(default_factory=list)
    area: float = Field(..., gt=0)
    area_unit: str = Field("acres", pattern="^(acres|hectares)$")
    village: str = Field(..., min_length=2, max_length=100)
    tehsil: Optional[str] = Field(None, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    state: str = Field("Chhattisgarh", min_length=2, max_length=100)
    ownership_type: str = Field("owned", pattern="^(owned|tenant-rented|sharecropper|leased-in|family-joint|government-leased|other)$")
    ownership_other_text: Optional[str] = None
    landlord_name: Optional[str] = None
    lease_start_date: Optional[str] = None
    lease_end_date: Optional[str] = None
    lease_rent_amount: Optional[float] = None
    irrigation_type: str = Field("rainfed", pattern="^(rainfed|canal|borewell|other)$")
    soil_type: Optional[str] = None
    linked_doc_uuids: List[str] = Field(default_factory=list)

    @validator("lease_end_date")
    def validate_lease_dates(cls, end_date, values):
        start_date = values.get("lease_start_date")
        if start_date and end_date and end_date < start_date:
            raise ValueError("Lease end date must be on or after lease start date.")
        return end_date

class BankAccountSchema(BaseModel):
    id: int
    account_ref: str
    farmer_id: int
    bank_name: str
    branch: str
    ifsc: str
    account_number_masked: str
    account_last4: str
    account_type: str
    is_primary: bool
    verification_status: str

    class Config:
        from_attributes = True

class BankAccountCreateUpdateRequest(BaseModel):
    bank_name: str = Field(..., min_length=2, max_length=100)
    branch: str = Field(..., min_length=2, max_length=100)
    ifsc: str = Field(..., min_length=11, max_length=11)
    account_number: str = Field(..., min_length=4, max_length=20, description="Enter last 4 digits or full account number")
    account_type: str = Field("savings", pattern="^(savings|KCC|crop-loan|current|other)$")
    is_primary: bool = False

    @validator("ifsc")
    def validate_ifsc_format(cls, v):
        ok, cleaned, err = validate_ifsc(v)
        if not ok:
            raise ValueError(err)
        return cleaned

    @validator("account_number")
    def validate_account_format(cls, v):
        ok, last4, err = process_account_number_input(v)
        if not ok:
            raise ValueError(err)
        return last4

class IdentityUpdateRequest(BaseModel):
    aadhaar: Optional[str] = None
    pan: Optional[str] = None

class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    name_hi: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, min_length=10, max_length=20)
    preferred_language: Optional[str] = Field(None, pattern="^(en|hi|mr|gu|pa|bn|or|ta|te|kn|ml)$")
    village: Optional[str] = Field(None, min_length=2, max_length=100)
    district: Optional[str] = Field(None, min_length=2, max_length=100)
    state: Optional[str] = Field(None, min_length=2, max_length=100)
    category: Optional[str] = Field(None, pattern="^(Small Farmer|Marginal Farmer|Large Farmer|Other)$")

class FarmerProfileResponse(BaseModel):
    farmer_id: str
    name: str
    name_hi: Optional[str] = None
    phone: str
    preferred_language: str
    village: str
    district: str
    state: str
    category: str
    land_area_acres: float
    crop: str
    bank_name: str
    account_number_masked: str
    kcc_active: bool
    aadhaar_masked: Optional[str] = None
    aadhaar_last4: Optional[str] = None
    aadhaar_status: str
    pan_masked: Optional[str] = None
    pan_status: str
    land_parcels: List[LandParcelSchema] = []
    bank_accounts: List[BankAccountSchema] = []
    profile_completeness: Dict[str, Any]

# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------

def get_farmer_or_404(db: Session, farmer_id: Optional[str] = None) -> Farmer:
    target_id = farmer_id or "FV12345"
    farmer = db.query(Farmer).filter_by(farmer_id=target_id).first()
    if not farmer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Farmer '{target_id}' not found."
        )
    return farmer

def record_audit_log(
    db: Session,
    farmer_id: str,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    changes: Optional[Dict[str, Any]] = None,
):
    try:
        log_entry = ProfileAuditLog(
            farmer_id=farmer_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id else None,
            changes=changes or {},
        )
        db.add(log_entry)
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Warning: Failed to record profile audit log: {e}")

def format_bank_account_response(acc: BankAccount) -> BankAccountSchema:
    masked_display = f"XXXXXX{acc.account_last4}"
    return BankAccountSchema(
        id=acc.id,
        account_ref=acc.account_ref,
        farmer_id=acc.farmer_id,
        bank_name=acc.bank_name,
        branch=acc.branch,
        ifsc=acc.ifsc,
        account_number_masked=masked_display,
        account_last4=acc.account_last4,
        account_type=acc.account_type,
        is_primary=acc.is_primary,
        verification_status=acc.verification_status,
    )

def build_profile_response(farmer: Farmer, db: Session) -> FarmerProfileResponse:
    parcels = db.query(LandParcel).filter_by(farmer_id=farmer.id).order_by(LandParcel.id.asc()).all()
    accounts = db.query(BankAccount).filter_by(farmer_id=farmer.id).order_by(BankAccount.id.asc()).all()

    parcel_schemas = []
    for p in parcels:
        crops = [CropEntrySchema.model_validate(c) for c in p.crops]
        parcel_schemas.append(
            LandParcelSchema(
                id=p.id,
                parcel_ref=p.parcel_ref,
                farmer_id=p.farmer_id,
                label=p.label,
                khasra_numbers=p.khasra_numbers or [],
                area=float(p.area),
                area_unit=p.area_unit,
                village=p.village,
                tehsil=p.tehsil,
                district=p.district,
                state=p.state,
                ownership_type=p.ownership_type,
                ownership_other_text=p.ownership_other_text,
                landlord_name=p.landlord_name,
                lease_start_date=p.lease_start_date,
                lease_end_date=p.lease_end_date,
                lease_rent_amount=p.lease_rent_amount,
                irrigation_type=p.irrigation_type,
                soil_type=p.soil_type,
                linked_doc_uuids=p.linked_doc_uuids or [],
                crops=crops,
            )
        )

    account_schemas = [format_bank_account_response(a) for a in accounts]
    completeness = compute_profile_completeness(farmer, parcels, accounts)

    aadhaar_masked = f"XXXX-XXXX-{farmer.aadhaar_last4}" if farmer.aadhaar_last4 else None

    return FarmerProfileResponse(
        farmer_id=farmer.farmer_id,
        name=farmer.name,
        name_hi=farmer.name_hi,
        phone=farmer.phone,
        preferred_language=farmer.preferred_language or "hi",
        village=farmer.village,
        district=farmer.district,
        state=farmer.state,
        category=farmer.category,
        land_area_acres=float(farmer.land_area_acres or 0.0),
        crop=farmer.crop,
        bank_name=farmer.bank_name,
        account_number_masked=farmer.account_number_masked,
        kcc_active=bool(farmer.kcc_active),
        aadhaar_masked=aadhaar_masked,
        aadhaar_last4=farmer.aadhaar_last4,
        aadhaar_status=farmer.aadhaar_status or "not_verified",
        pan_masked=farmer.pan_masked,
        pan_status=farmer.pan_status or "not_verified",
        land_parcels=parcel_schemas,
        bank_accounts=account_schemas,
        profile_completeness=completeness,
    )

# ---------------------------------------------------------
# Attention Endpoints (Preserved for Backward Compatibility)
# ---------------------------------------------------------

def compute_farmer_attention(farmer: Farmer, db: Session) -> AttentionResponse:
    attention_statuses = {"Needs Review", "Possible Discrepancy"}
    items: List[AttentionItem] = []

    # 1. Loans
    loans = db.query(Loan).filter_by(farmer_id=farmer.id).all()
    for l in loans:
        if l.status in attention_statuses or (l.difference and l.difference > 0 and l.status != "Verified"):
            items.append(
                AttentionItem(
                    record_type="Loan",
                    record_ref=l.loan_ref,
                    title=f"KCC Loan ({l.bank_name})",
                    title_hi=f"केसीसी ऋण ({l.bank_name})",
                    difference=float(l.difference or 0.0),
                    status=l.status,
                    link=f"/farmer/loan-verify?recordId={l.loan_ref}",
                    date=l.loan_date,
                    reasons=l.reasons or []
                )
            )

    # 2. MSP Records
    msps = db.query(MSPRecord).filter_by(farmer_id=farmer.id).all()
    for m in msps:
        if m.status in attention_statuses or (m.difference and m.difference > 0 and m.status != "Verified"):
            items.append(
                AttentionItem(
                    record_type="MSP",
                    record_ref=m.record_ref,
                    title=f"MSP Payment ({m.crop})",
                    title_hi=f"एमएसपी भुगतान ({m.crop})",
                    difference=float(m.difference or 0.0),
                    status=m.status,
                    link=f"/farmer/msp-verify?recordId={m.record_ref}",
                    date=m.payment_date,
                    reasons=m.reasons or []
                )
            )

    # 3. Insurance Records
    insurances = db.query(InsuranceRecord).filter_by(farmer_id=farmer.id).all()
    for ins in insurances:
        if ins.claim_status in attention_statuses or (ins.difference and ins.difference > 0 and ins.claim_status not in {"Verified", "Under Review"}):
            items.append(
                AttentionItem(
                    record_type="Insurance",
                    record_ref=ins.insurance_ref,
                    title=f"Crop Insurance ({ins.crop})",
                    title_hi=f"फसल बीमा ({ins.crop})",
                    difference=float(ins.difference or 0.0),
                    status=ins.claim_status,
                    link=f"/farmer/insurance-verify?recordId={ins.insurance_ref}",
                    date=ins.filing_date,
                    reasons=ins.reasons or []
                )
            )

    return AttentionResponse(
        farmer_id=farmer.farmer_id,
        farmer_name=farmer.name,
        count=len(items),
        items=items,
        has_discrepancies=len(items) > 0
    )

@router.get("/me/attention", response_model=AttentionResponse)
def get_current_farmer_attention(
    farmer_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resolved = assert_farmer_access(current_user, farmer_id)
    farmer = get_farmer_or_404(db, resolved or "FV12345")
    return compute_farmer_attention(farmer, db)

@router.get("/{farmer_id}/attention", response_model=AttentionResponse)
def get_farmer_attention_by_id(
    farmer_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resolved = assert_farmer_access(current_user, farmer_id)
    farmer = get_farmer_or_404(db, resolved)
    return compute_farmer_attention(farmer, db)

# ---------------------------------------------------------
# Profile Endpoints
# ---------------------------------------------------------

@router.get("/me/profile", response_model=FarmerProfileResponse)
@router.get("/me", response_model=FarmerProfileResponse)
def get_my_profile(
    farmer_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resolved = assert_farmer_access(current_user, farmer_id)
    farmer = get_farmer_or_404(db, resolved or "FV12345")
    return build_profile_response(farmer, db)

@router.patch("/me/profile", response_model=FarmerProfileResponse)
def update_my_profile(
    req: ProfileUpdateRequest,
    farmer_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resolved = assert_farmer_access(current_user, farmer_id)
    farmer = get_farmer_or_404(db, resolved or "FV12345")
    changes = {}

    if req.name is not None:
        farmer.name = req.name.strip()
        changes["name"] = farmer.name
    if req.name_hi is not None:
        farmer.name_hi = req.name_hi.strip()
        changes["name_hi"] = farmer.name_hi
    if req.phone is not None:
        farmer.phone = req.phone.strip()
        changes["phone"] = farmer.phone
    if req.preferred_language is not None:
        farmer.preferred_language = req.preferred_language
        changes["preferred_language"] = farmer.preferred_language
    if req.village is not None:
        farmer.village = req.village.strip()
        changes["village"] = farmer.village
    if req.district is not None:
        farmer.district = req.district.strip()
        changes["district"] = farmer.district
    if req.state is not None:
        farmer.state = req.state.strip()
        changes["state"] = farmer.state
    if req.category is not None:
        farmer.category = req.category
        changes["category"] = farmer.category

    db.commit()
    db.refresh(farmer)
    record_audit_log(db, farmer.farmer_id, "UPDATE_PERSONAL", "profile", str(farmer.id), changes)
    return build_profile_response(farmer, db)

@router.patch("/me/identity", response_model=FarmerProfileResponse)
def update_my_identity(
    req: IdentityUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    """
    Updates Aadhaar last 4 (with Verhoeff validation) and masked PAN.
    Never stores or returns unmasked Aadhaar or PAN.
    """
    farmer = get_farmer_or_404(db, farmer_id)
    changes = {}

    if req.aadhaar:
        ok, last4, err = process_aadhaar_input(req.aadhaar)
        if not ok:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=err)
        farmer.aadhaar_last4 = last4
        farmer.aadhaar_status = "self_declared"
        changes["aadhaar_last4"] = last4

    if req.pan:
        ok, masked_pan, err = process_pan_input(req.pan)
        if not ok:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=err)
        farmer.pan_masked = masked_pan
        farmer.pan_status = "self_declared"
        changes["pan_masked"] = masked_pan

    db.commit()
    db.refresh(farmer)
    record_audit_log(db, farmer.farmer_id, "UPDATE_IDENTITY", "identity", str(farmer.id), changes)
    return build_profile_response(farmer, db)

# ---------------------------------------------------------
# Land Parcels CRUD
# ---------------------------------------------------------

@router.get("/me/lands", response_model=List[LandParcelSchema])
def list_my_lands(
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcels = db.query(LandParcel).filter_by(farmer_id=farmer.id).order_by(LandParcel.id.asc()).all()
    result = []
    for p in parcels:
        crops = [CropEntrySchema.model_validate(c) for c in p.crops]
        result.append(
            LandParcelSchema(
                id=p.id,
                parcel_ref=p.parcel_ref,
                farmer_id=p.farmer_id,
                label=p.label,
                khasra_numbers=p.khasra_numbers or [],
                area=float(p.area),
                area_unit=p.area_unit,
                village=p.village,
                tehsil=p.tehsil,
                district=p.district,
                state=p.state,
                ownership_type=p.ownership_type,
                ownership_other_text=p.ownership_other_text,
                landlord_name=p.landlord_name,
                lease_start_date=p.lease_start_date,
                lease_end_date=p.lease_end_date,
                lease_rent_amount=p.lease_rent_amount,
                irrigation_type=p.irrigation_type,
                soil_type=p.soil_type,
                linked_doc_uuids=p.linked_doc_uuids or [],
                crops=crops,
            )
        )
    return result

@router.post("/me/lands", response_model=LandParcelSchema, status_code=status.HTTP_201_CREATED)
def create_my_land(
    req: LandCreateUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    ref_num = random.randint(100, 999)
    parcel_ref = f"PRCL-{farmer.farmer_id[-4:]}-{ref_num}"

    new_parcel = LandParcel(
        parcel_ref=parcel_ref,
        farmer_id=farmer.id,
        label=req.label.strip(),
        khasra_numbers=[k.strip() for k in req.khasra_numbers if k.strip()],
        area=req.area,
        area_unit=req.area_unit,
        village=req.village.strip(),
        tehsil=req.tehsil.strip() if req.tehsil else None,
        district=req.district.strip(),
        state=req.state.strip(),
        ownership_type=req.ownership_type,
        ownership_other_text=req.ownership_other_text.strip() if req.ownership_other_text else None,
        landlord_name=req.landlord_name.strip() if req.landlord_name else None,
        lease_start_date=req.lease_start_date,
        lease_end_date=req.lease_end_date,
        lease_rent_amount=req.lease_rent_amount,
        irrigation_type=req.irrigation_type,
        soil_type=req.soil_type.strip() if req.soil_type else None,
        linked_doc_uuids=req.linked_doc_uuids or [],
    )

    db.add(new_parcel)
    db.commit()
    db.refresh(new_parcel)

    record_audit_log(
        db, farmer.farmer_id, "ADD_LAND", "land_parcel", str(new_parcel.id),
        {"parcel_ref": parcel_ref, "area": req.area, "ownership_type": req.ownership_type}
    )

    return LandParcelSchema(
        id=new_parcel.id,
        parcel_ref=new_parcel.parcel_ref,
        farmer_id=new_parcel.farmer_id,
        label=new_parcel.label,
        khasra_numbers=new_parcel.khasra_numbers or [],
        area=float(new_parcel.area),
        area_unit=new_parcel.area_unit,
        village=new_parcel.village,
        tehsil=new_parcel.tehsil,
        district=new_parcel.district,
        state=new_parcel.state,
        ownership_type=new_parcel.ownership_type,
        ownership_other_text=new_parcel.ownership_other_text,
        landlord_name=new_parcel.landlord_name,
        lease_start_date=new_parcel.lease_start_date,
        lease_end_date=new_parcel.lease_end_date,
        lease_rent_amount=new_parcel.lease_rent_amount,
        irrigation_type=new_parcel.irrigation_type,
        soil_type=new_parcel.soil_type,
        linked_doc_uuids=new_parcel.linked_doc_uuids or [],
        crops=[],
    )

@router.put("/me/lands/{land_id}", response_model=LandParcelSchema)
def update_my_land(
    land_id: int,
    req: LandCreateUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcel = db.query(LandParcel).filter_by(id=land_id, farmer_id=farmer.id).first()
    if not parcel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Land parcel {land_id} not found for this farmer."
        )

    parcel.label = req.label.strip()
    parcel.khasra_numbers = [k.strip() for k in req.khasra_numbers if k.strip()]
    parcel.area = req.area
    parcel.area_unit = req.area_unit
    parcel.village = req.village.strip()
    parcel.tehsil = req.tehsil.strip() if req.tehsil else None
    parcel.district = req.district.strip()
    parcel.state = req.state.strip()
    parcel.ownership_type = req.ownership_type
    parcel.ownership_other_text = req.ownership_other_text.strip() if req.ownership_other_text else None
    parcel.landlord_name = req.landlord_name.strip() if req.landlord_name else None
    parcel.lease_start_date = req.lease_start_date
    parcel.lease_end_date = req.lease_end_date
    parcel.lease_rent_amount = req.lease_rent_amount
    parcel.irrigation_type = req.irrigation_type
    parcel.soil_type = req.soil_type.strip() if req.soil_type else None
    parcel.linked_doc_uuids = req.linked_doc_uuids or []

    db.commit()
    db.refresh(parcel)

    record_audit_log(
        db, farmer.farmer_id, "UPDATE_LAND", "land_parcel", str(parcel.id),
        {"area": req.area, "ownership_type": req.ownership_type}
    )

    crops = [CropEntrySchema.from_orm(c) for c in parcel.crops]
    return LandParcelSchema(
        id=parcel.id,
        parcel_ref=parcel.parcel_ref,
        farmer_id=parcel.farmer_id,
        label=parcel.label,
        khasra_numbers=parcel.khasra_numbers or [],
        area=float(parcel.area),
        area_unit=parcel.area_unit,
        village=parcel.village,
        tehsil=parcel.tehsil,
        district=parcel.district,
        state=parcel.state,
        ownership_type=parcel.ownership_type,
        ownership_other_text=parcel.ownership_other_text,
        landlord_name=parcel.landlord_name,
        lease_start_date=parcel.lease_start_date,
        lease_end_date=parcel.lease_end_date,
        lease_rent_amount=parcel.lease_rent_amount,
        irrigation_type=parcel.irrigation_type,
        soil_type=parcel.soil_type,
        linked_doc_uuids=parcel.linked_doc_uuids or [],
        crops=crops,
    )

@router.delete("/me/lands/{land_id}", status_code=status.HTTP_200_OK)
def delete_my_land(
    land_id: int,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcel = db.query(LandParcel).filter_by(id=land_id, farmer_id=farmer.id).first()
    if not parcel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Land parcel {land_id} not found."
        )

    # Check if linked to active loan or claim
    linked_loans = db.query(Loan).filter_by(land_parcel_id=land_id).count()
    if linked_loans > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete parcel: It is linked to {linked_loans} loan record(s). Unlink records first."
        )

    parcel_ref = parcel.parcel_ref
    db.delete(parcel)
    db.commit()

    record_audit_log(db, farmer.farmer_id, "DELETE_LAND", "land_parcel", str(land_id), {"parcel_ref": parcel_ref})
    return {"status": "success", "message": f"Land parcel {parcel_ref} deleted successfully."}

# ---------------------------------------------------------
# Crops CRUD (per land parcel)
# ---------------------------------------------------------

@router.get("/me/lands/{land_id}/crops", response_model=List[CropEntrySchema])
def list_crops_for_land(
    land_id: int,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcel = db.query(LandParcel).filter_by(id=land_id, farmer_id=farmer.id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Land parcel not found.")

    crops = db.query(CropEntry).filter_by(land_parcel_id=land_id).order_by(CropEntry.id.desc()).all()
    return [CropEntrySchema.model_validate(c) for c in crops]

@router.post("/me/lands/{land_id}/crops", response_model=CropEntrySchema, status_code=status.HTTP_201_CREATED)
def add_crop_to_land(
    land_id: int,
    req: CropCreateUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcel = db.query(LandParcel).filter_by(id=land_id, farmer_id=farmer.id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Land parcel not found.")

    if req.sown_area > parcel.area:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Sown area ({req.sown_area}) cannot exceed parcel area ({parcel.area})."
        )

    ref_num = random.randint(10, 99)
    crop_ref = f"CRP-{req.season.upper()[:2]}-{req.year[-2:]}-{ref_num}"

    new_crop = CropEntry(
        crop_entry_ref=crop_ref,
        land_parcel_id=land_id,
        crop=req.crop.strip(),
        variety=req.variety.strip() if req.variety else None,
        season=req.season,
        year=req.year,
        sown_area=req.sown_area,
        sowing_date=req.sowing_date,
        expected_harvest_date=req.expected_harvest_date,
        status=req.status or "Growing",
    )
    db.add(new_crop)
    db.commit()
    db.refresh(new_crop)

    record_audit_log(
        db, farmer.farmer_id, "ADD_CROP", "crop_entry", str(new_crop.id),
        {"crop": req.crop, "season": req.season, "year": req.year, "land_id": land_id}
    )

    return CropEntrySchema.model_validate(new_crop)

@router.put("/me/lands/{land_id}/crops/{crop_id}", response_model=CropEntrySchema)
def update_crop(
    land_id: int,
    crop_id: int,
    req: CropCreateUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcel = db.query(LandParcel).filter_by(id=land_id, farmer_id=farmer.id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Land parcel not found.")

    crop_entry = db.query(CropEntry).filter_by(id=crop_id, land_parcel_id=land_id).first()
    if not crop_entry:
        raise HTTPException(status_code=404, detail="Crop record not found.")

    crop_entry.crop = req.crop.strip()
    crop_entry.variety = req.variety.strip() if req.variety else None
    crop_entry.season = req.season
    crop_entry.year = req.year
    crop_entry.sown_area = req.sown_area
    crop_entry.sowing_date = req.sowing_date
    crop_entry.expected_harvest_date = req.expected_harvest_date
    crop_entry.status = req.status or crop_entry.status

    db.commit()
    db.refresh(crop_entry)

    record_audit_log(
        db, farmer.farmer_id, "UPDATE_CROP", "crop_entry", str(crop_entry.id),
        {"crop": req.crop, "sown_area": req.sown_area}
    )
    return CropEntrySchema.model_validate(crop_entry)

@router.delete("/me/lands/{land_id}/crops/{crop_id}")
def delete_crop(
    land_id: int,
    crop_id: int,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    parcel = db.query(LandParcel).filter_by(id=land_id, farmer_id=farmer.id).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Land parcel not found.")

    crop_entry = db.query(CropEntry).filter_by(id=crop_id, land_parcel_id=land_id).first()
    if not crop_entry:
        raise HTTPException(status_code=404, detail="Crop record not found.")

    db.delete(crop_entry)
    db.commit()
    record_audit_log(db, farmer.farmer_id, "DELETE_CROP", "crop_entry", str(crop_id), {"land_id": land_id})
    return {"status": "success", "message": "Crop record deleted."}

# ---------------------------------------------------------
# Bank Accounts CRUD
# ---------------------------------------------------------

@router.get("/me/bank-accounts", response_model=List[BankAccountSchema])
def list_my_bank_accounts(
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    accounts = db.query(BankAccount).filter_by(farmer_id=farmer.id).order_by(BankAccount.id.asc()).all()
    return [format_bank_account_response(a) for a in accounts]

@router.post("/me/bank-accounts", response_model=BankAccountSchema, status_code=status.HTTP_201_CREATED)
def add_bank_account(
    req: BankAccountCreateUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)

    # If new account is marked primary, unmark existing accounts
    if req.is_primary:
        db.query(BankAccount).filter_by(farmer_id=farmer.id).update({"is_primary": False})

    ref_num = random.randint(10, 99)
    acc_ref = f"ACC-{req.bank_name[:3].upper()}-{ref_num}"

    new_acc = BankAccount(
        account_ref=acc_ref,
        farmer_id=farmer.id,
        bank_name=req.bank_name.strip(),
        branch=req.branch.strip(),
        ifsc=req.ifsc.strip().upper(),
        account_last4=req.account_number, # strictly last 4 digits
        account_type=req.account_type,
        is_primary=req.is_primary,
        verification_status="self-declared",
    )
    db.add(new_acc)
    db.commit()
    db.refresh(new_acc)

    record_audit_log(
        db, farmer.farmer_id, "ADD_BANK", "bank_account", str(new_acc.id),
        {"bank": req.bank_name, "ifsc": req.ifsc, "account_last4": req.account_number, "is_primary": req.is_primary}
    )
    return format_bank_account_response(new_acc)

@router.put("/me/bank-accounts/{account_id}", response_model=BankAccountSchema)
def update_bank_account(
    account_id: int,
    req: BankAccountCreateUpdateRequest,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    acc = db.query(BankAccount).filter_by(id=account_id, farmer_id=farmer.id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Bank account not found.")

    if req.is_primary and not acc.is_primary:
        db.query(BankAccount).filter_by(farmer_id=farmer.id).update({"is_primary": False})

    acc.bank_name = req.bank_name.strip()
    acc.branch = req.branch.strip()
    acc.ifsc = req.ifsc.strip().upper()
    acc.account_last4 = req.account_number
    acc.account_type = req.account_type
    acc.is_primary = req.is_primary

    db.commit()
    db.refresh(acc)

    record_audit_log(
        db, farmer.farmer_id, "UPDATE_BANK", "bank_account", str(acc.id),
        {"bank": req.bank_name, "ifsc": req.ifsc, "is_primary": req.is_primary}
    )
    return format_bank_account_response(acc)

@router.patch("/me/bank-accounts/{account_id}/primary", response_model=BankAccountSchema)
def set_primary_bank_account(
    account_id: int,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    target = db.query(BankAccount).filter_by(id=account_id, farmer_id=farmer.id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Bank account not found.")

    # Reset all others to false
    db.query(BankAccount).filter_by(farmer_id=farmer.id).update({"is_primary": False})
    target.is_primary = True
    db.commit()
    db.refresh(target)

    record_audit_log(db, farmer.farmer_id, "SET_PRIMARY_BANK", "bank_account", str(target.id), {"account_ref": target.account_ref})
    return format_bank_account_response(target)

@router.delete("/me/bank-accounts/{account_id}")
def delete_bank_account(
    account_id: int,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    acc = db.query(BankAccount).filter_by(id=account_id, farmer_id=farmer.id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Bank account not found.")

    # Check if linked to active loan
    linked_loans = db.query(Loan).filter_by(bank_account_id=account_id).count()
    if linked_loans > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete account: It is linked to {linked_loans} loan record(s)."
        )

    ref = acc.account_ref
    db.delete(acc)
    db.commit()
    record_audit_log(db, farmer.farmer_id, "DELETE_BANK", "bank_account", str(account_id), {"account_ref": ref})
    return {"status": "success", "message": f"Bank account {ref} deleted."}

# ---------------------------------------------------------
# Audit Logs Transparency Endpoint
# ---------------------------------------------------------

@router.get("/me/audit-logs")
def get_my_audit_logs(
    farmer_id: Optional[str] = Query("FV12345"),
    limit: int = Query(20, le=100),
    db: Session = Depends(get_db)
):
    farmer = get_farmer_or_404(db, farmer_id)
    logs = (
        db.query(ProfileAuditLog)
        .filter_by(farmer_id=farmer.farmer_id)
        .order_by(ProfileAuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "changes": l.changes,
            "timestamp": l.timestamp.strftime("%d %b %Y, %I:%M %p"),
        }
        for l in logs
    ]
