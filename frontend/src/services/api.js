/**
 * FastAPI REST API client for DocuSense AI (JWT Auth + Vault + Grounded RAG).
 */

const API_ORIGIN = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_BASE = `${API_ORIGIN.replace(/\/+$/, "")}/api`;
const TOKEN_KEY = "docusense_access_token";

export function getAuthToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function requestJson(path, options = {}) {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = await response.json();
      if (payload?.detail) {
        message =
          typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // Ignore non-JSON error body
    }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }
  if (response.status === 204) return null;
  return response.json();
}

export function mapApiDocument(doc) {
  return {
    id: doc.id,
    filename: doc.filename,
    title: doc.title,
    category: doc.category,
    labelId: doc.label_id,
    holderName: doc.holder_name || "Not detected",
    maskedNumber: doc.masked_number || "Not detected",
    issueDate: doc.issue_date || null,
    expiryDate: doc.expiry_date || null,
    uploadDate: doc.upload_date,
    status: doc.status,
    confirmedByUser: Boolean(doc.confirmed_by_user),
    confidence: doc.confidence,
    modelVersion: doc.model_version,
    fileType: doc.file_type,
    fileSizeKb: doc.file_size_kb,
    pages: doc.pages,
    extractionMethod: doc.extraction_method,
    issuingOrg: doc.issuing_org || "Pending review",
    extraMetadata: doc.extra_metadata || {},
    previewExcerpt: doc.preview_excerpt,
    extractedText: doc.extracted_text || null,
    fromBackend: true,
  };
}

export async function fetchHealth() {
  return requestJson("/health");
}

export async function registerUser({ email, fullName, password }) {
  const data = await requestJson("/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, full_name: fullName, password }),
  });
  setAuthToken(data.access_token);
  return data.user;
}

export async function loginUser({ email, password }) {
  const data = await requestJson("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  setAuthToken(data.access_token);
  return data.user;
}

export async function fetchCurrentUser() {
  return requestJson("/auth/me");
}

export function logoutUser() {
  setAuthToken(null);
}

export async function fetchVaultDocuments(params = {}) {
  const query = new URLSearchParams();
  if (params.search) query.set("search", params.search);
  if (params.category && params.category !== "All") query.set("category", params.category);
  if (params.status && params.status !== "All") query.set("status", params.status);
  const qs = query.toString();
  const rows = await requestJson(`/documents${qs ? `?${qs}` : ""}`);
  return rows.map(mapApiDocument);
}

export async function fetchDocumentDetail(docId) {
  const doc = await requestJson(`/documents/${encodeURIComponent(docId)}`);
  return mapApiDocument(doc);
}

export async function uploadDocument(file) {
  const formData = new FormData();
  formData.append("file", file);
  const doc = await requestJson("/documents/upload", {
    method: "POST",
    body: formData,
  });
  return mapApiDocument(doc);
}

export async function updateDocumentMetadata(docId, payload) {
  const doc = await requestJson(`/documents/${encodeURIComponent(docId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return mapApiDocument(doc);
}

export async function deleteDocumentById(docId) {
  await requestJson(`/documents/${encodeURIComponent(docId)}`, {
    method: "DELETE",
  });
}

export async function fetchActivity(limit = 20) {
  return requestJson(`/activity?limit=${limit}`);
}

export async function askRagDocuments({ question, documentId = null, topK = 4 }) {
  return requestJson("/rag/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      document_id: documentId,
      top_k: topK,
    }),
  });
}

export async function openPrivateDocumentFile(docId) {
  const token = getAuthToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(
    `${API_BASE}/documents/${encodeURIComponent(docId)}/file`,
    { headers }
  );
  if (!response.ok) {
    throw new Error(`Unable to open document file (${response.status})`);
  }
  const blob = await response.blob();
  const blobUrl = URL.createObjectURL(blob);
  window.open(blobUrl, "_blank", "noopener,noreferrer");
  setTimeout(() => URL.revokeObjectURL(blobUrl), 60_000);
}
