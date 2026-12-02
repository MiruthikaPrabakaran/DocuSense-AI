"""ML classification service wrapping `ml.predict` for FastAPI."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.core.config import Settings
from ml.predict import (
    load_classical_model,
    predict_classical,
    predict_pytorch,
    predict_transformer,
)


def classify_document_text(
    text: str,
    *,
    settings: Settings,
    model_family: str = "logistic_regression",
) -> dict:
    """Run inference using the selected trained ML/DL model family."""
    if model_family == "pytorch":
        return predict_pytorch(text, models_dir=settings.models_dir)
    if model_family == "distilbert":
        return predict_transformer(text, models_dir=settings.models_dir)
    return predict_classical(text, model_name=model_family, models_dir=settings.models_dir)


def get_classifier_health(settings: Settings) -> tuple[bool, str | None]:
    """Check whether the default Logistic Regression model is loadable."""
    try:
        _, _, meta = load_classical_model(
            str(settings.models_dir.resolve()), "logistic_regression"
        )
        return True, str(meta.get("model_version", "tfidf-logreg-v1.0"))
    except FileNotFoundError:
        return False, None


def list_model_reports(settings: Settings) -> dict:
    """Return saved model comparison metrics if available under `results/`."""
    cmp_path = settings.results_dir / "model_comparison.json"
    if cmp_path.exists():
        return json.loads(cmp_path.read_text(encoding="utf-8"))
    return {"models": []}
