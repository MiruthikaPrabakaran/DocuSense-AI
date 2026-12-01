# DocuSense AI

DocuSense AI is an intelligent document classification, metadata extraction, and personal document vault application featuring smart digital document cards and grounded Retrieval-Augmented Generation (**"Ask My Documents"**).

> **Disclaimer:** DocuSense AI is an independent portfolio and educational project. It does **not** integrate with DigiLocker or any government system, and it does **not** perform legal or official document authenticity verification. User-reviewed cards are labeled **"Confirmed by You"**.

---

## Project Status (Day 1 Milestone Completed)

### Implemented (Day 1)
- **Dataset Research & Manifest:** Audited public document benchmarks (RVL-CDIP, CORD, FUNSD, SROIE, CUAD, DocLayNet, Enron-Spam, Open Resumes) in [docs/dataset_research.md](docs/dataset_research.md) and documented provenance/checksums in [data/MANIFEST.md](data/MANIFEST.md).
- **Synthetic Fictional Corpus (`data/synthetic/`):** Deterministic (`seed=42`) generator across **40 structurally distinct template families** (8 per category: `4 train / 2 val / 2 test`), controlled OCR noise, zero real PII, and unmistakable synthetic placeholders (`+91-XXXXX-XXXXX`, `SYNTH0000000`, `XXXX-XXXX-XXXX`, `XXXX-XXXX-0000`, `SYNTH-DOC-000001`).
- **Preprocessing & Validation (`ml/preprocessing.py`, `ml/validate_dataset.py`):** Unicode `NFKC` normalization, pre-split exact SHA-256 + near-duplicate detection, strict template-family split isolation (`450 train / 150 val / 150 test`), and automated PII/leakage auditing.
- **Classical ML Baseline (`ml/train_classical.py`, `ml/predict.py`, `ml/evaluate.py`):** TF-IDF + Logistic Regression trained on `train`, tuned via validation Macro F1 on `val`, persisted locally under `models/` (git-ignored), and evaluated on held-out `test_synthetic.jsonl` with saved metrics in `results/`.
- **Glassmorphism React Frontend (`frontend/`):** Responsive React + Vite + Tailwind CSS SPA featuring dark-navy frosted-glass design across five interactive demo screens:
  - **Dashboard** (stats, category breakdown, expiry alerts, recent uploads, activity feed)
  - **Document Vault** (grid/list toggle, filename/ID search, category & status filters, sorting, masked identifiers, detail preview modal, "Confirmed by You" review, delete confirmation)
  - **Upload Documents** (drag-and-drop PDF/JPG/JPEG/PNG/TXT validation, size limits, simulated transfer progress with explicit Day 2 backend notice)
  - **Ask My Documents (Demo)** (chat UI, vault vs. single-document scope selector, suggested prompts, source-page citations, grounded abstention demo)
  - **Expiry Tracker** (Valid, Expiring Soon, Expired, and Needs Review status tracking, filtering, and sorting)
- **Automated Python Tests (`tests/`):** Pytest coverage for dataset generation, PII safety, deduplication, split isolation, and Logistic Regression training/inference/evaluation.

### Planned Roadmap (Day 2)
- **Additional ML / DL / Transformer Models:** SVM, Decision Tree, LDA (with TruncatedSVD), custom PyTorch neural network, and fine-tuned Hugging Face DistilBERT with unified cross-model comparison.
- **Document Processing & OCR:** PyMuPDF digital PDF extraction, Tesseract OCR for scanned PDFs/images, and regex/date metadata extractors (`document_processing/`).
- **Backend & Persistence:** FastAPI modular monolith (`backend/app/`), JWT authentication, private auth-gated file storage, and PostgreSQL integration.
- **Production RAG ("Ask My Documents"):** Modular `rag/` package using PyTorch Sentence Transformers (`all-MiniLM-L6-v2`), local FAISS index with user-level isolation, calibrated evidence validation, and benchmarked local Hugging Face answer generation.
- **Containerization:** Docker & Docker Compose packaging after full-stack local verification.

---

## Current Architecture & Folder Structure

```text
DocuSense AI/
├── frontend/                  # Implemented (Day 1): React + Vite + Tailwind CSS glassmorphism SPA
│   └── src/
│       ├── components/        # GlassCard, Badges, DocumentCard, DocumentDetailModal, DeleteConfirmModal
│       ├── data/mockData.js   # Fictional sample vault records & demo RAG responses
│       ├── layouts/           # AppLayout with collapsible sidebar & mobile drawer
│       ├── pages/             # Dashboard, DocumentVault, UploadDocuments, AskDocuments, ExpiryTracker
│       └── services/api.js    # REST service stubs for Day 2 FastAPI integration
├── data/
│   ├── MANIFEST.md            # Source registry, split counts, SHA-256 digests & limitations
│   ├── synthetic/             # 40 template families & deterministic corpus generator
│   │   ├── generated/         # (git-ignored) synthetic_smoke.jsonl, synthetic_corpus_v1.jsonl
│   └── processed/             # (git-ignored) train.jsonl, val.jsonl, test_synthetic.jsonl
├── ml/                        # Implemented (Day 1): preprocessing, validation, TF-IDF + LogReg, predict, evaluate
├── results/                   # Saved evaluation metrics (logistic_regression_eval.json, report.md)
├── models/                    # Saved .joblib model & vectorizer artifacts (git-ignored)
├── docs/dataset_research.md   # Public dataset audit & synthetic corpus design
├── tests/                     # Automated pytest suite
├── backend/app/               # Planned (Day 2): FastAPI modular monolith
├── document_processing/       # Planned (Day 2): PyMuPDF, Tesseract OCR, regex/date extractors
├── rag/                       # Planned (Day 2): Chunking, embeddings, FAISS retrieval, grounded QA
├── storage/                   # Planned (Day 2): Private uploads & local FAISS index (git-ignored)
├── requirements.txt           # Day 1 Python dependencies (numpy, pandas, scikit-learn, pytest)
└── .gitignore
```

---

## Technology Stack

- **Day 1 Active:** Python 3.12 (`uv`), Scikit-learn, NumPy, Pandas, Pytest, React.js, Vite, Tailwind CSS, React Router, Lucide React, Git.
- **Day 2 Planned:** PyTorch, Hugging Face Transformers (DistilBERT), Sentence Transformers (`all-MiniLM-L6-v2`), FAISS (`faiss-cpu`), PyMuPDF, Tesseract OCR, FastAPI, PostgreSQL, Docker.

---

## Setup & Usage Commands

### 1. Python Environment Setup (No `Activate.ps1` Required)
```powershell
uv python pin 3.12
uv venv --python 3.12
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
```

### 2. Synthetic Dataset Generation, Preprocessing & Validation
```powershell
# Generate 750-document synthetic corpus (seed=42)
.\.venv\Scripts\python.exe -m data.synthetic.generate_corpus --mode full --seed 42

# Preprocess, deduplicate, and create template-disjoint splits (450 train / 150 val / 150 test)
.\.venv\Scripts\python.exe -m ml.preprocessing --input data/synthetic/generated/synthetic_corpus_v1.jsonl --output-dir data/processed --seed 42

# Validate raw and processed splits (schema, labels, duplicates, PII, template leakage)
.\.venv\Scripts\python.exe -m ml.validate_dataset --raw data/synthetic/generated/synthetic_corpus_v1.jsonl --processed-dir data/processed
```

### 3. Logistic Regression Training, Evaluation & Inference
```powershell
# Train & select best TF-IDF + Logistic Regression hyperparameters on validation split
.\.venv\Scripts\python.exe -m ml.train_classical

# Evaluate on held-out synthetic test split and save metrics to results/
.\.venv\Scripts\python.exe -m ml.evaluate

# Run single-document inference
.\.venv\Scripts\python.exe -m ml.predict --text "Aurelia National Bank monthly statement IFSC SYNTH0000000 account XXXX-XXXX-XXXX"
```

### 4. Frontend Installation & Run
```powershell
cd frontend
npm install
npm run dev       # Local dev server
npm run build     # Production build check
```

### 5. Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
