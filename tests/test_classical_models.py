"""Tests for SVM, Decision Tree, and TruncatedSVD + LDA classical pipelines."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.evaluate import build_comparison_report, evaluate_classical_model
from ml.predict import load_classical_model, predict_classical
from ml.train_classical import (
    CLASSICAL_MODELS,
    save_classical_artifacts,
    train_classical_model,
)
from ml.validate_dataset import load_jsonl


@pytest.mark.parametrize("model_name", CLASSICAL_MODELS)
def test_classical_model_train_save_predict_and_evaluate(
    model_name: str, tmp_path: Path
) -> None:
    processed_dir = Path("data/processed")
    train_records = load_jsonl(processed_dir / "train.jsonl")
    val_records = load_jsonl(processed_dir / "val.jsonl")
    test_records = load_jsonl(processed_dir / "test_synthetic.jsonl")

    result = train_classical_model(model_name, train_records, val_records, seed=42)
    assert result["train_count"] == 450
    assert result["val_count"] == 150

    models_dir = tmp_path / "models"
    paths = save_classical_artifacts(result, models_dir)
    assert all(p.exists() for p in paths.values())

    load_classical_model.cache_clear()
    pred = predict_classical(
        "Aurelia National Bank monthly statement IFSC SYNTH0000000 account XXXX-XXXX-XXXX",
        model_name=model_name,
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

    ev = evaluate_classical_model(
        test_records, model_name=model_name, models_dir=models_dir
    )
    assert ev["test_count"] == 150
    assert len(ev["confusion_matrix"]) == 5

    if model_name == "lda":
        assert "actual_svd_components" in result["config"]
        assert result["config"]["actual_svd_components"] <= 120


def test_build_comparison_report_writes_files(tmp_path: Path) -> None:
    processed_dir = Path("data/processed")
    train_records = load_jsonl(processed_dir / "train.jsonl")
    val_records = load_jsonl(processed_dir / "val.jsonl")
    test_records = load_jsonl(processed_dir / "test_synthetic.jsonl")

    evals = []
    models_dir = tmp_path / "models"
    for name in ("logistic_regression", "lda"):
        res = train_classical_model(name, train_records, val_records, seed=42)
        save_classical_artifacts(res, models_dir)
        load_classical_model.cache_clear()
        evals.append(
            evaluate_classical_model(test_records, model_name=name, models_dir=models_dir)
        )

    json_path, md_path = build_comparison_report(evals, tmp_path / "results")
    assert json_path.exists()
    assert md_path.exists()
