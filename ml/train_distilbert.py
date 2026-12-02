"""Fine-tuned DistilBERT document classification pipeline (Transformers + PyTorch).

Supports fine-tuning `distilbert-base-uncased` (or a custom DistilBertConfig in
unit tests), logs sequence-length and truncation statistics, tracks per-epoch
overfitting gaps, saves Hugging Face model/tokenizer checkpoints under
`models/distilbert/`, and exposes `predict_with_distilbert_model`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import random
import sys
import time
from typing import Iterable

import numpy as np
from sklearn.metrics import accuracy_score, f1_score
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from transformers import (
    DistilBertConfig,
    DistilBertForSequenceClassification,
    DistilBertTokenizerFast,
)

from ml import CATEGORIES, ID_TO_CATEGORY
from ml.preprocessing import normalize_text
from ml.validate_dataset import load_jsonl

DEFAULT_MODEL_NAME = "distilbert-base-uncased"
MODEL_VERSION = "distilbert-finetuned-v1.0"
DEFAULT_SEED = 42


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def compute_truncation_stats(
    texts: list[str],
    tokenizer: DistilBertTokenizerFast,
    max_length: int,
) -> dict:
    """Measure exact token lengths and percentage of truncated documents."""
    raw_lengths = [
        len(tokenizer.encode(text, add_special_tokens=True, truncation=False))
        for text in texts
    ]
    truncated = sum(1 for length in raw_lengths if length > max_length)
    total = max(1, len(raw_lengths))
    return {
        "max_length": max_length,
        "doc_count": len(raw_lengths),
        "min_tokens": min(raw_lengths) if raw_lengths else 0,
        "max_tokens": max(raw_lengths) if raw_lengths else 0,
        "mean_tokens": round(sum(raw_lengths) / total, 2),
        "truncated_count": truncated,
        "truncated_pct": round((truncated / total) * 100.0, 2),
    }


class TokenizedDocDataset(Dataset):
    """Dataset of pre-tokenized variable-length DistilBERT inputs."""

    def __init__(
        self,
        records: list[dict],
        tokenizer: DistilBertTokenizerFast,
        max_length: int,
    ) -> None:
        texts = [str(r["clean_text"]) for r in records]
        enc = tokenizer(texts, truncation=True, max_length=max_length, padding=False)
        self.input_ids = enc["input_ids"]
        self.attention_mask = enc["attention_mask"]
        self.labels = [int(r["label_id"]) for r in records]

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, idx: int) -> dict:
        return {
            "input_ids": self.input_ids[idx],
            "attention_mask": self.attention_mask[idx],
            "label": self.labels[idx],
        }


def _make_collate_fn(pad_token_id: int):
    def collate(batch: list[dict]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        max_batch_len = max(len(item["input_ids"]) for item in batch)
        ids_batch, mask_batch, labels_batch = [], [], []
        for item in batch:
            pad_n = max_batch_len - len(item["input_ids"])
            ids_batch.append(item["input_ids"] + [pad_token_id] * pad_n)
            mask_batch.append(item["attention_mask"] + [0] * pad_n)
            labels_batch.append(item["label"])
        return (
            torch.tensor(ids_batch, dtype=torch.long),
            torch.tensor(mask_batch, dtype=torch.long),
            torch.tensor(labels_batch, dtype=torch.long),
        )

    return collate


def _evaluate_epoch(
    model: DistilBertForSequenceClassification,
    loader: DataLoader,
    device: torch.device,
) -> tuple[float, float, float]:
    model.eval()
    total_loss = 0.0
    all_preds: list[int] = []
    all_labels: list[int] = []

    with torch.no_grad():
        for input_ids, attention_mask, labels in loader:
            input_ids = input_ids.to(device)
            attention_mask = attention_mask.to(device)
            labels = labels.to(device)

            outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            total_loss += float(outputs.loss.item()) * len(labels)
            all_preds.extend(outputs.logits.argmax(dim=-1).cpu().tolist())
            all_labels.extend(labels.cpu().tolist())

    avg_loss = total_loss / max(1, len(all_labels))
    acc = float(accuracy_score(all_labels, all_preds))
    macro_f1 = float(f1_score(all_labels, all_preds, average="macro", zero_division=0))
    return avg_loss, acc, macro_f1


def train_distilbert_classifier(
    train_records: list[dict],
    val_records: list[dict],
    *,
    pretrained_name_or_path: str = DEFAULT_MODEL_NAME,
    tokenizer: DistilBertTokenizerFast | None = None,
    custom_config: DistilBertConfig | None = None,
    max_length: int = 512,
    batch_size: int = 16,
    lr: float = 3e-5,
    epochs: int = 3,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Fine-tune DistilBertForSequenceClassification and select best validation epoch."""
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    _set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    tok = tokenizer or DistilBertTokenizerFast.from_pretrained(pretrained_name_or_path)
    if custom_config is not None:
        model = DistilBertForSequenceClassification(custom_config)
    else:
        model = DistilBertForSequenceClassification.from_pretrained(
            pretrained_name_or_path,
            num_labels=len(CATEGORIES),
            id2label={i: name for i, name in enumerate(CATEGORIES)},
            label2id={name: i for i, name in enumerate(CATEGORIES)},
        )
    model.to(device)

    train_trunc = compute_truncation_stats(
        [str(r["clean_text"]) for r in train_records], tok, max_length=max_length
    )
    val_trunc = compute_truncation_stats(
        [str(r["clean_text"]) for r in val_records], tok, max_length=max_length
    )

    train_ds = TokenizedDocDataset(train_records, tok, max_length=max_length)
    val_ds = TokenizedDocDataset(val_records, tok, max_length=max_length)

    pad_id = tok.pad_token_id if tok.pad_token_id is not None else 0
    collate_fn = _make_collate_fn(pad_id)
    generator = torch.Generator().manual_seed(seed)

    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True, collate_fn=collate_fn, generator=generator
    )
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, collate_fn=collate_fn)

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)

    history: list[dict] = []
    best_state: dict | None = None
    best_score = (-1.0, -float("inf"))
    best_metrics = {"epoch": 0, "train_acc": 0.0, "train_f1": 0.0, "val_acc": 0.0, "val_f1": 0.0}

    t0 = time.perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        train_preds: list[int] = []
        train_labels: list[int] = []

        for input_ids, attention_mask, labels in train_loader:
            input_ids = input_ids.to(device)
            attention_mask = attention_mask.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()
            outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            outputs.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

            running_loss += float(outputs.loss.item()) * len(labels)
            train_preds.extend(outputs.logits.argmax(dim=-1).cpu().tolist())
            train_labels.extend(labels.cpu().tolist())

        train_loss = running_loss / len(train_labels)
        train_acc = float(accuracy_score(train_labels, train_preds))
        train_f1 = float(f1_score(train_labels, train_preds, average="macro", zero_division=0))

        val_loss, val_acc, val_f1 = _evaluate_epoch(model, val_loader, device)
        history.append(
            {
                "epoch": epoch,
                "train_loss": round(train_loss, 4),
                "train_acc": round(train_acc, 4),
                "train_macro_f1": round(train_f1, 4),
                "val_loss": round(val_loss, 4),
                "val_acc": round(val_acc, 4),
                "val_macro_f1": round(val_f1, 4),
            }
        )

        score = (round(val_f1, 6), -val_loss)
        if score > best_score:
            best_score = score
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            best_metrics = {
                "epoch": epoch,
                "train_acc": train_acc,
                "train_f1": train_f1,
                "val_acc": val_acc,
                "val_f1": val_f1,
            }

    train_time_s = time.perf_counter() - t0
    assert best_state is not None
    model.load_state_dict(best_state)

    return {
        "model_version": MODEL_VERSION,
        "model_type": f"DistilBERT ({pretrained_name_or_path})",
        "base_model": pretrained_name_or_path,
        "seed": seed,
        "device": str(device),
        "train_count": len(train_records),
        "val_count": len(val_records),
        "model": model,
        "tokenizer": tok,
        "truncation": {"train": train_trunc, "val": val_trunc},
        "config": {
            "base_model": pretrained_name_or_path,
            "max_length": max_length,
            "batch_size": batch_size,
            "lr": lr,
            "epochs": epochs,
            "best_epoch": best_metrics["epoch"],
        },
        "train_accuracy": best_metrics["train_acc"],
        "train_macro_f1": best_metrics["train_f1"],
        "val_accuracy": best_metrics["val_acc"],
        "val_macro_f1": best_metrics["val_f1"],
        "train_time_s": train_time_s,
        "history": history,
    }


def save_distilbert_artifacts(training_result: dict, models_dir: Path) -> dict[str, Path]:
    """Save DistilBERT weights, tokenizer, and training metadata under `models/`."""
    models_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir = models_dir / "distilbert"
    meta_path = models_dir / "distilbert_meta.json"

    training_result["model"].save_pretrained(ckpt_dir)
    training_result["tokenizer"].save_pretrained(ckpt_dir)

    metadata = {
        "model_version": training_result["model_version"],
        "model_type": training_result["model_type"],
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "exploratory_note": (
            "Trained on 450 synthetic documents (exploratory baseline only; "
            "does not establish real-world generalization)."
        ),
        "seed": training_result["seed"],
        "device": training_result["device"],
        "categories": list(CATEGORIES),
        "train_count": training_result["train_count"],
        "val_count": training_result["val_count"],
        "selected_config": training_result["config"],
        "truncation": training_result["truncation"],
        "train_accuracy": round(training_result["train_accuracy"], 4),
        "train_macro_f1": round(training_result["train_macro_f1"], 4),
        "val_accuracy": round(training_result["val_accuracy"], 4),
        "val_macro_f1": round(training_result["val_macro_f1"], 4),
        "overfitting_gap_f1": round(
            training_result["train_macro_f1"] - training_result["val_macro_f1"], 4
        ),
        "train_time_s": round(training_result["train_time_s"], 4),
        "history": training_result["history"],
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {"checkpoint_dir": ckpt_dir, "metadata": meta_path}


@lru_cache(maxsize=2)
def load_distilbert_model(
    models_dir: str = "models",
) -> tuple[DistilBertForSequenceClassification, DistilBertTokenizerFast, dict]:
    """Load saved DistilBERT checkpoint, tokenizer, and metadata."""
    base = Path(models_dir)
    ckpt_dir = base / "distilbert"
    meta_path = base / "distilbert_meta.json"
    if not ckpt_dir.exists():
        raise FileNotFoundError(
            f"DistilBERT checkpoint directory not found at '{ckpt_dir}'. "
            "Run `python -m ml.train_distilbert` first."
        )

    tokenizer = DistilBertTokenizerFast.from_pretrained(ckpt_dir)
    model = DistilBertForSequenceClassification.from_pretrained(ckpt_dir)
    model.eval()
    meta = (
        json.loads(meta_path.read_text(encoding="utf-8"))
        if meta_path.exists()
        else {"model_version": MODEL_VERSION, "selected_config": {"max_length": 512}}
    )
    return model, tokenizer, meta


def predict_with_distilbert_model(
    text: str,
    *,
    models_dir: Path = Path("models"),
) -> dict:
    """Classify a single document with the fine-tuned DistilBERT checkpoint."""
    cleaned = normalize_text(text)
    if not cleaned:
        raise ValueError("Input text cannot be empty after normalization.")

    model, tokenizer, meta = load_distilbert_model(str(models_dir.resolve()))
    max_length = int(meta.get("selected_config", {}).get("max_length", 512))

    t0 = time.perf_counter()
    inputs = tokenizer(cleaned, truncation=True, max_length=max_length, return_tensors="pt")
    with torch.no_grad():
        logits = model(**inputs).logits
        probs = F.softmax(logits, dim=-1).squeeze(0).tolist()
    latency_ms = (time.perf_counter() - t0) * 1000.0

    best_idx = max(range(len(probs)), key=lambda i: probs[i])
    return {
        "category": ID_TO_CATEGORY[best_idx],
        "label_id": best_idx,
        "confidence": round(float(probs[best_idx]), 4),
        "probabilities": {
            ID_TO_CATEGORY[i]: round(float(p), 4) for i, p in enumerate(probs)
        },
        "model_version": str(meta.get("model_version", MODEL_VERSION)),
        "latency_ms": round(latency_ms, 3),
    }


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT document classifier.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--models-dir", type=Path, default=Path("models"))
    parser.add_argument("--model-name", type=str, default=DEFAULT_MODEL_NAME)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=3e-5)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(list(argv) if argv is not None else None)

    train_records = load_jsonl(args.processed_dir / "train.jsonl")
    val_records = load_jsonl(args.processed_dir / "val.jsonl")

    result = train_distilbert_classifier(
        train_records,
        val_records,
        pretrained_name_or_path=args.model_name,
        max_length=args.max_length,
        batch_size=args.batch_size,
        lr=args.lr,
        epochs=args.epochs,
        seed=args.seed,
    )
    paths = save_distilbert_artifacts(result, args.models_dir)
    print(
        f"DistilBERT best epoch={result['config']['best_epoch']}/{args.epochs} | "
        f"Train macro_f1={result['train_macro_f1']:.4f} | "
        f"Val acc={result['val_accuracy']:.4f} macro_f1={result['val_macro_f1']:.4f}"
    )
    print("Truncation stats:", json.dumps(result["truncation"]))
    print(f"Saved DistilBERT artifacts: { {k: str(v) for k, v in paths.items()} }")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
