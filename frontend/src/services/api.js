/**
 * Day 1 API Service Layer (Stubs for Day 2 FastAPI + PostgreSQL + RAG Integration).
 *
 * All UI screens currently operate on local demo state in `src/data/mockData.js`.
 * These functions document the exact REST contracts to be connected in Day 2.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const DAY2_ENDPOINTS = {
  documents: `${API_BASE_URL}/documents`,
  upload: `${API_BASE_URL}/documents/upload`,
  classify: `${API_BASE_URL}/classification/predict`,
  search: `${API_BASE_URL}/search`,
  ragAsk: `${API_BASE_URL}/rag/ask`,
};

export function isBackendConnected() {
  return false;
}

export async function fetchVaultDocuments() {
  throw new Error("Backend API is scheduled for Day 2. Using local demo documents.");
}

export async function uploadDocumentForExtraction() {
  throw new Error("Real OCR and ML classification require Day 2 FastAPI integration.");
}

export async function askDocumentsRag() {
  throw new Error("Real Sentence-Transformers + FAISS RAG requires Day 2 backend integration.");
}
