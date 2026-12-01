"""Dataset validation utilities for DocuSense AI.

Checks schema completeness, label integrity, exact and near-duplicates,
template/document leakage across splits, and zero-PII placeholder safety.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Iterable

from ml import CATEGORY_TO_ID, ID_TO_CATEGORY

ALLOWED_EMAIL_DOMAINS = frozenset({"example.invalid", "docusense-synth.test"})
ALLOWED_IFSC_CODES = frozenset({"SYNTH0000000"})

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
INDIAN_MOBILE_RE = re.compile(r"(?<!\w)(?:\+91[\s-]?)?[6-9]\d{9}(?!\w)")
PLUS91_DIGITS_RE = re.compile(r"\+91[\s-]?\d{4,5}[\s-]?\d{4,5}")
AADHAAR_RE = re.compile(
    r"(?<!\w)[2-9]\d{3}[\s-]\d{4}[\s-]\d{4}(?!\w)|(?<!\w)[2-9]\d{11}(?!\w)"
)
PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
LONG_CARD_OR_ACCOUNT_RE = re.compile(
    r"(?<!\w)\d{4}[\s-]\d{4}[\s-]\d{4}(?:[\s-]\d{4})?(?!\w)|(?<!\w)\d{13,16}(?!\w)"
)


@dataclass
class ValidationReport:
    """Structured outcome of dataset and split validation checks."""

    passed: bool
    record_count: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    summary: dict = field(default_factory=dict)


def normalized_text_hash(text: str) -> str:
    """Compute a whitespace- and case-normalized SHA-256 digest."""
    collapsed = " ".join(text.lower().split())
    return hashlib.sha256(collapsed.encode("utf-8")).hexdigest()


def word_shingles(text: str, n: int = 3) -> set[tuple[str, ...]]:
    """Build word n-gram shingles for near-duplicate similarity checks."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if len(tokens) < n:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def jaccard_similarity(a: set[tuple[str, ...]], b: set[tuple[str, ...]]) -> float:
    """Return Jaccard similarity in [0.0, 1.0] between two shingle sets."""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def find_pii_issues(text: str) -> list[str]:
    """Return descriptions of any real-looking PII or unsafe credentials in text."""
    issues: list[str] = []

    for match in EMAIL_RE.finditer(text):
        domain = match.group(1).lower()
        if domain not in ALLOWED_EMAIL_DOMAINS:
            issues.append(f"Disallowed email domain '{domain}'")

    if INDIAN_MOBILE_RE.search(text) or PLUS91_DIGITS_RE.search(text):
        issues.append("Unmasked phone number detected (must use '+91-XXXXX-XXXXX')")

    if AADHAAR_RE.search(text):
        issues.append("Unmasked 12-digit Aadhaar-like number detected")

    if PAN_RE.search(text):
        issues.append("Unmasked PAN-like identifier detected")

    for match in IFSC_RE.finditer(text):
        code = match.group(0)
        if code not in ALLOWED_IFSC_CODES:
            issues.append(f"Disallowed IFSC-like code '{code}' (must use 'SYNTH0000000')")

    if LONG_CARD_OR_ACCOUNT_RE.search(text):
        issues.append("Unmasked 12-16 digit account/card number detected")

    return issues


def load_jsonl(path: Path) -> list[dict]:
    """Load non-empty JSONL lines from disk."""
    records: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                records.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{line_no}: {exc}") from exc
    return records


def _extract_text(record: dict) -> str:
    """Retrieve canonical text field from either processed or raw records."""
    if "clean_text" in record:
        return str(record.get("clean_text") or "")
    return str(record.get("raw_text") or "")


def validate_records(
    records: list[dict],
    *,
    require_split_field: bool = False,
    near_dup_threshold: float = 0.90,
) -> ValidationReport:
    """Validate individual dataset records for schema, labels, duplicates, and PII."""
    errors: list[str] = []
    warnings: list[str] = []
    seen_doc_ids: set[str] = set()
    seen_hashes: dict[str, str] = {}
    class_counts: dict[str, int] = {name: 0 for name in CATEGORY_TO_ID}

    required_base = {"doc_id", "category", "label_id", "template_id", "metadata", "provenance"}
    if require_split_field:
        required_base = required_base | {"split", "clean_text", "text_sha256"}

    for idx, rec in enumerate(records):
        missing = sorted(k for k in required_base if k not in rec or rec[k] is None)
        if missing:
            errors.append(f"Record #{idx} missing required fields: {missing}")
            continue

        doc_id = str(rec["doc_id"])
        if doc_id in seen_doc_ids:
            errors.append(f"Duplicate doc_id '{doc_id}'")
        seen_doc_ids.add(doc_id)

        label_id = rec["label_id"]
        category = rec["category"]
        if not isinstance(label_id, int) or label_id not in ID_TO_CATEGORY:
            errors.append(f"{doc_id}: invalid label_id '{label_id}'")
        elif ID_TO_CATEGORY[label_id] != category:
            errors.append(
                f"{doc_id}: label_id {label_id} mismatches category '{category}'"
            )
        else:
            class_counts[category] += 1

        if not isinstance(rec["metadata"], dict):
            errors.append(f"{doc_id}: metadata must be a dict")

        text = _extract_text(rec)
        if len(text.strip()) < 20:
            errors.append(f"{doc_id}: text is empty or unexpectedly short")
            continue

        template_id = str(rec["template_id"])
        if template_id and template_id in text:
            errors.append(f"{doc_id}: template_id '{template_id}' leaked into text")

        for pii_msg in find_pii_issues(text):
            errors.append(f"{doc_id}: {pii_msg}")

        text_hash = normalized_text_hash(text)
        if require_split_field and rec.get("text_sha256") != text_hash:
            errors.append(f"{doc_id}: stored text_sha256 does not match clean_text")
        if text_hash in seen_hashes:
            errors.append(
                f"{doc_id}: exact duplicate text of '{seen_hashes[text_hash]}'"
            )
        else:
            seen_hashes[text_hash] = doc_id

    missing_classes = [name for name, count in class_counts.items() if count == 0]
    if missing_classes:
        errors.append(f"Missing categories in dataset: {missing_classes}")

    near_dups = _find_near_duplicates(records, threshold=near_dup_threshold)
    for doc_a, doc_b, sim in near_dups:
        warnings.append(
            f"High similarity ({sim:.3f}) between {doc_a} and {doc_b}"
        )

    return ValidationReport(
        passed=len(errors) == 0,
        record_count=len(records),
        errors=errors,
        warnings=warnings,
        summary={"class_counts": class_counts, "near_duplicate_pairs": len(near_dups)},
    )


def _find_near_duplicates(
    records: list[dict],
    *,
    threshold: float = 0.90,
) -> list[tuple[str, str, float]]:
    """Compare records within the same category using word 3-gram Jaccard."""
    by_category: dict[str, list[tuple[str, set[tuple[str, ...]]]]] = {}
    for rec in records:
        cat = str(rec.get("category", ""))
        doc_id = str(rec.get("doc_id", ""))
        text = _extract_text(rec)
        by_category.setdefault(cat, []).append((doc_id, word_shingles(text)))

    flagged: list[tuple[str, str, float]] = []
    for items in by_category.values():
        for i in range(len(items)):
            id_a, sh_a = items[i]
            for j in range(i + 1, len(items)):
                id_b, sh_b = items[j]
                sim = jaccard_similarity(sh_a, sh_b)
                if sim >= threshold:
                    flagged.append((id_a, id_b, sim))
    return flagged


def validate_splits(
    splits: dict[str, list[dict]],
    *,
    near_dup_threshold: float = 0.90,
) -> ValidationReport:
    """Validate processed train/val/test splits and enforce zero cross-split leakage."""
    errors: list[str] = []
    warnings: list[str] = []
    split_counts: dict[str, int] = {}

    all_records: list[dict] = []
    split_templates: dict[str, set[str]] = {}
    split_doc_ids: dict[str, set[str]] = {}
    split_hashes: dict[str, set[str]] = {}
    split_shingles: dict[str, list[tuple[str, set[tuple[str, ...]]]]] = {}

    for split_name, records in splits.items():
        split_counts[split_name] = len(records)
        if not records:
            errors.append(f"Split '{split_name}' is empty")
            continue

        report = validate_records(
            records,
            require_split_field=True,
            near_dup_threshold=near_dup_threshold,
        )
        errors.extend(f"[{split_name}] {err}" for err in report.errors)
        warnings.extend(f"[{split_name}] {warn}" for warn in report.warnings)

        for rec in records:
            if rec.get("split") != split_name:
                errors.append(
                    f"[{split_name}] {rec.get('doc_id')}: split field '{rec.get('split')}' mismatch"
                )

        split_templates[split_name] = {str(r["template_id"]) for r in records}
        split_doc_ids[split_name] = {str(r["doc_id"]) for r in records}
        split_hashes[split_name] = {str(r["text_sha256"]) for r in records}
        split_shingles[split_name] = [
            (str(r["doc_id"]), word_shingles(_extract_text(r))) for r in records
        ]
        all_records.extend(records)

    split_names = list(splits.keys())
    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            s1, s2 = split_names[i], split_names[j]
            tpl_overlap = sorted(split_templates.get(s1, set()) & split_templates.get(s2, set()))
            if tpl_overlap:
                errors.append(
                    f"Template leakage between '{s1}' and '{s2}': {tpl_overlap}"
                )

            id_overlap = sorted(split_doc_ids.get(s1, set()) & split_doc_ids.get(s2, set()))
            if id_overlap:
                errors.append(f"doc_id overlap between '{s1}' and '{s2}': {id_overlap[:5]}")

            hash_overlap = split_hashes.get(s1, set()) & split_hashes.get(s2, set())
            if hash_overlap:
                errors.append(
                    f"Exact text duplicate leakage between '{s1}' and '{s2}' ({len(hash_overlap)} hashes)"
                )

            for id_a, sh_a in split_shingles.get(s1, []):
                for id_b, sh_b in split_shingles.get(s2, []):
                    sim = jaccard_similarity(sh_a, sh_b)
                    if sim >= near_dup_threshold:
                        errors.append(
                            f"Cross-split near-duplicate ({sim:.3f}) between {s1}:{id_a} and {s2}:{id_b}"
                        )

    return ValidationReport(
        passed=len(errors) == 0,
        record_count=len(all_records),
        errors=errors,
        warnings=warnings,
        summary={"split_counts": split_counts},
    )


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate DocuSense AI synthetic datasets.")
    parser.add_argument("--raw", type=Path, help="Path to raw synthetic JSONL file.")
    parser.add_argument(
        "--processed-dir",
        type=Path,
        help="Directory containing train.jsonl, val.jsonl, and test_synthetic.jsonl.",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.raw and not args.processed_dir:
        parser.error("Provide --raw and/or --processed-dir.")

    overall_passed = True

    if args.raw:
        raw_records = load_jsonl(args.raw)
        raw_report = validate_records(raw_records, require_split_field=False)
        print(f"[RAW] {args.raw}: passed={raw_report.passed} records={raw_report.record_count}")
        print(f"      class_counts={raw_report.summary.get('class_counts')}")
        if raw_report.warnings:
            print(f"      warnings={len(raw_report.warnings)}")
        for err in raw_report.errors:
            print(f"      ERROR: {err}")
        overall_passed = overall_passed and raw_report.passed

    if args.processed_dir:
        splits = {
            "train": load_jsonl(args.processed_dir / "train.jsonl"),
            "val": load_jsonl(args.processed_dir / "val.jsonl"),
            "test": load_jsonl(args.processed_dir / "test_synthetic.jsonl"),
        }
        split_report = validate_splits(splits)
        print(
            f"[SPLITS] {args.processed_dir}: passed={split_report.passed} "
            f"records={split_report.record_count}"
        )
        print(f"         split_counts={split_report.summary.get('split_counts')}")
        if split_report.warnings:
            print(f"         warnings={len(split_report.warnings)}")
        for err in split_report.errors:
            print(f"         ERROR: {err}")
        overall_passed = overall_passed and split_report.passed

    return 0 if overall_passed else 1


if __name__ == "__main__":
    sys.exit(_main())
