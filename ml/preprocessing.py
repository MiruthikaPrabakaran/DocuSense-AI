"""Canonical text preprocessing, deduplication, and template-grouped splitting."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import sys
from typing import Iterable
import unicodedata

from ml import CATEGORIES
from ml.validate_dataset import (
    jaccard_similarity,
    load_jsonl,
    normalized_text_hash,
    validate_splits,
    word_shingles,
)

DEFAULT_SEED = 42
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Normalize Unicode, line breaks, and whitespace while keeping domain tokens."""
    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _CONTROL_CHAR_RE.sub("", cleaned)

    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in cleaned.split("\n")]
    joined = "\n".join(lines)
    joined = _MULTI_NEWLINE_RE.sub("\n\n", joined)
    return joined.strip()


def deduplicate_records(
    records: list[dict],
    *,
    near_dup_threshold: float = 0.90,
) -> tuple[list[dict], dict[str, int]]:
    """Remove exact and near-duplicate texts prior to splitting."""
    seen_hashes: set[str] = set()
    kept_by_cat: dict[str, list[set[tuple[str, ...]]]] = {}
    unique_records: list[dict] = []

    exact_dropped = 0
    near_dropped = 0

    for rec in records:
        raw_text = str(rec.get("raw_text") or rec.get("clean_text") or "")
        clean_text = normalize_text(raw_text)
        text_hash = normalized_text_hash(clean_text)

        if text_hash in seen_hashes:
            exact_dropped += 1
            continue

        category = str(rec["category"])
        shingles = word_shingles(clean_text)
        existing_shingles = kept_by_cat.get(category, [])
        if any(
            jaccard_similarity(shingles, prev) >= near_dup_threshold
            for prev in existing_shingles
        ):
            near_dropped += 1
            continue

        seen_hashes.add(text_hash)
        kept_by_cat.setdefault(category, []).append(shingles)

        enriched = dict(rec)
        enriched["clean_text"] = clean_text
        enriched["text_sha256"] = text_hash
        unique_records.append(enriched)

    stats = {
        "input_count": len(records),
        "kept_count": len(unique_records),
        "exact_dropped": exact_dropped,
        "near_dropped": near_dropped,
    }
    return unique_records, stats


def split_by_template_group(
    records: list[dict],
    *,
    seed: int = DEFAULT_SEED,
) -> dict[str, list[dict]]:
    """Partition records strictly by template family (`split_group`) without leakage."""
    splits: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    template_to_split: dict[str, str] = {}

    for rec in records:
        template_id = str(rec["template_id"])
        target_split = str(rec["split_group"])
        if target_split not in splits:
            raise ValueError(f"{rec.get('doc_id')}: invalid split_group '{target_split}'")

        prev_split = template_to_split.get(template_id)
        if prev_split is not None and prev_split != target_split:
            raise ValueError(
                f"Template '{template_id}' assigned to multiple splits: "
                f"'{prev_split}' and '{target_split}'"
            )
        template_to_split[template_id] = target_split

        out_rec = {
            "doc_id": rec["doc_id"],
            "category": rec["category"],
            "label_id": rec["label_id"],
            "template_id": template_id,
            "split": target_split,
            "noise_level": rec.get("noise_level", "none"),
            "word_count": len(rec["clean_text"].split()),
            "clean_text": rec["clean_text"],
            "text_sha256": rec["text_sha256"],
            "metadata": rec["metadata"],
            "provenance": rec["provenance"],
        }
        splits[target_split].append(out_rec)

    rng = random.Random(seed)
    for split_records in splits.values():
        rng.shuffle(split_records)

    return splits


def _file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file on disk."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_jsonl(records: list[dict], path: Path) -> str:
    """Atomically write JSONL split and return its SHA-256 hex digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    tmp_path.replace(path)
    return _file_sha256(path)


def run_preprocessing(
    input_path: Path,
    output_dir: Path,
    *,
    seed: int = DEFAULT_SEED,
    near_dup_threshold: float = 0.90,
) -> dict:
    """Execute full preprocessing, deduplication, split validation, and export."""
    raw_records = load_jsonl(input_path)
    dedup_records, dedup_stats = deduplicate_records(
        raw_records, near_dup_threshold=near_dup_threshold
    )
    splits = split_by_template_group(dedup_records, seed=seed)

    report = validate_splits(splits, near_dup_threshold=near_dup_threshold)
    if not report.passed:
        err_preview = "\n".join(report.errors[:10])
        raise RuntimeError(f"Processed splits failed validation:\n{err_preview}")

    file_names = {
        "train": "train.jsonl",
        "val": "val.jsonl",
        "test": "test_synthetic.jsonl",
    }
    split_summary: dict[str, dict] = {}
    for split_name, filename in file_names.items():
        out_path = output_dir / filename
        sha256 = _write_jsonl(splits[split_name], out_path)
        per_class = {cat: 0 for cat in CATEGORIES}
        for rec in splits[split_name]:
            per_class[rec["category"]] += 1
        split_summary[split_name] = {
            "file": str(out_path),
            "count": len(splits[split_name]),
            "sha256": sha256,
            "per_class": per_class,
            "template_ids": sorted({r["template_id"] for r in splits[split_name]}),
        }

    stats_payload = {
        "seed": seed,
        "input_file": str(input_path),
        "dedup": dedup_stats,
        "splits": split_summary,
        "warnings": report.warnings,
    }
    stats_path = output_dir / "split_stats.json"
    stats_path.write_text(json.dumps(stats_payload, indent=2), encoding="utf-8")
    return stats_payload


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Preprocess and split DocuSense AI dataset.")
    parser.add_argument("--input", type=Path, required=True, help="Raw synthetic JSONL path.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/processed"),
        help="Target directory for processed splits.",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(list(argv) if argv is not None else None)

    stats = run_preprocessing(args.input, args.output_dir, seed=args.seed)
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
