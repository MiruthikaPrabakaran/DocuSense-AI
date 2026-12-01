"""Tests for TF-IDF + Logistic Regression training, saving, inference, and evaluation."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.evaluate import evaluate_classical_model, save_evaluation_results
from ml.predict import load_classical_model, predict_classical
from ml.train_classical import save_classical_artifacts, train_logistic_regression
from ml.validate_dataset import load_jsonl


def test_train_save_predict_and_evaluate_pipeline(tmp_path: Path) -> None:
    processed_dir = Path("data/processed")
    train_records = load_jsonl(processed_dir / "train.jsonl")
    val_records = load_jsonl(processed_dir / "val.jsonl")
    test_records = load_jsonl(processed_dir / "test_synthetic.jsonl")

    result = train_logistic_regression(train_records, val_records, seed=42)
    assert result["train_count"] == 450
    assert result["val_count"] == 150
    assert 0.0 <= result["val_macro_f1"] <= 1.0

    models_dir = tmp_path / "models"
    paths = save_classical_artifacts(result, models_dir)
    assert paths["vectorizer"].exists()
    assert paths["model"].exists()
    assert paths["metadata"].exists()

    load_classical_model.cache_clear()
    pred = predict_classical(
        "Aurelia National Bank monthly savings statement IFSC SYNTH0000000 account XXXX-XXXX-XXXX",
        models_dir=models_dir,
    )
    assert pred["category"] == "Banking & Finance"
    assert 0.0 <= pred["confidence"] <= 1.0
    assert pytest.approx(sum(pred["probabilities"].values()), abs=1e-2) == 1.0
    assert pred["latency_ms"] >= 0.0

    eval_data = evaluate_classical_model(test_records, models_dir=models_dir)
    assert eval_data["test_count"] == 150
    assert len(eval_data["confusion_matrix"]) == 5
    assert all(len(row) == 5 for row in eval_data["confusion_matrix"])

    results_dir = tmp_path / "results"
    json_path, md_path = save_evaluation_results(eval_data, results_dir)
    assert json_path.exists()
    assert md_path.exists()


def test_predict_classical_rejects_empty_text(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        predict_classical("   \n\t  ", models_dir=tmp_path)
