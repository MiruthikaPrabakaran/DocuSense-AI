import { useState } from "react";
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

export default function App() {
  const [documents, setDocuments] = useState(INITIAL_DOCUMENTS);
  const [activity, setActivity] = useState(INITIAL_ACTIVITY);
  const [previewDoc, setPreviewDoc] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  const handleConfirmReview = (docId) => {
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

    const target = documents.find((d) => d.id === docId);
    if (target) {
      setActivity((prev) => [
        {
          id: `ACT-${Date.now()}`,
          action: "Confirmed by You",
          documentTitle: target.title,
          category: target.category,
          timestamp: "Just now (Demo)",
          detail: `User reviewed and confirmed metadata for ${target.maskedNumber}.`,
        },
        ...prev,
      ]);
    }
  };

  const handleDeleteDocument = (docId) => {
    const target = documents.find((d) => d.id === docId);
    setDocuments((prev) => prev.filter((d) => d.id !== docId));
    setDeleteTarget(null);
    if (previewDoc?.id === docId) setPreviewDoc(null);

    if (target) {
      setActivity((prev) => [
        {
          id: `ACT-${Date.now()}`,
          action: "Deleted (Demo)",
          documentTitle: target.title,
          category: target.category,
          timestamp: "Just now (Demo)",
          detail: `Removed ${target.filename} from local sample vault.`,
        },
        ...prev,
      ]);
    }
  };

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout documentCount={documents.length} />}>
          <Route
            path="/"
            element={
              <Dashboard
                documents={documents}
                activity={activity}
                onPreviewDoc={setPreviewDoc}
              />
            }
          />
          <Route
            path="/vault"
            element={
              <DocumentVault
                documents={documents}
                onPreviewDoc={setPreviewDoc}
                onRequestDelete={setDeleteTarget}
              />
            }
          />
          <Route path="/upload" element={<UploadDocuments />} />
          <Route
            path="/ask"
            element={
              <AskDocuments documents={documents} onPreviewDoc={setPreviewDoc} />
            }
          />
          <Route
            path="/expiry"
            element={
              <ExpiryTracker
                documents={documents}
                onPreviewDoc={setPreviewDoc}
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
