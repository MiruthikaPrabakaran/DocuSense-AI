import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import DeleteConfirmModal from "./components/DeleteConfirmModal";
import DocumentDetailModal from "./components/DocumentDetailModal";
import { INITIAL_ACTIVITY, INITIAL_DOCUMENTS } from "./data/mockData";
import AppLayout from "./layouts/AppLayout";
import AskDocuments from "./pages/AskDocuments";
import Dashboard from "./pages/Dashboard";
import DocumentVault from "./pages/DocumentVault";
import ExpiryTracker from "./pages/ExpiryTracker";
import UploadDocuments from "./pages/UploadDocuments";
import {
  deleteDocumentById,
  fetchActivity,
  fetchDocumentDetail,
  fetchHealth,
  fetchVaultDocuments,
  updateDocumentMetadata,
} from "./services/api";

export default function App() {
  const [documents, setDocuments] = useState(INITIAL_DOCUMENTS);
  const [activity, setActivity] = useState(INITIAL_ACTIVITY);
  const [previewDoc, setPreviewDoc] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const [backendConnected, setBackendConnected] = useState(false);
  const [healthInfo, setHealthInfo] = useState(null);
  const [loadingBackend, setLoadingBackend] = useState(true);
  const [backendError, setBackendError] = useState(null);

  const syncFromBackend = useCallback(async () => {
    setLoadingBackend(true);
    setBackendError(null);
    try {
      const health = await fetchHealth();
      const [docs, acts] = await Promise.all([fetchVaultDocuments(), fetchActivity()]);
      setHealthInfo(health);
      setBackendConnected(true);
      setDocuments(docs);
      setActivity(
        acts.map((a) => ({
          id: a.id,
          action: a.action,
          documentTitle: a.document_title,
          category: a.category,
          timestamp: a.timestamp,
          detail: a.detail,
        }))
      );
    } catch (err) {
      setBackendConnected(false);
      setHealthInfo(null);
      setBackendError(err?.message || "Backend API unreachable");
      setDocuments(INITIAL_DOCUMENTS);
      setActivity(INITIAL_ACTIVITY);
    } finally {
      setLoadingBackend(false);
    }
  }, []);

  useEffect(() => {
    syncFromBackend();
  }, [syncFromBackend]);

  const handlePreviewDoc = async (doc) => {
    setPreviewDoc(doc);
    if (backendConnected && doc.fromBackend && !doc.extractedText) {
      try {
        const fullDoc = await fetchDocumentDetail(doc.id);
        setPreviewDoc(fullDoc);
      } catch {
        // Keep summary preview if detail fetch fails
      }
    }
  };

  const handleUploadedDoc = async (createdDoc) => {
    setDocuments((prev) => [createdDoc, ...prev.filter((d) => d.id !== createdDoc.id)]);
    if (backendConnected) {
      try {
        const acts = await fetchActivity();
        setActivity(
          acts.map((a) => ({
            id: a.id,
            action: a.action,
            documentTitle: a.document_title,
            category: a.category,
            timestamp: a.timestamp,
            detail: a.detail,
          }))
        );
      } catch {
        // Non-blocking activity refresh
      }
    }
  };

  const handleConfirmReview = async (docId) => {
    if (backendConnected) {
      const updated = await updateDocumentMetadata(docId, { confirmed_by_user: true });
      setDocuments((prev) => prev.map((d) => (d.id === docId ? updated : d)));
      setPreviewDoc((prev) => (prev && prev.id === docId ? updated : prev));
      const acts = await fetchActivity();
      setActivity(
        acts.map((a) => ({
          id: a.id,
          action: a.action,
          documentTitle: a.document_title,
          category: a.category,
          timestamp: a.timestamp,
          detail: a.detail,
        }))
      );
      return;
    }

    setDocuments((prev) =>
      prev.map((doc) =>
        doc.id === docId
          ? {
              ...doc,
              confirmedByUser: true,
              status: doc.status === "Needs Review" ? "Valid" : doc.status,
            }
          : doc
      )
    );
    setPreviewDoc((prev) =>
      prev && prev.id === docId
        ? {
            ...prev,
            confirmedByUser: true,
            status: prev.status === "Needs Review" ? "Valid" : prev.status,
          }
        : prev
    );
  };

  const handleDeleteDocument = async (docId) => {
    const target = documents.find((d) => d.id === docId);
    if (backendConnected && target?.fromBackend) {
      await deleteDocumentById(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      setDeleteTarget(null);
      if (previewDoc?.id === docId) setPreviewDoc(null);
      const acts = await fetchActivity();
      setActivity(
        acts.map((a) => ({
          id: a.id,
          action: a.action,
          documentTitle: a.document_title,
          category: a.category,
          timestamp: a.timestamp,
          detail: a.detail,
        }))
      );
      return;
    }

    setDocuments((prev) => prev.filter((d) => d.id !== docId));
    setDeleteTarget(null);
    if (previewDoc?.id === docId) setPreviewDoc(null);
  };

  return (
    <BrowserRouter>
      <Routes>
        <Route
          element={
            <AppLayout
              documentCount={documents.length}
              backendConnected={backendConnected}
              loadingBackend={loadingBackend}
              backendError={backendError}
              healthInfo={healthInfo}
              onRetryBackend={syncFromBackend}
            />
          }
        >
          <Route
            path="/"
            element={
              <Dashboard
                documents={documents}
                activity={activity}
                onPreviewDoc={handlePreviewDoc}
                backendConnected={backendConnected}
              />
            }
          />
          <Route
            path="/vault"
            element={
              <DocumentVault
                documents={documents}
                onPreviewDoc={handlePreviewDoc}
                onRequestDelete={setDeleteTarget}
                loading={loadingBackend}
              />
            }
          />
          <Route
            path="/upload"
            element={
              <UploadDocuments
                backendConnected={backendConnected}
                onDocumentUploaded={handleUploadedDoc}
                onPreviewDoc={handlePreviewDoc}
              />
            }
          />
          <Route
            path="/ask"
            element={
              <AskDocuments documents={documents} onPreviewDoc={handlePreviewDoc} />
            }
          />
          <Route
            path="/expiry"
            element={
              <ExpiryTracker
                documents={documents}
                onPreviewDoc={handlePreviewDoc}
                onConfirmReview={handleConfirmReview}
              />
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>

      <DocumentDetailModal
        doc={previewDoc}
        onClose={() => setPreviewDoc(null)}
        onConfirmReview={handleConfirmReview}
      />
      <DeleteConfirmModal
        doc={deleteTarget}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleDeleteDocument}
      />
    </BrowserRouter>
  );
}
