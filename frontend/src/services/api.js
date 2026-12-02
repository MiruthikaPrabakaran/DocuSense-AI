/**
 * FastAPI REST API client for DocuSense AI.
 */

const API_ORIGIN = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_BASE = `${API_ORIGIN.replace(/\/+$/, "")}/api`;

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = await response.json();
      if (payload?.detail) {
        message = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // Ignore non-JSON error body
    }
    throw new Error(message);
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

export function getPrivateDocumentFileUrl(docId) {
  return `${API_BASE}/documents/${encodeURIComponent(docId)}/file`;
}
