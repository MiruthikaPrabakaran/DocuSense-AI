# DocuSense AI

**An AI-powered personal document intelligence vault.**

DocuSense AI is an intelligent document classification, metadata extraction, and personal document management application. It transforms uploaded documents into searchable digital cards, tracks expiry dates, and enables users to ask questions about their own documents through source-grounded Retrieval-Augmented Generation (RAG).

The application combines a FastAPI backend, machine learning and deep learning classifiers, a local FAISS vector index, JWT authentication, and a glassmorphism React frontend.

## Features

### Personal Document Vault
- Upload PDF, TXT, and image documents.
- Automatically extract text and classify documents.
- Organize documents into five categories:
  - Identity & KYC
  - Banking & Finance
  - Land & Legal / Property
  - Personal Documents
  - Spam / Junk
- Extract relevant metadata, mask sensitive identifiers, and calculate expiry status.
- Search, filter, sort, preview, confirm, download, and delete documents.
- Display user-reviewed metadata as **Confirmed by You**.

### Ask My Documents — Grounded RAG
- Ask questions across the entire document vault or within a specific document.
- Split extracted content into page-aware chunks.
- Generate embeddings using Sentence Transformers.
- Retrieve relevant content using FAISS.
- Generate answers using a local Hugging Face model.
- Provide document and page citations for retrieved evidence.
- Abstain when the available evidence is insufficient.

### Authentication & Security
- User registration and login with JWT Bearer authentication.
- Password hashing using salted `scrypt`.
- Owner-level document access control.
- Protected upload, download, classification, activity, and RAG endpoints.
- Private file storage outside the frontend's public directory.
- Document deletion synchronizes the database records and FAISS index.

### Document Processing & OCR
- Digital PDF text extraction using PyMuPDF.
- Plain-text extraction.
- Image and scanned-PDF OCR using Tesseract.
- Metadata and date extraction.
- Identifier masking and expiry-status calculation.
- Upload type and size validation.

### Machine Learning Classification
The project implements and compares multiple classification approaches:

- TF-IDF + Logistic Regression
- Calibrated Linear SVM
- Decision Tree
- TF-IDF + TruncatedSVD + LDA
- PyTorch Embedding + Mean/Max Pooling MLP
- Fine-tuned DistilBERT

The default backend classifier uses Logistic Regression. Model comparison results are available in [`results/model_comparison.md`](results/model_comparison.md).

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Authentication | JWT, scrypt |
| Database | SQLAlchemy, SQLite / PostgreSQL configuration |
| Machine Learning | scikit-learn, PyTorch, Hugging Face Transformers |
| Embeddings | Sentence Transformers, `all-MiniLM-L6-v2` |
| Vector Search | FAISS |
| Document Processing | PyMuPDF, pytesseract, Tesseract OCR |
| RAG Generation | Hugging Face `google/flan-t5-small` |

## Architecture

```text
                   React Frontend
                         |
                  JWT Bearer Token
                         |
                    FastAPI API
                         |
          +--------------+--------------+
          |              |              |
     Authentication  Document       RAG API
          |          Processing         |
          |              |              |
          |        Classification   Retrieval
          |              |              |
          +--------------+--------------+
                         |
              SQLAlchemy Database
                         |
             +-----------+-----------+
             |                       |
        Document Metadata       Document Chunks
             |                       |
       Private File Storage     FAISS Index
                                     |
                              Local Embeddings
                                     |
                              Answer Generation
                                     |
                           Source/Page Citations
```

### RAG Workflow

1. A user uploads a document.
2. The backend extracts text and classifies the document.
3. Extracted text is divided into page-aware chunks.
4. Chunks are embedded using `sentence-transformers/all-MiniLM-L6-v2`.
5. Embeddings are stored in a local FAISS index with document ownership metadata.
6. When a user asks a question, retrieval is scoped to their authorized documents.
7. Retrieved evidence is validated before answer generation.
8. The response includes source document and page citations, or an explicit abstention when evidence is insufficient.

## Setup & Run Instructions

The following instructions are for Windows PowerShell.

### Prerequisites

- Python 3.12
- Node.js and npm
- Git
- `uv` Python package manager

Optional:
- Tesseract OCR for scanned PDFs and image documents
- PostgreSQL for local PostgreSQL-based development

### 1. Clone the repository

```powershell
git clone https://github.com/MiruthikaPrabakaran/DocuSense-AI.git
cd DocuSense-AI
```

### 2. Set up the Python environment

```powershell
uv python pin 3.12
uv venv --python 3.12
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
```

### 3. Configure environment variables

Copy the example configuration:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and configure a strong `JWT_SECRET_KEY` of at least 32 characters.

The application supports:

- **SQLite:** Default local development database.
- **PostgreSQL:** Optional database configuration through `DATABASE_URL`.

Example PostgreSQL configuration:

```env
DATABASE_URL=postgresql+psycopg://postgres:<password>@localhost:5432/docusense_ai
```

For scanned PDFs and images, install Tesseract OCR for Windows using the [UB Mannheim Tesseract releases](https://github.com/UB-Mannheim/tesseract/wiki). Add Tesseract to your system `PATH` or configure `TESSERACT_CMD` in `.env`.

### 4. Train the baseline classifier

Train the available classical models:

```powershell
.\.venv\Scripts\python.exe -m ml.train_classical --model all
```

### 5. Start the backend

Open a terminal in the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend API is available at:

- API: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs

Keep this terminal running.

### 6. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the application at:

http://localhost:5173

## Using DocuSense AI

1. Register an account and sign in.
2. Upload a PDF, TXT, or supported image document.
3. Review the extracted text, classification, and metadata.
4. Open the Document Vault to search, filter, preview, confirm, download, or delete documents.
5. Use the Expiry Tracker to view documents requiring attention.
6. Open **Ask My Documents** and select the entire vault or a specific document.
7. Ask a question and review the answer with its source document and page citation.

For best results, ask questions that can be answered directly from the contents of your uploaded documents.

## Testing & Build Verification

Run the Python test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Build the frontend for production:

```powershell
cd frontend
npm run build
```

The test suite covers dataset validation, ML/DL models, document processing, authentication, RAG retrieval, API behavior, and end-to-end workflows.

## Dataset & Evaluation

The classification models were trained and evaluated using a synthetic dataset containing **750 fictional documents** across five document categories.

The dataset uses unseen template families for evaluation to reduce direct template leakage.

All reported classification metrics are based on synthetic documents and must not be interpreted as real-world document classification accuracy.

See:
- [`docs/dataset_research.md`](docs/dataset_research.md)
- [`data/MANIFEST.md`](data/MANIFEST.md)
- [`results/model_comparison.md`](results/model_comparison.md)

## Security & Privacy

- User documents are stored locally in private storage.
- Uploaded files are not committed to the repository.
- Document and RAG access is restricted by authenticated user ownership.
- Hosted RAG is disabled by default through `ALLOW_HOSTED_RAG=false`.
- User documents are not intentionally sent to hosted LLM providers in the default local configuration.

Do not commit `.env` files, private documents, database files, model checkpoints, or generated user data.

## Current Limitations

- **Synthetic evaluation:** Classification metrics do not establish real-world accuracy.
- **OCR dependency:** Scanned documents and images require a local Tesseract installation.
- **Local inference:** Embedding and answer generation run on the local machine and may be slower on CPU, especially for longer documents.
- **Database setup:** SQLite is the default local development option. PostgreSQL requires a separate local installation and configuration.
- **Deployment:** Docker and Docker Compose are planned as future deployment improvements and are not included in the current milestone.

## Disclaimer

DocuSense AI is an independent portfolio and educational project.

It does not integrate with DigiLocker or any government system and does not perform legal or official document authenticity verification. Metadata reviewed by the user is labeled **Confirmed by You** and should not be interpreted as official verification.

---

**Built as a portfolio project exploring document intelligence, machine learning, secure document management, and locally grounded RAG.**
