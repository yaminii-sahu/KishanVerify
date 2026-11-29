from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
import datetime

from app.core.auth_deps import assert_farmer_access, get_current_user
from app.core.database import get_db
from app.models.models import Farmer, Loan, LoanProduct, Document, RuleSource, LoanEvent, LandParcel, BankAccount, LoanApplication, User
from app.services.loan_eligibility import (
    evaluate_loan_eligibility,
    LoanEligibilityResult,
    DocumentCheckItem,
)
from app.services.verification_engine import verify_loan
from app.i18n import get_locale, localize_loan_reason, LOAN_REASONS

router = APIRouter(
    prefix="/loans",
    tags=["Loans & Loan Products"],
    dependencies=[Depends(get_current_user)],
)

class LoanProductResponse(BaseModel):
    id: int
    product_code: str
    name: str
    name_hi: Optional[str] = None
    level: str
    state: Optional[str] = None
    lender_type: str
    purpose: str
    purpose_hi: Optional[str] = None
    description: str
    description_hi: Optional[str] = None
    max_amount_rule: str
    interest_rate_rule: str
    tenure: str
    collateral_rule: str
    required_documents: List[str]
    eligibility_rules: Dict[str, Any]
    official_url: Optional[str] = None
    source_name: str
    source_document: str
    last_verified_on: str
    status: str
    eligibility: LoanEligibilityResult

class LoanProductListResponse(BaseModel):
    count: int
    likely_eligible_count: int
    possibly_eligible_count: int
    not_eligible_count: int
    products: List[LoanProductResponse]

class LoanItemResponse(BaseModel):
    id: int
    loan_ref: str
    bank_name: str
    loan_type: str
    approved_amount: float
    disbursed_amount: float
    interest_rate: float
    deductions: float
    repayments: float
    difference: float
    status: str
    verification_status: str # "Verified", "Needs Review", "Not Verified"
    reason_codes: List[str]
    reasons: List[str]
    reasons_localized: Optional[List[str]] = None
    loan_date: str
    last_verified_at: Optional[str] = None
    sanction_doc_name: Optional[str] = None
    basis_of_check: List[Dict[str, Any]]

class LoanApplicationDocItem(BaseModel):
    document_name: str
    document_name_hi: str
    is_provided: bool
    doc_ref: Optional[str] = None
    status: str # "provided", "missing", "expired"
    upload_hint: Optional[str] = None

class LoanApplicationStageItem(BaseModel):
    stage: str
    stage_hi: str
    status: str # "completed", "current", "failed", "upcoming"
    date: Optional[str] = None
    description: Optional[str] = None

class LoanApplicationResponse(BaseModel):
    id: int
    application_ref: str
    farmer_id: str
    product_code: str
    product_name: str
    product_name_hi: Optional[str] = None
    requested_amount: float
    bank_name: str
    branch_name: Optional[str] = None
    status: str
    status_date: str
    applied_date: str
    lifecycle_stages: List[LoanApplicationStageItem]
    reason_codes: List[str]
    reasons: List[str]
    reasons_localized: List[str]
    checklist: List[LoanApplicationDocItem]
    provided_documents_count: int
    total_required_documents_count: int
    bank_notes: Optional[str] = None
    land_parcel_label: Optional[str] = None
    land_ownership_type: Optional[str] = None
    bank_account_masked: Optional[str] = None
    statutory_basis: List[Dict[str, Any]]

class MyLoansResponse(BaseModel):
    farmer_id: str
    farmer_name: str
    total_count: int
    verified_count: int
    needs_review_count: int
    not_verified_count: int
    loans: List[LoanItemResponse]
    applications: List[LoanApplicationResponse] = []

class TimelineEventItem(BaseModel):
    id: Optional[int] = None
    event_type: str # "application", "sanction", "disbursement", "deduction", "repayment", "interest_accrual", "closure", "note"
    fee_type: Optional[str] = None
    date: str
    amount: float
    direction: str # "credit", "debit", "neutral"
    description_en: str
    description_hi: Optional[str] = None
    source: str
    data_origin: str # "sanction_letter", "bank_statement", "user_entered", "demo"
    running_balance: float
    is_missing_placeholder: bool = False

class LoanTimelineResponse(BaseModel):
    loan_ref: str
    bank_name: str
    approved_amount: float
    disbursed_amount: float
    current_balance: float
    events_count: int
    missing_events_count: int
    events: List[TimelineEventItem]

def get_default_basis_rules(db: Session) -> List[Dict[str, Any]]:
    rules = db.query(RuleSource).filter(
        RuleSource.rule_type.in_(["loan_disbursement", "interest_subvention", "processing_fee"])
    ).all()
    return [
        {
            "rule_code": r.rule_code,
            "scheme_name": r.scheme_name,
            "rule_type": r.rule_type,
            "description_en": r.description_en,
            "description_hi": r.description_hi,
            "formula_or_value": r.formula_or_value,
            "source_name": r.source_name,
            "source_document": r.source_document,
            "source_url": r.source_url,
            "status": r.status,
            "last_verified_on": r.last_verified_on,
        }
        for r in rules
    ]

@router.get("/products", response_model=LoanProductListResponse)
def get_loan_products(
    farmer_id: Optional[str] = Query("FV12345", description="Farmer ID for eligibility evaluation"),
    level: Optional[str] = Query(None, description="Filter by level: Central or State"),
    state: Optional[str] = Query(None, description="Filter by State"),
    purpose: Optional[str] = Query(None, description="Filter by Purpose"),
    status: Optional[str] = Query(None, description="Filter by eligibility status: likely, possibly, unmet"),
    db: Session = Depends(get_db)
):
    """
    Returns available loan products deterministically evaluated against farmer profile and vault records.
    """
    farmer = db.query(Farmer).filter_by(farmer_id=farmer_id).first()
    if farmer:
        farmer_profile = {
            "name": farmer.name,
            "state": farmer.state,
            "district": farmer.district,
            "land_area_acres": farmer.land_area_acres,
            "crop": farmer.crop,
            "category": farmer.category,
        }
        existing_loans = db.query(Loan).filter_by(farmer_id=farmer.id).all()
        vault_docs = db.query(Document).filter_by(farmer_id=farmer_id).all()
    else:
        farmer_profile = {
            "name": "Ramesh Kumar",
            "state": "Chhattisgarh",
            "district": "Durg",
            "land_area_acres": 3.0,
            "crop": "Paddy",
            "category": "Small Farmer",
        }
        existing_loans = []
        vault_docs = []

    query = db.query(LoanProduct)
    if level and level.lower() != "all":
        query = query.filter(LoanProduct.level.ilike(level.strip()))
    if state and state.lower() != "all":
        query = query.filter(
            (LoanProduct.state.ilike(f"%{state.strip()}%")) | (LoanProduct.level == "Central")
        )
    if purpose and purpose.lower() != "all":
        query = query.filter(LoanProduct.purpose.ilike(f"%{purpose.strip()}%"))

    products = query.order_by(LoanProduct.id.asc()).all()

    evaluated_items: List[LoanProductResponse] = []
    likely_cnt = 0
    possibly_cnt = 0
    not_cnt = 0

    for p in products:
        elig = evaluate_loan_eligibility(
            product=p,
            farmer_profile=farmer_profile,
            existing_loans=existing_loans,
            vault_documents=vault_docs,
        )

        if elig.eligibility_status == "Likely eligible":
            likely_cnt += 1
        elif elig.eligibility_status == "Possibly eligible (more info needed)":
            possibly_cnt += 1
        else:
            not_cnt += 1

        if status:
            s_clean = status.strip().lower()
            if s_clean == "likely" and elig.eligibility_status != "Likely eligible":
                continue
            if s_clean == "possibly" and elig.eligibility_status != "Possibly eligible (more info needed)":
                continue
            if s_clean in ["unmet", "not_eligible"] and elig.eligibility_status != "Not eligible":
                continue

        evaluated_items.append(
            LoanProductResponse(
                id=p.id,
                product_code=p.product_code,
                name=p.name,
                name_hi=p.name_hi,
                level=p.level,
                state=p.state,
                lender_type=p.lender_type,
                purpose=p.purpose,
                purpose_hi=p.purpose_hi,
                description=p.description,
                description_hi=p.description_hi,
                max_amount_rule=p.max_amount_rule,
                interest_rate_rule=p.interest_rate_rule,
                tenure=p.tenure,
                collateral_rule=p.collateral_rule,
                required_documents=p.required_documents or [],
                eligibility_rules=p.eligibility_rules or {},
                official_url=p.official_url,
                source_name=p.source_name,
                source_document=p.source_document,
                last_verified_on=p.last_verified_on,
                status=p.status,
                eligibility=elig,
            )
        )

    return LoanProductListResponse(
        count=len(evaluated_items),
        likely_eligible_count=likely_cnt,
        possibly_eligible_count=possibly_cnt,
        not_eligible_count=not_cnt,
        products=evaluated_items,
    )

@router.get("/products/{product_code}", response_model=LoanProductResponse)
def get_loan_product_detail(
    product_code: str,
    farmer_id: Optional[str] = Query("FV12345"),
    db: Session = Depends(get_db)
):
    product = db.query(LoanProduct).filter_by(product_code=product_code).first()
    if not product:
        raise HTTPException(status_code=404, detail=f"Loan product '{product_code}' not found.")

    farmer = db.query(Farmer).filter_by(farmer_id=farmer_id).first()
    farmer_profile = {
        "name": farmer.name if farmer else "Ramesh Kumar",
        "state": farmer.state if farmer else "Chhattisgarh",
        "district": farmer.district if farmer else "Durg",
        "land_area_acres": farmer.land_area_acres if farmer else 3.0,
        "crop": farmer.crop if farmer else "Paddy",
        "category": farmer.category if farmer else "Small Farmer",
    }
    existing_loans = db.query(Loan).filter_by(farmer_id=farmer.id).all() if farmer else []
    vault_docs = db.query(Document).filter_by(farmer_id=farmer_id).all() if farmer else []

    elig = evaluate_loan_eligibility(
        product=product,
        farmer_profile=farmer_profile,
        existing_loans=existing_loans,
        vault_documents=vault_docs,
    )

    return LoanProductResponse(
        id=product.id,
        product_code=product.product_code,
        name=product.name,
        name_hi=product.name_hi,
        level=product.level,
        state=product.state,
        lender_type=product.lender_type,
        purpose=product.purpose,
        purpose_hi=product.purpose_hi,
        description=product.description,
        description_hi=product.description_hi,
        max_amount_rule=product.max_amount_rule,
        interest_rate_rule=product.interest_rate_rule,
        tenure=product.tenure,
        collateral_rule=product.collateral_rule,
        required_documents=product.required_documents or [],
        eligibility_rules=product.eligibility_rules or {},
        official_url=product.official_url,
        source_name=product.source_name,
        source_document=product.source_document,
        last_verified_on=product.last_verified_on,
        status=product.status,
        eligibility=elig,
    )

@router.get("/reasons")
def list_loan_reasons(locale: str = Depends(get_locale)):
    """
    List all loan discrepancy and statutory rule reasons localized.
    """
    return [
        {
            "code": code,
            "text": localize_loan_reason(code, locale),
        }
        for code in LOAN_REASONS.keys()
    ]

@router.get("/me", response_model=MyLoansResponse)
def get_my_loans(
    farmer_id: Optional[str] = Query(None, description="Current logged in farmer ID"),
    status: Optional[str] = Query(None, description="Filter by status: Verified, Needs Review, Not Verified"),
    locale: str = Depends(get_locale),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns existing loans for the farmer with verification_status, reason_codes, and cited sources.
    """
    resolved = assert_farmer_access(current_user, farmer_id)
    farmer = db.query(Farmer).filter_by(farmer_id=resolved or "FV12345").first()
    if not farmer:
        raise HTTPException(status_code=404, detail=f"Farmer '{resolved or farmer_id}' not found.")

    basis_rules = get_default_basis_rules(db)
    query = db.query(Loan).filter_by(farmer_id=farmer.id)
    all_loans = query.order_by(Loan.id.desc()).all()

    verified_cnt = sum(1 for l in all_loans if (l.verification_status or l.status) == "Verified")
    needs_review_cnt = sum(1 for l in all_loans if (l.verification_status or l.status) == "Needs Review")
    not_verified_cnt = sum(1 for l in all_loans if (l.verification_status or l.status) == "Not Verified")

    loan_items: List[LoanItemResponse] = []
    for l in all_loans:
        eff_status = l.verification_status or l.status or "Needs Review"
        if status and status.lower() != "all":
            if eff_status.lower() != status.strip().lower():
                continue

        raw_reasons = l.reasons or []
        localized_reasons = [localize_loan_reason(r, locale) for r in raw_reasons]

        loan_items.append(
            LoanItemResponse(
                id=l.id,
                loan_ref=l.loan_ref,
                bank_name=l.bank_name,
                loan_type=l.loan_type,
                approved_amount=float(l.approved_amount or 0.0),
                disbursed_amount=float(l.disbursed_amount or 0.0),
                interest_rate=float(l.interest_rate or 7.0),
                deductions=float(l.deductions or 0.0),
                repayments=float(l.repayments or 0.0),
                difference=float(l.difference or 0.0),
                status=l.status or eff_status,
                verification_status=eff_status,
                reason_codes=l.reason_codes or [],
                reasons=raw_reasons,
                reasons_localized=localized_reasons,
                loan_date=l.loan_date or "N/A",
                last_verified_at=l.last_verified_at,
                sanction_doc_name=l.sanction_doc_name,
                basis_of_check=basis_rules,
            )
        )

    loan_applications = db.query(LoanApplication).filter_by(farmer_id=farmer.id).order_by(LoanApplication.id.desc()).all()
    application_items: List[LoanApplicationResponse] = [
        build_loan_application_response(app=app, farmer=farmer, db=db, locale=locale)
        for app in loan_applications
    ]

    return MyLoansResponse(
        farmer_id=farmer.farmer_id,
        farmer_name=farmer.name,
        total_count=len(all_loans),
        verified_count=verified_cnt,
        needs_review_count=needs_review_cnt,
        not_verified_count=not_verified_cnt,
        loans=loan_items,
        applications=application_items,
    )

@router.get("/applications/me", response_model=List[LoanApplicationResponse])
def get_my_loan_applications(
    farmer_id: Optional[str] = Query(None, description="Current logged in farmer ID"),
    locale: str = Depends(get_locale),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns all loan applications for the farmer with lifecycle stages, missing documents checklist,
    and deterministic reasons (e.g. not sanctioned due to missing lease or pending documents).
    """
    resolved = assert_farmer_access(current_user, farmer_id)
    farmer = db.query(Farmer).filter_by(farmer_id=resolved or "FV12345").first()
    if not farmer:
        raise HTTPException(status_code=404, detail=f"Farmer '{resolved or farmer_id}' not found.")

    apps = db.query(LoanApplication).filter_by(farmer_id=farmer.id).order_by(LoanApplication.id.desc()).all()
    return [
        build_loan_application_response(app=app, farmer=farmer, db=db, locale=locale)
        for app in apps
    ]

def build_loan_application_response(
    app: LoanApplication,
    farmer: Farmer,
    db: Session,
    locale: str = "en"
) -> LoanApplicationResponse:
    product = db.query(LoanProduct).filter_by(product_code=app.product_code).first()
    product_name = product.name if product else "Kisan Credit Card (KCC) Crop Loan"
    product_name_hi = product.name_hi if product else "किसान क्रेडिट कार्ड (केसीसी) फसल ऋण"

    land = None
    if app.land_parcel_id:
        land = db.query(LandParcel).filter_by(id=app.land_parcel_id).first()
    if not land:
        land = db.query(LandParcel).filter_by(farmer_id=farmer.id).first()

    bank_acc = None
    if app.bank_account_id:
        bank_acc = db.query(BankAccount).filter_by(id=app.bank_account_id).first()
    if not bank_acc:
        bank_acc = db.query(BankAccount).filter_by(farmer_id=farmer.id, is_primary=True).first()
        if not bank_acc:
            bank_acc = db.query(BankAccount).filter_by(farmer_id=farmer.id).first()

    bank_name = bank_acc.bank_name if bank_acc else (farmer.bank_name or "State Bank of India")
    branch_name = bank_acc.branch if bank_acc else "Patan Main Branch"
    account_masked = f"XXXXXX{bank_acc.account_last4}" if bank_acc else (farmer.account_number_masked or "XXXXXX1234")

    # Farmer's documents in vault
    vault_docs = db.query(Document).filter(
        (Document.farmer_id == farmer.farmer_id) | (Document.farmer_id == str(farmer.id))
    ).all()

    # Checklist definition
    # 1. Identity (Aadhaar)
    has_aadhaar = (farmer.aadhaar_status == "verified") or any(
        "aadhaar" in (d.doc_type or "").lower() or "aadhaar" in (d.title or "").lower() for d in vault_docs
    )
    # 2. Land Record (Khasra / B-1)
    has_land_doc = any(
        any(k in (d.doc_type or "").lower() or k in (d.title or "").lower() for k in ["land", "khasra", "b1", "b-1", "b_1"])
        for d in vault_docs
    )
    # 3. Bank Passbook / Statement
    has_bank_doc = any(
        any(k in (d.doc_type or "").lower() or k in (d.title or "").lower() for k in ["passbook", "bank", "statement"])
        for d in vault_docs
    )
    # 4. Lease Agreement (if rented)
    is_rented = land and land.ownership_type in ["tenant-rented", "sharecropper", "leased-in"]
    has_lease_doc = any(
        any(k in (d.doc_type or "").lower() or k in (d.title or "").lower() for k in ["lease", "rent", "agreement"])
        for d in vault_docs
    )

    checklist: List[LoanApplicationDocItem] = [
        LoanApplicationDocItem(
            document_name="Aadhaar Card",
            document_name_hi="आधार कार्ड",
            is_provided=has_aadhaar,
            doc_ref="DOC-AADHAAR" if has_aadhaar else None,
            status="provided" if has_aadhaar else "missing",
            upload_hint="Upload masked e-Aadhaar PDF or update profile.",
        ),
        LoanApplicationDocItem(
            document_name="Land Record (Khasra / B-1)",
            document_name_hi="भूमि अभिलेख (खसरा / बी-1)",
            is_provided=has_land_doc,
            doc_ref="DOC-LAND-B1" if has_land_doc else None,
            status="provided" if has_land_doc else "missing",
            upload_hint="Digital B-1 from Bhuiyan / Revenue portal.",
        ),
        LoanApplicationDocItem(
            document_name="Bank Passbook",
            document_name_hi="बैंक पासबुक / विवरण",
            is_provided=has_bank_doc,
            doc_ref="DOC-BANK-PASS" if has_bank_doc else None,
            status="provided" if has_bank_doc else "missing",
            upload_hint="First page of bank passbook with IFSC and account number.",
        ),
    ]

    if is_rented:
        lease_status = "missing"
        if has_lease_doc:
            if land.lease_end_date and land.lease_end_date < datetime.date.today().isoformat():
                lease_status = "expired"
            else:
                lease_status = "provided"
        checklist.append(
            LoanApplicationDocItem(
                document_name="Registered Lease Agreement",
                document_name_hi="पंजीकृत पट्टा / अनुबंध पत्र",
                is_provided=(lease_status == "provided"),
                doc_ref="DOC-LEASE-AGR" if has_lease_doc else None,
                status=lease_status,
                upload_hint="Notarized or registered lease agreement for rented parcel.",
            )
        )

    provided_count = sum(1 for c in checklist if c.is_provided)
    total_count = len(checklist)

    # Deterministic reasons and codes
    reason_codes = list(app.reason_codes or [])
    reasons = list(app.reasons or [])

    if provided_count < total_count and "MISSING_MANDATORY_DOCS" not in reason_codes:
        reason_codes.append("MISSING_MANDATORY_DOCS")
        missing_names = [c.document_name for c in checklist if not c.is_provided]
        reasons.append(f"{total_count - provided_count} of {total_count} mandatory documents ({', '.join(missing_names)}) are missing from your vault.")

    if is_rented and "RENTED_LAND_LEASE_EXPIRED" not in reason_codes:
        if not has_lease_doc or (land.lease_end_date and land.lease_end_date < datetime.date.today().isoformat()):
            reason_codes.append("RENTED_LAND_LEASE_EXPIRED")
            reasons.append("Registered lease agreement for tenant-cultivated parcel is missing or expired. Current tenancy deed is required per statutory guidelines.")

    if (farmer.aadhaar_status != "verified" or (farmer.land_area_acres or 0.0) <= 0) and "PROFILE_INCOMPLETE" not in reason_codes:
        reason_codes.append("PROFILE_INCOMPLETE")
        reasons.append("Farmer profile verification is pending. Please verify Aadhaar last 4 and land records in Profile.")

    # Localized reasons
    reasons_localized = [localize_loan_reason(r, locale) for r in reason_codes]

    # Lifecycle stages
    status_lower = (app.status or "Under review").lower()
    is_not_sanctioned = status_lower in ["not sanctioned", "not_sanctioned"]

    stages: List[LoanApplicationStageItem] = [
        LoanApplicationStageItem(
            stage="Applied",
            stage_hi="आवेदन जमा किया",
            status="completed",
            date=app.applied_date,
            description="Application submitted to bank branch with requested loan limit."
        ),
        LoanApplicationStageItem(
            stage="Under review",
            stage_hi="समीक्षाधीन",
            status="current",
            date=app.status_date,
            description="Field appraisal, land ceiling check, and document scrutiny."
        ),
        LoanApplicationStageItem(
            stage="Sanctioned",
            stage_hi="स्वीकृत",
            status="completed" if status_lower == "sanctioned" else ("failed" if is_not_sanctioned else "upcoming"),
            date=app.status_date if status_lower == "sanctioned" else None,
            description="Not sanctioned yet (May need review - see checklist below)" if is_not_sanctioned else "Credit limit approved per scale of finance."
        ),
        LoanApplicationStageItem(
            stage="Disbursed",
            stage_hi="वितरित",
            status="completed" if status_lower == "disbursed" else "upcoming",
            date=None,
            description="Funds credited to active KCC account."
        )
    ]

    statutory_basis = [
        {
            "rule_code": "RBI_KCC_TENANCY",
            "title": "RBI Master Direction on Kisan Credit Card (FIDD.CO.FSD.BC.No.6/05.05.010/2018-19)",
            "rule": "Tenant farmers, oral lessees, and sharecroppers are eligible for crop loans upon producing valid lease agreement or oral tenancy certificate issued by revenue officer.",
            "source": "Reserve Bank of India",
            "url": "https://rbi.org.in"
        },
        {
            "rule_code": "RBI_ZERO_PROCESSING_FEE",
            "title": "RBI Waiver of Processing Charges for Agri Loans up to ₹3 Lakh",
            "rule": "Banks are mandated to waive all processing fees, documentation charges, and ledger inspection fees for agriculture loans up to ₹3,00,000.",
            "source": "Reserve Bank of India Notification 2019",
            "url": "https://rbi.org.in"
        }
    ]

    return LoanApplicationResponse(
        id=app.id,
        application_ref=app.application_ref,
        farmer_id=farmer.farmer_id,
        product_code=app.product_code,
        product_name=product_name,
        product_name_hi=product_name_hi,
        requested_amount=float(app.requested_amount or 0.0),
        bank_name=bank_name,
        branch_name=branch_name,
        status=app.status,
        status_date=app.status_date,
        applied_date=app.applied_date,
        lifecycle_stages=stages,
        reason_codes=reason_codes,
        reasons=reasons,
        reasons_localized=reasons_localized,
        checklist=checklist,
        provided_documents_count=provided_count,
        total_required_documents_count=total_count,
        bank_notes=app.bank_notes,
        land_parcel_label=land.label if land else None,
        land_ownership_type=land.ownership_type if land else None,
        bank_account_masked=account_masked,
        statutory_basis=statutory_basis,
    )

@router.post("/{loan_ref}/verify", response_model=LoanItemResponse)
def run_loan_verification(
    loan_ref: str,
    db: Session = Depends(get_db)
):
    """
    Deterministic re-verification of a specific loan record against official statutory guidelines.
    """
    loan = db.query(Loan).filter_by(loan_ref=loan_ref).first()
    if not loan:
        raise HTTPException(status_code=404, detail=f"Loan '{loan_ref}' not found.")

    result = verify_loan(
        approved_amount=loan.approved_amount,
        disbursed_amount=loan.disbursed_amount,
        deductions=loan.deductions or 0.0,
        interest_rate=loan.interest_rate or 7.0,
        bank_name=loan.bank_name,
    )

    reason_codes = []
    if result.difference > 0:
        reason_codes.append("DISBURSEMENT_MISMATCH")
    if (loan.interest_rate or 0.0) > 7.0:
        reason_codes.append("INTEREST_RATE_MISMATCH")
    if (loan.deductions or 0.0) > 0 and loan.approved_amount <= 300000:
        reason_codes.append("PROCESSING_FEE_FLAG")
    if not loan.sanction_doc_name:
        reason_codes.append("MISSING_SANCTION_DOC")

    loan.difference = result.difference
    loan.status = result.status
    loan.verification_status = result.status
    loan.reason_codes = reason_codes
    loan.reasons = result.reasons
    loan.last_verified_at = datetime.datetime.now().strftime("%d %b %Y")
    db.commit()
    db.refresh(loan)

    basis_rules = get_default_basis_rules(db)
    return LoanItemResponse(
        id=loan.id,
        loan_ref=loan.loan_ref,
        bank_name=loan.bank_name,
        loan_type=loan.loan_type,
        approved_amount=float(loan.approved_amount or 0.0),
        disbursed_amount=float(loan.disbursed_amount or 0.0),
        interest_rate=float(loan.interest_rate or 7.0),
        deductions=float(loan.deductions or 0.0),
        repayments=float(loan.repayments or 0.0),
        difference=float(loan.difference or 0.0),
        status=loan.status,
        verification_status=loan.verification_status or loan.status,
        reason_codes=loan.reason_codes or [],
        reasons=loan.reasons or [],
        loan_date=loan.loan_date or "N/A",
        last_verified_at=loan.last_verified_at,
        sanction_doc_name=loan.sanction_doc_name,
        basis_of_check=basis_rules,
    )

def compute_loan_timeline(loan: Loan, db: Session) -> LoanTimelineResponse:
    events = (
        db.query(LoanEvent)
        .filter_by(loan_id=loan.id)
        .order_by(LoanEvent.date.asc(), LoanEvent.id.asc())
        .all()
    )

    timeline_items: List[TimelineEventItem] = []
    running_balance = 0.0
    has_sanction = False
    has_disbursement = False

    for ev in events:
        if ev.event_type == "application":
            running_balance = 0.0
        elif ev.event_type == "sanction":
            has_sanction = True
            running_balance = float(ev.amount or 0.0)
        elif ev.event_type == "deduction":
            running_balance = round(running_balance - float(ev.amount or 0.0), 2)
        elif ev.event_type == "disbursement":
            has_disbursement = True
            running_balance = float(ev.amount or 0.0)
        elif ev.event_type == "interest_accrual":
            running_balance = round(running_balance + float(ev.amount or 0.0), 2)
        elif ev.event_type == "repayment":
            running_balance = round(max(0.0, running_balance - float(ev.amount or 0.0)), 2)
        elif ev.event_type in ["closure", "note"]:
            pass

        timeline_items.append(
            TimelineEventItem(
                id=ev.id,
                event_type=ev.event_type,
                fee_type=ev.fee_type,
                date=ev.date,
                amount=float(ev.amount or 0.0),
                direction=ev.direction,
                description_en=ev.description_en,
                description_hi=ev.description_hi,
                source=ev.source,
                data_origin=ev.data_origin,
                running_balance=running_balance,
                is_missing_placeholder=False,
            )
        )

    # Check for missing milestone events
    missing_count = 0
    if has_sanction and not has_disbursement:
        missing_count += 1
        timeline_items.append(
            TimelineEventItem(
                id=None,
                event_type="disbursement",
                fee_type=None,
                date="Date Pending",
                amount=0.0,
                direction="neutral",
                description_en="Expected loan disbursement record is missing. No credit confirmation received from bank.",
                description_hi="अपेक्षित ऋण वितरण रिकॉर्ड अनुपलब्ध है। बैंक से कोई वितरण पुष्टि प्राप्त नहीं हुई है।",
                source="Missing Record Alert",
                data_origin="demo",
                running_balance=running_balance,
                is_missing_placeholder=True,
            )
        )

    return LoanTimelineResponse(
        loan_ref=loan.loan_ref,
        bank_name=loan.bank_name,
        approved_amount=float(loan.approved_amount or 0.0),
        disbursed_amount=float(loan.disbursed_amount or 0.0),
        current_balance=running_balance,
        events_count=len(timeline_items),
        missing_events_count=missing_count,
        events=timeline_items,
    )

@router.get("/{loan_identifier}/timeline", response_model=LoanTimelineResponse)
def get_loan_timeline(
    loan_identifier: str,
    db: Session = Depends(get_db)
):
    """
    Returns chronological timeline events with running balance and missing milestone indicators.
    """
    loan = None
    if loan_identifier.isdigit():
        loan = db.query(Loan).filter_by(id=int(loan_identifier)).first()
    if not loan:
        loan = db.query(Loan).filter_by(loan_ref=loan_identifier).first()
    if not loan:
        raise HTTPException(status_code=404, detail=f"Loan '{loan_identifier}' not found.")

    return compute_loan_timeline(loan, db)

