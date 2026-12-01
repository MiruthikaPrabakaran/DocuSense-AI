"""Reusable document classification inference interface for DocuSense AI."""

from __future__ import annotations

import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys
import time
from typing import Iterable

import joblib

from ml import ID_TO_CATEGORY
from ml.preprocessing import normalize_text

DEFAULT_MODELS_DIR = Path("models")


@lru_cache(maxsize=4)
def load_classical_model(models_dir: str = str(DEFAULT_MODELS_DIR)) -> tuple:
    """Load persisted TF-IDF vectorizer, Logistic Regression classifier, and metadata."""
    base = Path(models_dir)
    vectorizer_path = base / "tfidf_vectorizer.joblib"
    model_path = base / "logistic_regression.joblib"
    meta_path = base / "logistic_regression_meta.json"

    if not vectorizer_path.exists() or not model_path.exists():
        raise FileNotFoundError(
            f"Classical model artifacts not found in '{base}'. "
            "Run `python -m ml.train_classical` first."
        )

    vectorizer = joblib.load(vectorizer_path)
    model = joblib.load(model_path)
    meta = (
        json.loads(meta_path.read_text(encoding="utf-8"))
        if meta_path.exists()
        else {"model_version": "tfidf-logreg-v1.0"}
    )
    return vectorizer, model, meta


def predict_classical(
    text: str,
    *,
    models_dir: Path = DEFAULT_MODELS_DIR,
) -> dict:
    """Classify input document text with the persisted TF-IDF + Logistic Regression model."""
    cleaned = normalize_text(text)
    if not cleaned:
        raise ValueError("Input text cannot be empty after normalization.")

    vectorizer, model, meta = load_classical_model(str(models_dir.resolve()))
    t0 = time.perf_counter()
    features = vectorizer.transform([cleaned])
    probs = model.predict_proba(features)[0]
    latency_ms = (time.perf_counter() - t0) * 1000.0

    best_idx = int(probs.argmax())
    class_id = int(model.classes_[best_idx])
    prob_map = {
        ID_TO_CATEGORY[int(cls_id)]: round(float(prob), 4)
        for cls_id, prob in zip(model.classes_, probs)
    }

    return {
        "category": ID_TO_CATEGORY[class_id],
        "label_id": class_id,
        "confidence": round(float(probs[best_idx]), 4),
        "probabilities": prob_map,
        "model_version": str(meta.get("model_version", "tfidf-logreg-v1.0")),
        "latency_ms": round(latency_ms, 3),
    }


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run single-document classical prediction.")
    parser.add_argument("--text", type=str, help="Document text string to classify.")
    parser.add_argument("--file", type=Path, help="Path to UTF-8 text file to classify.")
    parser.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.text and not args.file:
        parser.error("Provide --text or --file.")

    input_text = args.text if args.text else args.file.read_text(encoding="utf-8")
    prediction = predict_classical(input_text, models_dir=args.models_dir)
    print(json.dumps(prediction, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
