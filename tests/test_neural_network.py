"""Tests for custom PyTorch neural network training, checkpointing, and prediction."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.evaluate import evaluate_predictor
from ml.train_neural_network import (
    load_pytorch_model,
    predict_with_pytorch_model,
    save_pytorch_artifacts,
    train_pytorch_classifier,
)
from ml.validate_dataset import load_jsonl


def test_pytorch_train_save_load_predict_and_evaluate(tmp_path: Path) -> None:
    processed_dir = Path("data/processed")
    train_records = load_jsonl(processed_dir / "train.jsonl")
    val_records = load_jsonl(processed_dir / "val.jsonl")
    test_records = load_jsonl(processed_dir / "test_synthetic.jsonl")

    result = train_pytorch_classifier(
        train_records,
        val_records,
        epochs=12,
        patience=5,
        min_freq=2,
        seed=42,
    )
    assert result["train_count"] == 450
    assert result["val_count"] == 150
    assert len(result["history"]) >= 1

    models_dir = tmp_path / "models"
    paths = save_pytorch_artifacts(result, models_dir)
    assert paths["checkpoint"].exists()
    assert paths["metadata"].exists()

    load_pytorch_model.cache_clear()
    pred = predict_with_pytorch_model(
        "Residential leave and license rental agreement property survey SYNTH-SURV-0001",
        models_dir=models_dir,
    )
    assert pred["category"] in {
        "Identity & KYC",
        "Banking & Finance",
        "Land & Legal / Property",
        "Personal Documents",
        "Spam / Junk",
    }
    assert 0.0 <= pred["confidence"] <= 1.0
    assert pytest.approx(sum(pred["probabilities"].values()), abs=1e-2) == 1.0

    ev = evaluate_predictor(
        test_records,
        predict_fn=lambda t: predict_with_pytorch_model(t, models_dir=models_dir),
        meta={
            "model_version": result["model_version"],
            "model_type": result["model_type"],
            "selected_config": result["config"],
            "train_macro_f1": round(result["train_macro_f1"], 4),
            "val_macro_f1": round(result["val_macro_f1"], 4),
            "train_time_s": round(result["train_time_s"], 4),
        },
    )
    assert ev["test_count"] == 150
    assert len(ev["confusion_matrix"]) == 5


def test_pytorch_predict_rejects_empty_text(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        predict_with_pytorch_model("   ", models_dir=tmp_path)
