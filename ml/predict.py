"""Reusable document classification inference interface for DocuSense AI.

Exposes unified prediction functions across Classical ML (`predict_classical`),
PyTorch Neural Network (`predict_pytorch`), and Hugging Face DistilBERT
(`predict_transformer`).
"""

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


def _classical_artifact_paths(base: Path, model_name: str) -> tuple[Path, Path, Path]:
    if model_name == "logistic_regression":
        return (
            base / "tfidf_vectorizer.joblib",
            base / "logistic_regression.joblib",
            base / "logistic_regression_meta.json",
        )
    return (
        base / f"{model_name}_vectorizer.joblib",
        base / f"{model_name}.joblib",
        base / f"{model_name}_meta.json",
    )


@lru_cache(maxsize=16)
def load_classical_model(
    models_dir: str = str(DEFAULT_MODELS_DIR),
    model_name: str = "logistic_regression",
) -> tuple:
    """Load persisted TF-IDF vectorizer, classical classifier, and metadata."""
    base = Path(models_dir)
    vectorizer_path, model_path, meta_path = _classical_artifact_paths(base, model_name)

    if not vectorizer_path.exists() or not model_path.exists():
        raise FileNotFoundError(
            f"Classical model artifacts for '{model_name}' not found in '{base}'. "
            f"Run `python -m ml.train_classical --model {model_name}` first."
        )

    vectorizer = joblib.load(vectorizer_path)
    model = joblib.load(model_path)
    meta = (
        json.loads(meta_path.read_text(encoding="utf-8"))
        if meta_path.exists()
        else {"model_version": f"{model_name}-v1.0"}
    )
    return vectorizer, model, meta


def _format_prediction(
    probs: list[float],
    class_ids: list[int],
    model_version: str,
    latency_ms: float,
    extra: dict | None = None,
) -> dict:
    best_idx = max(range(len(probs)), key=lambda i: probs[i])
    class_id = int(class_ids[best_idx])
    prob_map = {
        ID_TO_CATEGORY[int(cls_id)]: round(float(prob), 4)
        for cls_id, prob in zip(class_ids, probs)
    }
    payload = {
        "category": ID_TO_CATEGORY[class_id],
        "label_id": class_id,
        "confidence": round(float(probs[best_idx]), 4),
        "probabilities": prob_map,
        "model_version": model_version,
        "latency_ms": round(latency_ms, 3),
    }
    if extra:
        payload.update(extra)
    return payload


def predict_classical(
    text: str,
    *,
    model_name: str = "logistic_regression",
    models_dir: Path = DEFAULT_MODELS_DIR,
) -> dict:
    """Classify input document text with a persisted classical ML model."""
    cleaned = normalize_text(text)
    if not cleaned:
        raise ValueError("Input text cannot be empty after normalization.")

    vectorizer, model, meta = load_classical_model(str(models_dir.resolve()), model_name)
    t0 = time.perf_counter()
    features = vectorizer.transform([cleaned])
    probs = model.predict_proba(features)[0]
    latency_ms = (time.perf_counter() - t0) * 1000.0

    return _format_prediction(
        [float(p) for p in probs],
        [int(c) for c in model.classes_],
        str(meta.get("model_version", f"{model_name}-v1.0")),
        latency_ms,
    )


def predict_pytorch(
    text: str,
    *,
    models_dir: Path = DEFAULT_MODELS_DIR,
) -> dict:
    """Classify input document text with the persisted PyTorch neural network."""
    from ml.train_neural_network import predict_with_pytorch_model

    return predict_with_pytorch_model(text, models_dir=models_dir)


def predict_transformer(
    text: str,
    *,
    models_dir: Path = DEFAULT_MODELS_DIR,
) -> dict:
    """Classify input document text with the fine-tuned DistilBERT classifier."""
    from ml.train_distilbert import predict_with_distilbert_model

    return predict_with_distilbert_model(text, models_dir=models_dir)


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run single-document ML prediction.")
    parser.add_argument(
        "--family",
        choices=("logistic_regression", "svm", "decision_tree", "lda", "pytorch", "distilbert"),
        default="logistic_regression",
    )
    parser.add_argument("--text", type=str, help="Document text string to classify.")
    parser.add_argument("--file", type=Path, help="Path to UTF-8 text file to classify.")
    parser.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.text and not args.file:
        parser.error("Provide --text or --file.")

    input_text = args.text if args.text else args.file.read_text(encoding="utf-8")
    if args.family == "pytorch":
        prediction = predict_pytorch(input_text, models_dir=args.models_dir)
    elif args.family == "distilbert":
        prediction = predict_transformer(input_text, models_dir=args.models_dir)
    else:
        prediction = predict_classical(
            input_text, model_name=args.family, models_dir=args.models_dir
        )
    print(json.dumps(prediction, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
