# DocuSense AI — Dataset Manifest

> **Manifest Status:** `UPDATED SELECTION PLAN — AWAITING APPROVAL BEFORE IMPLEMENTATION/DOWNLOAD`  
> No datasets have been downloaded, no synthetic files have been generated, and no preprocessing scripts have been executed yet. Exact checksums, download dates, and split counts will be populated once implementation begins.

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
| `SYN-01` | **Synthetic Fictional Vault Corpus** (`data/synthetic/`) | Local generator (`seed=42`) | Project-owned (Zero PII) | `v0.1 (Planned)` | `TBD` | `.jsonl` / `.txt` + metadata `.json` | **Approved (Primary)** | Primary corpus across all 5 classes (initial target: 750 docs = 150/class; 6–8 templates/class) |
| `PUB-01` | **CUAD** (`theatticusproject/cuad`) | [atticusprojectai.org/cuad](https://www.atticusprojectai.org/cuad) / [github.com/The-Atticus-Project/cuad](https://github.com/The-Atticus-Project/cuad) | **CC BY 4.0** *(Caveat: underlying SEC EDGAR contracts carry no warranty)* | `v1` | `TBD` | `.txt` / `.pdf` / `.json` | **Conditionally Approved** | Reserved strictly for supplementary legal-language & long-doc RAG/chunking evaluation; excluded from 5-class classification evaluation |
| `PUB-02` | **SROIE** (ICDAR 2019) | [rrc.cvc.uab.es/?ch=13&com=downloads](https://rrc.cvc.uab.es/?ch=13&com=downloads) | **CC BY 4.0** *(Portal registration required)* | `ICDAR 2019` | `TBD` | `.jpg` + `.txt` | **Conditionally Approved** | Reserved strictly for OCR & receipt metadata extraction experiments; do not auto-map to `Banking & Finance` |
| `PUB-03` | **Enron-Spam** (`SetFit/enron_spam`) | Original: Metsis et al. (2006) / CMU Enron; Mirror: [huggingface.co/datasets/SetFit/enron_spam](https://huggingface.co/datasets/SetFit/enron_spam) | Mirror: `MIT` / Upstream: Public FERC research corpus *(unverified commercial warranty)* | `TBD` | `TBD` | `.parquet` / `.jsonl` | **Pending** | Awaiting provenance, licensing, and residual PII audit (`ham` excluded; only `spam` under review) |
| `PUB-04` | **Open Resumes** (`datasetmaster/resumes` / `opensporks/resumes`) | [huggingface.co/datasets/datasetmaster/resumes](https://huggingface.co/datasets/datasetmaster/resumes) | Uploader tags: `MIT` / `CC0` *(provenance unverified)* | `TBD` | `TBD` | `.json` / `.csv` | **Pending** | Awaiting scraping permission, license validity, and real-candidate PII audit |
| `DEF-01` | **IBM DocLayNet** (`ds4sd/DocLayNet`) | [github.com/DS4SD/DocLayNet](https://github.com/DS4SD/DocLayNet) | `CDLA-Permissive-1.0` | `v1.1 / v1.2` | `N/A` | `.png` + `.json` | **Deferred** | Layout benchmark; layout labels not used as semantic categories |
| `DEF-02` | **CORD** (`clovaai/cord`) | [github.com/clovaai/cord](https://github.com/clovaai/cord) | `CC BY 4.0` | `v1 / v2` | `N/A` | `.png` + `.json` | **Deferred** | Indonesian receipt KIE; excluded from initial training corpus |
| `DEF-03` | **FUNSD** | [guillaumejaume.github.io/FUNSD](https://guillaumejaume.github.io/FUNSD/) | `Non-commercial / Research only` (EPFL-LTS5) | `v1` | `N/A` | `.png` + `.json` | **Deferred** | Excluded due to non-commercial restriction & 199-form size |
| `REJ-01` | **RVL-CDIP** | [cs.cmu.edu/~aharley/rvl-cdip](https://www.cs.cmu.edu/~aharley/rvl-cdip/) | `Uncertain / IIT-CDIP LTDL` | `v1` | `N/A` | `.tif` (~37 GB) | **Rejected** | Do not download |

---

## 3. Synthetic Dataset Generation Specification (`SYN-01`)

- **Generator Script:** `data/synthetic/generate_corpus.py` *(not yet implemented)*
- **Output Directory (Git-Ignored):** `data/synthetic/generated/`
- **Random Seed:** `42`
- **Initial Volume:** `750` documents (`150` per class across `5` classes)
- **Template Families:** `6–8` independent `template_id` families per class; partitioned at the `template_id` level so test templates are strictly unseen during training and validation.
- **Document Lengths & Layouts:** Mixed compact OCR blocks (`80–180` words), standard forms/notices (`180–400` words), and multi-section agreements/statements (`450–1,100` words) balanced across all 5 classes.
- **OCR Noise Profile:** `40%` clean digital text, `40%` mild OCR noise, `20%` moderate/heavy scan noise (character confusions, line-wrap breaks, whitespace artifacts).
- **Zero-PII Safeguards:** Fictional entities/domains (`@example.invalid`, `@docusense-synth.test`), unmistakable placeholder identifiers only (Phone: `+91-XXXXX-XXXXX`, IFSC: `SYNTH0000000`, Account: `XXXX-XXXX-XXXX`, Document ID: `SYNTH-DOC-000001`, Aadhaar-style mask: `XXXX-XXXX-0000`), plus automated pre-save regex/PII checks ensuring no real-looking credentials are generated.

---

## 4. Preprocessing & Splitting Protocol (`ml/preprocessing.py`)

1. Normalize Unicode (`NFKC`), line breaks, and redundant whitespace; remove control characters and source-specific leakage markers.
2. Deduplicate **before splitting** using normalized SHA-256 hashes (exact duplicates) and similarity filtering (near-duplicates).
3. Split via **group-aware stratified partitioning** (`group_id = template_id`, `RANDOM_SEED = 42`):
   - Initial synthetic target ratio: `60% train (90/class) / 20% val (30/class) / 20% test (30/class)` — ensuring dedicated unseen template families in both `val` and `test` (exploratory initial corpus; expandable via learning curves and overfitting monitoring).
   - Supplementary public benchmarks (`CUAD` for legal-language/RAG chunking, `SROIE` for OCR/receipt extraction) are stored and tracked separately and **excluded** from 5-class classification splits unless a defensible mapping is established.
4. Write frozen output files to `data/processed/` (git-ignored) and populate exact counts and SHA-256 digests below.

---

## 5. Split-Level Tracking (To Be Populated Upon Generation)

### A. Training Split (`data/processed/train.jsonl`)
- **Provenance Breakdown:** `SYN-01` (train templates only)
- **Generation Date / SHA-256:** `TBD` / `TBD`

| Category | Synthetic Count | Total | Template IDs |
| :--- | :---: | :---: | :--- |
| `Identity & KYC` | `90 (target)` | `TBD` | `TBD` |
| `Banking & Finance` | `90 (target)` | `TBD` | `TBD` |
| `Land & Legal / Property` | `90 (target)` | `TBD` | `TBD` |
| `Personal Documents` | `90 (target)` | `TBD` | `TBD` |
| `Spam / Junk` | `90 (target)` | `TBD` | `TBD` |
| **Total Train** | `450 (target)` | `TBD` | — |

### B. Validation Split (`data/processed/val.jsonl`)
- **Provenance Breakdown:** `SYN-01` (held-out val templates only)
- **Generation Date / SHA-256:** `TBD` / `TBD`

| Category | Synthetic Count | Total | Template IDs |
| :--- | :---: | :---: | :--- |
| `Identity & KYC` | `30 (target)` | `TBD` | `TBD` |
| `Banking & Finance` | `30 (target)` | `TBD` | `TBD` |
| `Land & Legal / Property` | `30 (target)` | `TBD` | `TBD` |
| `Personal Documents` | `30 (target)` | `TBD` | `TBD` |
| `Spam / Junk` | `30 (target)` | `TBD` | `TBD` |
| **Total Val** | `150 (target)` | `TBD` | — |

### C. Test Split — Synthetic Unseen Templates (`data/processed/test_synthetic.jsonl`)
- **Provenance Breakdown:** `SYN-01` (strictly unseen test templates only; measures cross-template synthetic performance, not real-world generalization)
- **Generation Date / SHA-256:** `TBD` / `TBD`

| Category | Synthetic Count | Total | Unseen Template IDs |
| :--- | :---: | :---: | :--- |
| `Identity & KYC` | `30 (target)` | `TBD` | `TBD` |
| `Banking & Finance` | `30 (target)` | `TBD` | `TBD` |
| `Land & Legal / Property` | `30 (target)` | `TBD` | `TBD` |
| `Personal Documents` | `30 (target)` | `TBD` | `TBD` |
| `Spam / Junk` | `30 (target)` | `TBD` | `TBD` |
| **Total Synthetic Test** | `150 (target)` | `TBD` | — |

### D. Supplementary Legal-Language & RAG/Chunking Evaluation Slice (`CUAD`)
- **Provenance:** `PUB-01` (`CUAD`, unseen corporate contract documents only; **excluded from 5-class classification evaluation**)
- **Generation Date / SHA-256:** `TBD` / `TBD`
- **Row Count / Notes:** `TBD`

### E. OCR & Metadata Extraction Benchmark Slice (Separate from Classification)
- **Provenance:** `PUB-02` (`SROIE` receipts, if registered & downloaded for `document_processing/` testing only)
- **Download Date / Version / SHA-256:** `TBD`
- **Notes:** Never merged into `Banking & Finance` classification splits.

---

## 6. Reproducibility Record

- **Random Seed:** `42`
- **Preprocessing Script:** `ml/preprocessing.py` *(not yet implemented)*
- **Last Run:** `N/A`
