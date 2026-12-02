# DocuSense AI

DocuSense AI is an intelligent document classification, metadata extraction, and personal document vault application featuring smart digital document cards, a FastAPI backend, and a glassmorphism React frontend.

> **Disclaimer:** DocuSense AI is an independent portfolio and educational project. It does **not** integrate with DigiLocker or any government system, and it does **not** perform legal or official document authenticity verification. User-reviewed cards are labeled **"Confirmed by You"**.

---

## Project Status (Day 2 Milestone)

### Implemented & Verified
- **Synthetic Corpus & Validation ([data/MANIFEST.md](data/MANIFEST.md)):** 750 fictional Indian-style documents (`seed=42`) across 40 disjoint template families (`450 train / 150 val / 150 test`), zero-PII placeholder safeguards, and automated dataset validation (`ml/validate_dataset.py`).
- **Classical ML Suite (`ml/train_classical.py`, `ml/predict.py`, `ml/evaluate.py`):**
  - TF-IDF + Logistic Regression (`tfidf-logreg-v1.0`, default backend classifier)
  - TF-IDF + Calibrated Linear SVM (`tfidf-svm-v1.0`)
  - TF-IDF + Decision Tree (`tfidf-dt-v1.0`)
  - TF-IDF + `TruncatedSVD` + Linear Discriminant Analysis (`tfidf-svd-lda-v1.0`)
- **Deep Learning & Transformer Pipelines:**
  - Custom PyTorch Embedding + Masked Mean/Max Pooling MLP (`ml/train_neural_network.py`) with early stopping and `.pt` checkpointing.
  - Fine-tuned Hugging Face DistilBERT (`ml/train_distilbert.py`) with truncation logging and overfitting gap tracking.
  - Cross-model evaluation reports saved in [results/model_comparison.md](results/model_comparison.md).
- **Document Processing (`document_processing/`):**
  - Page-aware digital PDF text extraction via **PyMuPDF** (`pymupdf`).
  - Image (`JPG`/`JPEG`/`PNG`) and scanned-PDF OCR via **Tesseract OCR** (`pytesseract`) when the Tesseract binary is installed locally, with explicit `TesseractUnavailableError` handling when absent.
  - Plain-text (`.txt`) extraction, upload size/type validation, regex/date metadata parsing (`extractor.py`), identifier masking, and deterministic expiry status calculation.
- **FastAPI Backend (`backend/app/`):**
  - Modular monolith exposing `/api/health`, `/api/documents/upload`, `/api/documents`, `/api/documents/{id}`, `/api/documents/{id}/file`, `/api/activity`, `/api/classification/predict`, and `/api/classification/models`.
  - SQLAlchemy ORM (`DocumentRecord`, `ActivityLog`) compatible with PostgreSQL (`postgresql+psycopg://...`) and configured with a local development SQLite fallback (`sqlite:///./storage/docusense_dev.db`) when PostgreSQL is not installed locally.
  - Private uploaded files stored outside `frontend/` under `storage/uploads/` (git-ignored).
  - Explicitly scoped as **`local_single_user`** development mode until authentication is added.
- **React Frontend Integration (`frontend/`):**
  - Connected to live FastAPI endpoints for real upload, extraction, classification, vault listing, metadata review ("Confirmed by You"), and deletion, with loading/error states and automatic fallback to clearly labeled demo samples when the backend is offline.
  - **Ask My Documents** remains explicitly labeled as a **Demo Mode** UI preview.

### Remaining Next Milestones
1. **RAG Backend ("Ask My Documents"):** Sentence Transformers (`all-MiniLM-L6-v2`), single local FAISS index with pre-generator user/document filtering, calibrated evidence validation & abstention, hardware benchmarking of lightweight Hugging Face generators, and chunk metadata storage.
2. **External Services Setup (Local/Prod):** Installing PostgreSQL and Tesseract OCR locally (instructions below) and adding JWT multi-user authentication.
3. **Containerization:** Docker & Docker Compose setup after full-stack + RAG verification.

---

## Architecture & Folder Structure

```text
DocuSense AI/
├── frontend/                  # React + Vite + Tailwind CSS v4 SPA connected to FastAPI
├── backend/app/               # FastAPI modular monolith (routers, services, ORM, schemas, config)
├── document_processing/       # PyMuPDF PDF extraction, Tesseract OCR wrapper, regex/date extractors
├── ml/                        # Preprocessing, validation, classical ML, PyTorch NN, DistilBERT, predict, evaluate
├── data/
│   ├── MANIFEST.md            # Dataset source registry, split counts, SHA-256 digests & limitations
│   ├── synthetic/             # 40 template families & deterministic corpus generator
│   │   └── generated/         # (git-ignored) synthetic JSONL outputs
│   └── processed/             # (git-ignored) train.jsonl, val.jsonl, test_synthetic.jsonl
├── models/                    # Trained joblib / PyTorch / DistilBERT artifacts (git-ignored)
├── results/                   # Model evaluation JSON & Markdown comparison reports
├── storage/                   # Private uploaded files & local dev DB (git-ignored)
├── tests/                     # Pytest suite (data, ML, DL, DistilBERT, OCR, FastAPI E2E)
├── .env.example               # Environment configuration template (no secrets)
└── requirements.txt
```

---

## Setup & Local Run Instructions

### 1. Python Environment
```powershell
uv python pin 3.12
uv venv --python 3.12
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
```

### 2. Environment Configuration (`.env`)
Copy `.env.example` to `.env`:
- **PostgreSQL (recommended when installed locally):**
  1. Install PostgreSQL 16 ([postgresql.org/download/windows](https://www.postgresql.org/download/windows/)) and create a `docusense_ai` database.
  2. Set `DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/docusense_ai` in `.env`.
- **Local SQLite fallback (default if PostgreSQL is not installed):**
  Uses `DATABASE_URL=sqlite:///./storage/docusense_dev.db` automatically.
- **Tesseract OCR (required for scanned PDFs and JPG/PNG uploads):**
  Install Tesseract for Windows ([UB Mannheim releases](https://github.com/UB-Mannheim/tesseract/wiki)), add it to `PATH`, or set `TESSERACT_CMD` in `.env`.

### 3. ML Training & Evaluation Commands
```powershell
# Train & evaluate all 4 classical ML models
.\.venv\Scripts\python.exe -m ml.train_classical --model all
.\.venv\Scripts\python.exe -m ml.evaluate --model all_classical

# Train custom PyTorch neural network
.\.venv\Scripts\python.exe -m ml.train_neural_network

# Fine-tune DistilBERT (exploratory baseline on 450 synthetic docs)
.\.venv\Scripts\python.exe -m ml.train_distilbert --epochs 3 --batch-size 16

# Generate unified comparison across all trained models
.\.venv\Scripts\python.exe -m ml.evaluate --model all
```

### 4. Run Backend + Connected Frontend Locally
**Terminal 1 — FastAPI Backend:**
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

**Terminal 2 — React Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

### 5. Tests & Frontend Build
```powershell
# Complete Python test suite (dataset, classical ML, PyTorch, DistilBERT, OCR, FastAPI E2E)
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production build
cd frontend
npm run build
```

---

## Honest Limitations

- **Synthetic Evaluation Scope:** All ML/DL metrics reflect performance on `150` synthetic unseen-template documents (`47–124` words each). Real-world scanned PDF generalization has not yet been benchmarked.
- **DistilBERT Exploratory Baseline:** Trained on `450` synthetic documents; best checkpoint occurred at epoch 1 before overfitting (`train_macro_f1=1.0` vs lower validation F1 in later epochs).
- **Single-User Local Mode:** The current FastAPI backend enforces `owner_id="local-dev"` for local development; multi-user JWT authentication is not yet implemented.
- **Tesseract & PostgreSQL Local Availability:** Neither binary is installed in the current workstation environment, so OCR image tests use mocked `pytesseract` outputs and API tests run against isolated temporary SQLite databases.
