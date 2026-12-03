import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AuthModal from "./components/AuthModal";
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
  fetchCurrentUser,
  fetchDocumentDetail,
  fetchHealth,
  fetchVaultDocuments,
  getAuthToken,
  logoutUser,
  setAuthToken,
  updateDocumentMetadata,
} from "./services/api";

export default function App() {
  const [documents, setDocuments] = useState(INITIAL_DOCUMENTS);
  const [activity, setActivity] = useState(INITIAL_ACTIVITY);
  const [previewDoc, setPreviewDoc] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const [backendConnected, setBackendConnected] = useState(false);
  const [healthInfo, setHealthInfo] = useState(null);
  const [currentUser, setCurrentUser] = useState(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [loadingBackend, setLoadingBackend] = useState(true);
  const [backendError, setBackendError] = useState(null);

  const loadUserVault = useCallback(async () => {
    const [docs, acts] = await Promise.all([fetchVaultDocuments(), fetchActivity()]);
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
  }, []);

  const syncFromBackend = useCallback(async () => {
    setLoadingBackend(true);
    setBackendError(null);
    try {
      const health = await fetchHealth();
      setHealthInfo(health);
      setBackendConnected(true);

      if (getAuthToken()) {
        try {
          const user = await fetchCurrentUser();
          setCurrentUser(user);
          await loadUserVault();
        } catch {
          setAuthToken(null);
          setCurrentUser(null);
          setDocuments([]);
          setActivity([]);
        }
      } else {
        setCurrentUser(null);
        setDocuments([]);
        setActivity([]);
      }
    } catch (err) {
      setBackendConnected(false);
      setHealthInfo(null);
      setCurrentUser(null);
      setBackendError(err?.message || "Backend API unreachable");
      setDocuments(INITIAL_DOCUMENTS);
      setActivity(INITIAL_ACTIVITY);
    } finally {
      setLoadingBackend(false);
    }
  }, [loadUserVault]);

  useEffect(() => {
    syncFromBackend();
  }, [syncFromBackend]);

  const handleAuthenticated = async (user) => {
    setCurrentUser(user);
    await loadUserVault();
  };

  const handleLogout = () => {
    logoutUser();
    setCurrentUser(null);
    setPreviewDoc(null);
    setDeleteTarget(null);
    if (backendConnected) {
      setDocuments([]);
      setActivity([]);
    }
  };

  const handlePreviewDoc = async (doc) => {
    setPreviewDoc(doc);
    if (backendConnected && currentUser && doc.fromBackend && !doc.extractedText) {
      try {
        const fullDoc = await fetchDocumentDetail(doc.id);
        setPreviewDoc(fullDoc);
      } catch {
        // Keep summary preview
      }
    }
  };

  const handleUploadedDoc = async (createdDoc) => {
    setDocuments((prev) => [createdDoc, ...prev.filter((d) => d.id !== createdDoc.id)]);
    if (backendConnected && currentUser) {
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
    if (backendConnected && currentUser) {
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
    if (backendConnected && currentUser && target?.fromBackend) {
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
              currentUser={currentUser}
              onOpenAuth={() => setAuthModalOpen(true)}
              onLogout={handleLogout}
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
                backendConnected={backendConnected && Boolean(currentUser)}
                onDocumentUploaded={handleUploadedDoc}
                onPreviewDoc={handlePreviewDoc}
              />
            }
          />
          <Route
            path="/ask"
            element={
              <AskDocuments
                documents={documents}
                onPreviewDoc={handlePreviewDoc}
                backendConnected={backendConnected}
                currentUser={currentUser}
                onOpenAuth={() => setAuthModalOpen(true)}
              />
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

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onAuthenticated={handleAuthenticated}
      />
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
