"""Offline unit tests for DistilBERT training, truncation logging, saving, and inference."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace
from transformers import DistilBertConfig, DistilBertTokenizerFast

from ml.train_distilbert import (
    compute_truncation_stats,
    load_distilbert_model,
    predict_with_distilbert_model,
    save_distilbert_artifacts,
    train_distilbert_classifier,
)


def _build_local_tokenizer(tmp_dir: Path) -> DistilBertTokenizerFast:
    vocab = {
        "[PAD]": 0,
        "[UNK]": 1,
        "[CLS]": 2,
        "[SEP]": 3,
        "bank": 4,
        "ifsc": 5,
        "kyc": 6,
        "passport": 7,
        "lease": 8,
        "survey": 9,
        "degree": 10,
        "spam": 11,
        "lottery": 12,
        "statement": 13,
    }
    tok = Tokenizer(WordLevel(vocab=vocab, unk_token="[UNK]"))
    tok.pre_tokenizer = Whitespace()
    tok_file = tmp_dir / "tokenizer.json"
    tok.save(str(tok_file))
    return DistilBertTokenizerFast(
        tokenizer_file=str(tok_file),
        unk_token="[UNK]",
        pad_token="[PAD]",
        cls_token="[CLS]",
        sep_token="[SEP]",
    )


def test_distilbert_pipeline_offline_config_save_load_predict(tmp_path: Path) -> None:
    tokenizer = _build_local_tokenizer(tmp_path)
    config = DistilBertConfig(
        vocab_size=tokenizer.vocab_size,
        dim=32,
        hidden_dim=64,
        n_layers=1,
        n_heads=2,
        max_position_embeddings=64,
        num_labels=5,
    )

    samples = [
        {"clean_text": "kyc passport statement", "label_id": 0},
        {"clean_text": "bank ifsc statement", "label_id": 1},
        {"clean_text": "lease survey", "label_id": 2},
        {"clean_text": "degree", "label_id": 3},
        {"clean_text": "spam lottery", "label_id": 4},
    ]

    trunc = compute_truncation_stats(
        ["bank " * 20, "short"], tokenizer=tokenizer, max_length=10
    )
    assert trunc["truncated_count"] == 1
    assert trunc["truncated_pct"] == 50.0

    result = train_distilbert_classifier(
        samples,
        samples,
        pretrained_name_or_path="tiny-offline-distilbert",
        tokenizer=tokenizer,
        custom_config=config,
        max_length=32,
        batch_size=2,
        epochs=1,
        seed=42,
    )
    assert result["train_count"] == 5

    models_dir = tmp_path / "models"
    paths = save_distilbert_artifacts(result, models_dir)
    assert paths["checkpoint_dir"].exists()
    meta = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    assert "truncation" in meta
    assert "overfitting_gap_f1" in meta

    load_distilbert_model.cache_clear()
    pred = predict_with_distilbert_model("bank ifsc statement", models_dir=models_dir)
    assert 0 <= pred["label_id"] <= 4
    assert pytest.approx(sum(pred["probabilities"].values()), abs=1e-2) == 1.0


def test_distilbert_predict_rejects_empty_text(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        predict_with_distilbert_model("  ", models_dir=tmp_path)
