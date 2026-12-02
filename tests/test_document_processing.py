"""Tests for PyMuPDF extraction, mocked Tesseract OCR, validation, and metadata parsing."""

from __future__ import annotations

from datetime import date
import io
from pathlib import Path

import pymupdf
from PIL import Image
import pytest

from document_processing.extractor import (
    compute_expiry_status,
    extract_metadata,
    mask_sensitive_identifier,
)
from document_processing.ocr import (
    DocumentExtractionError,
    TesseractUnavailableError,
    extract_document_text,
    validate_upload_bytes,
)


def _make_digital_pdf(pages_text: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _make_png_bytes() -> bytes:
    img = Image.new("RGB", (120, 40), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_pymupdf_extracts_multipage_digital_pdf() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "AURELIA NATIONAL BANK STATEMENT\nAccount Number: XXXX-XXXX-4821\nIFSC: SYNTH0000000",
            "Page 2 Closing Balance: INR 1,18,450.00",
        ]
    )
    res = extract_document_text("statement.pdf", pdf_bytes)
    assert res.extraction_method == "pymupdf"
    assert not res.ocr_used
    assert res.page_count == 2
    assert res.pages[0].page_number == 1
    assert "SYNTH0000000" in res.pages[0].text
    assert "Closing Balance" in res.pages[1].text


def test_image_ocr_uses_tesseract_and_handles_missing_binary(monkeypatch) -> None:
    png_bytes = _make_png_bytes()

    monkeypatch.setattr("document_processing.ocr.resolve_tesseract_cmd", lambda _c=None: None)
    with pytest.raises(TesseractUnavailableError):
        extract_document_text("scan.png", png_bytes)

    monkeypatch.setattr(
        "document_processing.ocr.resolve_tesseract_cmd", lambda _c=None: "tesseract"
    )
    monkeypatch.setattr(
        "document_processing.ocr.pytesseract.image_to_string",
        lambda _img: "NATIONAL CIVIC IDENTITY REGISTRY\nName: Aarav Deshmukh",
    )
    res = extract_document_text("scan.png", png_bytes)
    assert res.extraction_method == "tesseract"
    assert res.ocr_used
    assert "Aarav Deshmukh" in res.full_text


def test_upload_validation_rejects_bad_type_empty_and_oversized() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        validate_upload_bytes("malware.exe", b"hello")
    with pytest.raises(ValueError, match="empty"):
        validate_upload_bytes("empty.txt", b"")
    with pytest.raises(ValueError, match="exceeds"):
        validate_upload_bytes("big.txt", b"a" * 50, max_bytes=20)
    with pytest.raises(DocumentExtractionError):
        extract_document_text("blank.txt", b"   \n\t ")


def test_metadata_extraction_masking_and_expiry_status() -> None:
    sample = (
        "RESIDENTIAL LEAVE AND LICENSE AGREEMENT\n"
        "Lessee: Meera Krishnan\n"
        "Document Ref: SYNTH-LEASE-000104\n"
        "Survey No: SYNTH-SURV-0104\n"
        "Issue Date: 01/12/2025\n"
        "Expiry Date: 22-Dec-2026\n"
        "IFSC: SYNTH0000000 | Account No: 123456789012\n"
    )
    meta = extract_metadata(sample)
    assert meta["holder_name"] == "Meera Krishnan"
    assert meta["masked_number"] == "SYNTH-LEASE-000104"
    assert meta["issue_date"] == "2025-12-01"
    assert meta["expiry_date"] == "2026-12-22"
    assert meta["extra_metadata"]["ifscCode"] == "SYNTH0000000"
    assert meta["extra_metadata"]["accountNumber"] == "XXXXXXXX9012"
    assert meta["extra_metadata"]["surveyNumber"] == "SYNTH-SURV-0104"
    assert mask_sensitive_identifier("ABCD123456") == "XXXXXX3456"

    ref = date(2026, 12, 2)
    assert compute_expiry_status("2026-12-22", reference_date=ref) == "Expiring Soon"
    assert compute_expiry_status("2026-11-01", reference_date=ref) == "Expired"
    assert compute_expiry_status("2027-08-01", reference_date=ref) == "Valid"
    assert compute_expiry_status(None, confidence=0.55, confirmed_by_user=False) == "Needs Review"
    assert compute_expiry_status(None, confidence=0.95, confirmed_by_user=True) == "Valid"
