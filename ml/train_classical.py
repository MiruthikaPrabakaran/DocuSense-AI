"""TF-IDF + Logistic Regression training and validation-based model selection.

Day 1 baseline implementation: fits TF-IDF strictly on the training split,
selects hyperparameters exclusively on the validation split, and persists the
selected vectorizer and Logistic Regression model under `models/`.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Iterable

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

from ml import CATEGORIES
from ml.validate_dataset import load_jsonl

MODEL_VERSION = "tfidf-logreg-v1.0"
DEFAULT_SEED = 42


@dataclass(frozen=True)
class CandidateConfig:
    """Hyperparameter candidate evaluated on the validation split."""

    ngram_range: tuple[int, int]
    min_df: int
    max_features: int
    sublinear_tf: bool
    c_value: float


DEFAULT_CANDIDATES: tuple[CandidateConfig, ...] = (
    CandidateConfig((1, 1), min_df=2, max_features=10000, sublinear_tf=True, c_value=0.5),
    CandidateConfig((1, 1), min_df=2, max_features=10000, sublinear_tf=True, c_value=1.0),
    CandidateConfig((1, 1), min_df=2, max_features=10000, sublinear_tf=True, c_value=2.0),
    CandidateConfig((1, 2), min_df=2, max_features=15000, sublinear_tf=True, c_value=0.5),
    CandidateConfig((1, 2), min_df=2, max_features=15000, sublinear_tf=True, c_value=1.0),
    CandidateConfig((1, 2), min_df=2, max_features=15000, sublinear_tf=True, c_value=2.0),
    CandidateConfig((1, 2), min_df=2, max_features=15000, sublinear_tf=True, c_value=5.0),
    CandidateConfig((1, 2), min_df=1, max_features=20000, sublinear_tf=True, c_value=1.0),
)


def _extract_xy(records: list[dict]) -> tuple[list[str], list[int]]:
    texts = [str(r["clean_text"]) for r in records]
    labels = [int(r["label_id"]) for r in records]
    return texts, labels


def train_logistic_regression(
    train_records: list[dict],
    val_records: list[dict],
    *,
    candidates: tuple[CandidateConfig, ...] = DEFAULT_CANDIDATES,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Train candidate TF-IDF + Logistic Regression models and pick the best on `val`.

    Returns the fitted vectorizer, classifier, validation selection history,
    and training summary without touching any held-out test records.
    """
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    x_train, y_train = _extract_xy(train_records)
    x_val, y_val = _extract_xy(val_records)

    best_bundle: dict | None = None
    selection_trials: list[dict] = []

    for cfg in candidates:
        t0 = time.perf_counter()
        vectorizer = TfidfVectorizer(
            ngram_range=cfg.ngram_range,
            min_df=cfg.min_df,
            max_features=cfg.max_features,
            sublinear_tf=cfg.sublinear_tf,
            lowercase=True,
        )
        x_train_vec = vectorizer.fit_transform(x_train)
        x_val_vec = vectorizer.transform(x_val)

        clf = LogisticRegression(
            C=cfg.c_value,
            max_iter=1000,
            random_state=seed,
        )
        clf.fit(x_train_vec, y_train)
        train_time_s = time.perf_counter() - t0

        train_pred = clf.predict(x_train_vec)
        val_pred = clf.predict(x_val_vec)

        train_acc = float(accuracy_score(y_train, train_pred))
        train_f1 = float(f1_score(y_train, train_pred, average="macro"))
        val_acc = float(accuracy_score(y_val, val_pred))
        val_f1 = float(f1_score(y_val, val_pred, average="macro"))

        trial = {
            "config": {
                **asdict(cfg),
                "ngram_range": list(cfg.ngram_range),
            },
            "vocab_size": len(vectorizer.vocabulary_),
            "train_accuracy": round(train_acc, 4),
            "train_macro_f1": round(train_f1, 4),
            "val_accuracy": round(val_acc, 4),
            "val_macro_f1": round(val_f1, 4),
            "train_time_s": round(train_time_s, 4),
        }
        selection_trials.append(trial)

        if best_bundle is None or (val_f1, val_acc, -cfg.c_value) > (
            best_bundle["val_macro_f1"],
            best_bundle["val_accuracy"],
            -best_bundle["c_value"],
        ):
            best_bundle = {
                "vectorizer": vectorizer,
                "model": clf,
                "config": trial["config"],
                "c_value": cfg.c_value,
                "vocab_size": len(vectorizer.vocabulary_),
                "train_accuracy": train_acc,
                "train_macro_f1": train_f1,
                "val_accuracy": val_acc,
                "val_macro_f1": val_f1,
                "train_time_s": train_time_s,
            }

    assert best_bundle is not None
    return {
        "model_version": MODEL_VERSION,
        "categories": list(CATEGORIES),
        "seed": seed,
        "train_count": len(train_records),
        "val_count": len(val_records),
        "selection_trials": selection_trials,
        **best_bundle,
    }


def save_classical_artifacts(training_result: dict, models_dir: Path) -> dict[str, Path]:
    """Persist fitted TF-IDF vectorizer, Logistic Regression model, and metadata."""
    models_dir.mkdir(parents=True, exist_ok=True)
    vectorizer_path = models_dir / "tfidf_vectorizer.joblib"
    model_path = models_dir / "logistic_regression.joblib"
    meta_path = models_dir / "logistic_regression_meta.json"

    joblib.dump(training_result["vectorizer"], vectorizer_path)
    joblib.dump(training_result["model"], model_path)

    metadata = {
        "model_version": training_result["model_version"],
        "model_type": "TF-IDF + LogisticRegression",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": training_result["seed"],
        "categories": training_result["categories"],
        "train_count": training_result["train_count"],
        "val_count": training_result["val_count"],
        "selected_config": training_result["config"],
        "vocab_size": training_result["vocab_size"],
        "train_accuracy": round(training_result["train_accuracy"], 4),
        "train_macro_f1": round(training_result["train_macro_f1"], 4),
        "val_accuracy": round(training_result["val_accuracy"], 4),
        "val_macro_f1": round(training_result["val_macro_f1"], 4),
        "train_time_s": round(training_result["train_time_s"], 4),
        "selection_trials": training_result["selection_trials"],
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {
        "vectorizer": vectorizer_path,
        "model": model_path,
        "metadata": meta_path,
    }


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Train TF-IDF + Logistic Regression baseline on DocuSense AI splits."
    )
    parser.add_argument(
        "--processed-dir",
        type=Path,
        default=Path("data/processed"),
        help="Directory containing train.jsonl and val.jsonl.",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("models"),
        help="Directory where trained artifacts will be saved.",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(list(argv) if argv is not None else None)

    train_records = load_jsonl(args.processed_dir / "train.jsonl")
    val_records = load_jsonl(args.processed_dir / "val.jsonl")

    result = train_logistic_regression(train_records, val_records, seed=args.seed)
    paths = save_classical_artifacts(result, args.models_dir)

    print(f"Model selected: {result['model_version']} config={result['config']}")
    print(
        f"Train acc={result['train_accuracy']:.4f} macro_f1={result['train_macro_f1']:.4f} | "
        f"Val acc={result['val_accuracy']:.4f} macro_f1={result['val_macro_f1']:.4f}"
    )
    print(f"Saved artifacts: { {k: str(v) for k, v in paths.items()} }")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
