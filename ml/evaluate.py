"""Held-out evaluation and cross-model comparison for DocuSense AI classifiers."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Callable, Iterable

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)

from ml import CATEGORIES
from ml.predict import load_classical_model, predict_classical, predict_pytorch, predict_transformer
from ml.train_classical import CLASSICAL_MODELS
from ml.validate_dataset import load_jsonl


def compute_evaluation_metrics(
    test_records: list[dict],
    *,
    y_pred: list[int],
    single_latencies_ms: list[float],
    batch_ms: float,
    model_version: str,
    model_type: str,
    meta: dict | None = None,
) -> dict:
    """Compute standardized metrics, confusion matrix, and error summary."""
    meta = meta or {}
    y_true = [int(r["label_id"]) for r in test_records]
    label_ids = list(range(len(CATEGORIES)))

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
        "model_version": model_version,
        "model_type": model_type,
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


def evaluate_classical_model(
    test_records: list[dict],
    *,
    model_name: str = "logistic_regression",
    models_dir: Path = Path("models"),
) -> dict:
    """Evaluate a persisted classical ML model on held-out test records."""
    if not test_records:
        raise ValueError("test_records must be non-empty.")

    vectorizer, model, meta = load_classical_model(str(models_dir.resolve()), model_name)
    x_test = [str(r["clean_text"]) for r in test_records]

    batch_t0 = time.perf_counter()
    x_vec = vectorizer.transform(x_test)
    y_pred = [int(c) for c in model.predict(x_vec)]
    batch_ms = (time.perf_counter() - batch_t0) * 1000.0

    single_latencies_ms: list[float] = []
    for text in x_test:
        res = predict_classical(text, model_name=model_name, models_dir=models_dir)
        single_latencies_ms.append(float(res["latency_ms"]))

    return compute_evaluation_metrics(
        test_records,
        y_pred=y_pred,
        single_latencies_ms=single_latencies_ms,
        batch_ms=batch_ms,
        model_version=str(meta.get("model_version", f"{model_name}-v1.0")),
        model_type=str(meta.get("model_type", model_name)),
        meta=meta,
    )


def evaluate_predictor(
    test_records: list[dict],
    *,
    predict_fn: Callable[[str], dict],
    meta: dict,
) -> dict:
    """Evaluate any single-document prediction callable (PyTorch / DistilBERT)."""
    if not test_records:
        raise ValueError("test_records must be non-empty.")

    y_pred: list[int] = []
    single_latencies_ms: list[float] = []
    t_start = time.perf_counter()
    for rec in test_records:
        pred = predict_fn(str(rec["clean_text"]))
        y_pred.append(int(pred["label_id"]))
        single_latencies_ms.append(float(pred["latency_ms"]))
    batch_ms = (time.perf_counter() - t_start) * 1000.0

    return compute_evaluation_metrics(
        test_records,
        y_pred=y_pred,
        single_latencies_ms=single_latencies_ms,
        batch_ms=batch_ms,
        model_version=str(meta.get("model_version", "unknown")),
        model_type=str(meta.get("model_type", "unknown")),
        meta=meta,
    )


def _format_markdown_report(eval_data: dict, title: str) -> str:
    m = eval_data["metrics"]
    lines = [
        f"# {title}",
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


def save_evaluation_results(
    eval_data: dict,
    results_dir: Path,
    *,
    stem: str = "logistic_regression",
    title: str = "Logistic Regression Evaluation Report (Held-Out Synthetic Unseen Templates)",
) -> tuple[Path, Path]:
    """Save JSON metrics and Markdown summary report under `results/`."""
    results_dir.mkdir(parents=True, exist_ok=True)
    json_path = results_dir / f"{stem}_eval.json"
    md_path = results_dir / f"{stem}_report.md"

    json_path.write_text(json.dumps(eval_data, indent=2), encoding="utf-8")
    md_path.write_text(_format_markdown_report(eval_data, title), encoding="utf-8")
    return json_path, md_path


def build_comparison_report(evaluations: list[dict], results_dir: Path) -> tuple[Path, Path]:
    """Write a unified comparison table across all evaluated models."""
    results_dir.mkdir(parents=True, exist_ok=True)
    json_path = results_dir / "model_comparison.json"
    md_path = results_dir / "model_comparison.md"

    json_path.write_text(json.dumps({"models": evaluations}, indent=2), encoding="utf-8")

    lines = [
        "# DocuSense AI — Model Evaluation Comparison",
        "",
        "> **Evaluation Scope:** Held-out synthetic unseen-template test split (`150` docs). "
        "Does **not** imply real-world generalization without real-document evaluation.",
        "",
        "| Model | Train Macro F1 | Val Macro F1 | Test Accuracy | Test Macro F1 | Macro Prec | Macro Rec | Train Time (s) | Mean Latency (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for ev in evaluations:
        m = ev["metrics"]
        lines.append(
            f"| {ev['model_type']} (`{ev['model_version']}`) | "
            f"`{ev.get('train_macro_f1')}` | `{ev.get('val_macro_f1')}` | "
            f"`{m['accuracy']:.4f}` | `{m['macro_f1']:.4f}` | "
            f"`{m['macro_precision']:.4f}` | `{m['macro_recall']:.4f}` | "
            f"`{ev.get('train_time_s')}` | `{ev['latency_ms']['single_doc_mean_ms']}` |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate saved classifiers on test split.")
    parser.add_argument(
        "--model",
        choices=(*CLASSICAL_MODELS, "pytorch", "distilbert", "all_classical", "all"),
        default="logistic_regression",
    )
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
    evaluated: list[dict] = []

    if args.model in (*CLASSICAL_MODELS, "all_classical", "all"):
        classical_targets = (
            CLASSICAL_MODELS if args.model in ("all_classical", "all") else (args.model,)
        )
        for name in classical_targets:
            ev = evaluate_classical_model(
                test_records, model_name=name, models_dir=args.models_dir
            )
            save_evaluation_results(
                ev,
                args.results_dir,
                stem=name,
                title=f"{ev['model_type']} Evaluation Report (Held-Out Synthetic Unseen Templates)",
            )
            evaluated.append(ev)
            print(f"=== {ev['model_type']} ===")
            print(ev["classification_report_text"])

    if args.model in ("pytorch", "all"):
        meta_path = args.models_dir / "pytorch_mlp_meta.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            ev = evaluate_predictor(
                test_records,
                predict_fn=lambda t: predict_pytorch(t, models_dir=args.models_dir),
                meta=meta,
            )
            save_evaluation_results(
                ev,
                args.results_dir,
                stem="pytorch_mlp",
                title="PyTorch Neural Network Evaluation Report (Held-Out Synthetic Unseen Templates)",
            )
            evaluated.append(ev)
            print(f"=== {ev['model_type']} ===")
            print(ev["classification_report_text"])

    if args.model in ("distilbert", "all"):
        meta_path = args.models_dir / "distilbert_meta.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            ev = evaluate_predictor(
                test_records,
                predict_fn=lambda t: predict_transformer(t, models_dir=args.models_dir),
                meta=meta,
            )
            save_evaluation_results(
                ev,
                args.results_dir,
                stem="distilbert",
                title="DistilBERT Evaluation Report (Held-Out Synthetic Unseen Templates)",
            )
            evaluated.append(ev)
            print(f"=== {ev['model_type']} ===")
            print(ev["classification_report_text"])

    if len(evaluated) > 1:
        json_cmp, md_cmp = build_comparison_report(evaluated, args.results_dir)
        print(f"Saved model comparison -> {json_cmp} and {md_cmp}")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
