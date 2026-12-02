import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  FileText,
  Info,
  Loader2,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { CategoryBadge, StatusBadge } from "../components/Badges";
import GlassCard from "../components/GlassCard";
import { uploadDocument } from "../services/api";

const ALLOWED_EXTENSIONS = ["pdf", "jpg", "jpeg", "png", "txt"];
const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function getExtension(filename) {
  const parts = filename.split(".");
  return parts.length > 1 ? parts.pop().toLowerCase() : "";
}

export default function UploadDocuments({
  backendConnected,
  onDocumentUploaded,
  onPreviewDoc,
}) {
  const fileInputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [validationErrors, setValidationErrors] = useState([]);
  const [uploading, setUploading] = useState(false);

  const handleFiles = (fileList) => {
    const errors = [];
    const accepted = [];

    Array.from(fileList).forEach((file) => {
      const ext = getExtension(file.name);
      if (!ALLOWED_EXTENSIONS.includes(ext)) {
        errors.push(
          `${file.name}: unsupported format (.${ext || "none"}). Allowed: PDF, JPG, JPEG, PNG, TXT.`
        );
        return;
      }
      if (file.size === 0) {
        errors.push(`${file.name}: file is empty (0 bytes).`);
        return;
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        errors.push(`${file.name}: exceeds 10 MB size limit (${formatBytes(file.size)}).`);
        return;
      }
      accepted.push({
        id: `${file.name}-${file.size}-${Date.now()}-${Math.random()}`,
        file,
        name: file.name,
        size: file.size,
        ext: ext.toUpperCase(),
        progress: 0,
        status: "Ready",
        error: null,
        resultDoc: null,
      });
    });

    setValidationErrors(errors);
    if (accepted.length > 0) {
      setSelectedFiles((prev) => [...prev, ...accepted]);
    }
  };

  const uploadSingleFile = async (item) => {
    if (!backendConnected) {
      setSelectedFiles((prev) =>
        prev.map((f) =>
          f.id === item.id
            ? {
                ...f,
                progress: 0,
                status: "Backend offline — start FastAPI to extract & classify",
                error: "FastAPI backend is not connected.",
              }
            : f
        )
      );
      return;
    }

    setSelectedFiles((prev) =>
      prev.map((f) =>
        f.id === item.id
          ? { ...f, progress: 35, status: "Extracting & Classifying...", error: null }
          : f
      )
    );

    try {
      const createdDoc = await uploadDocument(item.file);
      setSelectedFiles((prev) =>
        prev.map((f) =>
          f.id === item.id
            ? {
                ...f,
                progress: 100,
                status: `Classified: ${createdDoc.category}`,
                resultDoc: createdDoc,
              }
            : f
        )
      );
      if (onDocumentUploaded) {
        await onDocumentUploaded(createdDoc);
      }
    } catch (err) {
      setSelectedFiles((prev) =>
        prev.map((f) =>
          f.id === item.id
            ? {
                ...f,
                progress: 0,
                status: "Processing failed",
                error: err?.message || "Upload failed",
              }
            : f
        )
      );
    }
  };

  const processAllFiles = async () => {
    setUploading(true);
    try {
      for (const item of selectedFiles) {
        if (!item.resultDoc) {
          await uploadSingleFile(item);
        }
      }
    } finally {
      setUploading(false);
    }
  };

  const removeFile = (id) => {
    setSelectedFiles((prev) => prev.filter((item) => item.id !== id));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Upload Documents</h1>
        <p className="text-sm text-slate-300">
          Upload PDF, image, or TXT files for PyMuPDF/OCR extraction, ML classification, and
          smart card creation.
        </p>
      </div>

      {/* Live vs Offline Notice */}
      <GlassCard
        className={`p-4 ${
          backendConnected
            ? "border-emerald-400/25 bg-emerald-500/10 text-emerald-100"
            : "border-amber-400/25 bg-amber-500/10 text-amber-100"
        }`}
      >
        <div className="flex items-start gap-3 text-xs sm:text-sm">
          <Info className="h-5 w-5 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="font-semibold">
              {backendConnected
                ? "Connected to FastAPI Processing Pipeline"
                : "FastAPI Backend Not Detected (Local Demo Fallback)"}
            </p>
            <p className="text-slate-200/90 leading-relaxed">
              {backendConnected
                ? "Uploads run real PyMuPDF PDF extraction (or Tesseract OCR when installed), TF-IDF + Logistic Regression classification, regex metadata extraction, and private database storage."
                : "Start the FastAPI backend (`uvicorn backend.app.main:app --reload`) to upload, extract text, classify, and persist documents."}
            </p>
          </div>
        </div>
      </GlassCard>

      {/* Dropzone */}
      <GlassCard
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          if (e.dataTransfer.files?.length) handleFiles(e.dataTransfer.files);
        }}
        className={`border-2 border-dashed p-10 text-center transition ${
          isDragging
            ? "border-indigo-400 bg-indigo-500/15"
            : "border-white/15 hover:border-indigo-400/45"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.jpg,.jpeg,.png,.txt"
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.length) handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-indigo-400/30 bg-indigo-500/15 text-indigo-300">
          <UploadCloud className="h-7 w-7" />
        </div>
        <h2 className="mt-4 text-lg font-semibold text-white">
          Drag and drop documents here
        </h2>
        <p className="mt-1 text-xs text-slate-300">
          Supported formats:{" "}
          <span className="font-mono text-indigo-200">PDF, JPG, JPEG, PNG, TXT</span> • Max size:
          10 MB per file
        </p>
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          className="mt-5 rounded-xl bg-indigo-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-400"
        >
          Browse Local Files
        </button>
      </GlassCard>

      {/* Validation Errors */}
      {validationErrors.length > 0 ? (
        <GlassCard className="border-rose-400/30 bg-rose-500/10 p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-sm font-semibold text-rose-200">
            <AlertCircle className="h-4 w-4" />
            <span>File Validation Issues</span>
          </div>
          <ul className="list-disc pl-5 text-xs text-rose-100/90 space-y-1">
            {validationErrors.map((err) => (
              <li key={err}>{err}</li>
            ))}
          </ul>
        </GlassCard>
      ) : null}

      {/* Selected Files & Results */}
      <GlassCard className="p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-white">
              Upload Queue ({selectedFiles.length})
            </h2>
            <p className="text-xs text-slate-400">
              Processed documents are stored privately outside public frontend directories
            </p>
          </div>
          {selectedFiles.length > 0 ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={uploading}
                onClick={processAllFiles}
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
              >
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                {backendConnected ? "Upload, Extract & Classify" : "Check Upload"}
              </button>
              <Link
                to="/vault"
                className="rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-white/10"
              >
                Open Vault
              </Link>
            </div>
          ) : null}
        </div>

        {selectedFiles.length === 0 ? (
          <p className="rounded-xl border border-white/10 bg-slate-950/40 p-6 text-center text-xs text-slate-400">
            No files queued yet. Drop or select a PDF, image, or TXT file above.
          </p>
        ) : (
          <div className="space-y-3">
            {selectedFiles.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-white/10 bg-slate-950/50 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-indigo-300">
                      <FileText className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-white">{item.name}</p>
                      <p className="text-xs text-slate-400">
                        {item.ext} • {formatBytes(item.size)}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-200">
                      {item.resultDoc ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                      ) : item.error ? (
                        <AlertCircle className="h-4 w-4 text-rose-400" />
                      ) : null}
                      {item.status}
                    </span>
                    <button
                      type="button"
                      onClick={() => removeFile(item.id)}
                      aria-label={`Remove ${item.name}`}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-rose-300"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <div className="h-2 w-full overflow-hidden rounded-full bg-white/10">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${
                      item.error
                        ? "bg-rose-500"
                        : "bg-gradient-to-r from-indigo-500 to-sky-400"
                    }`}
                    style={{ width: `${item.progress}%` }}
                  />
                </div>

                {item.error ? (
                  <p className="rounded-lg border border-rose-400/25 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                    {item.error}
                  </p>
                ) : null}

                {item.resultDoc ? (
                  <div className="rounded-xl border border-emerald-400/20 bg-emerald-500/5 p-3.5 space-y-2.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <CategoryBadge category={item.resultDoc.category} />
                        <StatusBadge status={item.resultDoc.status} />
                        <span className="rounded-md bg-white/10 px-2 py-0.5 text-sky-200">
                          {Math.round(item.resultDoc.confidence * 100)}% confidence (
                          {item.resultDoc.modelVersion})
                        </span>
                        <span className="text-slate-400">
                          {item.resultDoc.extractionMethod} • {item.resultDoc.pages} page(s)
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => onPreviewDoc && onPreviewDoc(item.resultDoc)}
                        className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500/20"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Review Smart Card
                      </button>
                    </div>
                    <p className="font-mono text-[11px] text-slate-300 line-clamp-2">
                      {item.resultDoc.previewExcerpt}
                    </p>
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
