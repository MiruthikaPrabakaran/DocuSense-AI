# DocuSense AI — Dataset Manifest

> **Manifest Status:** `DAY 1 ACTIVE — SYNTHETIC CORPUS GENERATED, PREPROCESSED & VALIDATED (2026-12-01)`  
> Public datasets remain undownloaded. Generated raw (`data/synthetic/generated/`) and processed (`data/processed/`) JSONL splits are kept strictly local and git-ignored.

---

## 1. Target Label Schema

| Label ID | Category Name | Scope Description |
| :--- | :--- | :--- |
| `0` | `Identity & KYC` | Fictional ID proofs (masked Aadhaar-style, PAN-style, Passport, Driving License), KYC & address verification forms |
| `1` | `Banking & Finance` | Fictional bank statements, loan sanction letters, NEFT/IMPS advices, FD receipts, credit card bills, TDS notices |
| `2` | `Land & Legal / Property` | Fictional rental agreements, sale deeds, property tax receipts, land survey extracts, NOCs |
| `3` | `Personal Documents` | Fictional marksheets, degree/bonafide certificates, medical bills/summaries, insurance policies, travel tickets, CVs |
| `4` | `Spam / Junk` | Fictional spam emails, KYC-phishing alerts, fake loan/lottery scams, unsolicited promotional flyers |

---

## 2. Dataset Source Registry (Status & Provenance)

| Source ID | Dataset / Generator | Official Source URL | License | Dataset Version | Download / Gen Date | File Format | Status | Intended Role & Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SYN-01` | **Synthetic Fictional Vault Corpus** (`data/synthetic/`) | Local generator (`seed=42`) | Project-owned (Zero PII) | `v1.0` | `2026-12-01` | `.jsonl` | **Approved & Generated** | Primary corpus across all 5 classes (`750` docs = `150`/class; `40` template families). Raw SHA-256: `9a6223def4c4094d75940c589f1ef97257b7a630c161352cafab636e84b05cff` |
| `PUB-01` | **CUAD** (`theatticusproject/cuad`) | [atticusprojectai.org/cuad](https://www.atticusprojectai.org/cuad) / [github.com/The-Atticus-Project/cuad](https://github.com/The-Atticus-Project/cuad) | **CC BY 4.0** *(Caveat: underlying SEC EDGAR contracts carry no warranty)* | `v1` | `Not downloaded` | `.txt` / `.pdf` / `.json` | **Conditionally Approved** | Reserved strictly for Day 2 supplementary legal-language & long-doc RAG/chunking evaluation; excluded from 5-class classification evaluation |
| `PUB-02` | **SROIE** (ICDAR 2019) | [rrc.cvc.uab.es/?ch=13&com=downloads](https://rrc.cvc.uab.es/?ch=13&com=downloads) | **CC BY 4.0** *(Portal registration required)* | `ICDAR 2019` | `Not downloaded` | `.jpg` + `.txt` | **Conditionally Approved** | Reserved strictly for Day 2 OCR & receipt metadata extraction experiments; do not auto-map to `Banking & Finance` |
| `PUB-03` | **Enron-Spam** (`SetFit/enron_spam`) | Original: Metsis et al. (2006) / CMU Enron; Mirror: [huggingface.co/datasets/SetFit/enron_spam](https://huggingface.co/datasets/SetFit/enron_spam) | Mirror: `MIT` / Upstream: Public FERC research corpus *(unverified commercial warranty)* | `N/A` | `Not downloaded` | `.parquet` / `.jsonl` | **Pending** | Awaiting provenance, licensing, and residual PII audit (`ham` excluded) |
| `PUB-04` | **Open Resumes** (`datasetmaster/resumes` / `opensporks/resumes`) | [huggingface.co/datasets/datasetmaster/resumes](https://huggingface.co/datasets/datasetmaster/resumes) | Uploader tags: `MIT` / `CC0` *(provenance unverified)* | `N/A` | `Not downloaded` | `.json` / `.csv` | **Pending** | Awaiting scraping permission, license validity, and real-candidate PII audit |
| `DEF-01` | **IBM DocLayNet** (`ds4sd/DocLayNet`) | [github.com/DS4SD/DocLayNet](https://github.com/DS4SD/DocLayNet) | `CDLA-Permissive-1.0` | `v1.1 / v1.2` | `N/A` | `.png` + `.json` | **Deferred** | Layout benchmark; layout labels not used as semantic categories |
| `DEF-02` | **CORD** (`clovaai/cord`) | [github.com/clovaai/cord](https://github.com/clovaai/cord) | `CC BY 4.0` | `v1 / v2` | `N/A` | `.png` + `.json` | **Deferred** | Indonesian receipt KIE; excluded from initial training corpus |
| `DEF-03` | **FUNSD** | [guillaumejaume.github.io/FUNSD](https://guillaumejaume.github.io/FUNSD/) | `Non-commercial / Research only` (EPFL-LTS5) | `v1` | `N/A` | `.png` + `.json` | **Deferred** | Excluded due to non-commercial restriction & 199-form size |
| `REJ-01` | **RVL-CDIP** | [cs.cmu.edu/~aharley/rvl-cdip](https://www.cs.cmu.edu/~aharley/rvl-cdip/) | `Uncertain / IIT-CDIP LTDL` | `v1` | `N/A` | `.tif` (~37 GB) | **Rejected** | Do not download |

---

## 3. Synthetic Dataset Generation Specification & Limitations (`SYN-01`)

- **Generator Script:** `data/synthetic/generate_corpus.py` + `data/synthetic/templates.py`
- **Output File (Git-Ignored):** `data/synthetic/generated/synthetic_corpus_v1.jsonl`
- **Random Seed:** `42` (verified deterministic byte-for-byte match against in-memory regeneration)
- **Generated Volume:** `750` documents (`150` per class across `5` classes)
- **Template Families:** `40` structurally distinct `template_id` families (`8` per class: `4` train / `2` val / `2` test), strictly disjoint across splits.
- **Observed Length Profile:** Concise single-page style (`47–124` words per document; category averages `~61–74` words), balanced across classes so length does not leak labels.
- **OCR Noise Profile:** `40%` clean digital text, `40%` mild OCR noise, `20%` moderate scan noise (character confusions, spacing/line breaks, `[SCAN-OCR PAGE ...]` headers) while preserving synthetic placeholders and `.example.invalid` / `.docusense-synth.test` URLs.
- **Zero-PII Safeguards:** Fictional entities/domains (`@example.invalid`, `@docusense-synth.test`), unmistakable placeholders (`+91-XXXXX-XXXXX`, `SYNTH0000000`, `XXXX-XXXX-XXXX`, `XXXX-XXXX-0000`, `SYNTH-<PREFIX>-<ID>`), enforced by `ml/validate_dataset.py` (`0` PII hits).
- **Documented Limitations:**
  1. Synthetic unseen-template accuracy reflects cross-template generalization on synthetic text only, **not** real-world OCR performance on noisy multi-page scanned PDFs.
  2. Current templates are concise (`47–124` words); multi-page long-context behavior (e.g., DistilBERT 512-token truncation) is not yet stressed by this `v1.0` corpus.

---

## 4. Preprocessing & Splitting Protocol (`ml/preprocessing.py`)

1. Canonical Unicode `NFKC` normalization, line-break standardization, control-character removal, and whitespace normalization.
2. Pre-split deduplication: exact normalized SHA-256 + word 3-gram Jaccard near-duplicate check (`threshold=0.90`). Observed drops on `v1.0`: `exact_dropped=0`, `near_dropped=0` (`750` kept).
3. Strictly template-grouped partition (`seed=42`): `60% train (90/class) / 20% val (30/class) / 20% test (30/class)` with zero `template_id` or normalized text overlap across splits (`warnings=[]`).
4. Validation verified via `ml/validate_dataset.py` (`passed=True` on raw and processed splits).

---

## 5. Split-Level Tracking (Populated 2026-12-01)

### A. Training Split (`data/processed/train.jsonl`)
- **Provenance:** `SYN-01` (20 train template families only)
- **Generation Date:** `2026-12-01`
- **SHA-256:** `4e3a641c696a59635316ce4b8899483186627618991269ce84aa33a344f0175e`

| Category | Synthetic Count | Template IDs |
| :--- | :---: | :--- |
| `Identity & KYC` | `90` | `kyc_driving_license`, `kyc_national_id_card`, `kyc_passport_bio`, `kyc_tax_pan_card` |
| `Banking & Finance` | `90` | `fin_fd_receipt`, `fin_loan_sanction`, `fin_neft_advice`, `fin_savings_statement` |
| `Land & Legal / Property` | `90` | `prop_land_survey_patta`, `prop_rental_agreement`, `prop_sale_deed_abstract`, `prop_tax_receipt` |
| `Personal Documents` | `90` | `pers_degree_provisional`, `pers_insurance_policy`, `pers_medical_discharge`, `pers_university_marksheet` |
| `Spam / Junk` | `90` | `spam_fake_loan_approval`, `spam_kyc_phishing`, `spam_lottery_prize`, `spam_plot_investment_flyer` |
| **Total Train** | **`450`** | `20` template families |

### B. Validation Split (`data/processed/val.jsonl`)
- **Provenance:** `SYN-01` (10 held-out validation template families only)
- **Generation Date:** `2026-12-01`
- **SHA-256:** `dbc6a0265e5dbc97ec37252f4a5b66ae6a61ce7ec23f8afed4f2673e20b85ddd`

| Category | Synthetic Count | Template IDs |
| :--- | :---: | :--- |
| `Identity & KYC` | `30` | `kyc_bank_update_form`, `kyc_telecom_caf` |
| `Banking & Finance` | `30` | `fin_credit_card_bill`, `fin_tds_summary` |
| `Land & Legal / Property` | `30` | `prop_noc_certificate`, `prop_possession_letter` |
| `Personal Documents` | `30` | `pers_offer_letter`, `pers_travel_itinerary` |
| `Spam / Junk` | `30` | `spam_credit_limit_scam`, `spam_crypto_newsletter` |
| **Total Val** | **`150`** | `10` template families |

### C. Test Split — Synthetic Unseen Templates (`data/processed/test_synthetic.jsonl`)
- **Provenance:** `SYN-01` (10 strictly unseen test template families; measures cross-template synthetic performance, not real-world generalization)
- **Generation Date:** `2026-12-01`
- **SHA-256:** `be81428a90d6c96ef5be11b1ac1925a662c8a9b469dc1236a7d7a68d559286b7`

| Category | Synthetic Count | Unseen Template IDs |
| :--- | :---: | :--- |
| `Identity & KYC` | `30` | `kyc_address_affidavit`, `kyc_voter_roll_extract` |
| `Banking & Finance` | `30` | `fin_cheque_return_memo`, `fin_emi_schedule` |
| `Land & Legal / Property` | `30` | `prop_encumbrance_extract`, `prop_lease_renewal_addendum` |
| `Personal Documents` | `30` | `pers_bonafide_letter`, `pers_fictional_resume` |
| `Spam / Junk` | `30` | `spam_edtech_promo`, `spam_retail_voucher` |
| **Total Synthetic Test** | **`150`** | `10` unseen template families |

### D. Supplementary Legal-Language & RAG/Chunking Evaluation Slice (`CUAD`)
- **Provenance:** `PUB-01` (`CUAD`, **excluded from 5-class classification evaluation**)
- **Status:** `Not downloaded (Day 2)`

### E. OCR & Metadata Extraction Benchmark Slice (Separate from Classification)
- **Provenance:** `PUB-02` (`SROIE` receipts, **excluded from `Banking & Finance` classification splits**)
- **Status:** `Not downloaded (Day 2)`

---

## 6. Reproducibility Record

- **Random Seed:** `42`
- **Generation Command:** `.\.venv\Scripts\python.exe -m data.synthetic.generate_corpus --mode full --seed 42`
- **Preprocessing Command:** `.\.venv\Scripts\python.exe -m ml.preprocessing --input data/synthetic/generated/synthetic_corpus_v1.jsonl --output-dir data/processed --seed 42`
- **Validation Command:** `.\.venv\Scripts\python.exe -m ml.validate_dataset --raw data/synthetic/generated/synthetic_corpus_v1.jsonl --processed-dir data/processed`
- **Last Executed:** `2026-12-01` (`passed=True`, `750` total records, `0` errors, `0` warnings)
