"""Deterministic synthetic fictional document corpus generator.

Generates realistic Indian-style vault documents across the five approved
categories using 40 independent template families (8 per category), controlled
OCR noise profiles, and strict zero-PII safeguards.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import re
import sys
from typing import Iterable

from data.synthetic.templates import (
    TEMPLATE_REGISTRY,
    TemplateSpec,
    sample_entity,
)
from ml import CATEGORIES
from ml.validate_dataset import validate_records

DEFAULT_SEED = 42
SMOKE_COUNTS = {"train": 3, "val": 1, "test": 1}
FULL_COUNTS = {"train": 90, "val": 30, "test": 30}

# Tokens that must remain untouched by OCR noise to preserve placeholder safety
_PROTECTED_TOKEN_RE = re.compile(
    r"(https?://[^\s]+?(?:example\.invalid|docusense-synth\.test)(?:/[^\s.]*)?|SYNTH-[A-Z]+-\d+|SYNTH0000000|\+91-XXXXX-XXXXX|XXXX-XXXX-XXXX|XXXX-XXXX-0000|\S+@(?:example\.invalid|docusense-synth\.test))"
)


def _apply_ocr_noise(text: str, noise_level: str, rng: random.Random) -> str:
    """Inject realistic OCR artifacts into non-placeholder body text."""
    if noise_level == "none":
        return text

    segments = _PROTECTED_TOKEN_RE.split(text)
    char_prob = 0.015 if noise_level == "mild" else 0.04
    swaps = {"0": "O", "O": "0", "1": "l", "l": "1", "5": "S", "S": "5"}

    noisy_segments: list[str] = []
    for seg_idx, segment in enumerate(segments):
        if seg_idx % 2 == 1:
            noisy_segments.append(segment)
            continue

        out_chars: list[str] = []
        for ch in segment:
            if ch in swaps and rng.random() < char_prob:
                out_chars.append(swaps[ch])
            elif ch == ":" and noise_level == "moderate" and rng.random() < 0.15:
                out_chars.append(" ")
            elif ch == " " and rng.random() < char_prob:
                out_chars.append("  ")
            else:
                out_chars.append(ch)
        noisy_segments.append("".join(out_chars))

    noisy_text = "".join(noisy_segments)
    if noise_level == "moderate":
        page_num = rng.randint(1, 3)
        noisy_text = f"[SCAN-OCR PAGE {page_num} OF {page_num}]\n" + noisy_text
    return noisy_text


def _allocate_counts(templates: list[TemplateSpec], total: int) -> list[tuple[TemplateSpec, int]]:
    """Distribute `total` documents as evenly as possible across `templates`."""
    base, rem = divmod(total, len(templates))
    return [
        (spec, base + (1 if idx < rem else 0))
        for idx, spec in enumerate(templates)
        if base + (1 if idx < rem else 0) > 0
    ]


def generate_corpus(
    *,
    mode: str = "smoke",
    seed: int = DEFAULT_SEED,
) -> list[dict]:
    """Generate synthetic documents deterministically and validate before returning."""
    if mode not in {"smoke", "full"}:
        raise ValueError(f"Unsupported mode '{mode}'. Choose 'smoke' or 'full'.")

    counts_map = SMOKE_COUNTS if mode == "smoke" else FULL_COUNTS
    rng = random.Random(seed)
    noise_choices = ("none", "mild", "moderate")
    noise_weights = (0.4, 0.4, 0.2)

    records: list[dict] = []
    doc_counter = 1

    for category in CATEGORIES:
        for split_group in ("train", "val", "test"):
            pool = [
                spec
                for spec in TEMPLATE_REGISTRY
                if spec.category == category and spec.split_group == split_group
            ]
            target_count = counts_map[split_group]
            for spec, n_docs in _allocate_counts(pool, target_count):
                for _ in range(n_docs):
                    entity = sample_entity(rng, doc_counter)
                    base_text, metadata = spec.builder(rng, doc_counter, entity)
                    noise_level = rng.choices(noise_choices, weights=noise_weights, k=1)[0]
                    raw_text = _apply_ocr_noise(base_text, noise_level, rng)

                    records.append(
                        {
                            "doc_id": f"SYNTH-DOC-{doc_counter:06d}",
                            "category": spec.category,
                            "label_id": spec.label_id,
                            "template_id": spec.template_id,
                            "split_group": spec.split_group,
                            "noise_level": noise_level,
                            "word_count": len(raw_text.split()),
                            "raw_text": raw_text,
                            "metadata": metadata,
                            "provenance": "SYN-01",
                        }
                    )
                    doc_counter += 1

    report = validate_records(records, require_split_field=False)
    if not report.passed:
        sample_errs = "\n".join(report.errors[:10])
        raise RuntimeError(f"Generated corpus failed validation:\n{sample_errs}")

    return records


def write_jsonl(records: list[dict], output_path: Path) -> None:
    """Write records atomically as UTF-8 JSON Lines."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(output_path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    tmp_path.replace(output_path)


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic DocuSense AI documents.")
    parser.add_argument(
        "--mode",
        choices=("smoke", "full"),
        default="smoke",
        help="'smoke' generates 25 docs (5/class); 'full' generates 750 docs (150/class).",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional explicit output JSONL path.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    default_name = (
        "synthetic_smoke.jsonl" if args.mode == "smoke" else "synthetic_corpus_v1.jsonl"
    )
    output_path = args.output or (Path("data/synthetic/generated") / default_name)

    records = generate_corpus(mode=args.mode, seed=args.seed)
    write_jsonl(records, output_path)
    print(f"Generated {len(records)} validated records -> {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
