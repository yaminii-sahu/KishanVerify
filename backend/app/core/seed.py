import os
import sys

# Ensure backend root is on path when running as script
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(os.path.dirname(current_dir))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from sqlalchemy import text
import datetime
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.core.security import hash_password
from app.models.models import (
    User,
    Farmer,
    Loan,
    MSPRecord,
    InsuranceRecord,
    Scheme,
    Grievance,
    Report,
    Document,
    Office,
    ContactMessage,
    RuleSource,
    LoanProduct,
    LoanEvent,
    ClaimEvent,
    MSPEvent,
    AdjustmentRule,
    LandParcel,
    CropEntry,
    BankAccount,
    LoanApplication,
    GrievanceEvent,
    ProfileAuditLog,
)
from app.services.storage import get_storage_backend

DUMMY_PDF_BYTES = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj 3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj\nxref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n0000000101 00000 n \ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF"
DUMMY_PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x03\x05\xfe\x02\xfe\x1c\xc1m\x00\x00\x00\x00IEND\xaeB`\x82"

def get_all_seed_schemes():
    return [
        Scheme(
            scheme_code="PM-KISAN",
            title="PM-KISAN Samman Nidhi",
            title_hi="पीएम-किसान सम्मान निधि",
            level="Central",
            state=None,
            category="Income Support",
            short_description="Direct income support of ₹6,000/year to landholding farmer families.",
            eligibility_summary="All landholding farmer families having cultivable landholding in their name.",
            description="Central sector scheme providing income support of ₹6,000 per year in three equal 4-monthly installments directly to farmer bank accounts.",
            description_hi="किसानों के बैंक खातों में सीधे तीन समान 4-मासिक किश्तों में प्रति वर्ष ₹6,000 की आय सहायता प्रदान करने वाली केंद्रीय योजना।",
            benefits="₹6,000 / year via Direct Benefit Transfer (DBT)",
            benefits_hi="₹6,000 प्रति वर्ष सीधे बैंक खाते में (डीबीटी)",
            eligibility_rules={
                "max_land_holding": 999.0,
                "categories": ["Small Farmer", "Marginal Farmer", "Large Farmer"],
                "institutional_landholder": False,
            },
            documents_required=["Aadhaar Card", "Land Ownership Record (B-1/Khasra)", "Bank Passbook"],
            deadline="Apply by 31 Dec 2025",
            official_url="https://pmkisan.gov.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/pm-kisan",
            source_note="Official portal of PM-KISAN, Ministry of Agriculture & Farmers Welfare, GoI",
            last_verified_on="2025-04-10",
            ministry="Ministry of Agriculture and Farmers Welfare",
            source="myScheme.gov.in",
        ),
        Scheme(
            scheme_code="PMFBY",
            title="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            title_hi="प्रधानमंत्री फसल बीमा योजना",
            level="Central",
            state=None,
            category="Insurance",
            short_description="Subsidized crop insurance coverage against non-preventable natural risks.",
            eligibility_summary="All farmers growing notified crops in notified areas including sharecroppers and tenant farmers.",
            description="Comprehensive crop insurance covering non-preventable natural risks from pre-sowing to post-harvest at very low farmer premiums (2% for Kharif, 1.5% for Rabi).",
            description_hi="बुवाई से पहले से लेकर कटाई के बाद तक गैर-रोकथाम प्राकृतिक जोखिमों को कवर करने वाला व्यापक फसल बीमा।",
            benefits="Up to ₹50,000/acre insurance sum assured against natural calamities",
            benefits_hi="प्राकृतिक आपदाओं के विरुद्ध ₹50,000/एकड़ तक की बीमा राशि",
            eligibility_rules={
                "crops": ["Paddy", "Wheat", "Maize", "Pulses", "Oilseeds"],
                "states": ["Chhattisgarh", "All India"],
            },
            documents_required=["Land Girdawari Certificate", "Sowing Certificate", "Aadhaar Card", "Bank Account Details"],
            deadline="Apply by 31 Mar 2026",
            official_url="https://pmfby.gov.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/pmfby",
            source_note="Official PMFBY Portal, Ministry of Agriculture & Farmers Welfare, GoI",
            last_verified_on="2025-04-10",
            ministry="Ministry of Agriculture and Farmers Welfare",
            source="myScheme.gov.in",
        ),
        Scheme(
            scheme_code="KCC",
            title="Kisan Credit Card (KCC) Scheme",
            title_hi="किसान क्रेडिट कार्ड योजना",
            level="Central",
            state=None,
            category="Loan",
            short_description="Flexible revolving cash credit for cultivation and farm asset maintenance at 4% interest.",
            eligibility_summary="All farmers, individual/joint borrowers who are owner cultivators or tenant farmers.",
            description="Timely, flexible and cost-effective institutional short-term credit for cultivation, post-harvest expenses and maintenance @ effective 4% interest upon prompt repayment.",
            description_hi="समय पर पुनर्भुगतान करने पर प्रभावी 4% ब्याज पर खेती और रख-रखाव के लिए समयबद्ध और लचीला संस्थागत ऋण।",
            benefits="Credit limit up to ₹3,00,000 with 3% prompt repayment subvention",
            benefits_hi="3% ब्याज छूट के साथ ₹3,00,000 तक की ऋण सीमा",
            eligibility_rules={
                "land_holding_min": 0.1,
                "age_min": 18,
                "age_max": 75,
            },
            documents_required=["Land Title (B-1/Khasra Copy)", "Identity Proof", "Address Proof", "No-Dues Certificate"],
            deadline="Apply by 31 Dec 2025",
            official_url="https://agricoop.nic.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/kcc",
            source_note="Official portal under Department of Agriculture & Farmers Welfare, GoI",
            last_verified_on="2025-04-10",
            ministry="Ministry of Agriculture and Farmers Welfare",
            source="myScheme.gov.in",
        ),
        Scheme(
            scheme_code="SOIL-CARD",
            title="Soil Health Card Scheme",
            title_hi="मृदा स्वास्थ्य कार्ड योजना",
            level="Central",
            state=None,
            category="Subsidy",
            short_description="Free soil testing report card with crop-wise nutrient recommendations.",
            eligibility_summary="Open to all farmers across India holding cultivable land.",
            description="Provides farmers with soil health cards carrying nutrient status and fertilizer dosage recommendations every 2 years to reduce farming costs.",
            description_hi="किसानों को मिट्टी की गुणवत्ता और पोषक तत्वों की सटीक रिपोर्ट तथा खाद उपयोग की सिफारिशें।",
            benefits="Free scientific soil laboratory test and customized fertilizer advisory",
            benefits_hi="निःशुल्क वैज्ञानिक मिट्टी परीक्षण और उर्वरक सलाह",
            eligibility_rules={"categories": ["All Farmers"]},
            documents_required=["Aadhaar Card", "Land Identification Details (Khasra No.)"],
            deadline="Ongoing cycle 2025-26",
            official_url="https://soilhealth.dac.gov.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/shc",
            source_note="Official Soil Health Portal, Ministry of Agriculture & Farmers Welfare, GoI",
            last_verified_on="2025-04-10",
            ministry="Ministry of Agriculture and Farmers Welfare",
            source="myScheme.gov.in",
        ),
        Scheme(
            scheme_code="ENAM",
            title="National Agriculture Market (e-NAM)",
            title_hi="राष्ट्रीय कृषि बाजार (ई-नाम)",
            level="Central",
            state=None,
            category="Equipment",
            short_description="Pan-India electronic trading portal integrating APMC mandis.",
            eligibility_summary="Farmers selling agricultural commodities through regulated APMC markets.",
            description="Online trading platform for agricultural commodities facilitating transparent price discovery and online payment directly into farmer accounts.",
            description_hi="पारदर्शी बोली और बेहतर मूल्य प्राप्ति के लिए अखिल भारतीय इलेक्ट्रॉनिक कृषि व्यापार पोर्टल।",
            benefits="Direct access to nationwide buyers and transparent digital bidding",
            benefits_hi="देशभर के व्यापारियों से सीधे ऑनलाइन बोली और बैंक भुगतान",
            eligibility_rules={"categories": ["All Farmers"]},
            documents_required=["Aadhaar Card", "Bank Account Details", "Mandi Entry Pass"],
            deadline="Year-round operation",
            official_url="https://enam.gov.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/e-nam",
            source_note="Official e-NAM portal under Small Farmers Agribusiness Consortium (SFAC), GoI",
            last_verified_on="2025-04-10",
            ministry="Ministry of Agriculture and Farmers Welfare",
            source="myScheme.gov.in",
        ),
        Scheme(
            scheme_code="PM-KUSUM",
            title="Pradhan Mantri KUSUM Yojana",
            title_hi="प्रधानमंत्री कुसुम योजना (सोलर पंप)",
            level="Central",
            state=None,
            category="Irrigation",
            short_description="Up to 60% subsidy for installation of stand-alone solar agriculture pumps.",
            eligibility_summary="Individual farmers, cooperatives, panchayats with agricultural land.",
            description="Supports farmers in installing solar irrigation water pumps, replacing expensive diesel pumps and securing reliable daytime irrigation.",
            description_hi="कृषि में सिंचाई के लिए सोलर पंप स्थापना पर 60% तक का भारी सरकारी अनुदान।",
            benefits="60% government subsidy (30% Central + 30% State) on solar pump systems",
            benefits_hi="सोलर पंप स्थापना पर 60% तक का अनुदान",
            eligibility_rules={"categories": ["Small Farmer", "Marginal Farmer", "Large Farmer"]},
            documents_required=["Land Ownership Papers (Khasra/B1)", "Bank Details", "Aadhaar Card"],
            deadline="Apply by 31 Dec 2025",
            official_url="https://pmkusum.mnre.gov.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/pm-kusum",
            source_note="Official portal of PM-KUSUM, Ministry of New and Renewable Energy, GoI",
            last_verified_on="2025-04-10",
            ministry="Ministry of New and Renewable Energy",
            source="myScheme.gov.in",
        ),
        Scheme(
            scheme_code="CG-KUY",
            title="Krishi Unnati Yojana (Chhattisgarh)",
            title_hi="कृषक उन्नति योजना (छत्तीसगढ़)",
            level="State",
            state="Chhattisgarh",
            category="Subsidy",
            short_description="State input incentive ensuring up to ₹3,100/quintal remunerative price for paddy.",
            eligibility_summary="Farmers selling paddy at designated Primary Agricultural Cooperative Societies (PACS) in Chhattisgarh.",
            description="Flagship scheme of Govt of Chhattisgarh providing input assistance to paddy farmers, ensuring ₹3,100 per quintal total price for up to 21 quintals/acre.",
            description_hi="धान उत्पादक किसानों को ₹3,100 प्रति क्विंटल तक का सुनिश्चित लाभकारी मूल्य व आदान सहायता।",
            benefits="Input assistance bridging market price to ₹3,100 per quintal up to 21 quintals/acre",
            benefits_hi="21 क्विंटल/एकड़ तक ₹3,100 प्रति क्विंटल का भुगतान",
            eligibility_rules={
                "states": ["Chhattisgarh"],
                "crops": ["Paddy"],
            },
            documents_required=["Kisan Rin Pustika (KRP)", "Girdawari Registration Slip", "Aadhaar Card", "Bank Passbook"],
            deadline="Procurement season cycle",
            official_url="https://agriportal.cg.nic.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/smam",
            source_note="Official Portal of Directorate of Agriculture, Government of Chhattisgarh",
            last_verified_on="2025-04-10",
            ministry="Department of Agriculture, Govt of Chhattisgarh",
            source="agriportal.cg.nic.in",
        ),
        Scheme(
            scheme_code="CG-SSY",
            title="Saur Sujala Yojana (Chhattisgarh)",
            title_hi="सौर सुजला योजना (छत्तीसगढ़)",
            level="State",
            state="Chhattisgarh",
            category="Irrigation",
            short_description="Subsidized solar-powered water irrigation pumps for Chhattisgarh farmers.",
            eligibility_summary="Farmers in un-electrified or low-voltage agricultural regions of Chhattisgarh.",
            description="CREDA initiative to deploy 3HP and 5HP solar irrigation pumps to farmers at highly subsidized rates for un-electrified agricultural lands.",
            description_hi="छत्तीसगढ़ के गैर-विद्युतीकृत कृषि क्षेत्रों में 3HP/5HP सोलर पंप नाममात्र दर पर उपलब्ध कराना।",
            benefits="Solar water pump installation at 90%+ subsidized cost for small/marginal farmers",
            benefits_hi="लघु व सीमांत किसानों को 90% से अधिक अनुदान पर सोलर पंप",
            eligibility_rules={
                "states": ["Chhattisgarh"],
            },
            documents_required=["B-1/P-II Khasra Copy", "Caste Certificate (for SC/ST concession)", "Aadhaar Card", "Bank Details"],
            deadline="Apply via District CREDA office",
            official_url="https://creda.cgstate.gov.in",
            myscheme_url="https://www.myscheme.gov.in/schemes/pm-kusum",
            source_note="Official Portal of Chhattisgarh State Renewable Energy Development Agency (CREDA)",
            last_verified_on="2025-04-10",
            ministry="CREDA, Energy Department, Govt of Chhattisgarh",
            source="creda.cgstate.gov.in",
        ),
    ]

def seed_schemes_list(db):
    schemes = get_all_seed_schemes()
    for s in schemes:
        existing = db.query(Scheme).filter_by(scheme_code=s.scheme_code).first()
        if existing:
            existing.title = s.title
            existing.title_hi = s.title_hi
            existing.level = s.level
            existing.state = s.state
            existing.category = s.category
            existing.short_description = s.short_description
            existing.description = s.description
            existing.description_hi = s.description_hi
            existing.benefits = s.benefits
            existing.benefits_hi = s.benefits_hi
            existing.eligibility_summary = s.eligibility_summary
            existing.official_url = s.official_url
            existing.myscheme_url = s.myscheme_url
            existing.source_note = s.source_note
            existing.last_verified_on = s.last_verified_on
            existing.deadline = s.deadline
            existing.documents_required = s.documents_required
        else:
            db.add(s)
    db.commit()

def ensure_sqlite_columns():
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            # 1. Check schemes table
            res = conn.execute(text("PRAGMA table_info(schemes)")).fetchall()
            col_names = [r[1] for r in res]
            if col_names and ("level" not in col_names or "ministry" not in col_names or "official_url" not in col_names):
                conn.execute(text("DROP TABLE IF EXISTS schemes"))
                conn.commit()
            
            # 2. Check loans table columns
            l_res = conn.execute(text("PRAGMA table_info(loans)")).fetchall()
            loan_cols = [r[1] for r in l_res]
            if loan_cols:
                if "verification_status" not in loan_cols:
                    conn.execute(text("ALTER TABLE loans ADD COLUMN verification_status VARCHAR(50) DEFAULT 'Needs Review'"))
                if "reason_codes" not in loan_cols:
                    conn.execute(text("ALTER TABLE loans ADD COLUMN reason_codes JSON DEFAULT '[]'"))
                if "last_verified_at" not in loan_cols:
                    conn.execute(text("ALTER TABLE loans ADD COLUMN last_verified_at VARCHAR(50)"))
                if "sanction_doc_name" not in loan_cols:
                    conn.execute(text("ALTER TABLE loans ADD COLUMN sanction_doc_name VARCHAR(200)"))
                conn.commit()

            # 3. Check insurance_records table columns
            ins_res = conn.execute(text("PRAGMA table_info(insurance_records)")).fetchall()
            ins_cols = [r[1] for r in ins_res]
            if ins_cols:
                if "state" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN state VARCHAR(100) DEFAULT 'Chhattisgarh'"))
                if "district" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN district VARCHAR(100) DEFAULT 'Durg'"))
                if "insured_area_hectares" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN insured_area_hectares FLOAT DEFAULT 2.0"))
                if "sum_insured" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN sum_insured FLOAT DEFAULT 80000.0"))
                if "loss_intimated_date" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN loss_intimated_date VARCHAR(50) DEFAULT '2024-09-12'"))
                if "survey_date" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN survey_date VARCHAR(50) DEFAULT '2024-09-16'"))
                if "assessed_loss_percentage" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN assessed_loss_percentage FLOAT DEFAULT 37.5"))
                if "claim_amount_calculated" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN claim_amount_calculated FLOAT DEFAULT 30000.0"))
                if "last_status_date" not in ins_cols:
                    conn.execute(text("ALTER TABLE insurance_records ADD COLUMN last_status_date VARCHAR(50) DEFAULT '2024-11-05'"))
                conn.commit()

            # 4. Check msp_records table columns
            msp_res = conn.execute(text("PRAGMA table_info(msp_records)")).fetchall()
            msp_cols = [r[1] for r in msp_res]
            if msp_cols:
                if "variety_grade" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN variety_grade VARCHAR(50) DEFAULT 'Common'"))
                if "season" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN season VARCHAR(50) DEFAULT 'Kharif 2024-25'"))
                if "year" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN year VARCHAR(20) DEFAULT '2024'"))
                if "state" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN state VARCHAR(100) DEFAULT 'Chhattisgarh'"))
                if "farmer_reg_id_masked" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN farmer_reg_id_masked VARCHAR(50) DEFAULT 'CG-KRY-****891'"))
                if "receipt_no_masked" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN receipt_no_masked VARCHAR(50) DEFAULT 'REC-PTN-****441'"))
                if "weight_slip_quantity" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN weight_slip_quantity FLOAT DEFAULT 50.0"))
                if "recorded_quantity" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN recorded_quantity FLOAT DEFAULT 50.0"))
                if "state_bonus_per_quintal" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN state_bonus_per_quintal FLOAT DEFAULT 0.0"))
                if "adjustments" not in msp_cols:
                    conn.execute(text("ALTER TABLE msp_records ADD COLUMN adjustments JSON DEFAULT '[]'"))
                conn.commit()

            # 5. Check callback_requests table columns
            cb_res = conn.execute(text("PRAGMA table_info(callback_requests)")).fetchall()
            cb_cols = [r[1] for r in cb_res]
            if cb_cols:
                if "callback_ref" not in cb_cols:
                    conn.execute(text("ALTER TABLE callback_requests ADD COLUMN callback_ref VARCHAR(50)"))
                if "preferred_language" not in cb_cols:
                    conn.execute(text("ALTER TABLE callback_requests ADD COLUMN preferred_language VARCHAR(20) DEFAULT 'hi'"))
                conn.commit()

        Base.metadata.tables["schemes"].create(bind=engine, checkfirst=True)
        if "loan_products" in Base.metadata.tables:
            Base.metadata.tables["loan_products"].create(bind=engine, checkfirst=True)
        if "loan_events" in Base.metadata.tables:
            Base.metadata.tables["loan_events"].create(bind=engine, checkfirst=True)
        if "claim_events" in Base.metadata.tables:
            Base.metadata.tables["claim_events"].create(bind=engine, checkfirst=True)
        if "msp_events" in Base.metadata.tables:
            Base.metadata.tables["msp_events"].create(bind=engine, checkfirst=True)
        if "adjustment_rules" in Base.metadata.tables:
            Base.metadata.tables["adjustment_rules"].create(bind=engine, checkfirst=True)
        if "callback_requests" in Base.metadata.tables:
            Base.metadata.tables["callback_requests"].create(bind=engine, checkfirst=True)
        if "tool_audit_logs" in Base.metadata.tables:
            Base.metadata.tables["tool_audit_logs"].create(bind=engine, checkfirst=True)
    except Exception as e:
        print(f"Table columns check notice: {e}")

def get_all_seed_loan_products():
    return [
        LoanProduct(
            product_code="KCC-CROP-LOAN",
            name="Kisan Credit Card (KCC) Crop Loan",
            name_hi="किसान क्रेडिट कार्ड (केसीसी) फसल ऋण",
            level="Central",
            state=None,
            lender_type="Commercial Bank / RRB / Cooperative",
            purpose="Crop Production",
            purpose_hi="फसल उत्पादन एवं कार्यशील पूंजी",
            description="Revolving short-term credit facility for cultivation expenses, harvesting, and farm asset maintenance at 4% effective interest with timely repayment.",
            description_hi="समय पर पुनर्भुगतान करने पर 4% की प्रभावी ब्याज दर पर फसल बुआई, कटाई एवं कृषि परिसंपत्ति रखरखाव हेतु रियायती अल्पावधि साख सीमा।",
            max_amount_rule="Up to ₹3,00,000 (collateral-free up to ₹1,60,000)",
            interest_rate_rule="7.0% p.a. standard (Effective 4.0% with prompt repayment incentive)",
            tenure="1 Year (Revolving for 5 Years)",
            collateral_rule="No collateral / hypothecation up to ₹1.60 Lakh",
            required_documents=[
                "Aadhaar Card",
                "Land Ownership Record (7/12 / Khasra / B-1)",
                "Bank Passbook",
                "Sowing Certificate (Girdawari)",
            ],
            eligibility_rules={
                "min_land_acres": 0.5,
                "max_land_acres": None,
                "farmer_categories": ["Marginal Farmer", "Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://agricoop.nic.in",
            source_name="Ministry of Agriculture & Farmers Welfare, GoI / RBI",
            source_document="Master Circular – Kisan Credit Card (KCC) Scheme (FIDD.CO.FSD.BC.No.12/05.05.010/2018-19)",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="AGRI-TERM-TRACTOR",
            name="Agricultural Term Loan - Farm Mechanization (Tractor & Implements)",
            name_hi="कृषि मियादी ऋण - फार्म मशीनीकरण (ट्रैक्टर एवं उपकरण)",
            level="Central",
            state=None,
            lender_type="Commercial Bank",
            purpose="Farm Mechanization",
            purpose_hi="ट्रैक्टर एवं उन्नत कृषि यंत्र",
            description="Term loan for purchasing new tractors, power tillers, rotavators, and harvesters under SMAM mechanization guidelines.",
            description_hi="खेती की उत्पादकता बढ़ाने हेतु नए ट्रैक्टर, पावर टिलर एवं आधुनिक कृषि यंत्रों की खरीद के लिए दीर्घकालिक मियादी ऋण।",
            max_amount_rule="Up to ₹10,00,000 or 85% of asset invoice",
            interest_rate_rule="8.50% - 9.75% p.a. (Bank base rate linked)",
            tenure="5 to 7 Years (Half-yearly EMIs after harvest)",
            collateral_rule="Hypothecation of purchased tractor/implement + Land mortgage for > ₹5 Lakh",
            required_documents=[
                "Aadhaar Card",
                "Land Record (Khasra / B-1)",
                "Dealer Proforma Invoice / Quotation",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 2.0,
                "max_land_acres": None,
                "farmer_categories": ["Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://farmech.dac.gov.in",
            source_name="Department of Agriculture & Farmers Welfare (DA&FW)",
            source_document="Sub-Mission on Agricultural Mechanization (SMAM) Operational Guidelines",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="AIF-POST-HARVEST",
            name="Agriculture Infrastructure Fund (AIF) Term Loan",
            name_hi="कृषि अवसंरचना कोष (एआईएफ) मियादी ऋण",
            level="Central",
            state=None,
            lender_type="Commercial Bank / Cooperative",
            purpose="Post-Harvest Infrastructure",
            purpose_hi="गोदाम, कोल्ड स्टोरेज एवं प्राथमिक प्रसंस्करण",
            description="Medium-to-long term debt financing for post-harvest management infrastructure and community farming assets with 3% interest subvention and CGTMSE guarantee.",
            description_hi="कटाई उपरांत फसल प्रबंधन, भंडारण, गोदाम एवं प्राथमिक प्रसंस्करण इकाइयों के निर्माण हेतु 3% ब्याज अनुदान सहित दीर्घकालिक वित्तपोषण।",
            max_amount_rule="Up to ₹2,00,00,000 eligible for 3% interest subvention",
            interest_rate_rule="Effective rate capped at Bank Base Rate + 1% minus 3% subvention (~6.0% p.a.)",
            tenure="Up to 7 Years (Including moratorium up to 2 years)",
            collateral_rule="CGTMSE credit guarantee coverage up to ₹2 Crore",
            required_documents=[
                "Aadhaar Card",
                "Land Record (Khasra / B-1)",
                "Detailed Project Report (DPR)",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 1.0,
                "max_land_acres": None,
                "farmer_categories": ["Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://agriinfra.dac.gov.in",
            source_name="Ministry of Agriculture & Farmers Welfare, GoI",
            source_document="Central Sector Scheme of Financing Facility under Agriculture Infrastructure Fund",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="KCC-DAIRY-ANIMAL",
            name="KCC for Animal Husbandry & Dairy Farming",
            name_hi="पशुपालन एवं डेयरी किसान क्रेडिट कार्ड",
            level="Central",
            state=None,
            lender_type="Commercial Bank / Cooperative",
            purpose="Dairy & Animal Husbandry",
            purpose_hi="दुधारू पशु आहार, स्वास्थ्य एवं रख-रखाव",
            description="Working capital cash credit for dairy farmers, buffalo/cow rearers to meet feeding, veterinary, and operating expenses.",
            description_hi="दुग्ध उत्पादकों व पशुपालकों को पशु आहार, चिकित्सा एवं दैनिक कार्यशील पूंजी की पूर्ति हेतु रियायती केसीसी सुविधा।",
            max_amount_rule="Up to ₹2,00,000 (collateral-free limit)",
            interest_rate_rule="7.0% p.a. standard (Effective 4.0% with prompt repayment incentive)",
            tenure="1 Year (Revolving facility)",
            collateral_rule="Collateral-free up to ₹1.60 Lakh (or ₹2.0 Lakh with tie-up)",
            required_documents=[
                "Aadhaar Card",
                "Animal Health Certificate / Ear Tagging Record",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 0.0,
                "max_land_acres": None,
                "farmer_categories": ["Marginal Farmer", "Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://dahd.nic.in",
            source_name="Department of Animal Husbandry & Dairying (DAHD), GoI / RBI",
            source_document="RBI Circular FIDD.CO.FSD.BC.12/05.05.010/2018-19: Extension of KCC facility to Animal Husbandry Farmers and Fisheries",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="KCC-FISHERIES",
            name="KCC for Fisheries and Aquaculture",
            name_hi="मत्स्य पालन किसान क्रेडिट कार्ड",
            level="Central",
            state=None,
            lender_type="Commercial Bank / Cooperative",
            purpose="Fisheries",
            purpose_hi="मत्स्य बीज, दाना एवं तालाब रख-रखाव",
            description="Short-term credit for inland fisheries, fish seed purchase, feed, maintenance, and harvesting expenses.",
            description_hi="मत्स्य पालकों को बीज, चारा, जल शोधन एवं तालाब संचालन के दैनिक खर्चों हेतु रियायती कार्यशील पूंजी साख।",
            max_amount_rule="Up to ₹2,00,000 (collateral-free)",
            interest_rate_rule="7.0% p.a. standard (Effective 4.0% with prompt repayment incentive)",
            tenure="1 Year (Revolving facility)",
            collateral_rule="Collateral-free up to ₹1.60 Lakh",
            required_documents=[
                "Aadhaar Card",
                "Water Body Title / Lease Agreement",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 0.0,
                "max_land_acres": None,
                "farmer_categories": ["Marginal Farmer", "Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://dof.gov.in",
            source_name="Department of Fisheries, Ministry of Fisheries, Animal Husbandry & Dairying, GoI",
            source_document="KCC Guidelines for Fisheries and Aquaculture Beneficiaries",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="PM-KUSUM-SOLAR",
            name="PM-KUSUM Component-B Standalone Solar Agri Pump Loan",
            name_hi="पीएम-कुसुम कंपोनेंट-बी सोलर कृषि पंप ऋण",
            level="Central",
            state=None,
            lender_type="Commercial Bank / Regional Rural Bank",
            purpose="Irrigation & Solar",
            purpose_hi="सौर ऊर्जा संचालित सिंचाई पंप",
            description="Subsidized term loan financing for the remaining farmer contribution (up to 30%) towards standalone 3HP to 7.5HP solar agricultural pumps.",
            description_hi="सौर सिंचाई पंप स्थापना हेतु कृषक अंशदान (30% तक) के लिए बैंक ऋण सुविधा, शेष 60% केंद्र व राज्य सरकार द्वारा अनुदानित।",
            max_amount_rule="Up to ₹2,50,000 (covering up to 30% farmer share)",
            interest_rate_rule="8.00% - 9.00% p.a.",
            tenure="5 to 7 Years",
            collateral_rule="Hypothecation of solar pump system",
            required_documents=[
                "Aadhaar Card",
                "Land Record (Khasra / B-1)",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 1.0,
                "max_land_acres": None,
                "farmer_categories": ["Marginal Farmer", "Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://pmkusum.mnre.gov.in",
            source_name="Ministry of New and Renewable Energy (MNRE), GoI",
            source_document="PM-KUSUM Scheme Guidelines for Component-B",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="CG-SHAKAMBHARI-IRRIGATION",
            name="Shakambhari Yojana Well & Pump Set Subsidy & Loan (Chhattisgarh)",
            name_hi="शाकंभरी योजना कूप एवं पंप अनुदान व ऋण (छत्तीसगढ़)",
            level="State",
            state="Chhattisgarh",
            lender_type="Cooperative / Commercial Bank",
            purpose="Irrigation & Solar",
            purpose_hi="कूप निर्माण एवं सिंचाई पंप",
            description="Specialized irrigation support for small and marginal farmers in Chhattisgarh with up to 75% subsidy on pump sets and 50% on open wells with bank co-financing.",
            description_hi="छत्तीसगढ़ के लघु एवं सीमांत किसानों के लिए कूप निर्माण (50% अनुदान) एवं पंप स्थापना (75% अनुदान) हेतु विशेष सहायता व बैंक सह-ऋण।",
            max_amount_rule="Up to ₹1,50,000 (Project unit cost)",
            interest_rate_rule="7.50% - 8.50% p.a. (Post state subsidy)",
            tenure="5 Years",
            collateral_rule="Hypothecation of pump machinery",
            required_documents=[
                "Aadhaar Card",
                "Land Record (Khasra / B-1)",
                "Small/Marginal Farmer Certificate",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 0.5,
                "max_land_acres": 5.0,
                "farmer_categories": ["Marginal Farmer", "Small Farmer"],
                "allowed_crops": [],
            },
            official_url="https://agriportal.cg.nic.in",
            source_name="Department of Agriculture, Govt of Chhattisgarh",
            source_document="Directorate of Agriculture Shakambhari Scheme Guidelines",
            last_verified_on="2025-04-10",
            status="verified",
        ),
        LoanProduct(
            product_code="CG-KISAN-SAMRIDHI",
            name="Kisan Samridhi Nalkoop Tube-Well Loan & Subsidy (Chhattisgarh)",
            name_hi="किसान समृद्धि नलकूप योजना ऋण एवं अनुदान (छत्तीसगढ़)",
            level="State",
            state="Chhattisgarh",
            lender_type="Cooperative / Commercial Bank",
            purpose="Irrigation & Solar",
            purpose_hi="नलकूप खनन एवं विद्युतीकरण",
            description="Tube well boring and pump energization loan with state capital subsidies for non-command agricultural lands in Chhattisgarh.",
            description_hi="असिंचित कृषि क्षेत्रों में नलकूप खनन एवं पंप स्थापना हेतु शासकीय अनुदान एवं रियायती ऋण सहायता।",
            max_amount_rule="Up to ₹1,80,000",
            interest_rate_rule="8.00% p.a.",
            tenure="5 to 7 Years",
            collateral_rule="Hypothecation of equipment + Land mortgage",
            required_documents=[
                "Aadhaar Card",
                "Land Record (Khasra / B-1)",
                "Gram Panchayat NOC",
                "Bank Passbook",
            ],
            eligibility_rules={
                "min_land_acres": 1.5,
                "max_land_acres": 15.0,
                "farmer_categories": ["Small Farmer", "Large Farmer"],
                "allowed_crops": [],
            },
            official_url="https://agriportal.cg.nic.in",
            source_name="Department of Agriculture, Govt of Chhattisgarh",
            source_document="Kisan Samridhi Yojana Implementation Circular",
            last_verified_on="2025-04-10",
            status="verified",
        ),
    ]

def enrich_farmer_loans(db, ramesh):
    l1 = db.query(Loan).filter_by(loan_ref="LN-2024-8812").first()
    if l1:
        l1.verification_status = "Needs Review"
        l1.reason_codes = ["DISBURSEMENT_MISMATCH", "PROCESSING_FEE_FLAG"]
        l1.last_verified_at = "12 Apr 2025"
        l1.sanction_doc_name = "Loan_Sanction_Letter_SBI.pdf"
        l1.reasons = [
            "Approved amount (₹80,000) exceeds disbursed amount (₹70,000) by ₹10,000 difference.",
            "Deductions include ₹5,000 unitemized processing or administrative fee (RBI mandates ₹0 fee up to ₹3 Lakh).",
            "Crop insurance (PMFBY) premium auto-deduction requires verification against policy certificate.",
        ]

    l_sunita = db.query(Loan).filter_by(loan_ref="LN-2024-9104").first()
    if l_sunita:
        l_sunita.verification_status = "Verified"
        l_sunita.difference = 0.0
        l_sunita.last_verified_at = "18 May 2024"

    if not db.query(Loan).filter_by(loan_ref="LN-2023-4102").first():
        l_ver = Loan(
            loan_ref="LN-2023-4102",
            farmer_id=ramesh.id,
            bank_name="State Bank of India",
            loan_type="KCC Short-term",
            approved_amount=50000.0,
            disbursed_amount=50000.0,
            interest_rate=7.0,
            deductions=0.0,
            repayments=50000.0,
            difference=0.0,
            status="Verified",
            verification_status="Verified",
            reason_codes=[],
            reasons=["All figures match the approved sanction letter and statutory guidelines."],
            loan_date="10-06-2023",
            last_verified_at="15 Jan 2024",
            sanction_doc_name="KCC_Sanction_Letter_2023.pdf",
        )
        db.add(l_ver)

    if not db.query(Loan).filter_by(loan_ref="LN-2024-9943").first():
        l_not_ver = Loan(
            loan_ref="LN-2024-9943",
            farmer_id=ramesh.id,
            bank_name="Chhattisgarh Rajya Gramin Bank",
            loan_type="Agri Term Loan",
            approved_amount=120000.0,
            disbursed_amount=0.0,
            interest_rate=9.5,
            deductions=0.0,
            repayments=0.0,
            difference=120000.0,
            status="Not Verified",
            verification_status="Not Verified",
            reason_codes=["MISSING_SANCTION_DOC", "CHECK_NOT_RUN"],
            reasons=[
                "Missing sanction letter or document. Please upload your sanction letter to verify.",
                "Verification check has not been executed yet.",
            ],
            loan_date="20-03-2024",
            last_verified_at=None,
            sanction_doc_name=None,
        )
        db.add(l_not_ver)

    db.commit()
    seed_demo_loan_events(db)

def seed_demo_loan_events(db):
    l1 = db.query(Loan).filter_by(loan_ref="LN-2024-8812").first()
    if l1 and db.query(LoanEvent).filter_by(loan_id=l1.id).count() == 0:
        events_l1 = [
            LoanEvent(
                loan_id=l1.id,
                event_type="application",
                fee_type=None,
                date="2024-02-15",
                amount=80000.0,
                direction="neutral",
                description_en="KCC loan application submitted with 3.0-acre Patan land records.",
                description_hi="3.0 एकड़ पाटन भूमि अभिलेखों के साथ केसीसी अल्पावधि फसल ऋण आवेदन प्रस्तुत किया गया।",
                source="Branch Application Form",
                data_origin="user_entered",
            ),
            LoanEvent(
                loan_id=l1.id,
                event_type="sanction",
                fee_type=None,
                date="2024-03-01",
                amount=80000.0,
                direction="credit",
                description_en="KCC credit limit approved for ₹80,000 @ 7.0% p.a. standard lending rate.",
                description_hi="7.0% वार्षिक मानक ब्याज दर पर ₹80,000 की केसीसी साख सीमा स्वीकृत।",
                source="SBI Sanction Letter (Ref: LN-2024-8812)",
                data_origin="sanction_letter",
            ),
            LoanEvent(
                loan_id=l1.id,
                event_type="deduction",
                fee_type="processing_fee",
                date="2024-03-10",
                amount=500.0,
                direction="debit",
                description_en="Bank documentation & administrative processing fee deduction.",
                description_hi="बैंक दस्तावेज़ीकरण एवं प्रशासनिक प्रोसेसिंग शुल्क कटौती।",
                source="Bank Debit Advice",
                data_origin="bank_statement",
            ),
            LoanEvent(
                loan_id=l1.id,
                event_type="deduction",
                fee_type="crop_insurance",
                date="2024-03-11",
                amount=1200.0,
                direction="debit",
                description_en="PMFBY Kharif Paddy crop insurance premium auto-debit (2% farmer share).",
                description_hi="पीएमएफबीवाई खरीफ धान फसल बीमा प्रीमियम स्वतः कटौती (2% कृषक अंश)।",
                source="PMFBY Insurance Policy Certificate",
                data_origin="bank_statement",
            ),
            LoanEvent(
                loan_id=l1.id,
                event_type="disbursement",
                fee_type=None,
                date="2024-03-12",
                amount=70000.0,
                direction="credit",
                description_en="Loan proceeds credited to Farmer Savings Account (SBIN*******1234).",
                description_hi="ऋण राशि किसान बचत खाते (SBIN*******1234) में जमा की गई।",
                source="SBI Account Statement",
                data_origin="bank_statement",
            ),
            LoanEvent(
                loan_id=l1.id,
                event_type="interest_accrual",
                fee_type=None,
                date="2024-06-30",
                amount=1225.0,
                direction="debit",
                description_en="Quarterly interest accrued on disbursed balance @ 7.0% p.a.",
                description_hi="वितरित ऋण राशि पर 7.0% वार्षिक दर से त्रैमासिक ब्याज गणना।",
                source="Bank Interest Subvention Ledger",
                data_origin="bank_statement",
            ),
            LoanEvent(
                loan_id=l1.id,
                event_type="note",
                fee_type=None,
                date="2024-07-05",
                amount=0.0,
                direction="neutral",
                description_en="Farmer initiated KisanVerify check; flagged ₹10,000 difference between sanction and disbursement.",
                description_hi="किसान द्वारा किसानवेरीफाई जांच प्रारंभ; संस्वीकृति और वितरण में ₹10,000 का अंतर दर्ज।",
                source="KisanVerify Audit Log",
                data_origin="user_entered",
            ),
        ]
        db.add_all(events_l1)

    l_ver = db.query(Loan).filter_by(loan_ref="LN-2023-4102").first()
    if l_ver and db.query(LoanEvent).filter_by(loan_id=l_ver.id).count() == 0:
        events_ver = [
            LoanEvent(
                loan_id=l_ver.id,
                event_type="application",
                fee_type=None,
                date="2023-05-20",
                amount=50000.0,
                direction="neutral",
                description_en="KCC crop loan renewal application submitted.",
                description_hi="केसीसी फसल ऋण नवीनीकरण आवेदन प्रस्तुत।",
                source="SBI Application Form",
                data_origin="user_entered",
            ),
            LoanEvent(
                loan_id=l_ver.id,
                event_type="sanction",
                fee_type=None,
                date="2023-06-05",
                amount=50000.0,
                direction="credit",
                description_en="Sanction letter issued for ₹50,000 @ 7.0% p.a.",
                description_hi="₹50,000 का संस्वीकृति पत्र 7.0% वार्षिक ब्याज पर जारी।",
                source="SBI Sanction Letter",
                data_origin="sanction_letter",
            ),
            LoanEvent(
                loan_id=l_ver.id,
                event_type="disbursement",
                fee_type=None,
                date="2023-06-10",
                amount=50000.0,
                direction="credit",
                description_en="Full approved amount of ₹50,000 credited to account with zero unauthorized deductions.",
                description_hi="बिना किसी कटौती के पूरी स्वीकृत राशि ₹50,000 खाते में अंतरित।",
                source="SBI Account Statement",
                data_origin="bank_statement",
            ),
            LoanEvent(
                loan_id=l_ver.id,
                event_type="repayment",
                fee_type=None,
                date="2024-01-15",
                amount=50000.0,
                direction="debit",
                description_en="Full loan repayment completed within prompt repayment period; 3% PRI applied.",
                description_hi="समय पर पूर्ण ऋण चुकता; 3% शीघ्र पुनर्भुगतान प्रोत्साहन का लाभ प्राप्त।",
                source="SBI Repayment Receipt",
                data_origin="bank_statement",
            ),
            LoanEvent(
                loan_id=l_ver.id,
                event_type="closure",
                fee_type=None,
                date="2024-01-15",
                amount=0.0,
                direction="neutral",
                description_en="No-dues certificate issued; loan account closed successfully.",
                description_hi="अदेय प्रमाण पत्र (No-dues) जारी; ऋण खाता सफलतापूर्वक बंद।",
                source="SBI No-Dues Certificate",
                data_origin="bank_statement",
            ),
        ]
        db.add_all(events_ver)

    l_not_ver = db.query(Loan).filter_by(loan_ref="LN-2024-9943").first()
    if l_not_ver and db.query(LoanEvent).filter_by(loan_id=l_not_ver.id).count() == 0:
        events_not_ver = [
            LoanEvent(
                loan_id=l_not_ver.id,
                event_type="application",
                fee_type=None,
                date="2024-03-05",
                amount=120000.0,
                direction="neutral",
                description_en="Agri term loan application recorded.",
                description_hi="कृषि मियादी ऋण आवेदन दर्ज।",
                source="CRGB Application Portal",
                data_origin="user_entered",
            ),
            LoanEvent(
                loan_id=l_not_ver.id,
                event_type="sanction",
                fee_type=None,
                date="2024-03-20",
                amount=120000.0,
                direction="credit",
                description_en="Sanction recorded for ₹1,20,000. Physical sanction letter not yet uploaded to vault.",
                description_hi="₹1,20,000 की संस्वीकृति दर्ज। संस्वीकृति पत्र अभी वॉल्ट में अपलोड नहीं किया गया।",
                source="Bank Notification SMS",
                data_origin="demo",
            ),
        ]
        db.add_all(events_not_ver)

    db.commit()

def seed_demo_claim_events(db):
    ins = db.query(InsuranceRecord).filter_by(insurance_ref="INS-2024-7711").first()
    if ins and db.query(ClaimEvent).filter_by(claim_id=ins.id).count() == 0:
        events = [
            ClaimEvent(
                claim_id=ins.id,
                event_type="policy_enrolled",
                date="2024-07-15",
                amount=1600.0,
                description_en="Policy enrolled under PMFBY Kharif 2024 via SBI Patan branch with 2% statutory farmer premium of ₹1,600.",
                description_hi="पीएमएफबीवाई खरीफ 2024 के तहत 2% वैधानिक कृषक अंशदान ₹1,600 के साथ पॉलिसी नामांकित।",
                source="PMFBY National Crop Insurance Portal",
                data_origin="official",
            ),
            ClaimEvent(
                claim_id=ins.id,
                event_type="loss_intimated",
                date="2024-09-12",
                amount=None,
                description_en="Crop inundation and localized flooding loss intimated within statutory 72-hour window.",
                description_hi="लगातार वर्षा से जलभराव की सूचना वैधानिक 72 घंटे की समय सीमा के भीतर दर्ज कराई गई।",
                source="Crop Insurance App / Toll-Free 14447",
                data_origin="user_entered",
            ),
            ClaimEvent(
                claim_id=ins.id,
                event_type="survey_done",
                date="2024-09-16",
                amount=None,
                description_en="Joint loss survey conducted by Patwari and AIC Surveyor; 37.5% damage assessed.",
                description_hi="पटवारी एवं बीमा कंपनी सर्वेक्षक द्वारा संयुक्त सर्वेक्षण; 37.5% फसल क्षति निर्धारित।",
                source="Joint Field Survey Loss Intimation Sheet",
                data_origin="official",
            ),
            ClaimEvent(
                claim_id=ins.id,
                event_type="claim_calculated",
                date="2024-09-28",
                amount=30000.0,
                description_en="Deterministic claim assessed: 37.5% on ₹80,000 total sum insured = ₹30,000.",
                description_hi="दावा पात्रता का निर्धारण: ₹80,000 कुल बीमित राशि पर 37.5% क्षति = ₹30,000।",
                source="PMFBY State Technical Advisory Committee Formula",
                data_origin="official",
            ),
            ClaimEvent(
                claim_id=ins.id,
                event_type="claim_approved",
                date="2024-10-15",
                amount=20000.0,
                description_en="Initial payment tranche of ₹20,000 approved by State Level Coordination Committee.",
                description_hi="राज्य स्तरीय समन्वय समिति द्वारा ₹20,000 की प्रथम अंतरिम किश्त स्वीकृत।",
                source="State Level Coordination Committee on Crop Insurance (SLCCCI)",
                data_origin="official",
            ),
            ClaimEvent(
                claim_id=ins.id,
                event_type="amount_credited",
                date="2024-10-24",
                amount=20000.0,
                description_en="First tranche of ₹20,000 credited via Direct Benefit Transfer (DBT) to SBI A/C *1234.",
                description_hi="डीबीटी के माध्यम से ₹20,000 की प्रथम किश्त किसान के एसबीआई खाते में जमा।",
                source="PFMS / Bank DBT Credit Scroll",
                data_origin="bank_document",
            ),
            ClaimEvent(
                claim_id=ins.id,
                event_type="note",
                date="2024-11-05",
                amount=10000.0,
                description_en="Secondary tranche of ₹10,000 pending final state subsidy share release and CCE yield reconciliation.",
                description_hi="राज्य सब्सिडी अंश जारी होने एवं अंतिम सीसीई उपज मिलान के कारण ₹10,000 की द्वितीय किश्त समीक्षाधीन।",
                source="District Level Monitoring Committee (DLMC)",
                data_origin="official",
            ),
        ]
        db.add_all(events)
        db.commit()

def get_all_seed_adjustment_rules():
    return [
        AdjustmentRule(
            rule_code="CG-MANDI-CESS-2024",
            name="Mandi Fee (Mandi Shulk)",
            name_hi="मंडी शुल्क",
            category="mandi_fee",
            fee_type="percentage",
            rate_or_value=0.5,
            state="Chhattisgarh",
            mandi_name="All Mandis",
            authority="Chhattisgarh State Agricultural Marketing Board (Mandi Board)",
            source_document="Chhattisgarh Krishi Upaj Mandi Adhiniyam 1972 (Section 19)",
            official_url="https://agriportal.cg.nic.in",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        AdjustmentRule(
            rule_code="CG-HAMALI-2024",
            name="Handling / Loading Charges (Hamali)",
            name_hi="हम्माली / उतराई शुल्क",
            category="hamali",
            fee_type="fixed",
            rate_or_value=12.50,
            state="Chhattisgarh",
            mandi_name="Patan Krishi Upaj Mandi",
            authority="APMC Mandi By-Laws",
            source_document="Directorate of Agricultural Marketing Mandi Circular 2024",
            official_url="https://agriportal.cg.nic.in",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        AdjustmentRule(
            rule_code="CG-MOISTURE-CUT-2024",
            name="Moisture Content Quality Cut",
            name_hi="नमी कटौती समायोजन",
            category="quality_cut",
            fee_type="fixed",
            rate_or_value=23.00,
            state="Chhattisgarh",
            mandi_name="All Mandis",
            authority="Food Corporation of India (FCI) / CACP",
            source_document="Uniform Specifications for FAQ Kharif Foodgrains",
            official_url="https://fci.gov.in",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        AdjustmentRule(
            rule_code="CG-BARDANA-SECURITY",
            name="Gunny Bag Retention / Bardana",
            name_hi="बारदाना कटौती",
            category="bardana",
            fee_type="fixed",
            rate_or_value=15.00,
            state="Chhattisgarh",
            mandi_name="All Mandis",
            authority="State Civil Supplies Corporation",
            source_document="Paddy Procurement Policy Guidelines",
            official_url="https://agriportal.cg.nic.in",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
    ]

def seed_demo_msp_events(db):
    msp1 = db.query(MSPRecord).filter_by(record_ref="MSP-2024-4411").first()
    if msp1 and db.query(MSPEvent).filter_by(record_id=msp1.id).count() == 0:
        events1 = [
            MSPEvent(
                record_id=msp1.id,
                event_type="registered",
                date="2024-03-10",
                amount=None,
                quantity=None,
                description_en="Farmer registered for Kharif Paddy procurement on CG e-Uparjan portal with biometric KYC.",
                description_hi="बायोमेट्रिक ई-केवाईसी के साथ छत्तीसगढ़ ई-उपार्जन पोर्टल पर खरीफ धान उपार्जन हेतु किसान पंजीयन दर्ज।",
                source="Chhattisgarh e-Uparjan Food Portal",
                data_origin="official",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="produce_delivered",
                date="2024-03-22",
                amount=None,
                quantity=50.0,
                description_en="50.00 quintals of Paddy (Common) delivered at Patan Krishi Upaj Mandi procurement centre.",
                description_hi="पाटन कृषि उपज मंडी उपार्जन केंद्र पर 50.00 क्विंटल धान (सामान्य) की आवक दर्ज।",
                source="Mandi Entry Gate Pass",
                data_origin="procurement_record",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="quality_checked",
                date="2024-03-22",
                amount=None,
                quantity=50.0,
                description_en="Quality analysis: Moisture 16.5% (FAQ standard limit 17.0%), Foreign matter 1.2%. FAQ grade certified.",
                description_hi="गुणवत्ता विश्लेषण: नमी 16.5% (एफएक्यू मानक सीमा 17.0%), बाह्य अशुद्धि 1.2%। एफएक्यू श्रेणी प्रमाणित।",
                source="Mandi Quality Inspection Slip",
                data_origin="procurement_record",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="weighed",
                date="2024-03-22",
                amount=None,
                quantity=50.0,
                description_en="Electronic weighbridge slip REC-PTN-****441 issued. Gross quantity: 50.00 quintals.",
                description_hi="इलेक्ट्रॉनिक तौल पर्ची REC-PTN-****441 जारी। कुल वजन: 50.00 क्विंटल।",
                source="Weighbridge Electronic Scale Slip",
                data_origin="procurement_record",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="procurement_recorded",
                date="2024-03-24",
                amount=115000.0,
                quantity=50.0,
                description_en="Procurement purchase confirmed at notified statutory MSP ₹2,300/qtl. Total gross value: ₹1,15,000.",
                description_hi="अधिसूचित न्यूनतम समर्थन मूल्य ₹2,300/क्विंटल की दर से खरीद दर्ज। कुल सकल देय राशि: ₹1,15,000।",
                source="Department of Food & Civil Supplies, CG",
                data_origin="official",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="payment_initiated",
                date="2024-03-29",
                amount=105000.0,
                quantity=None,
                description_en="DBT payment scroll initiated via PFMS. Adjustments & deductions withheld: ₹10,000.",
                description_hi="पीएफएमएस के माध्यम से डीबीटी भुगतान स्क्रॉल प्रेषित। कटौतियां एवं शुल्क रोका गया: ₹10,000।",
                source="Public Financial Management System (PFMS)",
                data_origin="official",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="payment_credited",
                date="2024-04-05",
                amount=105000.0,
                quantity=None,
                description_en="Net payment of ₹1,05,000 credited to farmer SBI Account *1234 via DBT.",
                description_hi="डीबीटी के माध्यम से किसान के एसबीआई खाते *1234 में ₹1,05,000 की राशि अंतरित।",
                source="Bank DBT Credit Scroll",
                data_origin="bank_document",
            ),
            MSPEvent(
                record_id=msp1.id,
                event_type="note",
                date="2024-04-12",
                amount=10000.0,
                quantity=None,
                description_en="Farmer raised check on ₹10,000 difference; review pending for itemized deductions breakdown.",
                description_hi="किसान द्वारा ₹10,000 के अंतर की जांच दर्ज कराई गई। मदवार कटौतियों (हम्माली, उपकर, समिति वसूली) का मिलान आवश्यक।",
                source="KisanVerify Audit Log",
                data_origin="user_entered",
            ),
        ]
        db.add_all(events1)

    msp2 = db.query(MSPRecord).filter_by(record_ref="MSP-2024-4820").first()
    if msp2 and db.query(MSPEvent).filter_by(record_id=msp2.id).count() == 0:
        events2 = [
            MSPEvent(
                record_id=msp2.id,
                event_type="registered",
                date="2024-03-12",
                amount=None,
                quantity=None,
                description_en="Farmer registered on CG e-Uparjan portal.",
                description_hi="छत्तीसगढ़ ई-उपार्जन पोर्टल पर किसान पंजीयन दर्ज।",
                source="Chhattisgarh e-Uparjan Food Portal",
                data_origin="official",
            ),
            MSPEvent(
                record_id=msp2.id,
                event_type="produce_delivered",
                date="2024-03-25",
                amount=None,
                quantity=50.0,
                description_en="50.00 quintals of Paddy (Grade A) delivered at Durg Mandi Samiti.",
                description_hi="दुर्ग मंडी समिति में 50.00 क्विंटल धान (ग्रेड ए) की आवक दर्ज।",
                source="Mandi Entry Gate Pass",
                data_origin="procurement_record",
            ),
            MSPEvent(
                record_id=msp2.id,
                event_type="quality_checked",
                date="2024-03-25",
                amount=None,
                quantity=50.0,
                description_en="Quality certified: FAQ Grade A standard met.",
                description_hi="गुणवत्ता प्रमाणित: एफएक्यू ग्रेड ए मानक पूर्ण।",
                source="Mandi Quality Inspection Slip",
                data_origin="procurement_record",
            ),
            MSPEvent(
                record_id=msp2.id,
                event_type="weighed",
                date="2024-03-25",
                amount=None,
                quantity=50.0,
                description_en="Electronic weighbridge slip issued for 50.00 quintals.",
                description_hi="50.00 क्विंटल के लिए इलेक्ट्रॉनिक तौल पर्ची जारी।",
                source="Weighbridge Electronic Scale Slip",
                data_origin="procurement_record",
            ),
            MSPEvent(
                record_id=msp2.id,
                event_type="procurement_recorded",
                date="2024-03-26",
                amount=115000.0,
                quantity=50.0,
                description_en="Procurement recorded at ₹2,300/qtl. Total: ₹1,15,000.",
                description_hi="₹2,300/क्विंटल पर खरीद दर्ज। कुल राशि: ₹1,15,000।",
                source="Department of Food & Civil Supplies, CG",
                data_origin="official",
            ),
            MSPEvent(
                record_id=msp2.id,
                event_type="payment_credited",
                date="2024-04-14",
                amount=115000.0,
                quantity=None,
                description_en="Full payment of ₹1,15,000 credited to bank account via DBT.",
                description_hi="डीबीटी के माध्यम से बैंक खाते में ₹1,15,000 का पूर्ण भुगतान अंतरित।",
                source="Bank DBT Credit Scroll",
                data_origin="bank_document",
            ),
        ]
        db.add_all(events2)

    db.commit()

def get_all_seed_offices():
    return [
        Office(
            office_code="OFF-CG-DUR-01",
            name="Common Service Centre (CSC) Digital Seva Kendra",
            name_hi="कॉमन सर्विस सेंटर (सीएससी) डिजिटल सेवा केंद्र",
            office_type="CSC",
            category_label="Common Service Centre",
            address="Gram Panchayat Bhawan, Main Chowk, Patan, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491111",
            phone="011-49754975",
            email="csc.patan@digitalindia.gov.in",
            lat=21.0371,
            lon=81.5348,
            opening_hours="Mon-Sun: 9:00 AM - 7:00 PM",
            services_offered=["PM-KISAN e-KYC", "Khasra B-1 Printing", "PMFBY Enrollment", "Aadhaar Seeding", "Banking Correspondent"],
        ),
        Office(
            office_code="OFF-CG-DUR-02",
            name="State Bank of India (SBI) - Patan Branch (KCC Nodal)",
            name_hi="भारतीय स्टेट बैंक (एसबीआई) - पाटन शाखा (केसीसी नोडल)",
            office_type="Bank",
            category_label="KCC / Agriculture Bank Branch",
            address="Main Road, Opposite Tehsil Office, Patan, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491111",
            phone="1800-11-2211",
            email="sbi.01423@sbi.co.in",
            lat=21.0362,
            lon=81.5375,
            opening_hours="Mon-Fri: 10:00 AM - 4:00 PM, Alt Sat",
            services_offered=["Kisan Credit Card (KCC)", "Agri Term Loan", "Tractor Finance", "Subsidized Interest Subvention"],
        ),
        Office(
            office_code="OFF-CG-DUR-03",
            name="District Soil Testing Laboratory",
            name_hi="जिला मृदा परीक्षण प्रयोगशाला",
            office_type="Soil Lab",
            category_label="Soil Testing Laboratory",
            address="Block Agriculture Office Campus, Near Tehsil, Patan, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491111",
            phone="07826-273515",
            email="soillab.patan@cg.gov.in",
            lat=21.0385,
            lon=81.5390,
            opening_hours="Mon-Sat: 10:30 AM - 5:00 PM",
            services_offered=["Free Soil Health Card Analysis", "NPK & pH Testing", "Micronutrient Profiling", "Fertilizer Dosage Recommendation"],
        ),
        Office(
            office_code="OFF-CG-DUR-04",
            name="Patan Krishi Upaj Mandi Samiti (APMC)",
            name_hi="पाटन कृषि उपज मंडी समिति (एपीएमसी)",
            office_type="APMC",
            category_label="Mandi Samiti / APMC",
            address="Mandi Road, Near Bus Stand, Patan, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491111",
            phone="07826-273210",
            email="mandi.patan@cg.gov.in",
            lat=21.0350,
            lon=81.5360,
            opening_hours="Mon-Sat: 8:00 AM - 6:00 PM",
            services_offered=["MSP Paddy Procurement", "Electronic Weighbridge", "e-NAM Digital Auction", "Direct Payment Verification"],
        ),
        Office(
            office_code="OFF-CG-DUR-05",
            name="Krishi Vigyan Kendra (KVK), Anjora",
            name_hi="कृषि विज्ञान केंद्र (केवीके), अंजोरा",
            office_type="KVK",
            category_label="Krishi Vigyan Kendra",
            address="IGKV Research Campus, Anjora, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491001",
            phone="0788-2623344",
            email="kvk.durg@igkv.ac.in",
            lat=21.1610,
            lon=81.2580,
            opening_hours="Mon-Sat: 10:00 AM - 5:00 PM",
            services_offered=["Crop Advisory & Pest Diagnosis", "Certified Foundation Seeds", "Organic Farming Demonstration", "Weather-smart Agriculture Training"],
        ),
        Office(
            office_code="OFF-CG-DUR-06",
            name="Deputy Director of Agriculture (DDA) Office",
            name_hi="उप संचालक कृषि कार्यालय, दुर्ग",
            office_type="DDA",
            category_label="District Agriculture Office",
            address="Collectorate Compound, G.E. Road, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491001",
            phone="0788-2322521",
            email="dda-agri.durg@cg.nic.in",
            lat=21.1904,
            lon=81.2849,
            opening_hours="Mon-Fri: 10:00 AM - 5:30 PM",
            services_offered=["State Scheme Subsidies (Rajiv Gandhi / Krishak Unnati)", "Fertilizer Retail Licensing", "PM-KISAN Grievance Cell", "Crop Loss Assessment"],
        ),
        Office(
            office_code="OFF-CG-RPR-01",
            name="Raipur Krishi Vigyan Kendra & Research Centre",
            name_hi="रायपुर कृषि विज्ञान केंद्र एवं अनुसंधान केंद्र",
            office_type="KVK",
            category_label="Krishi Vigyan Kendra",
            address="Indira Gandhi Krishi Vishwavidyalaya Campus, Krishak Nagar, Raipur, Chhattisgarh",
            district="Raipur",
            state="Chhattisgarh",
            pin_code="492012",
            phone="0771-2442537",
            email="kvk.raipur@igkv.ac.in",
            lat=21.2335,
            lon=81.7065,
            opening_hours="Mon-Sat: 10:00 AM - 5:00 PM",
            services_offered=["Advanced Soil & Water Testing", "Tissue Culture Seedlings", "Agricultural Drone Demonstration", "Farm Mechanization Workshops"],
        ),
        Office(
            office_code="OFF-CG-DUR-07",
            name="Durg Krishi Upaj Mandi Samiti (APMC)",
            name_hi="दुर्ग कृषि उपज मंडी समिति (एपीएमसी)",
            office_type="APMC",
            category_label="Mandi Samiti / APMC",
            address="Mandi Parisar, Dhamdha Road, Durg, Chhattisgarh",
            district="Durg",
            state="Chhattisgarh",
            pin_code="491001",
            phone="0788-2210892",
            email="mandidurg@cg.gov.in",
            lat=21.2050,
            lon=81.2720,
            opening_hours="Mon-Sat: 8:00 AM - 6:00 PM",
            services_offered=["Multi-Crop Mandi Auction", "Storage Godowns", "Moisture Quality Testing", "Kisan Vishram Griha"],
        ),
    ]

def get_all_seed_rules():
    return [
        RuleSource(
            rule_code="CACP-MSP-KHARIF-PADDY-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Paddy",
            season="Kharif 2024-25",
            description_en="Statutory Minimum Support Price for Paddy (Common) for Kharif Marketing Season 2024-25 at ₹2,300 per quintal.",
            description_hi="खरीफ विपणन सत्र 2024-25 के लिए धान (सामान्य) का वैधानिक न्यूनतम समर्थन मूल्य ₹2,300 प्रति क्विंटल।",
            formula_or_value="₹2,300 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Kharif Crops: The Marketing Season 2024-25",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-10-01",
            effective_to="2025-09-30",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="CACP-MSP-KHARIF-PADDY-A-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Paddy (Grade A)",
            season="Kharif 2024-25",
            description_en="Statutory Minimum Support Price for Paddy (Grade A) for Kharif Marketing Season 2024-25 at ₹2,320 per quintal.",
            description_hi="खरीफ विपणन सत्र 2024-25 के लिए धान (ग्रेड ए) का वैधानिक न्यूनतम समर्थन मूल्य ₹2,320 प्रति क्विंटल।",
            formula_or_value="₹2,320 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Kharif Crops: The Marketing Season 2024-25 (Grade A)",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-10-01",
            effective_to="2025-09-30",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="CACP-MSP-RABI-WHEAT-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Wheat",
            season="Rabi 2024-25",
            description_en="Statutory Minimum Support Price for Wheat for Rabi Marketing Season 2024-25 at ₹2,275 per quintal.",
            description_hi="रबी विपणन सत्र 2024-25 के लिए गेहूं का वैधानिक न्यूनतम समर्थन मूल्य ₹2,275 प्रति क्विंटल।",
            formula_or_value="₹2,275 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Rabi Crops: The Marketing Season 2024-25",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-04-01",
            effective_to="2025-03-31",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="CACP-MSP-KHARIF-SOYBEAN-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Soybean",
            season="Kharif 2024-25",
            description_en="Statutory Minimum Support Price for Soybean (Yellow) for Kharif Marketing Season 2024-25 at ₹4,600 per quintal.",
            description_hi="खरीफ विपणन सत्र 2024-25 के लिए सोयाबीन (पीला) का वैधानिक न्यूनतम समर्थन मूल्य ₹4,600 प्रति क्विंटल।",
            formula_or_value="₹4,600 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Kharif Crops: The Marketing Season 2024-25 (Oilseeds)",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-10-01",
            effective_to="2025-09-30",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="CACP-MSP-KHARIF-MAIZE-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Maize",
            season="Kharif 2024-25",
            description_en="Statutory Minimum Support Price for Maize for Kharif Marketing Season 2024-25 at ₹2,090 per quintal.",
            description_hi="खरीफ विपणन सत्र 2024-25 के लिए मक्का का वैधानिक न्यूनतम समर्थन मूल्य ₹2,090 प्रति क्विंटल।",
            formula_or_value="₹2,090 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Kharif Crops: The Marketing Season 2024-25 (Coarse Cereals)",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-10-01",
            effective_to="2025-09-30",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="CACP-MSP-RABI-CHANA-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Chana",
            season="Rabi 2024-25",
            description_en="Statutory Minimum Support Price for Chana (Gram) for Rabi Marketing Season 2024-25 at ₹5,440 per quintal.",
            description_hi="रबी विपणन सत्र 2024-25 के लिए चना (ग्राम) का वैधानिक न्यूनतम समर्थन मूल्य ₹5,440 प्रति क्विंटल।",
            formula_or_value="₹5,440 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Rabi Crops: The Marketing Season 2024-25 (Pulses)",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-04-01",
            effective_to="2025-03-31",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="CACP-MSP-RABI-MUSTARD-2024",
            scheme_name="Minimum Support Price (MSP)",
            rule_type="msp",
            crop="Mustard",
            season="Rabi 2024-25",
            description_en="Statutory Minimum Support Price for Rapeseed & Mustard for Rabi Marketing Season 2024-25 at ₹5,650 per quintal.",
            description_hi="रबी विपणन सत्र 2024-25 के लिए सरसों/तोरिया का वैधानिक न्यूनतम समर्थन मूल्य ₹5,650 प्रति क्विंटल।",
            formula_or_value="₹5,650 / quintal",
            source_name="Commission for Agricultural Costs and Prices (CACP) / DA&FW, GoI",
            source_document="Price Policy for Rabi Crops: The Marketing Season 2024-25 (Rapeseed & Mustard)",
            source_url="https://cacp.dacnet.nic.in",
            effective_from="2024-04-01",
            effective_to="2025-03-31",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="RBI-FIDD-KCC-2019",
            scheme_name="Kisan Credit Card (KCC) Scheme",
            rule_type="loan_disbursement",
            crop=None,
            season=None,
            description_en="RBI Master Circular governing credit limits, revolving cash credit facility, and mandatory scale of finance for KCC.",
            description_hi="आरबीआई मास्टर परिपत्र: केसीसी ऋण सीमा, आवर्ती नकद साख सुविधा और वित्त मापमान के नियम।",
            formula_or_value="Scale of Finance + 10% post-harvest + 20% maintenance",
            source_name="Reserve Bank of India (RBI)",
            source_document="Master Circular – Kisan Credit Card (KCC) Scheme (FIDD.CO.FSD.BC.No.12/05.05.010/2018-19)",
            source_url="https://www.rbi.org.in",
            effective_from="2019-02-04",
            effective_to=None,
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="MOA-MISS-PRI-2024",
            scheme_name="Modified Interest Subvention Scheme (MISS)",
            rule_type="interest_subvention",
            crop=None,
            season=None,
            description_en="Operational Guidelines for Modified Interest Subvention Scheme: 7.0% p.a. standard benchmark lending rate; 3.0% Prompt Repayment Incentive (effective 4.0% p.a.) up to ₹3 Lakh.",
            description_hi="संशोधित ब्याज अनुदान योजना परिचालन दिशानिर्देश: 7% मानक ब्याज दर एवं 3% शीघ्र पुनर्भुगतान प्रोत्साहन (प्रभावी 4%) ₹3 लाख तक।",
            formula_or_value="Standard 7.0% p.a. - 3.0% PRI = Effective 4.0% p.a. up to ₹3,00,000",
            source_name="Ministry of Agriculture & Farmers Welfare, GoI / RBI",
            source_document="Operational Guidelines for Modified Interest Subvention Scheme (MISS) for Short-Term Agri Loans",
            source_url="https://agriwelfare.gov.in",
            effective_from="2024-04-01",
            effective_to="2025-03-31",
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="RBI-FEE-WAIVER-2019",
            scheme_name="Agricultural Loan Service Charges Waiver",
            rule_type="processing_fee",
            crop=None,
            season=None,
            description_en="Mandatory statutory waiver of processing, documentation, inspection, and ledger folio charges for crop loans up to ₹3 Lakh.",
            description_hi="₹3 लाख तक के फसल ऋणों पर प्रोसेसिंग, दस्तावेज़ीकरण, निरीक्षण और लेज़र फोलियो शुल्क की वैधानिक पूर्ण छूट।",
            formula_or_value="₹0 charges on crop loans up to ₹3,00,000",
            source_name="Reserve Bank of India (RBI)",
            source_document="Waiver of Processing, Documentation, Inspection and Ledger Folio Charges for KCC loans up to ₹3 Lakh (FIDD.CO.FSD.BC.No.13/05.05.010/2018-19)",
            source_url="https://www.rbi.org.in",
            effective_from="2019-02-07",
            effective_to=None,
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="PMFBY-REV-GUIDELINES-2020",
            scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            rule_type="insurance_claim",
            crop=None,
            season=None,
            description_en="PMFBY statutory threshold yield assessment, localized calamity claim settlement, and post-harvest loss indemnity rules.",
            description_hi="पीएमएफबीवाई वैधानिक थ्रेशोल्ड उपज आकलन, स्थानीयकृत आपदा दावा निपटान एवं कटाई उपरांत क्षतिपूर्ति नियम।",
            formula_or_value="Indemnity = [(Threshold Yield - Actual Yield) / Threshold Yield] * Sum Insured",
            source_name="Ministry of Agriculture & Farmers Welfare, Government of India",
            source_document="PMFBY Revised Operational Guidelines 2020",
            source_url="https://pmfby.gov.in",
            effective_from="2020-04-01",
            effective_to=None,
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="PMFBY-STATUTORY-PREMIUM-KHARIF",
            scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            rule_type="insurance_claim",
            crop=None,
            season="Kharif",
            description_en="Statutory farmer share of premium capped at 2.0% of Sum Insured for all Kharif food and oilseed crops.",
            description_hi="सभी खरीफ खाद्यान्न व तिलहन फसलों हेतु किसान प्रीमियम शेयर बीमित राशि के अधिकतम 2.0% तक सीमित।",
            formula_or_value="Farmer Premium Share = min(Actuarial Premium, 2.0% of Sum Insured)",
            source_name="Ministry of Agriculture & Farmers Welfare, Government of India",
            source_document="PMFBY Revised Operational Guidelines 2020 (Section 7.1)",
            source_url="https://pmfby.gov.in",
            effective_from="2020-04-01",
            effective_to=None,
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="PMFBY-INTIMATION-72H",
            scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            rule_type="insurance_claim",
            crop=None,
            season=None,
            description_en="Mandatory 72-hour reporting window for localized calamities (hailstorm, inundation, landslide) via Crop Insurance App or Kisan Call Centre 14447.",
            description_hi="स्थानीयकृत आपदाओं की सूचना 72 घंटे के भीतर किसान ऐप या 14447 पर देना अनिवार्य।",
            formula_or_value="Loss intimation <= 72 hours from calamity onset",
            source_name="Ministry of Agriculture & Farmers Welfare, Government of India",
            source_document="PMFBY Revised Operational Guidelines 2020 (Section 11.2)",
            source_url="https://pmfby.gov.in",
            effective_from="2020-04-01",
            effective_to=None,
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
        RuleSource(
            rule_code="PMFBY-DISTRICT-INDEMNITY-LEVEL",
            scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            rule_type="insurance_claim",
            crop=None,
            season=None,
            description_en="Statutory minimum district indemnity level set at 70%, 80%, or 90% depending on notified crop risk classification.",
            description_hi="फसल जोखिम वर्गीकरण के आधार पर वैधानिक जिला क्षतिपूर्ति स्तर 70%, 80% या 90% निर्धारित।",
            formula_or_value="Indemnity Level = 80% (Notified Moderate Risk Classification)",
            source_name="Ministry of Agriculture & Farmers Welfare, Government of India",
            source_document="PMFBY Revised Operational Guidelines 2020 (Section 5)",
            source_url="https://pmfby.gov.in",
            effective_from="2020-04-01",
            effective_to=None,
            last_verified_on="2025-04-10",
            status="verified",
            data_origin="official",
        ),
    ]

def enrich_farmer_profile_lands_and_banks(db, farmer):
    if not farmer:
        return
    # Update farmer identity fields if missing
    if not farmer.aadhaar_last4:
        farmer.aadhaar_last4 = "8921"
    if not farmer.pan_masked:
        farmer.pan_masked = "ABCDE****F"
    farmer.aadhaar_status = "verified"
    farmer.pan_status = "self_declared"
    if not farmer.preferred_language:
        farmer.preferred_language = "hi"
    db.commit()

    # Lands
    if db.query(LandParcel).filter_by(farmer_id=farmer.id).count() == 0:
        land1 = LandParcel(
            parcel_ref="PRCL-PATAN-01",
            farmer_id=farmer.id,
            label="North Field (Patan Badi)",
            khasra_numbers=["142/1", "142/2"],
            area=2.0,
            area_unit="acres",
            village="Patan",
            tehsil="Patan",
            district="Durg",
            state="Chhattisgarh",
            ownership_type="owned",
            irrigation_type="canal",
            soil_type="Black Clay (Kanhar)",
            linked_doc_uuids=["DOC-LAND-01"],
        )
        land2 = LandParcel(
            parcel_ref="PRCL-PATAN-02",
            farmer_id=farmer.id,
            label="South Leased Parcel",
            khasra_numbers=["188/3"],
            area=1.0,
            area_unit="acres",
            village="Patan",
            tehsil="Patan",
            district="Durg",
            state="Chhattisgarh",
            ownership_type="tenant-rented",
            landlord_name="Thakur Baldev Singh",
            lease_start_date="2024-06-01",
            lease_end_date="2025-05-31",
            lease_rent_amount=18000.0,
            irrigation_type="borewell",
            soil_type="Sandy Loam (Dorsa)",
            linked_doc_uuids=["DOC-LEASE-01"],
        )
        db.add_all([land1, land2])
        db.commit()
        db.refresh(land1)
        db.refresh(land2)

        # Crops
        crop1 = CropEntry(
            crop_entry_ref="CRP-2024-01",
            land_parcel_id=land1.id,
            crop="Paddy",
            variety="Swarna (MTU 7029)",
            season="kharif",
            year="2024",
            sown_area=2.0,
            sowing_date="2024-06-25",
            expected_harvest_date="2024-11-20",
            status="Harvested",
        )
        crop2 = CropEntry(
            crop_entry_ref="CRP-2024-02",
            land_parcel_id=land2.id,
            crop="Wheat",
            variety="Sharbati (GW 322)",
            season="rabi",
            year="2024",
            sown_area=1.0,
            sowing_date="2024-11-28",
            expected_harvest_date="2025-03-25",
            status="Growing",
        )
        db.add_all([crop1, crop2])
        db.commit()

    # Banks
    if db.query(BankAccount).filter_by(farmer_id=farmer.id).count() == 0:
        acc1 = BankAccount(
            account_ref="ACC-SBI-01",
            farmer_id=farmer.id,
            bank_name="State Bank of India",
            branch="Patan Branch",
            ifsc="SBIN0001234",
            account_last4="1234",
            account_type="KCC",
            is_primary=True,
            verification_status="verified",
        )
        acc2 = BankAccount(
            account_ref="ACC-CRGB-02",
            farmer_id=farmer.id,
            bank_name="Chhattisgarh Rajya Gramin Bank",
            branch="Durg Central",
            ifsc="CRGB0005678",
            account_last4="8821",
            account_type="savings",
            is_primary=False,
            verification_status="self-declared",
        )
        db.add_all([acc1, acc2])
        db.commit()

    # Loan application
    if db.query(LoanApplication).filter_by(farmer_id=farmer.id).count() == 0:
        first_land = db.query(LandParcel).filter_by(farmer_id=farmer.id).first()
        first_bank = db.query(BankAccount).filter_by(farmer_id=farmer.id).first()
        app1 = LoanApplication(
            application_ref="APP-LN-2025-01",
            farmer_id=farmer.id,
            product_code="KCC_CROP_LOAN",
            requested_amount=120000.0,
            land_parcel_id=first_land.id if first_land else None,
            bank_account_id=first_bank.id if first_bank else None,
            status="Not sanctioned",
            status_date="2025-04-12",
            applied_date="2025-04-01",
            reason_codes=["MISSING_MANDATORY_DOCS", "RENTED_LAND_LEASE_EXPIRED"],
            reasons=[
                "Mandatory lease agreement document is missing or expired for rented parcel.",
                "Updated Khasra-Khatauni B-1 record missing for current agricultural year."
            ],
            missing_documents=[
                "Land Record (Khasra / B-1)",
                "Water Body Title / Lease Agreement"
            ],
            bank_notes="Application held at Patan branch pending verification of tenant lease deed.",
            events=[
                {"date": "2025-04-01", "status": "Applied", "note": "KCC application submitted online"},
                {"date": "2025-04-05", "status": "Under review", "note": "Branch initial desk appraisal"},
                {"date": "2025-04-12", "status": "Not sanctioned", "note": "Tenant lease deed documentation deficient"}
            ]
        )
        db.add(app1)
        db.commit()


def ensure_demo_users_auth(db):
    """Ensure seeded demo users have Argon2id hashed passwords, E.164 mobile, bank_id, and demo flags."""
    now_utc = datetime.datetime.utcnow()

    # 1. Demo Farmer (ramesh)
    ramesh_user = db.query(User).filter(User.username == "ramesh").first()
    if ramesh_user:
        changed = False
        if not ramesh_user.hashed_password.startswith("$argon2"):
            ramesh_user.hashed_password = hash_password(settings.DEMO_FARMER_PASSWORD)
            changed = True
        if not ramesh_user.full_name:
            ramesh_user.full_name = "Ramesh Kumar"
            changed = True
        if not ramesh_user.mobile:
            ramesh_user.mobile = "+919876543210"
            changed = True
        if not ramesh_user.is_demo:
            ramesh_user.is_demo = True
            changed = True
        if not ramesh_user.mobile_verified_at:
            ramesh_user.mobile_verified_at = now_utc
            changed = True
        if changed:
            db.commit()

    # 2. Demo Bank Officer (migrate legacy admin_sbi -> officer_sbi)
    officer_user = db.query(User).filter(User.username.in_(["officer_sbi", "admin_sbi"])).first()
    if officer_user:
        changed = False
        if officer_user.username == "admin_sbi":
            officer_user.username = "officer_sbi"
            changed = True
        if officer_user.role != "bank_officer":
            officer_user.role = "bank_officer"
            changed = True
        if not officer_user.bank_id:
            officer_user.bank_id = "State Bank of India"
            changed = True
        if not officer_user.full_name:
            officer_user.full_name = "Vikas Sharma (SBI Durg)"
            changed = True
        if not officer_user.hashed_password.startswith("$argon2"):
            officer_user.hashed_password = hash_password(settings.DEMO_OFFICER_PASSWORD)
            changed = True
        if not officer_user.is_demo:
            officer_user.is_demo = True
            changed = True
        if not officer_user.email_verified_at:
            officer_user.email_verified_at = now_utc
            changed = True
        if changed:
            db.commit()
    else:
        db.add(User(
            username="officer_sbi",
            full_name="Vikas Sharma (SBI Durg)",
            mobile="+919123456789",
            email="officer.durg@sbi.co.in",
            hashed_password=hash_password(settings.DEMO_OFFICER_PASSWORD),
            role="bank_officer",
            bank_id="State Bank of India",
            preferred_language="en",
            is_active=True,
            is_demo=True,
            email_verified_at=now_utc,
        ))
        db.commit()

    # 3. Demo System Admin (admin_kv)
    admin_user = db.query(User).filter(User.username == "admin_kv").first()
    if not admin_user:
        db.add(User(
            username="admin_kv",
            full_name="KisanVerify System Admin",
            email="admin@kisanverify.local",
            hashed_password=hash_password(settings.DEMO_ADMIN_PASSWORD),
            role="admin",
            preferred_language="en",
            is_active=True,
            is_demo=True,
            email_verified_at=now_utc,
        ))
        db.commit()
    elif not admin_user.hashed_password.startswith("$argon2"):
        admin_user.hashed_password = hash_password(settings.DEMO_ADMIN_PASSWORD)
        admin_user.is_demo = True
        admin_user.email_verified_at = admin_user.email_verified_at or now_utc
        db.commit()

def seed_database():
    print("Creating all database tables...")
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_columns()

    db = SessionLocal()
    try:
        # Check if already seeded
        farmer_exists = db.query(Farmer).filter_by(farmer_id="FV12345").first()
        if farmer_exists:
            # Check if schemes need enrichment
            if not db.query(Scheme).filter_by(scheme_code="SOIL-CARD").first():
                print("Enriching schemes with Central/State entries...")
                seed_schemes_list(db)
            if db.query(Office).count() == 0:
                print("Seeding offices...")
                db.add_all(get_all_seed_offices())
                db.commit()
            # Upsert all reference rules
            for r in get_all_seed_rules():
                existing = db.query(RuleSource).filter_by(rule_code=r.rule_code).first()
                if not existing:
                    db.add(r)
            db.commit()
            if db.query(LoanProduct).count() == 0:
                print("Seeding loan products...")
                db.add_all(get_all_seed_loan_products())
                db.commit()
            if db.query(AdjustmentRule).count() == 0:
                print("Seeding adjustment rules...")
                db.add_all(get_all_seed_adjustment_rules())
                db.commit()
            enrich_farmer_loans(db, farmer_exists)
            seed_demo_msp_events(db)
            enrich_farmer_profile_lands_and_banks(db, farmer_exists)
            ensure_demo_users_auth(db)
            print("Database already seeded with demo data.")
            return

        print("Seeding synthetic demo data for KisanVerify...")

        # 1. Users
        now_utc = datetime.datetime.utcnow()
        users = [
            User(
                username="ramesh",
                full_name="Ramesh Kumar",
                mobile="+919876543210",
                email="ramesh.kumar@example.com",
                hashed_password=hash_password(settings.DEMO_FARMER_PASSWORD),
                role="farmer",
                preferred_language="hi",
                is_active=True,
                is_demo=True,
                mobile_verified_at=now_utc,
                email_verified_at=now_utc,
                farmer_ref="FV12345",
            ),
            User(
                username="officer_sbi",
                full_name="Vikas Sharma (SBI Durg)",
                mobile="+919123456789",
                email="officer.durg@sbi.co.in",
                hashed_password=hash_password(settings.DEMO_OFFICER_PASSWORD),
                role="bank_officer",
                bank_id="State Bank of India",
                preferred_language="en",
                is_active=True,
                is_demo=True,
                email_verified_at=now_utc,
                farmer_ref=None,
            ),
            User(
                username="admin_kv",
                full_name="KisanVerify System Admin",
                email="admin@kisanverify.local",
                hashed_password=hash_password(settings.DEMO_ADMIN_PASSWORD),
                role="admin",
                preferred_language="en",
                is_active=True,
                is_demo=True,
                email_verified_at=now_utc,
                farmer_ref=None,
            ),
        ]
        db.add_all(users)
        db.flush()

        # 2. Farmers
        ramesh = Farmer(
            farmer_id="FV12345",
            name="Ramesh Kumar",
            name_hi="रमेश कुमार",
            phone="+91 98765 43210",
            preferred_language="hi",
            village="Patan",
            district="Durg",
            state="Chhattisgarh",
            land_area_acres=3.0,
            crop="Paddy",
            category="Small Farmer",
            bank_name="State Bank of India",
            account_number_masked="SBIN*******1234",
            kcc_active=True,
            aadhaar_last4="8921",
            pan_masked="ABCDE****F",
            aadhaar_status="verified",
            pan_status="self_declared",
        )
        sita = Farmer(
            farmer_id="FV67890",
            name="Sita Devi",
            name_hi="सीता देवी",
            phone="+91 98111 22233",
            preferred_language="hi",
            village="Gunderdehi",
            district="Durg",
            state="Chhattisgarh",
            land_area_acres=2.5,
            crop="Paddy",
            category="Small Farmer",
            bank_name="Chhattisgarh Rajya Gramin Bank",
            account_number_masked="CRGB*******5678",
            kcc_active=True,
            aadhaar_last4="4412",
            pan_masked="ABCDE****M",
            aadhaar_status="verified",
            pan_status="self_declared",
        )
        mohan = Farmer(
            farmer_id="FV54321",
            name="Mohan Lal",
            name_hi="मोहन लाल",
            phone="+91 97222 33344",
            preferred_language="hi",
            village="Bhilai Rural",
            district="Durg",
            state="Chhattisgarh",
            land_area_acres=4.0,
            crop="Wheat",
            category="Small Farmer",
            bank_name="Bank of Baroda",
            account_number_masked="BARB*******9012",
            kcc_active=False,
            aadhaar_last4="7731",
            pan_masked="BARBP****K",
            aadhaar_status="self_declared",
            pan_status="not_verified",
        )
        sunita = Farmer(
            farmer_id="FV99887",
            name="Sunita Bai",
            name_hi="सुनीता बाई",
            phone="+91 96333 44455",
            preferred_language="hi",
            village="Kurud",
            district="Dhamtari",
            state="Chhattisgarh",
            land_area_acres=2.0,
            crop="Paddy",
            category="Marginal Farmer",
            bank_name="State Bank of India",
            account_number_masked="SBIN*******4433",
            kcc_active=True,
            aadhaar_last4="9914",
            pan_masked="SBINP****T",
            aadhaar_status="verified",
            pan_status="self_declared",
        )

        db.add_all([ramesh, sita, mohan, sunita])
        db.flush()

        # 2a. Land Parcels for Ramesh Kumar
        land1 = LandParcel(
            parcel_ref="PRCL-PATAN-01",
            farmer_id=ramesh.id,
            label="North Field (Patan Badi)",
            khasra_numbers=["142/1", "142/2"],
            area=2.0,
            area_unit="acres",
            village="Patan",
            tehsil="Patan",
            district="Durg",
            state="Chhattisgarh",
            ownership_type="owned",
            irrigation_type="canal",
            soil_type="Black Clay (Kanhar)",
            linked_doc_uuids=["DOC-LAND-01"],
        )
        land2 = LandParcel(
            parcel_ref="PRCL-PATAN-02",
            farmer_id=ramesh.id,
            label="South Leased Parcel",
            khasra_numbers=["188/3"],
            area=1.0,
            area_unit="acres",
            village="Patan",
            tehsil="Patan",
            district="Durg",
            state="Chhattisgarh",
            ownership_type="tenant-rented",
            landlord_name="Thakur Baldev Singh",
            lease_start_date="2024-06-01",
            lease_end_date="2025-05-31",
            lease_rent_amount=18000.0,
            irrigation_type="borewell",
            soil_type="Sandy Loam (Dorsa)",
            linked_doc_uuids=["DOC-LEASE-01"],
        )
        db.add_all([land1, land2])
        db.flush()

        # 2b. Crops for Land Parcels
        crop1 = CropEntry(
            crop_entry_ref="CRP-2024-01",
            land_parcel_id=land1.id,
            crop="Paddy",
            variety="Swarna (MTU 7029)",
            season="kharif",
            year="2024",
            sown_area=2.0,
            sowing_date="2024-06-25",
            expected_harvest_date="2024-11-20",
            status="Harvested",
        )
        crop2 = CropEntry(
            crop_entry_ref="CRP-2024-02",
            land_parcel_id=land2.id,
            crop="Wheat",
            variety="Sharbati (GW 322)",
            season="rabi",
            year="2024",
            sown_area=1.0,
            sowing_date="2024-11-28",
            expected_harvest_date="2025-03-25",
            status="Growing",
        )
        db.add_all([crop1, crop2])

        # 2c. Bank Accounts for Ramesh Kumar
        acc1 = BankAccount(
            account_ref="ACC-SBI-01",
            farmer_id=ramesh.id,
            bank_name="State Bank of India",
            branch="Patan Branch",
            ifsc="SBIN0001234",
            account_last4="1234",
            account_type="KCC",
            is_primary=True,
            verification_status="verified",
        )
        acc2 = BankAccount(
            account_ref="ACC-CRGB-02",
            farmer_id=ramesh.id,
            bank_name="Chhattisgarh Rajya Gramin Bank",
            branch="Durg Central",
            ifsc="CRGB0005678",
            account_last4="8821",
            account_type="savings",
            is_primary=False,
            verification_status="self-declared",
        )
        db.add_all([acc1, acc2])
        db.flush()

        # 2d. Seed Loan Application (Not Sanctioned for Demo)
        app1 = LoanApplication(
            application_ref="APP-LN-2025-01",
            farmer_id=ramesh.id,
            product_code="KCC_CROP_LOAN",
            requested_amount=120000.0,
            land_parcel_id=land2.id,
            bank_account_id=acc1.id,
            status="Not sanctioned",
            status_date="2025-04-12",
            applied_date="2025-04-01",
            reason_codes=["MISSING_MANDATORY_DOCS", "RENTED_LAND_LEASE_EXPIRED"],
            reasons=[
                "Mandatory lease agreement document is missing or expired for rented parcel.",
                "Updated Khasra-Khatauni B-1 record missing for current agricultural year."
            ],
            missing_documents=[
                "Land Record (Khasra / B-1)",
                "Water Body Title / Lease Agreement"
            ],
            bank_notes="Application held at Patan branch pending verification of tenant lease deed.",
            events=[
                {"date": "2025-04-01", "status": "Applied", "note": "KCC application submitted online"},
                {"date": "2025-04-05", "status": "Under review", "note": "Branch initial desk appraisal"},
                {"date": "2025-04-12", "status": "Not sanctioned", "note": "Tenant lease deed documentation deficient"}
            ]
        )
        db.add(app1)
        db.flush()

        # 3. Loans (Blueprint: Approved 80,000, Disbursed 70,000, Difference 10,000)
        loan1 = Loan(
            loan_ref="LN-2024-8812",
            farmer_id=ramesh.id,
            bank_name="State Bank of India",
            loan_type="Crop Loan (KCC)",
            approved_amount=80000.0,
            disbursed_amount=70000.0,
            interest_rate=7.5,
            deductions=5000.0,
            repayments=0.0,
            difference=10000.0,
            status="Needs Review",
            verification_status="Needs Review",
            reason_codes=["DISBURSEMENT_MISMATCH", "PROCESSING_FEE_FLAG"],
            reasons=[
                "Approved amount (₹80,000) exceeds disbursed amount (₹70,000) by ₹10,000 difference.",
                "Deductions include ₹5,000 unitemized processing or administrative fee (RBI mandates ₹0 fee up to ₹3 Lakh).",
                "Crop insurance (PMFBY) premium auto-deduction requires verification against policy certificate.",
            ],
            loan_date="12-03-2024",
            last_verified_at="12 Apr 2025",
            sanction_doc_name="Loan_Sanction_Letter_SBI.pdf",
            land_parcel_id=land1.id,
            bank_account_id=acc1.id,
        )
        loan_ver = Loan(
            loan_ref="LN-2023-4102",
            farmer_id=ramesh.id,
            bank_name="State Bank of India",
            loan_type="KCC Short-term",
            approved_amount=50000.0,
            disbursed_amount=50000.0,
            interest_rate=7.0,
            deductions=0.0,
            repayments=50000.0,
            difference=0.0,
            status="Verified",
            verification_status="Verified",
            reason_codes=[],
            reasons=["All figures match the approved sanction letter and statutory guidelines."],
            loan_date="10-06-2023",
            last_verified_at="15 Jan 2024",
            sanction_doc_name="KCC_Sanction_Letter_2023.pdf",
        )
        loan_not_ver = Loan(
            loan_ref="LN-2024-9943",
            farmer_id=ramesh.id,
            bank_name="Chhattisgarh Rajya Gramin Bank",
            loan_type="Agri Term Loan",
            approved_amount=120000.0,
            disbursed_amount=0.0,
            interest_rate=9.5,
            deductions=0.0,
            repayments=0.0,
            difference=120000.0,
            status="Not Verified",
            verification_status="Not Verified",
            reason_codes=["MISSING_SANCTION_DOC", "CHECK_NOT_RUN"],
            reasons=[
                "Missing sanction letter or document. Please upload your sanction letter to verify.",
                "Verification check has not been executed yet.",
            ],
            loan_date="20-03-2024",
            last_verified_at=None,
            sanction_doc_name=None,
        )
        loan2 = Loan(
            loan_ref="LN-2024-9104",
            farmer_id=sunita.id,
            bank_name="State Bank of India",
            loan_type="KCC Short-term",
            approved_amount=50000.0,
            disbursed_amount=50000.0,
            interest_rate=7.0,
            deductions=0.0,
            repayments=15000.0,
            difference=0.0,
            status="Verified",
            verification_status="Verified",
            reason_codes=[],
            reasons=["All figures match the approved sanction letter."],
            loan_date="18-05-2024",
            last_verified_at="18 May 2024",
        )
        db.add_all([loan1, loan_ver, loan_not_ver, loan2])

        # 4. MSP Records (Blueprint: 50 quintals * 2300 = 115000 expected, 105000 actual, diff 10000)
        msp1 = MSPRecord(
            record_ref="MSP-2024-4411",
            farmer_id=ramesh.id,
            crop="Paddy (Common)",
            quantity_quintals=50.0,
            msp_rate=2300.0,
            expected_payment=115000.0,
            actual_payment=105000.0,
            difference=10000.0,
            status="Needs Review",
            procurement_center="Patan Krishi Upaj Mandi",
            payment_date="05-04-2024",
            reasons=[
                "Grade deduction / moisture standard variation applied",
                "Partial disbursement by procurement agency",
                "Mandi cess or weighing handling charges withheld",
            ],
        )
        msp2 = MSPRecord(
            record_ref="MSP-2024-4820",
            farmer_id=sita.id,
            crop="Paddy (Grade A)",
            quantity_quintals=50.0,
            msp_rate=2300.0,
            expected_payment=115000.0,
            actual_payment=115000.0,
            difference=0.0,
            status="Verified",
            procurement_center="Durg Mandi Samiti",
            payment_date="14-04-2024",
            reasons=["Payment credited in full per MSP notification."],
        )
        db.add_all([msp1, msp2])

        # 5. Insurance Records
        ins1 = InsuranceRecord(
            insurance_ref="INS-2024-7711",
            farmer_id=ramesh.id,
            crop="Paddy",
            season="Kharif 2024",
            premium_paid=1400.0,
            claim_amount_expected=30000.0,
            amount_received=20000.0,
            difference=10000.0,
            claim_status="Under Review",
            filing_date="28-03-2024",
            reasons=[
                "Crop cutting experiment (CCE) threshold yield assessment ongoing",
                "First installment released; second tranche awaiting state subsidy release",
            ],
        )
        ins2 = InsuranceRecord(
            insurance_ref="INS-2024-8199",
            farmer_id=mohan.id,
            crop="Wheat",
            season="Rabi 2023-24",
            premium_paid=1200.0,
            claim_amount_expected=30000.0,
            amount_received=20000.0,
            difference=10000.0,
            claim_status="Needs Review",
            filing_date="15-02-2024",
            reasons=["Acreage mismatch between Patwari girdawari and insurance portal"],
        )
        db.add_all([ins1, ins2])

        # 6. Schemes (Central and State Schemes with verified government portals)
        seed_schemes_list(db)

        # 7. Grievances
        grievances = [
            Grievance(
                grievance_ref="GRV-2025-0891",
                farmer_id=ramesh.id,
                farmer_name=ramesh.name,
                issue_type="Loan Discrepancy",
                description="Approved loan amount was ₹80,000 under KCC, but bank disbursed ₹70,000 into my savings account. Please review the ₹10,000 difference.",
                status="In Progress",
                attachment_name="Loan_Sanction_SBI_Patan.pdf",
                resolution_notes="Case assigned to SBI Patan Branch Manager for review of processing fee & PMFBY deductions.",
            ),
            Grievance(
                grievance_ref="GRV-2025-0914",
                farmer_id=mohan.id,
                farmer_name=mohan.name,
                issue_type="MSP Payment Delay",
                description="Procurement receipt showed 50 quintals wheat at MSP ₹2,275, but total disbursement is delayed by over 25 days.",
                status="Open",
                attachment_name="Wheat_Mandi_Slip.pdf",
                resolution_notes="Forwarded to District Food & Civil Supplies Officer Durg.",
            ),
        ]
        db.add_all(grievances)

        # 8. Reports (Matching screenshot My Reports list)
        reports = [
            Report(
                report_ref="REP-LN-2025-01",
                farmer_id=ramesh.id,
                title="Loan Verification Report",
                title_hi="ऋण सत्यापन रिपोर्ट",
                report_type="Loan Verification",
                status="Needs Review",
                difference_amount=10000.0,
                summary="State Bank of India Loan LN-2024-8812 approved for ₹80,000 vs disbursed ₹70,000. Difference of ₹10,000 flagged for processing fee / insurance verification.",
                file_size="1.2 MB",
                report_date="12 Apr 2025",
            ),
            Report(
                report_ref="REP-MSP-2025-02",
                farmer_id=ramesh.id,
                title="MSP Payment Report",
                title_hi="एमएसपी भुगतान रिपोर्ट",
                report_type="MSP Payment",
                status="Verified",
                difference_amount=0.0,
                summary="Paddy procurement of 50 quintals at ₹2,300/qtl. Record matches expected payment of ₹1,15,000.",
                file_size="950 KB",
                report_date="05 Apr 2025",
            ),
            Report(
                report_ref="REP-INS-2025-03",
                farmer_id=ramesh.id,
                title="Insurance Claim Report",
                title_hi="फसल बीमा दावा रिपोर्ट",
                report_type="Insurance Claim",
                status="Under Review",
                difference_amount=10000.0,
                summary="PMFBY Claim INS-2024-7711 for Paddy Kharif. ₹20,000 released; ₹10,000 second tranche under administrative review.",
                file_size="1.4 MB",
                report_date="28 Mar 2025",
            ),
            Report(
                report_ref="REP-SCH-2025-04",
                farmer_id=ramesh.id,
                title="Scheme Eligibility Report",
                title_hi="योजना पात्रता रिपोर्ट",
                report_type="Scheme Eligibility",
                status="Verified",
                difference_amount=0.0,
                summary="Potentially eligible for PM-KISAN, PMFBY, KCC, and Chhattisgarh Input Subsidy Scheme based on 3.0-acre landholding in Durg.",
                file_size="800 KB",
                report_date="20 Mar 2025",
            ),
        ]
        db.add_all(reports)

        # 9. My Documents Vault (Ramesh Kumar - FV12345)
        storage = get_storage_backend()
        aadhaar_file = storage.save(DUMMY_PDF_BYTES, "pdf")
        khasra_file = storage.save(DUMMY_PDF_BYTES, "pdf")
        passbook_file = storage.save(DUMMY_PNG_BYTES, "png")
        insurance_file = storage.save(DUMMY_PDF_BYTES, "pdf")
        sanction_file = storage.save(DUMMY_PDF_BYTES, "pdf")

        import uuid
        documents = [
            Document(
                doc_uuid=str(uuid.uuid4()),
                farmer_id="FV12345",
                category="Identity",
                original_name="Aadhaar_Card_Ramesh.pdf",
                stored_filename=aadhaar_file,
                mime_type="application/pdf",
                size_bytes=len(DUMMY_PDF_BYTES),
                note="Aadhaar verified with bank for DBT transfers",
                masked_id="XXXX-XXXX-8921",
            ),
            Document(
                doc_uuid=str(uuid.uuid4()),
                farmer_id="FV12345",
                category="Land",
                original_name="Khasra_B1_Patan_142.pdf",
                stored_filename=khasra_file,
                mime_type="application/pdf",
                size_bytes=len(DUMMY_PDF_BYTES),
                note="3.0 Acres Land Record for Patan, Durg",
                masked_id="KH-142/1",
            ),
            Document(
                doc_uuid=str(uuid.uuid4()),
                farmer_id="FV12345",
                category="Bank",
                original_name="SBI_Passbook_FrontPage.png",
                stored_filename=passbook_file,
                mime_type="image/png",
                size_bytes=len(DUMMY_PNG_BYTES),
                note="SBI Patan Branch savings account",
                masked_id="SBIN*******1234",
            ),
            Document(
                doc_uuid=str(uuid.uuid4()),
                farmer_id="FV12345",
                category="Insurance",
                original_name="PMFBY_Policy_Certificate_2025.pdf",
                stored_filename=insurance_file,
                mime_type="application/pdf",
                size_bytes=len(DUMMY_PDF_BYTES),
                note="Kharif 2024-25 Paddy insurance policy certificate",
                expiry_date="31 Dec 2025",
                masked_id="CI20251234",
            ),
            Document(
                doc_uuid=str(uuid.uuid4()),
                farmer_id="FV12345",
                category="Bank",
                original_name="Loan_Sanction_Letter_SBI.pdf",
                stored_filename=sanction_file,
                mime_type="application/pdf",
                size_bytes=len(DUMMY_PDF_BYTES),
                note="Approved ₹80,000 KCC Sanction from SBI Patan",
                expiry_date="15 Mar 2026",
                masked_id="LN-2024-8812",
            ),
        ]
        db.add_all(documents)

        # 10. Nearby Agriculture Offices
        db.add_all(get_all_seed_offices())

        # 11. Cited Reference Rules and Statutory Benchmarks
        db.add_all(get_all_seed_rules())

        # 12. Loan Products Catalog
        db.add_all(get_all_seed_loan_products())

        # 13. Adjustment Rules
        db.add_all(get_all_seed_adjustment_rules())

        db.commit()
        seed_demo_loan_events(db)
        seed_demo_claim_events(db)
        seed_demo_msp_events(db)
        print("Demo database seeded successfully with all synthetic records!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
