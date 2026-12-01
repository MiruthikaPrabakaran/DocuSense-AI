"""Held-out evaluation and reporting for DocuSense AI classification models."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Iterable

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

from ml import CATEGORIES
from ml.predict import load_classical_model
from ml.validate_dataset import load_jsonl


def evaluate_classical_model(
    test_records: list[dict],
    *,
    models_dir: Path = Path("models"),
) -> dict:
    """Evaluate persisted TF-IDF + Logistic Regression model on held-out test records."""
    if not test_records:
        raise ValueError("test_records must be non-empty.")

    vectorizer, model, meta = load_classical_model(str(models_dir.resolve()))
    x_test = [str(r["clean_text"]) for r in test_records]
    y_true = [int(r["label_id"]) for r in test_records]
    label_ids = list(range(len(CATEGORIES)))

    batch_t0 = time.perf_counter()
    x_vec = vectorizer.transform(x_test)
    y_pred = model.predict(x_vec)
    batch_ms = (time.perf_counter() - batch_t0) * 1000.0

    # Measure single-document inference latency across test items
    single_latencies_ms: list[float] = []
    for text in x_test:
        t0 = time.perf_counter()
        _ = model.predict_proba(vectorizer.transform([text]))
        single_latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    acc = float(accuracy_score(y_true, y_pred))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=label_ids, average="macro", zero_division=0
    )
    weighted_p, weighted_r, weighted_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=label_ids, average="weighted", zero_division=0
    )
    per_p, per_r, per_f1, per_sup = precision_recall_fscore_support(
        y_true, y_pred, labels=label_ids, average=None, zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=label_ids).tolist()

    per_class = {
        CATEGORIES[idx]: {
            "precision": round(float(per_p[idx]), 4),
            "recall": round(float(per_r[idx]), 4),
            "f1": round(float(per_f1[idx]), 4),
            "support": int(per_sup[idx]),
        }
        for idx in label_ids
    }

    misclassified = [
        {
            "doc_id": rec["doc_id"],
            "template_id": rec["template_id"],
            "true_category": CATEGORIES[int(rec["label_id"])],
            "predicted_category": CATEGORIES[int(pred)],
        }
        for rec, pred in zip(test_records, y_pred)
        if int(rec["label_id"]) != int(pred)
    ]

    return {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_version": meta.get("model_version", "tfidf-logreg-v1.0"),
        "model_type": meta.get("model_type", "TF-IDF + LogisticRegression"),
        "evaluation_scope": "Synthetic Unseen-Template Test Split (does not represent real-world generalization)",
        "test_count": len(test_records),
        "selected_config": meta.get("selected_config"),
        "train_macro_f1": meta.get("train_macro_f1"),
        "val_macro_f1": meta.get("val_macro_f1"),
        "train_time_s": meta.get("train_time_s"),
        "metrics": {
            "accuracy": round(acc, 4),
            "macro_precision": round(float(macro_p), 4),
            "macro_recall": round(float(macro_r), 4),
            "macro_f1": round(float(macro_f1), 4),
            "weighted_precision": round(float(weighted_p), 4),
            "weighted_recall": round(float(weighted_r), 4),
            "weighted_f1": round(float(weighted_f1), 4),
        },
        "per_class": per_class,
        "confusion_matrix_labels": list(CATEGORIES),
        "confusion_matrix": cm,
        "latency_ms": {
            "batch_total_ms": round(batch_ms, 3),
            "single_doc_mean_ms": round(float(np.mean(single_latencies_ms)), 3),
            "single_doc_p95_ms": round(float(np.percentile(single_latencies_ms, 95)), 3),
        },
        "misclassified_count": len(misclassified),
        "misclassified_samples": misclassified[:20],
        "classification_report_text": classification_report(
            y_true, y_pred, labels=label_ids, target_names=list(CATEGORIES), digits=4, zero_division=0
        ),
    }


def _format_markdown_report(eval_data: dict) -> str:
    m = eval_data["metrics"]
    lines = [
        "# Logistic Regression Evaluation Report (Held-Out Synthetic Unseen Templates)",
        "",
        f"- **Model:** `{eval_data['model_version']}` ({eval_data['model_type']})",
        f"- **Evaluated At (UTC):** `{eval_data['evaluated_at_utc']}`",
        f"- **Scope Caveat:** {eval_data['evaluation_scope']}",
        f"- **Test Records:** `{eval_data['test_count']}`",
        f"- **Train / Val Macro F1:** `{eval_data.get('train_macro_f1')}` / `{eval_data.get('val_macro_f1')}`",
        f"- **Training Time:** `{eval_data.get('train_time_s')} s` | "
        f"**Mean Single-Doc Latency:** `{eval_data['latency_ms']['single_doc_mean_ms']} ms`",
        "",
        "## Summary Metrics",
        "",
        "| Metric | Score |",
        "| :--- | :---: |",
        f"| Accuracy | `{m['accuracy']:.4f}` |",
        f"| Macro Precision | `{m['macro_precision']:.4f}` |",
        f"| Macro Recall | `{m['macro_recall']:.4f}` |",
        f"| Macro F1 | `{m['macro_f1']:.4f}` |",
        f"| Weighted F1 | `{m['weighted_f1']:.4f}` |",
        "",
        "## Per-Class Metrics",
        "",
        "| Category | Precision | Recall | F1-Score | Support |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for cat in CATEGORIES:
        c = eval_data["per_class"][cat]
        lines.append(
            f"| {cat} | `{c['precision']:.4f}` | `{c['recall']:.4f}` | `{c['f1']:.4f}` | `{c['support']}` |"
        )

    lines.extend(["", "## Confusion Matrix (Rows = True, Cols = Predicted)", ""])
    short_cols = ["KYC", "Fin", "Prop", "Pers", "Spam"]
    lines.append("| True \\ Pred | " + " | ".join(short_cols) + " |")
    lines.append("| :--- | " + " | ".join([":---:"] * 5) + " |")
    for cat, row in zip(CATEGORIES, eval_data["confusion_matrix"]):
        lines.append(f"| {cat} | " + " | ".join(str(v) for v in row) + " |")

    lines.extend(["", f"Misclassified test records: `{eval_data['misclassified_count']}`"])
    return "\n".join(lines) + "\n"


def save_evaluation_results(eval_data: dict, results_dir: Path) -> tuple[Path, Path]:
    """Save JSON metrics and Markdown summary report under `results/`."""
    results_dir.mkdir(parents=True, exist_ok=True)
    json_path = results_dir / "logistic_regression_eval.json"
    md_path = results_dir / "logistic_regression_report.md"

    json_path.write_text(json.dumps(eval_data, indent=2), encoding="utf-8")
    md_path.write_text(_format_markdown_report(eval_data), encoding="utf-8")
    return json_path, md_path


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate saved classical classifier on test split.")
    parser.add_argument(
        "--test-file",
        type=Path,
        default=Path("data/processed/test_synthetic.jsonl"),
        help="Path to held-out test JSONL.",
    )
    parser.add_argument("--models-dir", type=Path, default=Path("models"))
    parser.add_argument("--results-dir", type=Path, default=Path("results"))
    args = parser.parse_args(list(argv) if argv is not None else None)

    test_records = load_jsonl(args.test_file)
    eval_data = evaluate_classical_model(test_records, models_dir=args.models_dir)
    json_path, md_path = save_evaluation_results(eval_data, args.results_dir)

    print(eval_data["classification_report_text"])
    print("Confusion Matrix:")
    for row in eval_data["confusion_matrix"]:
        print(" ", row)
    print(f"Saved evaluation results -> {json_path} and {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
