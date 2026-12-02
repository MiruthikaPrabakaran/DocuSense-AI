"""Rule-based regex & date metadata extraction and expiry status calculation."""

from __future__ import annotations

from datetime import date, datetime
import re
from typing import Any

from dateutil import parser as date_parser

_HOLDER_RE = re.compile(
    r"(?:Name|Account Holder(?: Name)?|Cardholder|Subscriber Name|Applicant|"
    r"Insured Proposer|Passenger Name|Student Name|Patient Name|Lessee|Member Name|"
    r"Owner|Property Owner|Elector Name)\s*[:\-]\s*([A-Z][A-Za-z.\s]{2,45})",
    re.IGNORECASE,
)
_DOC_NO_RE = re.compile(
    r"\b(SYNTH-[A-Z]+-\d+|XXXX-XXXX-\d{4}|[A-Z]{5}\d{4}[A-Z])\b"
)
_IFSC_RE = re.compile(r"\b(SYNTH0000000|[A-Z]{4}0[A-Z0-9]{6})\b")
_ACCOUNT_RE = re.compile(
    r"(?:Account(?:\s+No\.?|\s+Number)?|Linked Account)\s*[:\-]\s*([X\d\-]{8,20})",
    re.IGNORECASE,
)
_SURVEY_RE = re.compile(
    r"(?:Survey\s*(?:No\.?|Number|Ref)|Khata\s*Number|Plot\s*Ref)\s*[:\-]?\s*([A-Z0-9\-\/]{4,24})",
    re.IGNORECASE,
)
_ISSUE_DATE_RE = re.compile(
    r"(?:Date of Issue|Issue Date|Issuance Date|Statement Date|Executed On|Activation Date|"
    r"Payment Date|Booking Date|Consultation Date|Date of Execution)\s*[:\-]\s*([^\n|;]{6,26})",
    re.IGNORECASE,
)
_EXPIRY_DATE_RE = re.compile(
    r"(?:Date of Expiry|Expiry Date|Valid Till|Maturity Date|Payment Due Date|Policy Expiry Date|"
    r"Revised Term End)\s*[:\-]\s*([^\n|;]{6,26})",
    re.IGNORECASE,
)


def _parse_iso_date(raw_value: str | None) -> str | None:
    if not raw_value:
        return None
    candidate = raw_value.strip().rstrip(".,;")
    try:
        parsed = date_parser.parse(candidate, dayfirst=True, fuzzy=True)
        if 1950 <= parsed.year <= 2100:
            return parsed.date().isoformat()
    except (ValueError, OverflowError):
        return None
    return None


def mask_sensitive_identifier(identifier: str | None) -> str | None:
    """Mask all but the last 4 characters of an identifier unless already masked."""
    if not identifier:
        return None
    val = identifier.strip()
    if val.startswith(("XXXX", "SYNTH-")):
        return val
    if len(val) <= 4:
        return "X" * len(val)
    return "X" * (len(val) - 4) + val[-4:]


def compute_expiry_status(
    expiry_iso: str | None,
    *,
    confidence: float | None = None,
    confirmed_by_user: bool = False,
    reference_date: date | None = None,
    expiring_soon_days: int = 45,
) -> str:
    """Compute deterministic document status from expiry date and review state."""
    if not confirmed_by_user and confidence is not None and confidence < 0.70:
        return "Needs Review"
    if not expiry_iso:
        return "Valid" if confirmed_by_user else "Stored"

    today = reference_date or datetime.now().date()
    try:
        exp_date = date.fromisoformat(expiry_iso)
    except ValueError:
        return "Needs Review"

    delta_days = (exp_date - today).days
    if delta_days < 0:
        return "Expired"
    if delta_days <= expiring_soon_days:
        return "Expiring Soon"
    return "Valid"


def extract_metadata(text: str) -> dict[str, Any]:
    """Extract structured smart-card metadata fields from document text."""
    holder_match = _HOLDER_RE.search(text)
    holder_name = (
        holder_match.group(1).strip().split("\n")[0].split("|")[0].strip()
        if holder_match
        else None
    )

    doc_match = _DOC_NO_RE.search(text)
    masked_number = mask_sensitive_identifier(doc_match.group(1)) if doc_match else None

    issue_match = _ISSUE_DATE_RE.search(text)
    issue_date = _parse_iso_date(issue_match.group(1)) if issue_match else None

    expiry_match = _EXPIRY_DATE_RE.search(text)
    expiry_date = _parse_iso_date(expiry_match.group(1)) if expiry_match else None

    ifsc_match = _IFSC_RE.search(text)
    ifsc_code = ifsc_match.group(1) if ifsc_match else None

    acct_match = _ACCOUNT_RE.search(text)
    account_number = mask_sensitive_identifier(acct_match.group(1)) if acct_match else None

    survey_match = _SURVEY_RE.search(text)
    survey_number = survey_match.group(1).strip() if survey_match else None

    extra: dict[str, str] = {}
    if ifsc_code:
        extra["ifscCode"] = ifsc_code
    if account_number:
        extra["accountNumber"] = account_number
    if survey_number:
        extra["surveyNumber"] = survey_number

    return {
        "holder_name": holder_name,
        "masked_number": masked_number,
        "issue_date": issue_date,
        "expiry_date": expiry_date,
        "extra_metadata": extra,
    }
