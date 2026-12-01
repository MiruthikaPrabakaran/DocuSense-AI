# DocuSense AI

DocuSense AI is a planned intelligent document classification, metadata extraction, and personal document vault application featuring smart digital document cards and grounded Retrieval-Augmented Generation (**"Ask My Documents"**).

> **Disclaimer:** DocuSense AI is an independent portfolio and educational project. It does **not** integrate with DigiLocker or any government system, and it does **not** perform legal or official document authenticity verification. User-reviewed cards will be labeled **"Confirmed by You"**.

---

## Current Project Status

- **Phase 0 (Current):** Repository structure, `.gitignore`, and Python 3.12 environment setup via `uv`.
- **Implementation Status:** No application modules, ML models, OCR pipelines, RAG components, database schemas, or frontend screens are implemented yet. All features listed below describe the **planned** architecture.

---

## Planned Features

- **Document Ingestion & OCR (Planned):** Support PDF, JPG, JPEG, PNG, and TXT files using PyMuPDF for digital PDFs and Tesseract OCR for scanned PDFs/images while preserving page numbers.
- **Document Classification (Planned):** Classify documents into *Identity & KYC*, *Banking & Finance*, *Land & Legal / Property*, *Personal Documents*, and *Spam / Junk* by implementing and comparing:
  - Classical ML baselines (TF-IDF + Logistic Regression, SVM, Decision Tree, LDA)
  - Custom PyTorch neural network
  - Fine-tuned Hugging Face DistilBERT
- **Metadata Extraction & Smart Cards (Planned):** Regex and date-parsing extractors to populate draft Smart Document Cards with masked sensitive identifiers, expiry tracking, and human-in-the-loop review.
- **Ask My Documents — Modular RAG (Planned):** PyTorch-backed Sentence Transformers (`all-MiniLM-L6-v2`), local FAISS retrieval with strict user-level access control, calibrated evidence validation with explicit abstention, and configurable local Hugging Face answer generation with source-page citations.
- **Glassmorphism Frontend (Planned):** React + Tailwind CSS single-page application with persistent sidebar navigation, dashboard, vault, upload review, smart search, RAG chat, activity log, and settings.

---

## Planned Architecture

All major domain modules live at the repository root and communicate cleanly within a modular monolith:

```text
DocuSense AI/
├── frontend/              # Planned React + Tailwind CSS SPA
├── backend/
│   └── app/               # Planned FastAPI modular monolith (routers, services, ORM, auth)
├── document_processing/   # Planned root module: PyMuPDF, Tesseract OCR, regex/date extractors
├── ml/                    # Planned root module: training scripts, evaluation, unified inference
├── rag/                   # Planned root module: chunker, PyTorch embedder, FAISS retriever, validator, generator
├── data/                  # Dataset manifest, synthetic generator scripts, git-ignored raw/processed/generated data
├── models/                # Saved ML/DL checkpoints (git-ignored)
├── storage/               # Private uploaded files and local FAISS index (git-ignored)
└── tests/                 # Planned unit and integration tests
```

Data flow (planned):

```text
React Frontend (frontend/)
        │ REST API (JWT Auth)
        ▼
FastAPI Backend (backend/app/)
   ├──► document_processing/   (text extraction, OCR, metadata parsing)
   ├──► ml/                    (loads models/ for classification inference)
   ├──► rag/                   (chunks, embeds, searches storage/vector_indexes/, generates grounded answers)
   ├──► storage/uploads/       (private auth-gated document files)
   └──► PostgreSQL             (users, documents, smart cards, chunks, activity logs)
```

---

## Prerequisites

- **Python:** 3.12 (managed via [`uv`](https://docs.astral.sh/uv/))
- **Node.js & npm:** Node.js LTS (verified with `v26.14.0` / `npm 11.21.3`)
- **Tesseract OCR:** Required in the OCR phase for scanned PDFs and image files
- **PostgreSQL:** Required in the backend phase for metadata, smart cards, chunks, and activity persistence
- **Git:** Version control (`2.56.0`)

---

## Local Setup (Phase 0)

1. **Create the Python 3.12 virtual environment with `uv`:**
   ```powershell
   uv python pin 3.12
   uv venv --python 3.12
   ```

2. **Run Python commands without activating `Activate.ps1`:**
   Use `uv run` (recommended):
   ```powershell
   uv run python --version
   ```
   Or invoke the virtual environment interpreter directly:
   ```powershell
   .\.venv\Scripts\python.exe --version
   ```

3. **Verify Node.js & npm:**
   ```powershell
   node --version
   npm --version
   ```

*(Dependencies in `requirements.txt` and `frontend/package.json` will be added and documented in subsequent phases.)*
