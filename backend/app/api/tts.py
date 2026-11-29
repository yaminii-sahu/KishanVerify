"""
KishanVerify TTS & Spoken Audio Router
======================================
Provides endpoints for deterministic spoken script generation and audio synthesis.
Uses gTTS with persistent disk caching by sha256 hash.
Gracefully provides Web Speech API fallback flags when offline.
"""

import os
import hashlib
import io
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.core.auth_deps import get_current_user
from app.services.audio_script import (
    generate_loan_script,
    generate_msp_script,
    generate_claim_script,
    is_tts_supported_for_language,
    get_audio_notice_for_language,
    number_to_hindi_words,
    number_to_english_words,
)

router = APIRouter(
    prefix="/tts",
    tags=["Text-to-Speech & Audio Summaries"],
    dependencies=[Depends(get_current_user)],
)

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "storage", "tts_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

class ScriptRequest(BaseModel):
    check_type: str # "loan", "msp", or "claim"
    language: str = "hi"
    # Loan parameters
    approved_amount: Optional[float] = 80000.0
    disbursed_amount: Optional[float] = 70000.0
    deductions: Optional[float] = 5000.0
    bank_name: Optional[str] = "State Bank of India"
    # MSP parameters
    crop: Optional[str] = "Paddy (Common)"
    quantity_quintals: Optional[float] = 50.0
    msp_rate: Optional[float] = 2300.0
    actual_payment: Optional[float] = 105000.0
    procurement_center: Optional[str] = "Patan Krishi Upaj Mandi"
    # Claim parameters
    sum_insured: Optional[float] = 80000.0
    loss_pct: Optional[float] = 37.5
    expected_claim: Optional[float] = 30000.0
    amount_received: Optional[float] = 20000.0

class SynthesizeRequest(BaseModel):
    text: str
    language: str = "hi"

@router.post("/script")
def get_spoken_script(req: ScriptRequest):
    """
    Generate deterministic, calm, respectful spoken script with sentence-level chunks,
    with honest tts_supported flag and language-specific notices.
    """
    lang = req.language.lower().split("-")[0]
    tts_supported = is_tts_supported_for_language(lang)
    audio_notice = get_audio_notice_for_language(lang)

    if req.check_type == "loan":
        diff = (req.approved_amount or 80000.0) - (req.disbursed_amount or 70000.0)
        active_script = generate_loan_script(
            approved_amount=req.approved_amount or 80000.0,
            disbursed_amount=req.disbursed_amount or 70000.0,
            deductions=req.deductions or 0.0,
            difference=diff,
            bank_name=req.bank_name or "State Bank of India",
            language=lang
        )
        script_hi = generate_loan_script(
            approved_amount=req.approved_amount or 80000.0,
            disbursed_amount=req.disbursed_amount or 70000.0,
            deductions=req.deductions or 0.0,
            difference=diff,
            bank_name=req.bank_name or "State Bank of India",
            language="hi"
        )
        script_en = generate_loan_script(
            approved_amount=req.approved_amount or 80000.0,
            disbursed_amount=req.disbursed_amount or 70000.0,
            deductions=req.deductions or 0.0,
            difference=diff,
            bank_name=req.bank_name or "State Bank of India",
            language="en"
        )
    elif req.check_type == "claim":
        exp = req.expected_claim or 30000.0
        rec = req.amount_received or 20000.0
        diff = exp - rec
        active_script = generate_claim_script(
            crop=req.crop or "Paddy",
            sum_insured=req.sum_insured or 80000.0,
            loss_pct=req.loss_pct or 37.5,
            expected_claim=exp,
            amount_received=rec,
            difference=diff,
            language=lang
        )
        script_hi = generate_claim_script(
            crop=req.crop or "Paddy",
            sum_insured=req.sum_insured or 80000.0,
            loss_pct=req.loss_pct or 37.5,
            expected_claim=exp,
            amount_received=rec,
            difference=diff,
            language="hi"
        )
        script_en = generate_claim_script(
            crop=req.crop or "Paddy",
            sum_insured=req.sum_insured or 80000.0,
            loss_pct=req.loss_pct or 37.5,
            expected_claim=exp,
            amount_received=rec,
            difference=diff,
            language="en"
        )
    else: # msp
        exp = (req.quantity_quintals or 50.0) * (req.msp_rate or 2300.0)
        rec = req.actual_payment or 105000.0
        diff = exp - rec
        active_script = generate_msp_script(
            crop=req.crop or "Paddy",
            quantity_quintals=req.quantity_quintals or 50.0,
            msp_rate=req.msp_rate or 2300.0,
            expected_payment=exp,
            actual_payment=rec,
            difference=diff,
            procurement_center=req.procurement_center or "Patan Krishi Upaj Mandi",
            language=lang
        )
        script_hi = generate_msp_script(
            crop=req.crop or "Paddy",
            quantity_quintals=req.quantity_quintals or 50.0,
            msp_rate=req.msp_rate or 2300.0,
            expected_payment=exp,
            actual_payment=rec,
            difference=diff,
            procurement_center=req.procurement_center or "Patan Krishi Upaj Mandi",
            language="hi"
        )
        script_en = generate_msp_script(
            crop=req.crop or "Paddy",
            quantity_quintals=req.quantity_quintals or 50.0,
            msp_rate=req.msp_rate or 2300.0,
            expected_payment=exp,
            actual_payment=rec,
            difference=diff,
            procurement_center=req.procurement_center or "Patan Krishi Upaj Mandi",
            language="en"
        )

    return {
        "check_type": req.check_type,
        "selected_language": req.language,
        "tts_supported": tts_supported,
        "audio_available": tts_supported,
        "audio_notice": audio_notice,
        "active_script": active_script,
        "hi": script_hi,
        "en": script_en,
    }

@router.post("/synthesize")
def synthesize_audio(req: SynthesizeRequest):
    """
    Synthesize audio using gTTS and cache by SHA256 of text+language.
    Returns audio/mpeg stream.
    If TTS is unsupported for this language, returns 422 with explanation.
    """
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    raw_lang = req.language.lower().split("-")[0]
    if not is_tts_supported_for_language(raw_lang):
        raise HTTPException(
            status_code=422,
            detail=f"Audio isn't available in this language ({raw_lang}) yet. Please read the transcript."
        )

    # Valid supported gTTS language codes
    supported_gtts = {"en", "hi", "mr", "gu", "pa", "bn", "ta", "te", "kn", "ml"}
    lang_code = raw_lang if raw_lang in supported_gtts else "en"

    cache_key = hashlib.sha256(f"{lang_code}:{req.text.strip()}".encode("utf-8")).hexdigest()
    cache_path = os.path.join(CACHE_DIR, f"{cache_key}.mp3")

    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 0:
        return FileResponse(cache_path, media_type="audio/mpeg", headers={"X-Cache": "HIT"})

    try:
        from gtts import gTTS
        tts = gTTS(text=req.text.strip(), lang=lang_code, slow=False)
        tts.save(cache_path)
        return FileResponse(cache_path, media_type="audio/mpeg", headers={"X-Cache": "MISS"})
    except Exception as e:
        print(f"TTS synthesis notice: {e}. Client should use Web Speech API fallback.")
        raise HTTPException(
            status_code=503,
            detail=f"TTS server offline or unreachable ({e}). Please use client Web Speech API."
        )
