"""Custom PyTorch neural network document classifier for DocuSense AI.

Implements a train-only vocabulary, masked mean+max embedding pooling
architecture (`DocumentTextClassifier`), explicit training/validation loops with
CrossEntropyLoss and AdamW, early stopping, checkpoint saving/loading, and a
reusable inference function (`predict_with_pytorch_model`).
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import random
import re
import sys
import time
from typing import Iterable

import numpy as np
from sklearn.metrics import accuracy_score, f1_score
import torch
from torch import nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from ml import CATEGORIES, ID_TO_CATEGORY
from ml.preprocessing import normalize_text
from ml.validate_dataset import load_jsonl

MODEL_VERSION = "pytorch-embed-pool-v1.0"
DEFAULT_SEED = 42
TOKEN_RE = re.compile(r"[a-z0-9]+")


def set_torch_seed(seed: int) -> None:
    """Set deterministic seeds for Python, NumPy, and PyTorch."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def tokenize_words(text: str) -> list[str]:
    """Lowercase alphanumeric tokenization matching preprocessing vocabulary rules."""
    return TOKEN_RE.findall(text.lower())


def build_vocabulary(
    texts: list[str],
    *,
    min_freq: int = 2,
    max_vocab_size: int = 8000,
) -> dict[str, int]:
    """Build token->id vocabulary strictly from training texts."""
    counts: Counter[str] = Counter()
    for text in texts:
        counts.update(tokenize_words(text))

    vocab: dict[str, int] = {"<PAD>": 0, "<UNK>": 1}
    for token, freq in counts.most_common():
        if freq < min_freq or len(vocab) >= max_vocab_size:
            continue
        vocab[token] = len(vocab)
    return vocab


def encode_text(text: str, vocab: dict[str, int], max_len: int) -> tuple[list[int], list[int]]:
    """Encode text to padded token IDs and binary attention mask."""
    tokens = tokenize_words(text)[:max_len]
    unk_id = vocab["<UNK>"]
    ids = [vocab.get(tok, unk_id) for tok in tokens]
    if not ids:
        ids = [unk_id]
    mask = [1] * len(ids)

    pad_len = max_len - len(ids)
    if pad_len > 0:
        ids.extend([0] * pad_len)
        mask.extend([0] * pad_len)
    return ids, mask


class TextClassificationDataset(Dataset):
    """PyTorch Dataset wrapping encoded token IDs, attention masks, and labels."""

    def __init__(self, records: list[dict], vocab: dict[str, int], max_len: int) -> None:
        encoded = [encode_text(str(r["clean_text"]), vocab, max_len) for r in records]
        self.input_ids = torch.tensor([item[0] for item in encoded], dtype=torch.long)
        self.attention_mask = torch.tensor([item[1] for item in encoded], dtype=torch.float32)
        self.labels = torch.tensor([int(r["label_id"]) for r in records], dtype=torch.long)

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        return self.input_ids[idx], self.attention_mask[idx], self.labels[idx]


class DocumentTextClassifier(nn.Module):
    """Embedding + Masked Mean/Max Pooling + MLP document classifier."""

    def __init__(
        self,
        vocab_size: int,
        num_classes: int = 5,
        embed_dim: int = 64,
        hidden_dim: int = 96,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(embed_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_classes),
        )

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
        """Compute class logits from token IDs and binary non-pad attention mask."""
        embeds = self.embedding(input_ids)  # (B, L, D)
        mask_expanded = attention_mask.unsqueeze(-1)  # (B, L, 1)

        # Masked mean pooling over non-padding tokens
        summed = (embeds * mask_expanded).sum(dim=1)
        lengths = mask_expanded.sum(dim=1).clamp(min=1.0)
        mean_pool = summed / lengths

        # Masked max pooling over non-padding tokens
        masked_for_max = embeds.masked_fill(mask_expanded == 0, -1e9)
        max_pool = masked_for_max.max(dim=1).values

        pooled = torch.cat([mean_pool, max_pool], dim=1)
        return self.classifier(pooled)


def _evaluate_loader(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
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

            logits = model(input_ids, attention_mask)
            loss = criterion(logits, labels)
            total_loss += float(loss.item()) * len(labels)

            preds = logits.argmax(dim=-1).cpu().tolist()
            all_preds.extend(preds)
            all_labels.extend(labels.cpu().tolist())

    avg_loss = total_loss / max(1, len(all_labels))
    acc = float(accuracy_score(all_labels, all_preds))
    macro_f1 = float(f1_score(all_labels, all_preds, average="macro", zero_division=0))
    return avg_loss, acc, macro_f1


def train_pytorch_classifier(
    train_records: list[dict],
    val_records: list[dict],
    *,
    max_len: int = 256,
    embed_dim: int = 64,
    hidden_dim: int = 96,
    dropout: float = 0.3,
    batch_size: int = 32,
    lr: float = 3e-3,
    epochs: int = 25,
    patience: int = 6,
    min_freq: int = 2,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Train DocumentTextClassifier with validation early stopping."""
    if not train_records or not val_records:
        raise ValueError("Both train_records and val_records must be non-empty.")

    set_torch_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    train_texts = [str(r["clean_text"]) for r in train_records]
    vocab = build_vocabulary(train_texts, min_freq=min_freq)

    train_ds = TextClassificationDataset(train_records, vocab, max_len=max_len)
    val_ds = TextClassificationDataset(val_records, vocab, max_len=max_len)

    generator = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, generator=generator)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    model = DocumentTextClassifier(
        vocab_size=len(vocab),
        num_classes=len(CATEGORIES),
        embed_dim=embed_dim,
        hidden_dim=hidden_dim,
        dropout=dropout,
    ).to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-2)

    history: list[dict] = []
    best_state: dict | None = None
    best_score = (-1.0, -float("inf"))  # (val_macro_f1, -val_loss)
    best_metrics = {"train_acc": 0.0, "train_f1": 0.0, "val_acc": 0.0, "val_f1": 0.0, "epoch": 0}
    epochs_without_improvement = 0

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
            logits = model(input_ids, attention_mask)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

            running_loss += float(loss.item()) * len(labels)
            train_preds.extend(logits.argmax(dim=-1).cpu().tolist())
            train_labels.extend(labels.cpu().tolist())

        train_loss = running_loss / len(train_labels)
        train_acc = float(accuracy_score(train_labels, train_preds))
        train_f1 = float(f1_score(train_labels, train_preds, average="macro", zero_division=0))

        val_loss, val_acc, val_f1 = _evaluate_loader(model, val_loader, criterion, device)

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
                "val_loss": val_loss,
            }
            epochs_without_improvement = 0
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= patience:
                break

    train_time_s = time.perf_counter() - t0
    assert best_state is not None
    model.load_state_dict(best_state)

    return {
        "model_version": MODEL_VERSION,
        "model_type": "PyTorch Embedding+MeanMaxPool MLP",
        "seed": seed,
        "device": str(device),
        "train_count": len(train_records),
        "val_count": len(val_records),
        "vocab": vocab,
        "config": {
            "max_len": max_len,
            "embed_dim": embed_dim,
            "hidden_dim": hidden_dim,
            "dropout": dropout,
            "batch_size": batch_size,
            "lr": lr,
            "epochs_ran": len(history),
            "best_epoch": best_metrics["epoch"],
            "vocab_size": len(vocab),
        },
        "model_state": best_state,
        "train_accuracy": best_metrics["train_acc"],
        "train_macro_f1": best_metrics["train_f1"],
        "val_accuracy": best_metrics["val_acc"],
        "val_macro_f1": best_metrics["val_f1"],
        "train_time_s": train_time_s,
        "history": history,
    }


def save_pytorch_artifacts(training_result: dict, models_dir: Path) -> dict[str, Path]:
    """Save PyTorch checkpoint (.pt) and JSON training metadata under `models/`."""
    models_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = models_dir / "pytorch_mlp.pt"
    meta_path = models_dir / "pytorch_mlp_meta.json"

    torch.save(
        {
            "model_version": training_result["model_version"],
            "model_type": training_result["model_type"],
            "config": training_result["config"],
            "vocab": training_result["vocab"],
            "state_dict": training_result["model_state"],
        },
        ckpt_path,
    )

    metadata = {
        "model_version": training_result["model_version"],
        "model_type": training_result["model_type"],
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": training_result["seed"],
        "device": training_result["device"],
        "categories": list(CATEGORIES),
        "train_count": training_result["train_count"],
        "val_count": training_result["val_count"],
        "selected_config": training_result["config"],
        "train_accuracy": round(training_result["train_accuracy"], 4),
        "train_macro_f1": round(training_result["train_macro_f1"], 4),
        "val_accuracy": round(training_result["val_accuracy"], 4),
        "val_macro_f1": round(training_result["val_macro_f1"], 4),
        "train_time_s": round(training_result["train_time_s"], 4),
        "history": training_result["history"],
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {"checkpoint": ckpt_path, "metadata": meta_path}


@lru_cache(maxsize=4)
def load_pytorch_model(models_dir: str = "models") -> tuple[DocumentTextClassifier, dict[str, int], dict]:
    """Load persisted PyTorch classifier checkpoint and metadata."""
    base = Path(models_dir)
    ckpt_path = base / "pytorch_mlp.pt"
    meta_path = base / "pytorch_mlp_meta.json"
    if not ckpt_path.exists():
        raise FileNotFoundError(
            f"PyTorch checkpoint not found at '{ckpt_path}'. "
            "Run `python -m ml.train_neural_network` first."
        )

    payload = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    cfg = payload["config"]
    vocab = payload["vocab"]

    model = DocumentTextClassifier(
        vocab_size=len(vocab),
        num_classes=len(CATEGORIES),
        embed_dim=int(cfg["embed_dim"]),
        hidden_dim=int(cfg["hidden_dim"]),
        dropout=float(cfg["dropout"]),
    )
    model.load_state_dict(payload["state_dict"])
    model.eval()

    meta = (
        json.loads(meta_path.read_text(encoding="utf-8"))
        if meta_path.exists()
        else {"model_version": payload.get("model_version", MODEL_VERSION), "selected_config": cfg}
    )
    return model, vocab, meta


def predict_with_pytorch_model(text: str, *, models_dir: Path = Path("models")) -> dict:
    """Predict category probabilities for a single document using PyTorch."""
    cleaned = normalize_text(text)
    if not cleaned:
        raise ValueError("Input text cannot be empty after normalization.")

    model, vocab, meta = load_pytorch_model(str(models_dir.resolve()))
    max_len = int(meta.get("selected_config", {}).get("max_len", 256))

    t0 = time.perf_counter()
    ids, mask = encode_text(cleaned, vocab, max_len=max_len)
    input_ids = torch.tensor([ids], dtype=torch.long)
    attention_mask = torch.tensor([mask], dtype=torch.float32)

    with torch.no_grad():
        logits = model(input_ids, attention_mask)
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
    parser = argparse.ArgumentParser(description="Train custom PyTorch document classifier.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--models-dir", type=Path, default=Path("models"))
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(list(argv) if argv is not None else None)

    train_records = load_jsonl(args.processed_dir / "train.jsonl")
    val_records = load_jsonl(args.processed_dir / "val.jsonl")

    result = train_pytorch_classifier(
        train_records, val_records, epochs=args.epochs, seed=args.seed
    )
    paths = save_pytorch_artifacts(result, args.models_dir)
    print(
        f"PyTorch best epoch={result['config']['best_epoch']}/{result['config']['epochs_ran']} | "
        f"Train macro_f1={result['train_macro_f1']:.4f} | "
        f"Val acc={result['val_accuracy']:.4f} macro_f1={result['val_macro_f1']:.4f}"
    )
    print(f"Saved PyTorch artifacts: { {k: str(v) for k, v in paths.items()} }")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
