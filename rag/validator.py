"""Evidence validation and grounded abstention gate for RAG."""

from __future__ import annotations

from dataclasses import dataclass
import re

ABSTENTION_MESSAGE = (
    "I could not find sufficient evidence in your uploaded documents to answer this question."
)

_STOPWORDS = frozenset({
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "is", "are", "was", "were", "the", "a", "an", "in", "on", "at", "to",
    "for", "of", "and", "or", "my", "me", "your", "do", "does", "did", "can",
    "could", "would", "should", "tell", "show", "give", "find", "about", "with",
})
_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class RetrievedChunk:
    """Owned chunk fetched from DB paired with its FAISS similarity score."""

    chunk_id: int
    document_id: str
    document_name: str
    page_number: int
    content: str
    score: float


@dataclass(frozen=True)
class EvidenceCheck:
    """Result of retrieval sufficiency validation."""

    sufficient: bool
    reason: str
    accepted_chunks: list[RetrievedChunk]


def _content_keywords(text: str) -> set[str]:
    return {
        tok
        for tok in _TOKEN_RE.findall(text.lower())
        if len(tok) >= 3 and tok not in _STOPWORDS
    }


def validate_retrieved_evidence(
    question: str,
    chunks: list[RetrievedChunk],
    *,
    min_similarity: float = 0.25,
) -> EvidenceCheck:
    """Verify retrieved chunks clear similarity and basic lexical alignment thresholds."""
    if not chunks:
        return EvidenceCheck(
            sufficient=False,
            reason="No matching document chunks found in the selected scope.",
            accepted_chunks=[],
        )

    above_floor = [c for c in chunks if c.score >= min_similarity]
    if not above_floor:
        return EvidenceCheck(
            sufficient=False,
            reason=f"Top similarity ({chunks[0].score:.3f}) below threshold ({min_similarity:.2f}).",
            accepted_chunks=[],
        )

    query_terms = _content_keywords(question)
    if query_terms:
        combined_text = " ".join(c.content.lower() for c in above_floor)
        matched_terms = sum(1 for term in query_terms if term in combined_text)
        # Require at least one meaningful query keyword match when similarity is modest
        if matched_terms == 0 and above_floor[0].score < 0.55:
            return EvidenceCheck(
                sufficient=False,
                reason="Retrieved chunks lack supporting terms for the question.",
                accepted_chunks=[],
            )

    return EvidenceCheck(
        sufficient=True,
        reason="Sufficient grounded evidence retrieved.",
        accepted_chunks=above_floor,
    )
