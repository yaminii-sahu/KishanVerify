import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.pdf_generator import (
    generate_verification_pdf,
    generate_loan_report_pdf,
    generate_msp_report_pdf,
    generate_insurance_report_pdf,
)
from app.services.audio_script import (
    generate_loan_script,
    generate_msp_script,
    generate_claim_script,
    is_tts_supported_for_language,
    get_audio_notice_for_language,
)
from app.services.ai_simplifier import detect_intent, INTENT_GREETING, INTENT_LOAN_STATUS, INTENT_MSP_STATUS, INTENT_INSURANCE_CLAIM_STATUS, INTENT_GRIEVANCE

client = TestClient(app)

# ---------------------------------------------------------------------------
# 1. Localized PDF Generation Tests
# ---------------------------------------------------------------------------

def test_pdf_multilingual_loan_report():
    # Test Loan PDF generation with Marathi
    pdf_bytes = generate_loan_report_pdf(
        report_ref="REP-LN-MR-01",
        farmer_name="Ramesh Kumar",
        farmer_id="FV12345",
        village="Patan",
        district="Durg",
        state="Chhattisgarh",
        bank_name="State Bank of India",
        account_masked="SBIN*******1234",
        approved_amount=80000.0,
        disbursed_amount=70000.0,
        deductions=5000.0,
        difference=10000.0,
        unaccounted=5000.0,
        status="Needs Review",
        reasons=["Sanctioned vs Disbursed difference needs administrative review."],
        locale="mr",
    )
    assert len(pdf_bytes) > 2000
    assert pdf_bytes.startswith(b"%PDF")

def test_pdf_multilingual_msp_report():
    # Test MSP PDF generation with Gujarati
    pdf_bytes = generate_msp_report_pdf(
        report_ref="REP-MSP-GU-01",
        farmer_name="Ramesh Kumar",
        farmer_id="FV12345",
        village="Patan",
        district="Durg",
        state="Chhattisgarh",
        crop="Paddy (Common)",
        quantity_quintals=50.0,
        msp_rate=2300.0,
        expected_payment=115000.0,
        actual_payment=105000.0,
        difference=10000.0,
        status="Needs Review",
        reasons=["Procurement slip quantity differs from mill receipt ledger."],
        locale="gu",
    )
    assert len(pdf_bytes) > 2000
    assert pdf_bytes.startswith(b"%PDF")

def test_pdf_multilingual_insurance_report():
    # Test Insurance PDF generation with Tamil
    pdf_bytes = generate_insurance_report_pdf(
        report_ref="REP-INS-TA-01",
        farmer_name="Ramesh Kumar",
        farmer_id="FV12345",
        village="Patan",
        district="Durg",
        state="Chhattisgarh",
        crop="Paddy",
        season="Kharif 2024",
        sum_insured=80000.0,
        insured_area_hectares=2.0,
        assessed_loss_percentage=37.5,
        expected_claim=30000.0,
        actual_payment=20000.0,
        difference=10000.0,
        status="Under Review",
        reasons=["LATE_INTIMATION"],
        locale="ta",
    )
    assert len(pdf_bytes) > 2000
    assert pdf_bytes.startswith(b"%PDF")

def test_reports_api_download_with_locale():
    res = client.get("/api/v1/reports/download/REP-LN-2025-01?lang=hi")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert len(res.content) > 1000

# ---------------------------------------------------------------------------
# 2. Audio Script & TTS Support Tests
# ---------------------------------------------------------------------------

def test_claim_audio_script_generation():
    script_en = generate_claim_script(
        crop="Paddy",
        sum_insured=80000.0,
        loss_pct=37.5,
        expected_claim=30000.0,
        amount_received=20000.0,
        difference=10000.0,
        language="en"
    )
    assert script_en["is_flagged"] is True
    assert len(script_en["sentences"]) >= 4
    assert "Paddy" in script_en["full_text"]

    script_hi = generate_claim_script(
        crop="धान",
        sum_insured=80000.0,
        loss_pct=37.5,
        expected_claim=30000.0,
        amount_received=20000.0,
        difference=10000.0,
        language="hi"
    )
    assert script_hi["is_flagged"] is True
    assert "फसल बीमा" in script_hi["full_text"]

def test_tts_language_support_honesty():
    # Odia is not supported by standard browser or gTTS; must return False
    assert is_tts_supported_for_language("or") is False
    assert is_tts_supported_for_language("odia") is False

    # English, Hindi, Marathi, Tamil, etc. are supported
    assert is_tts_supported_for_language("en") is True
    assert is_tts_supported_for_language("hi") is True
    assert is_tts_supported_for_language("mr") is True
    assert is_tts_supported_for_language("ta") is True

    # Audio unavailable notice for Odia
    notice = get_audio_notice_for_language("or")
    assert notice is not None
    assert "Odia" in notice or "ଅଡିଓ" in notice

def test_tts_script_endpoint_odia_unsupported_notice():
    payload = {
        "check_type": "claim",
        "language": "or",
        "crop": "Paddy",
        "sum_insured": 80000.0,
        "loss_pct": 37.5,
        "expected_claim": 30000.0,
        "amount_received": 20000.0,
    }
    res = client.post("/api/v1/tts/script", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["tts_supported"] is False
    assert data["audio_available"] is False
    assert data["audio_notice"] is not None
    assert "Odia" in data["audio_notice"] or "ଅଡିଓ" in data["audio_notice"]
    assert "active_script" in data

def test_tts_synthesize_rejects_unsupported_language():
    # Synthesize endpoint must reject Odia with 422 explaining audio isn't available
    res = client.post("/api/v1/tts/synthesize", json={"text": "ନମସ୍କାର", "language": "or"})
    assert res.status_code == 422
    assert "Audio isn't available in this language" in res.json()["detail"]

# ---------------------------------------------------------------------------
# 3. AI Assistant Multilingual Intent Routing Tests
# ---------------------------------------------------------------------------

def test_ai_multilingual_greetings():
    # Test greetings in various Indian scripts
    assert detect_intent("नमस्ते") == INTENT_GREETING
    assert detect_intent("नमस्कार") == INTENT_GREETING
    assert detect_intent("નમસ્તે") == INTENT_GREETING
    assert detect_intent("ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ") == INTENT_GREETING
    assert detect_intent("নমস্কার") == INTENT_GREETING
    assert detect_intent("வணக்கம்") == INTENT_GREETING
    assert detect_intent("నమస్కారం") == INTENT_GREETING
    assert detect_intent("ನಮಸ್ಕಾರ") == INTENT_GREETING
    assert detect_intent("നമസ്കാരം") == INTENT_GREETING
    assert detect_intent("vanakkam") == INTENT_GREETING

def test_ai_multilingual_domain_intents():
    # Loan
    assert detect_intent("મારા લોન ખાતાની સ્થિતિ શું છે") == INTENT_LOAN_STATUS # Gujarati
    assert detect_intent("ਮੇਰੇ ਕਰਜ਼ੇ ਦਾ ਕੀ ਬਣਿਆ") == INTENT_LOAN_STATUS # Punjabi
    assert detect_intent("எனது கடன் விவரம்") == INTENT_LOAN_STATUS # Tamil

    # MSP
    assert detect_intent("माझा हमीभाव फरक किती आहे") == INTENT_MSP_STATUS # Marathi
    assert detect_intent("ટેકાના ભાવ અંગે માહિતી") == INTENT_MSP_STATUS # Gujarati

    # Crop Insurance
    assert detect_intent("पीक विमा क्लेम कधी जमा होणार") == INTENT_INSURANCE_CLAIM_STATUS # Marathi
    assert detect_intent("பயிர் காப்பீடு நிலை") == INTENT_INSURANCE_CLAIM_STATUS # Tamil

    # Grievance
    assert detect_intent("मला तक्रार नोंदवायची आहे") == INTENT_GRIEVANCE # Marathi
    assert detect_intent("புகார் பதிவு செய்வது எப்படி") == INTENT_GRIEVANCE # Tamil
