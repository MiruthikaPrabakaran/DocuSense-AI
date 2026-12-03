"""Configurable grounded answer generation for Ask My Documents."""

from __future__ import annotations

from functools import lru_cache
import re
from typing import Protocol

import torch

from rag.validator import ABSTENTION_MESSAGE, RetrievedChunk

DEFAULT_GENERATOR_MODEL = "google/flan-t5-small"


class AnswerGeneratorProtocol(Protocol):
    """Minimal generator interface for local, hosted, or test generators."""

    model_name: str

    def generate(self, question: str, chunks: list[RetrievedChunk]) -> str:
        ...


def _build_grounded_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    context_blocks = [
        f"[{c.document_name} - Page {c.page_number}]\n{c.content}"
        for c in chunks
    ]
    context = "\n\n".join(context_blocks)
    return (
        "Answer the question concisely using ONLY the document excerpts below. "
        "If the excerpts do not contain enough information to answer, reply exactly with: "
        "INSUFFICIENT_EVIDENCE.\n\n"
        f"Excerpts:\n{context}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )


def _extractive_fallback(question: str, chunks: list[RetrievedChunk]) -> str:
    """Deterministic sentence-level extractive answer when seq2seq model is unavailable."""
    q_words = set(re.findall(r"[a-z0-9]+", question.lower()))
    best_sentence = ""
    best_overlap = -1
    for chunk in chunks:
        for sent in re.split(r"(?<=[.!?])\s+|\n+", chunk.content):
            s_clean = sent.strip()
            if not s_clean:
                continue
            s_words = set(re.findall(r"[a-z0-9]+", s_clean.lower()))
            overlap = len(q_words & s_words)
            if overlap > best_overlap:
                best_overlap = overlap
                best_sentence = s_clean
    return best_sentence or chunks[0].content


@lru_cache(maxsize=2)
def _load_seq2seq(model_name: str):
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    model.eval()
    return tokenizer, model


class LocalHuggingFaceGenerator:
    """Local CPU-friendly Hugging Face Seq2Seq generator (`google/flan-t5-small`)."""

    def __init__(self, model_name: str = DEFAULT_GENERATOR_MODEL) -> None:
        self.model_name = model_name
        self._tokenizer, self._model = _load_seq2seq(model_name)

    def generate(self, question: str, chunks: list[RetrievedChunk]) -> str:
        prompt = _build_grounded_prompt(question, chunks)
        inputs = self._tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        with torch.no_grad():
            outputs = self._model.generate(
                **inputs,
                max_new_tokens=96,
                do_sample=False,
            )
        answer = self._tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        if not answer or "INSUFFICIENT_EVIDENCE" in answer.upper():
            return ABSTENTION_MESSAGE
        return answer


class ExtractiveFallbackGenerator:
    """Zero-download extractive fallback generator for offline tests or constrained mode."""

    def __init__(self, model_name: str = "extractive-grounded-v1") -> None:
        self.model_name = model_name

    def generate(self, question: str, chunks: list[RetrievedChunk]) -> str:
        return _extractive_fallback(question, chunks)
