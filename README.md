# DocuSense AI

DocuSense AI is an intelligent document classification, metadata extraction, and personal document vault application featuring smart digital document cards, JWT-authenticated user isolation, grounded Retrieval-Augmented Generation (**"Ask My Documents"**), a FastAPI backend, and a glassmorphism React frontend.

> **Disclaimer:** DocuSense AI is an independent portfolio and educational project. It does **not** integrate with DigiLocker or any government system, and it does **not** perform legal or official document authenticity verification. User-reviewed cards are labeled **"Confirmed by You"**.
>
> **Evaluation Caveat:** All document-classification metrics reported in this repository are measured on a **synthetic unseen-template dataset** (`750` fictional documents, `47–124` words each) and are **not** claims of real-world accuracy.

---

## Implemented Features

- **User Authentication & Document Security (`backend/app/api/auth.py`, `backend/app/core/security.py`):**
  - Registration and login (`/api/auth/register`, `/api/auth/login`, `/api/auth/me`) using salted `scrypt` password hashing and `HS256` JWT Bearer tokens.
  - All document, upload, download, delete, classification, activity, and RAG endpoints require authentication and enforce strict owner-level access control (`owner_id == current_user.id`).
  - Uploaded files are stored privately outside `frontend/` under `storage/uploads/` (git-ignored) and streamed only through authenticated endpoints.
- **Ask My Documents — Grounded RAG (`rag/` & `backend/app/api/rag.py`):**
  - Page-aware chunking (`rag/chunker.py`) preserving `document_id`, `owner_id`, `document_name`, and `page_number` in DB (`document_chunks`).
  - PyTorch-backed embeddings via Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`) in `rag/embedder.py`.
  - Single local FAISS index (`storage/vector_indexes/docusense.faiss`) with pre-search owner/document ID scoping and lifecycle sync on upload and deletion (`rag/retriever.py`, `rag/pipeline.py`).
  - Calibrated similarity + evidence validation (`rag/validator.py`) that explicitly abstains when evidence is insufficient.
  - Configurable local Hugging Face answer generator (`google/flan-t5-small` with deterministic extractive fallback) returning document name and page citations.
- **Document Processing & OCR (`document_processing/`):**
  - Page-aware digital PDF extraction (`pymupdf`), plain-text extraction, upload validation (type/size), regex/date metadata extraction, identifier masking, and deterministic expiry status calculation.
  - Scanned-PDF and image (`JPG`/`JPEG`/`PNG`) OCR via Tesseract (`pytesseract`) when Tesseract is installed locally, with explicit error handling when unavailable.
- **ML & DL Document Classification (`ml/`):**
  - Trained and evaluated TF-IDF + Logistic Regression (default backend classifier), Calibrated Linear SVM, Decision Tree, `TruncatedSVD` + LDA, custom PyTorch Embedding+MeanMaxPool MLP, and exploratory fine-tuned DistilBERT. Full synthetic test comparison in [results/model_comparison.md](results/model_comparison.md).
- **Glassmorphism React Frontend (`frontend/`):**
  - Auth modal (Sign In / Register), Dashboard, Document Vault (search, filters, sorting, masked IDs, preview/confirm/delete), Upload Documents, live Ask My Documents RAG chat (vault vs. single-document scope + citations), and Expiry Tracker.

---

## Setup & Run Instructions

### 1. Python Environment
```powershell
uv python pin 3.12
uv venv --python 3.12
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
```

### 2. Environment Configuration (`.env`)
Copy `.env.example` to `.env` and set a strong `JWT_SECRET_KEY` (at least 32 characters):
- **PostgreSQL (optional when installed locally):**
  Set `DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/docusense_ai`.
- **SQLite local fallback (default):**
  Uses `DATABASE_URL=sqlite:///./storage/docusense_dev.db` automatically.
- **Tesseract OCR (optional for scanned PDFs / images):**
  Install Tesseract for Windows ([UB Mannheim releases](https://github.com/UB-Mannheim/tesseract/wiki)), add it to `PATH`, or set `TESSERACT_CMD` in `.env`.

### 3. Train Baseline Classifier (Required Before Starting Backend)
```powershell
.\.venv\Scripts\python.exe -m ml.train_classical --model all
```

### 4. Start Backend & Frontend
**Terminal 1 — FastAPI Backend:**
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
**Terminal 2 — React Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

### 5. Using Authentication & Ask My Documents
1. Open the React app (`http://localhost:5173`) and click **Sign In / Register** in the sidebar to create an account or sign in.
2. Go to **Upload Documents** to upload a `PDF`, `TXT`, or image (`JPG`/`PNG`, requires Tesseract). Uploaded documents are automatically extracted, classified, stored privately, and chunk-indexed into FAISS.
3. Open **Document Vault** to inspect, confirm metadata (**Confirmed by You**), download your stored file, or delete it (which also removes its DB chunks and FAISS vectors).
4. Open **Ask My Documents**, select **Entire Document Vault** or a specific document, and ask a question to receive a grounded answer with document/page citations—or an explicit abstention if evidence is insufficient.

---

## Testing & Build Verification

```powershell
# Complete Python test suite (dataset, ML, DL, DistilBERT, OCR, auth, RAG, FastAPI E2E)
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production build
cd frontend
npm run build
```

---

## Current Limitations

- **Synthetic ML Evaluation:** Classification metrics come from `150` synthetic unseen-template documents (`47–124` words) and do not represent real-world scanned-document accuracy.
- **Local Hardware & Optional Binaries:** CPU-only inference (`google/flan-t5-small`, `all-MiniLM-L6-v2`) is slower on long contexts than hosted LLMs; PostgreSQL and Tesseract OCR are not installed on this workstation (SQLite and mocked `pytesseract` are used in automated tests).
- **Hosted LLM Mode:** Disabled by default (`ALLOW_HOSTED_RAG=false`) so user documents never leave the local machine.
- **Deployment:** Docker and Docker Compose are intentionally out of scope for this milestone.
