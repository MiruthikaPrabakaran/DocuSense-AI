"""Page-aware document chunking preserving document, owner, and page metadata."""

from __future__ import annotations

from dataclasses import dataclass
import re

from document_processing.ocr import PageText


@dataclass(frozen=True)
class ChunkPayload:
    """Single text chunk ready for DB persistence and vector indexing."""

    document_id: str
    owner_id: str
    document_name: str
    category: str
    page_number: int
    chunk_index: int
    content: str


_SENTENCE_BREAK_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def _split_page_text(
    text: str,
    *,
    max_chars: int = 450,
    overlap_chars: int = 75,
) -> list[str]:
    """Split a single page's text into overlapping sentence/line-aware chunks."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    units = [u.strip() for u in _SENTENCE_BREAK_RE.split(text.strip()) if u.strip()]
    if not units:
        units = [cleaned]

    chunks: list[str] = []
    current = ""

    for unit in units:
        if len(unit) > max_chars:
            # Flush current buffer before slicing an oversized single line/sentence
            if current:
                chunks.append(current.strip())
                current = ""
            step = max(50, max_chars - overlap_chars)
            for start in range(0, len(unit), step):
                part = unit[start : start + max_chars].strip()
                if part:
                    chunks.append(part)
            continue

        candidate = f"{current} {unit}".strip() if current else unit
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current.strip())
                tail = current[-overlap_chars:].strip() if overlap_chars > 0 else ""
                current = f"{tail} {unit}".strip() if tail else unit
            else:
                current = unit

    if current:
        chunks.append(current.strip())
    return chunks


def chunk_pages(
    pages: list[PageText],
    *,
    document_id: str,
    owner_id: str,
    document_name: str,
    category: str,
    max_chars: int = 450,
    overlap_chars: int = 75,
) -> list[ChunkPayload]:
    """Chunk extracted pages while preserving exact page numbers and ownership."""
    results: list[ChunkPayload] = []
    chunk_idx = 0
    for page in pages:
        for piece in _split_page_text(
            page.text, max_chars=max_chars, overlap_chars=overlap_chars
        ):
            results.append(
                ChunkPayload(
                    document_id=document_id,
                    owner_id=owner_id,
                    document_name=document_name,
                    category=category,
                    page_number=page.page_number,
                    chunk_index=chunk_idx,
                    content=piece,
                )
            )
            chunk_idx += 1
    return results
