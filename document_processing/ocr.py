"""Page-aware text extraction using PyMuPDF, Tesseract OCR, and plain text."""

from __future__ import annotations

from dataclasses import dataclass
import io
import os
from pathlib import Path
import shutil

import pymupdf  # PyMuPDF
from PIL import Image
import pytesseract

ALLOWED_EXTENSIONS = frozenset({".pdf", ".jpg", ".jpeg", ".png", ".txt"})
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


class DocumentExtractionError(Exception):
    """Raised when a document cannot be parsed or contains no extractable text."""


class TesseractUnavailableError(DocumentExtractionError):
    """Raised when OCR is required but the Tesseract binary is not available."""


@dataclass(frozen=True)
class PageText:
    """Extracted text for a single document page."""

    page_number: int
    text: str
    method: str  # "pymupdf" | "tesseract" | "plain_text"


@dataclass(frozen=True)
class ExtractionResult:
    """Full document extraction payload preserving page boundaries."""

    full_text: str
    pages: list[PageText]
    page_count: int
    extraction_method: str
    ocr_used: bool
    warnings: list[str]


def resolve_tesseract_cmd(explicit_cmd: str | None = None) -> str | None:
    """Locate Tesseract executable from explicit config, env, PATH, or Windows default."""
    candidates = [
        explicit_cmd,
        os.environ.get("TESSERACT_CMD"),
        shutil.which("tesseract"),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(candidate)
    return None


def is_tesseract_available(explicit_cmd: str | None = None) -> bool:
    """Return True if a usable Tesseract OCR binary is found."""
    return resolve_tesseract_cmd(explicit_cmd) is not None


def _run_ocr_on_image(image: Image.Image, tesseract_cmd: str | None = None) -> str:
    cmd = resolve_tesseract_cmd(tesseract_cmd)
    if not cmd:
        raise TesseractUnavailableError(
            "Tesseract OCR executable not found. Install Tesseract OCR and add it to PATH "
            "or set TESSERACT_CMD in your environment."
        )
    pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        return pytesseract.image_to_string(image)
    except pytesseract.TesseractNotFoundError as exc:
        raise TesseractUnavailableError(
            "Tesseract OCR executable could not be invoked."
        ) from exc


def validate_upload_bytes(filename: str, content: bytes, max_bytes: int = MAX_FILE_SIZE_BYTES) -> str:
    """Validate file extension and size; return normalized lowercase extension."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext or 'none'}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}"
        )
    if not content:
        raise ValueError("Uploaded file is empty (0 bytes).")
    if len(content) > max_bytes:
        raise ValueError(
            f"File size ({len(content)} bytes) exceeds maximum limit ({max_bytes} bytes)."
        )
    return ext


def extract_document_text(
    filename: str,
    content: bytes,
    *,
    tesseract_cmd: str | None = None,
) -> ExtractionResult:
    """Extract page-aware text from PDF, image (JPG/JPEG/PNG), or TXT bytes."""
    ext = validate_upload_bytes(filename, content)
    warnings: list[str] = []

    if ext == ".txt":
        try:
            decoded = content.decode("utf-8")
        except UnicodeDecodeError:
            decoded = content.decode("latin-1", errors="replace")
            warnings.append("Decoded text file with latin-1 fallback.")
        cleaned = decoded.strip()
        if not cleaned:
            raise DocumentExtractionError("Text file contains no readable characters.")
        page = PageText(page_number=1, text=cleaned, method="plain_text")
        return ExtractionResult(
            full_text=cleaned,
            pages=[page],
            page_count=1,
            extraction_method="plain_text",
            ocr_used=False,
            warnings=warnings,
        )

    if ext in {".jpg", ".jpeg", ".png"}:
        try:
            image = Image.open(io.BytesIO(content))
            image.load()
        except Exception as exc:
            raise DocumentExtractionError(f"Invalid or corrupted image file: {exc}") from exc

        ocr_text = _run_ocr_on_image(image, tesseract_cmd=tesseract_cmd).strip()
        if not ocr_text:
            raise DocumentExtractionError("OCR completed but no readable text was detected.")
        page = PageText(page_number=1, text=ocr_text, method="tesseract")
        return ExtractionResult(
            full_text=ocr_text,
            pages=[page],
            page_count=1,
            extraction_method="tesseract",
            ocr_used=True,
            warnings=warnings,
        )

    # PDF path: digital extraction via PyMuPDF with Tesseract OCR fallback for scanned pages
    try:
        pdf_doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentExtractionError(f"Could not open PDF document: {exc}") from exc

    pages: list[PageText] = []
    ocr_used = False
    try:
        if pdf_doc.page_count == 0:
            raise DocumentExtractionError("PDF contains 0 pages.")

        for idx in range(pdf_doc.page_count):
            page_obj = pdf_doc.load_page(idx)
            digital_text = (page_obj.get_text("text") or "").strip()
            if digital_text:
                pages.append(
                    PageText(page_number=idx + 1, text=digital_text, method="pymupdf")
                )
            else:
                pix = page_obj.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = _run_ocr_on_image(img, tesseract_cmd=tesseract_cmd).strip()
                ocr_used = True
                if ocr_text:
                    pages.append(
                        PageText(page_number=idx + 1, text=ocr_text, method="tesseract")
                    )
                else:
                    warnings.append(f"Page {idx + 1} yielded no readable text.")
    finally:
        pdf_doc.close()

    full_text = "\n\n".join(p.text for p in pages if p.text).strip()
    if not full_text:
        raise DocumentExtractionError("No readable text found across any PDF pages.")

    methods = {p.method for p in pages}
    if methods == {"pymupdf"}:
        summary_method = "pymupdf"
    elif methods == {"tesseract"}:
        summary_method = "tesseract"
    else:
        summary_method = "pymupdf+tesseract"

    return ExtractionResult(
        full_text=full_text,
        pages=pages,
        page_count=len(pages),
        extraction_method=summary_method,
        ocr_used=ocr_used,
        warnings=warnings,
    )
