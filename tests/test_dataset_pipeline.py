"""Tests for synthetic corpus generation, preprocessing, and dataset validation."""

from __future__ import annotations

from pathlib import Path

from data.synthetic.generate_corpus import generate_corpus, write_jsonl
from data.synthetic.templates import TEMPLATE_REGISTRY
from ml import CATEGORIES
from ml.preprocessing import (
    deduplicate_records,
    normalize_text,
    run_preprocessing,
    split_by_template_group,
)
from ml.validate_dataset import (
    find_pii_issues,
    normalized_text_hash,
    validate_records,
    validate_splits,
)


def test_template_registry_has_40_disjoint_split_families() -> None:
    assert len(TEMPLATE_REGISTRY) == 40
    for category in CATEGORIES:
        per_split = {
            split: [
                spec.template_id
                for spec in TEMPLATE_REGISTRY
                if spec.category == category and spec.split_group == split
            ]
            for split in ("train", "val", "test")
        }
        assert len(per_split["train"]) == 4
        assert len(per_split["val"]) == 2
        assert len(per_split["test"]) == 2
        assert set(per_split["train"]).isdisjoint(per_split["val"])
        assert set(per_split["train"]).isdisjoint(per_split["test"])
        assert set(per_split["val"]).isdisjoint(per_split["test"])


def test_generate_smoke_corpus_is_deterministic_and_balanced() -> None:
    run_a = generate_corpus(mode="smoke", seed=42)
    run_b = generate_corpus(mode="smoke", seed=42)

    assert len(run_a) == 25
    assert run_a == run_b

    report = validate_records(run_a, require_split_field=False)
    assert report.passed, report.errors
    assert report.summary["class_counts"] == {cat: 5 for cat in CATEGORIES}


def test_ocr_noise_preserves_synthetic_urls_and_placeholders() -> None:
    import random
    from data.synthetic.generate_corpus import _apply_ocr_noise

    sample = (
        "Notice SYNTH-SPAM-000015 on 01/05/2025: verify at "
        "http://kyc-update-fast.example.invalid/verify-now or "
        "https://rewards-redeem-portal.docusense-synth.test/claim?id=05 "
        "or email aarav.rao.001@example.invalid or call +91-XXXXX-XXXXX "
        "(IFSC SYNTH0000000, Account XXXX-XXXX-XXXX, ID XXXX-XXXX-0000)."
    )
    noisy = _apply_ocr_noise(sample, "moderate", random.Random(42))
    assert "http://kyc-update-fast.example.invalid/verify-now" in noisy
    assert "https://rewards-redeem-portal.docusense-synth.test/claim?id=05" in noisy
    assert "SYNTH-SPAM-000015" in noisy
    assert "aarav.rao.001@example.invalid" in noisy
    assert "+91-XXXXX-XXXXX" in noisy
    assert "SYNTH0000000" in noisy
    assert "XXXX-XXXX-XXXX" in noisy
    assert "XXXX-XXXX-0000" in noisy


def test_pii_validator_avoids_false_positives_on_safe_text() -> None:
    safe_sample = (
        "NATIONAL AUTHORITY — TEST RECORD SYNTH-DOC-000001\n"
        "Date of Birth: 14/08/1996 | Issue Date: 2025-02-01 | Expiry: August 14, 2030\n"
        "Amount Paid: INR 1,25,000.00 | Property Value: INR 45,00,000.00\n"
        "Phone: +91-XXXXX-XXXXX | IFSC: SYNTH0000000 | Account: XXXX-XXXX-XXXX\n"
        "Masked ID: XXXX-XXXX-0000 | Email: aarav.rao.001@example.invalid\n"
        "Alternate Email: meera.iyer.002@docusense-synth.test"
    )
    assert find_pii_issues(safe_sample) == []


def test_pii_validator_catches_real_looking_credentials() -> None:
    assert find_pii_issues("Contact me at user@gmail.com")
    assert find_pii_issues("Mobile: +91-9876543210")
    assert find_pii_issues("Aadhaar: 2345-6789-0123")
    assert find_pii_issues("PAN: ABCDE1234F")
    assert find_pii_issues("IFSC: SBIN0001234")
    assert find_pii_issues("Card: 4111-2222-3333-4444")


def test_deduplication_removes_exact_and_near_duplicates() -> None:
    base_text = (
        "Aurelia National Bank monthly statement for account XXXX-XXXX-XXXX "
        "showing payroll credit and rent transfer dated 2025-03-10."
    )
    records = [
        {
            "doc_id": "SYNTH-DOC-000001",
            "category": "Banking & Finance",
            "label_id": 1,
            "template_id": "fin_savings_statement",
            "split_group": "train",
            "raw_text": base_text,
            "metadata": {},
            "provenance": "SYN-01",
        },
        {
            "doc_id": "SYNTH-DOC-000002",
            "category": "Banking & Finance",
            "label_id": 1,
            "template_id": "fin_savings_statement",
            "split_group": "train",
            "raw_text": "  " + base_text.replace("monthly", "MONTHLY") + "  ",
            "metadata": {},
            "provenance": "SYN-01",
        },
        {
            "doc_id": "SYNTH-DOC-000003",
            "category": "Banking & Finance",
            "label_id": 1,
            "template_id": "fin_savings_statement",
            "split_group": "train",
            "raw_text": base_text + " Verified.",
            "metadata": {},
            "provenance": "SYN-01",
        },
    ]

    unique, stats = deduplicate_records(records, near_dup_threshold=0.80)
    assert len(unique) == 1
    assert stats["exact_dropped"] == 1
    assert stats["near_dropped"] == 1


def test_end_to_end_smoke_preprocessing_and_split_validation(tmp_path: Path) -> None:
    smoke_records = generate_corpus(mode="smoke", seed=42)
    raw_path = tmp_path / "smoke.jsonl"
    processed_dir = tmp_path / "processed"
    write_jsonl(smoke_records, raw_path)

    stats = run_preprocessing(raw_path, processed_dir, seed=42)
    assert stats["dedup"]["exact_dropped"] == 0
    assert stats["splits"]["train"]["count"] == 15
    assert stats["splits"]["val"]["count"] == 5
    assert stats["splits"]["test"]["count"] == 5

    train_tpls = set(stats["splits"]["train"]["template_ids"])
    val_tpls = set(stats["splits"]["val"]["template_ids"])
    test_tpls = set(stats["splits"]["test"]["template_ids"])
    assert train_tpls.isdisjoint(val_tpls)
    assert train_tpls.isdisjoint(test_tpls)
    assert val_tpls.isdisjoint(test_tpls)


def test_validate_splits_catches_template_and_hash_leakage() -> None:
    smoke_records = generate_corpus(mode="smoke", seed=42)
    deduped, _ = deduplicate_records(smoke_records)
    splits = split_by_template_group(deduped, seed=42)

    # Inject a cloned train record into test with matching template_id and text hash
    leaked = dict(splits["train"][0])
    leaked["doc_id"] = "SYNTH-DOC-999999"
    leaked["split"] = "test"
    leaked["clean_text"] = normalize_text(leaked["clean_text"])
    leaked["text_sha256"] = normalized_text_hash(leaked["clean_text"])
    splits["test"].append(leaked)

    report = validate_splits(splits)
    assert not report.passed
    assert any("Template leakage" in err for err in report.errors)
    assert any("Exact text duplicate leakage" in err for err in report.errors)
