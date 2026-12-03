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
        <h1 className="text-2xl font-bold text-[#FBF7F0]">Upload Documents</h1>
        <p className="text-sm text-[#E7DDD0]/90">
          Upload PDF, image, or TXT files for PyMuPDF/OCR extraction, ML classification, and
          smart card creation.
        </p>
      </div>

      {/* Live vs Offline Notice */}
      <GlassCard
        className={`p-4 ${
          backendConnected
            ? "border-emerald-400/25 bg-emerald-500/10 text-emerald-100"
            : "border-[#ECB914]/30 bg-[#ECB914]/10 text-[#F6D579]"
        }`}
      >
        <div className="flex items-start gap-3 text-xs sm:text-sm">
          <Info className="h-5 w-5 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="font-semibold">
              {backendConnected
                ? "Connected to FastAPI Processing Pipeline"
                : "FastAPI Backend Not Detected"}
            </p>
            <p className="text-[#E7DDD0]/90 leading-relaxed">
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
            ? "border-[#ECB914] bg-[#ECB914]/15"
            : "border-[#CBB8A0]/25 hover:border-[#ECB914]/55"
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
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-[#ECB914]/35 bg-[#ECB914]/15 text-[#F6D579]">
          <UploadCloud className="h-7 w-7" />
        </div>
        <h2 className="mt-4 text-lg font-semibold text-[#FBF7F0]">
          Drag and drop documents here
        </h2>
        <p className="mt-1 text-xs text-[#E7DDD0]/90">
          Supported formats:{" "}
          <span className="font-mono text-[#F6D579]">PDF, JPG, JPEG, PNG, TXT</span> • Max size:
          10 MB per file
        </p>
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          className="mt-5 rounded-xl bg-[#ECB914] px-5 py-2.5 text-sm font-semibold text-[#1D1511] transition hover:bg-[#F6D579]"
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
            <h2 className="text-base font-semibold text-[#FBF7F0]">
              Upload Queue ({selectedFiles.length})
            </h2>
            <p className="text-xs text-[#CBB8A0]/80">
              Processed documents are stored privately outside public frontend directories
            </p>
          </div>
          {selectedFiles.length > 0 ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={uploading}
                onClick={processAllFiles}
                className="inline-flex items-center gap-2 rounded-xl bg-[#ECB914] px-4 py-2 text-xs font-semibold text-[#1D1511] transition hover:bg-[#F6D579] disabled:opacity-50"
              >
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
                {backendConnected ? "Upload, Extract & Classify" : "Check Upload"}
              </button>
              <Link
                to="/vault"
                className="rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/40 px-4 py-2 text-xs font-medium text-[#E7DDD0] hover:bg-[#4F3D35]/60"
              >
                Open Vault
              </Link>
            </div>
          ) : null}
        </div>

        {selectedFiles.length === 0 ? (
          <p className="rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/55 p-6 text-center text-xs text-[#CBB8A0]/80">
            No files queued yet. Drop or select a PDF, image, or TXT file above.
          </p>
        ) : (
          <div className="space-y-3">
            {selectedFiles.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/60 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/40 text-[#ECB914]">
                      <FileText className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-[#FBF7F0]">{item.name}</p>
                      <p className="text-xs text-[#CBB8A0]/80">
                        {item.ext} • {formatBytes(item.size)}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="inline-flex items-center gap-1 text-xs font-medium text-[#E7DDD0]">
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
                      className="rounded-lg p-1.5 text-[#CBB8A0] hover:bg-[#4F3D35]/50 hover:text-rose-300"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <div className="h-2 w-full overflow-hidden rounded-full bg-[#4F3D35]/45">
                  <div
                    className={`h-full rounded-full transition-all duration-300 ${
                      item.error
                        ? "bg-rose-500"
                        : "bg-gradient-to-r from-[#9D8108] via-[#ECB914] to-[#F6D579]"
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
                  <div className="rounded-xl border border-emerald-400/25 bg-emerald-500/10 p-3.5 space-y-2.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <CategoryBadge category={item.resultDoc.category} />
                        <StatusBadge status={item.resultDoc.status} />
                        <span className="rounded-md bg-[#4F3D35]/55 px-2 py-0.5 text-[#F6D579]">
                          {Math.round(item.resultDoc.confidence * 100)}% confidence (
                          {item.resultDoc.modelVersion})
                        </span>
                        <span className="text-[#CBB8A0]/80">
                          {item.resultDoc.extractionMethod} • {item.resultDoc.pages} page(s)
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => onPreviewDoc && onPreviewDoc(item.resultDoc)}
                        className="inline-flex items-center gap-1 rounded-lg border border-[#CBB8A0]/20 bg-[#4F3D35]/45 px-3 py-1.5 text-xs font-medium text-[#FBF7F0] hover:border-[#ECB914]/45 hover:bg-[#ECB914]/15 hover:text-[#F6D579]"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Review Smart Card
                      </button>
                    </div>
                    <p className="font-mono text-[11px] text-[#E7DDD0] line-clamp-2">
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
