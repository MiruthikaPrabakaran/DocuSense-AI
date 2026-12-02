"""Classical ML training and validation-based model selection for DocuSense AI.

Supports TF-IDF + Logistic Regression, TF-IDF + Calibrated Linear SVM,
TF-IDF + Decision Tree, and TF-IDF + TruncatedSVD + Linear Discriminant
Analysis (LDA). All vectorizers and reducers are fit strictly on `train`,
hyperparameters are selected strictly on `val`, and artifacts are saved under
`models/` (git-ignored).
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any, Callable, Iterable

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from ml import CATEGORIES
from ml.validate_dataset import load_jsonl

DEFAULT_SEED = 42
CLASSICAL_MODELS: tuple[str, ...] = (
    "logistic_regression",
    "svm",
    "decision_tree",
    "lda",
)

MODEL_METADATA_NAMES = {
    "logistic_regression": ("tfidf-logreg-v1.0", "TF-IDF + LogisticRegression"),
    "svm": ("tfidf-svm-v1.0", "TF-IDF + Calibrated LinearSVC"),
    "decision_tree": ("tfidf-dt-v1.0", "TF-IDF + DecisionTreeClassifier"),
    "lda": ("tfidf-svd-lda-v1.0", "TF-IDF + TruncatedSVD + LDA"),
}


@dataclass(frozen=True)
class CandidateConfig:
    """Hyperparameter candidate evaluated on the validation split."""

    ngram_range: tuple[int, int]
    min_df: int
    max_features: int
    sublinear_tf: bool
    c_value: float = 1.0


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


def _artifact_paths(models_dir: Path, model_name: str) -> dict[str, Path]:
    if model_name == "logistic_regression":
        return {
            "vectorizer": models_dir / "tfidf_vectorizer.joblib",
            "model": models_dir / "logistic_regression.joblib",
            "metadata": models_dir / "logistic_regression_meta.json",
        }
    return {
        "vectorizer": models_dir / f"{model_name}_vectorizer.joblib",
        "model": models_dir / f"{model_name}.joblib",
        "metadata": models_dir / f"{model_name}_meta.json",
    }


def _evaluate_candidate(
    x_train: list[str],
    y_train: list[int],
    x_val: list[str],
    y_val: list[int],
    *,
    ngram_range: tuple[int, int],
    min_df: int,
    max_features: int,
    sublinear_tf: bool,
    estimator_factory: Callable[[int, int], Any],
    extra_config: dict[str, Any],
) -> tuple[TfidfVectorizer, Any, dict[str, Any]]:
    t0 = time.perf_counter()
    vectorizer = TfidfVectorizer(
        ngram_range=ngram_range,
        min_df=min_df,
        max_features=max_features,
        sublinear_tf=sublinear_tf,
        lowercase=True,
    )
    x_train_vec = vectorizer.fit_transform(x_train)
    x_val_vec = vectorizer.transform(x_val)

    estimator = estimator_factory(x_train_vec.shape[0], x_train_vec.shape[1])
    estimator.fit(x_train_vec, y_train)
    train_time_s = time.perf_counter() - t0

    train_pred = estimator.predict(x_train_vec)
    val_pred = estimator.predict(x_val_vec)

    train_acc = float(accuracy_score(y_train, train_pred))
    train_f1 = float(f1_score(y_train, train_pred, average="macro"))
    val_acc = float(accuracy_score(y_val, val_pred))
    val_f1 = float(f1_score(y_val, val_pred, average="macro"))

    trial = {
        "config": {
            "ngram_range": list(ngram_range),
            "min_df": min_df,
            "max_features": max_features,
            "sublinear_tf": sublinear_tf,
            **extra_config,
        },
        "vocab_size": len(vectorizer.vocabulary_),
        "train_accuracy": round(train_acc, 4),
        "train_macro_f1": round(train_f1, 4),
        "val_accuracy": round(val_acc, 4),
        "val_macro_f1": round(val_f1, 4),
        "train_time_s": round(train_time_s, 4),
    }
    metrics = {
        "train_accuracy": train_acc,
        "train_macro_f1": train_f1,
        "val_accuracy": val_acc,
        "val_macro_f1": val_f1,
        "train_time_s": train_time_s,
        "vocab_size": len(vectorizer.vocabulary_),
        "trial": trial,
    }
    return vectorizer, estimator, metrics


def train_logistic_regression(
    train_records: list[dict],
    val_records: list[dict],
    *,
    candidates: tuple[CandidateConfig, ...] = DEFAULT_CANDIDATES,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Train candidate TF-IDF + Logistic Regression models and pick the best on `val`."""
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    x_train, y_train = _extract_xy(train_records)
    x_val, y_val = _extract_xy(val_records)

    best_bundle: dict | None = None
    selection_trials: list[dict] = []

    for cfg in candidates:
        vectorizer, clf, m = _evaluate_candidate(
            x_train,
            y_train,
            x_val,
            y_val,
            ngram_range=cfg.ngram_range,
            min_df=cfg.min_df,
            max_features=cfg.max_features,
            sublinear_tf=cfg.sublinear_tf,
            estimator_factory=lambda _n, _d, c=cfg.c_value: LogisticRegression(
                C=c, max_iter=1000, random_state=seed
            ),
            extra_config={"c_value": cfg.c_value},
        )
        selection_trials.append(m["trial"])

        if best_bundle is None or (m["val_macro_f1"], m["val_accuracy"], -cfg.c_value) > (
            best_bundle["val_macro_f1"],
            best_bundle["val_accuracy"],
            -best_bundle["tie_break"],
        ):
            best_bundle = {
                "vectorizer": vectorizer,
                "model": clf,
                "config": m["trial"]["config"],
                "tie_break": cfg.c_value,
                "vocab_size": m["vocab_size"],
                "train_accuracy": m["train_accuracy"],
                "train_macro_f1": m["train_macro_f1"],
                "val_accuracy": m["val_accuracy"],
                "val_macro_f1": m["val_macro_f1"],
                "train_time_s": m["train_time_s"],
            }

    assert best_bundle is not None
    model_version, model_type = MODEL_METADATA_NAMES["logistic_regression"]
    return {
        "model_name": "logistic_regression",
        "model_version": model_version,
        "model_type": model_type,
        "categories": list(CATEGORIES),
        "seed": seed,
        "train_count": len(train_records),
        "val_count": len(val_records),
        "selection_trials": selection_trials,
        **best_bundle,
    }


def train_svm(
    train_records: list[dict],
    val_records: list[dict],
    *,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Train candidate TF-IDF + Calibrated LinearSVC models and pick best on `val`."""
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    x_train, y_train = _extract_xy(train_records)
    x_val, y_val = _extract_xy(val_records)
    min_class_count = min(Counter(y_train).values())
    cv_folds = max(2, min(3, min_class_count))

    svm_grid = [
        ((1, 1), 2, 10000, 0.5),
        ((1, 1), 2, 10000, 1.0),
        ((1, 2), 2, 15000, 0.25),
        ((1, 2), 2, 15000, 0.5),
        ((1, 2), 2, 15000, 1.0),
        ((1, 2), 2, 15000, 2.0),
        ((1, 2), 1, 20000, 1.0),
    ]

    best_bundle: dict | None = None
    selection_trials: list[dict] = []

    for ngram_range, min_df, max_features, c_val in svm_grid:
        def _factory(_n: int, _d: int, c: float = c_val) -> CalibratedClassifierCV:
            base_svc = LinearSVC(C=c, random_state=seed, max_iter=3000)
            return CalibratedClassifierCV(estimator=base_svc, cv=cv_folds, method="sigmoid")

        vectorizer, clf, m = _evaluate_candidate(
            x_train,
            y_train,
            x_val,
            y_val,
            ngram_range=ngram_range,
            min_df=min_df,
            max_features=max_features,
            sublinear_tf=True,
            estimator_factory=_factory,
            extra_config={"c_value": c_val, "calibration_cv": cv_folds},
        )
        selection_trials.append(m["trial"])

        if best_bundle is None or (m["val_macro_f1"], m["val_accuracy"], -c_val) > (
            best_bundle["val_macro_f1"],
            best_bundle["val_accuracy"],
            -best_bundle["tie_break"],
        ):
            best_bundle = {
                "vectorizer": vectorizer,
                "model": clf,
                "config": m["trial"]["config"],
                "tie_break": c_val,
                "vocab_size": m["vocab_size"],
                "train_accuracy": m["train_accuracy"],
                "train_macro_f1": m["train_macro_f1"],
                "val_accuracy": m["val_accuracy"],
                "val_macro_f1": m["val_macro_f1"],
                "train_time_s": m["train_time_s"],
            }

    assert best_bundle is not None
    model_version, model_type = MODEL_METADATA_NAMES["svm"]
    return {
        "model_name": "svm",
        "model_version": model_version,
        "model_type": model_type,
        "categories": list(CATEGORIES),
        "seed": seed,
        "train_count": len(train_records),
        "val_count": len(val_records),
        "selection_trials": selection_trials,
        **best_bundle,
    }


def train_decision_tree(
    train_records: list[dict],
    val_records: list[dict],
    *,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Train candidate TF-IDF + DecisionTreeClassifier models and pick best on `val`."""
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    x_train, y_train = _extract_xy(train_records)
    x_val, y_val = _extract_xy(val_records)

    dt_grid = [
        ((1, 2), 2, 10000, max_depth, min_leaf, criterion)
        for max_depth in (8, 16, 28, None)
        for min_leaf in (1, 2, 4)
        for criterion in ("gini", "entropy")
    ]

    best_bundle: dict | None = None
    selection_trials: list[dict] = []

    for ngram_range, min_df, max_features, max_depth, min_leaf, criterion in dt_grid:
        vectorizer, clf, m = _evaluate_candidate(
            x_train,
            y_train,
            x_val,
            y_val,
            ngram_range=ngram_range,
            min_df=min_df,
            max_features=max_features,
            sublinear_tf=True,
            estimator_factory=lambda _n, _d, md=max_depth, ml=min_leaf, cr=criterion: DecisionTreeClassifier(
                max_depth=md, min_samples_leaf=ml, criterion=cr, random_state=seed
            ),
            extra_config={
                "max_depth": max_depth,
                "min_samples_leaf": min_leaf,
                "criterion": criterion,
            },
        )
        selection_trials.append(m["trial"])

        if best_bundle is None or (m["val_macro_f1"], m["val_accuracy"]) > (
            best_bundle["val_macro_f1"],
            best_bundle["val_accuracy"],
        ):
            best_bundle = {
                "vectorizer": vectorizer,
                "model": clf,
                "config": m["trial"]["config"],
                "vocab_size": m["vocab_size"],
                "train_accuracy": m["train_accuracy"],
                "train_macro_f1": m["train_macro_f1"],
                "val_accuracy": m["val_accuracy"],
                "val_macro_f1": m["val_macro_f1"],
                "train_time_s": m["train_time_s"],
            }

    assert best_bundle is not None
    model_version, model_type = MODEL_METADATA_NAMES["decision_tree"]
    return {
        "model_name": "decision_tree",
        "model_version": model_version,
        "model_type": model_type,
        "categories": list(CATEGORIES),
        "seed": seed,
        "train_count": len(train_records),
        "val_count": len(val_records),
        "selection_trials": selection_trials,
        **best_bundle,
    }


def train_lda(
    train_records: list[dict],
    val_records: list[dict],
    *,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Train TF-IDF + TruncatedSVD + LDA models without dense TF-IDF blowup."""
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    x_train, y_train = _extract_xy(train_records)
    x_val, y_val = _extract_xy(val_records)

    lda_grid = [
        ((1, 2), 2, 15000, n_comp, shrinkage)
        for n_comp in (30, 50, 80, 120)
        for shrinkage in ("auto", None)
    ]

    best_bundle: dict | None = None
    selection_trials: list[dict] = []

    for ngram_range, min_df, max_features, n_comp, shrinkage in lda_grid:
        def _factory(n_samples: int, n_features: int, k: int = n_comp, sh: str | None = shrinkage) -> Pipeline:
            safe_k = max(2, min(k, n_samples - 1, n_features - 1))
            solver = "lsqr" if sh is not None else "svd"
            return Pipeline(
                [
                    ("svd", TruncatedSVD(n_components=safe_k, random_state=seed)),
                    ("clf", LinearDiscriminantAnalysis(solver=solver, shrinkage=sh)),
                ]
            )

        vectorizer, pipe, m = _evaluate_candidate(
            x_train,
            y_train,
            x_val,
            y_val,
            ngram_range=ngram_range,
            min_df=min_df,
            max_features=max_features,
            sublinear_tf=True,
            estimator_factory=_factory,
            extra_config={
                "requested_svd_components": n_comp,
                "shrinkage": shrinkage,
            },
        )
        m["trial"]["config"]["actual_svd_components"] = int(pipe.named_steps["svd"].n_components)
        selection_trials.append(m["trial"])

        if best_bundle is None or (m["val_macro_f1"], m["val_accuracy"]) > (
            best_bundle["val_macro_f1"],
            best_bundle["val_accuracy"],
        ):
            best_bundle = {
                "vectorizer": vectorizer,
                "model": pipe,
                "config": m["trial"]["config"],
                "vocab_size": m["vocab_size"],
                "train_accuracy": m["train_accuracy"],
                "train_macro_f1": m["train_macro_f1"],
                "val_accuracy": m["val_accuracy"],
                "val_macro_f1": m["val_macro_f1"],
                "train_time_s": m["train_time_s"],
            }

    assert best_bundle is not None
    model_version, model_type = MODEL_METADATA_NAMES["lda"]
    return {
        "model_name": "lda",
        "model_version": model_version,
        "model_type": model_type,
        "categories": list(CATEGORIES),
        "seed": seed,
        "train_count": len(train_records),
        "val_count": len(val_records),
        "selection_trials": selection_trials,
        **best_bundle,
    }


def train_classical_model(
    model_name: str,
    train_records: list[dict],
    val_records: list[dict],
    *,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Dispatch training for one of the four classical ML models."""
    trainers = {
        "logistic_regression": train_logistic_regression,
        "svm": train_svm,
        "decision_tree": train_decision_tree,
        "lda": train_lda,
    }
    if model_name not in trainers:
        raise ValueError(f"Unknown classical model '{model_name}'. Expected one of {CLASSICAL_MODELS}.")
    return trainers[model_name](train_records, val_records, seed=seed)


def save_classical_artifacts(training_result: dict, models_dir: Path) -> dict[str, Path]:
    """Persist fitted TF-IDF vectorizer, classical model, and metadata JSON."""
    models_dir.mkdir(parents=True, exist_ok=True)
    model_name = training_result.get("model_name", "logistic_regression")
    paths = _artifact_paths(models_dir, model_name)

    joblib.dump(training_result["vectorizer"], paths["vectorizer"])
    joblib.dump(training_result["model"], paths["model"])

    metadata = {
        "model_name": model_name,
        "model_version": training_result["model_version"],
        "model_type": training_result.get("model_type", "TF-IDF + LogisticRegression"),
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
    paths["metadata"].write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return paths


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Train classical ML document classifiers on DocuSense AI splits."
    )
    parser.add_argument(
        "--model",
        choices=(*CLASSICAL_MODELS, "all"),
        default="logistic_regression",
        help="Which classical model to train (or 'all').",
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

    targets = CLASSICAL_MODELS if args.model == "all" else (args.model,)
    for name in targets:
        result = train_classical_model(name, train_records, val_records, seed=args.seed)
        paths = save_classical_artifacts(result, args.models_dir)
        print(f"[{name}] Selected: {result['model_version']} config={result['config']}")
        print(
            f"         Train acc={result['train_accuracy']:.4f} macro_f1={result['train_macro_f1']:.4f} | "
            f"Val acc={result['val_accuracy']:.4f} macro_f1={result['val_macro_f1']:.4f}"
        )
        print(f"         Saved: { {k: str(v) for k, v in paths.items()} }")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
