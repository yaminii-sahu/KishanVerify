"""
Deterministic Identity & Financial Validation Utilities
========================================================
- Verhoeff algorithm for 12-digit Aadhaar checksum validation.
- PAN regex validation and masking (ABCDE****F).
- IFSC validation (4 uppercase letters, '0', 6 alphanumeric).
- Strict non-retention of full sensitive identity data:
  Full Aadhaar and full bank account numbers are validated in-memory and immediately discarded.
  Only the last 4 digits are persisted.
"""

import re
from typing import Tuple, Optional

# Verhoeff algorithm multiplication, permutation and inverse tables
_D_TABLE = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 6, 7, 8, 9, 0, 1, 2, 3, 4],
    [6, 7, 8, 9, 5, 1, 2, 3, 4, 0],
    [7, 8, 9, 5, 6, 2, 3, 4, 0, 1],
    [8, 9, 5, 6, 7, 3, 4, 0, 1, 2],
    [9, 5, 6, 7, 8, 4, 0, 1, 2, 3],
]

_P_TABLE = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]

_INV_TABLE = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]

def generate_verhoeff(num_str: str) -> str:
    """Computes Verhoeff check digit for a string of digits."""
    c = 0
    reversed_digits = [int(x) for x in reversed(num_str)]
    for i, digit in enumerate(reversed_digits):
        c = _D_TABLE[c][_P_TABLE[(i + 1) % 8][digit]]
    return str(_INV_TABLE[c])

def validate_verhoeff(num_str: str) -> bool:
    """Returns True if the numeric string satisfies Verhoeff checksum."""
    if not num_str.isdigit():
        return False
    c = 0
    reversed_digits = [int(x) for x in reversed(num_str)]
    for i, digit in enumerate(reversed_digits):
        c = _D_TABLE[c][_P_TABLE[i % 8][digit]]
    return c == 0

def process_aadhaar_input(aadhaar_raw: str) -> Tuple[bool, str, Optional[str]]:
    """
    Validates user Aadhaar input.
    - If 4 digits: accepted as last 4 directly.
    - If 12 digits (with optional spaces/dashes): validates Verhoeff checksum.
      On success, extracts only the last 4 digits and discards the rest.
    Returns: (is_valid, last4, error_message)
    """
    cleaned = re.sub(r"[\s\-]", "", aadhaar_raw.strip())
    if not cleaned:
        return False, "", "Aadhaar number cannot be blank."

    if len(cleaned) == 4 and cleaned.isdigit():
        return True, cleaned, None

    if len(cleaned) == 12 and cleaned.isdigit():
        if validate_verhoeff(cleaned):
            # Strict privacy: discard first 8 digits immediately
            last4 = cleaned[-4:]
            return True, last4, None
        else:
            return False, "", "Invalid Aadhaar number (Verhoeff checksum verification failed)."

    return False, "", "Please enter either the last 4 digits or a valid 12-digit Aadhaar number."

def process_pan_input(pan_raw: str) -> Tuple[bool, str, Optional[str]]:
    """
    Validates PAN format (5 letters, 4 digits, 1 letter) and produces masked representation: ABCDE****F
    Returns: (is_valid, masked_pan, error_message)
    """
    cleaned = pan_raw.strip().upper()
    if not cleaned:
        return False, "", "PAN cannot be blank."

    # If already masked, e.g. ABCDE****F
    if re.match(r"^[A-Z]{5}\*{4}[A-Z]$", cleaned):
        return True, cleaned, None

    # Full PAN validation
    if re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]$", cleaned):
        masked = f"{cleaned[:5]}****{cleaned[-1]}"
        return True, masked, None

    return False, "", "Invalid PAN format. Expected format: ABCDE1234F (or masked ABCDE****F)."

def validate_ifsc(ifsc_raw: str) -> Tuple[bool, str, Optional[str]]:
    """
    Validates Indian Financial System Code (IFSC) format.
    Standard: 4 uppercase letters, '0', followed by 6 alphanumeric characters.
    e.g. SBIN0001234
    """
    cleaned = ifsc_raw.strip().upper()
    if re.match(r"^[A-Z]{4}0[A-Z0-9]{6}$", cleaned):
        return True, cleaned, None
    return False, "", "Invalid IFSC code. Format must be 4 letters, '0', and 6 alphanumeric characters (e.g. SBIN0001234)."

def process_account_number_input(account_raw: str) -> Tuple[bool, str, Optional[str]]:
    """
    Extracts last 4 digits of bank account.
    - If 4 digits: accepted directly.
    - If 9-18 digits: extracts last 4 digits and discards the rest.
    """
    cleaned = re.sub(r"[\s\-]", "", str(account_raw).strip())
    if not cleaned.isdigit():
        return False, "", "Account number must contain only numeric digits."

    if len(cleaned) == 4:
        return True, cleaned, None

    if 9 <= len(cleaned) <= 18:
        return True, cleaned[-4:], None

    return False, "", "Please enter either the last 4 digits or full account number (9 to 18 digits)."

def compute_profile_completeness(farmer, land_parcels, bank_accounts) -> dict:
    """
    Deterministically scores farmer profile completeness (0 to 100%) and provides actionable suggestions.
    """
    steps = []
    suggestions = []
    score = 0

    # 1. Personal details
    if farmer.name and farmer.phone and farmer.district and farmer.state:
        score += 20
        steps.append("Personal details complete")
    else:
        suggestions.append("Complete your personal details (village, district, state)")

    # 2. Identity details
    if farmer.aadhaar_last4:
        score += 15
        steps.append("Aadhaar linked")
    else:
        suggestions.append("Add your Aadhaar last 4 digits to enable instant DBT checks")

    if farmer.pan_masked:
        score += 10
        steps.append("PAN recorded")

    # 3. Land records
    if land_parcels and len(land_parcels) > 0:
        score += 25
        steps.append(f"{len(land_parcels)} land parcel(s) registered")
        
        # Check if any parcel has crops
        total_crops = sum(len(p.crops) for p in land_parcels)
        if total_crops > 0:
            score += 15
            steps.append(f"{total_crops} crop season record(s) logged")
        else:
            suggestions.append("Log crop details on your land parcels for crop insurance & MSP audits")

        # Check tenant lease document requirement
        has_rented = any(p.ownership_type in ["tenant-rented", "leased-in", "sharecropper"] for p in land_parcels)
        if has_rented:
            has_lease_doc = any(len(p.linked_doc_uuids or []) > 0 for p in land_parcels if p.ownership_type in ["tenant-rented", "leased-in"])
            if not has_lease_doc:
                suggestions.append("Upload lease agreement for rented parcel to qualify for tenant farmer schemes")
    else:
        suggestions.append("Add at least one land parcel to verify PM-KISAN & KCC eligibility")

    # 4. Bank accounts
    if bank_accounts and len(bank_accounts) > 0:
        has_primary = any(a.is_primary for a in bank_accounts)
        if has_primary:
            score += 15
            steps.append("Primary bank account configured")
        else:
            score += 10
            suggestions.append("Designate one bank account as your primary DBT disbursement account")
    else:
        suggestions.append("Add your bank account with IFSC for loan and MSP payment verification")

    final_score = min(score, 100)
    return {
        "percentage": final_score,
        "completed_steps": steps,
        "suggestions": suggestions,
        "is_eligible_for_schemes": len(land_parcels) > 0 and len(bank_accounts) > 0,
    }
