import { useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Info,
  Trash2,
  UploadCloud,
} from "lucide-react";
import GlassCard from "../components/GlassCard";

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

export default function UploadDocuments() {
  const fileInputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [validationErrors, setValidationErrors] = useState([]);

  const handleFiles = (fileList) => {
    const errors = [];
    const accepted = [];

    Array.from(fileList).forEach((file) => {
      const ext = getExtension(file.name);
      if (!ALLOWED_EXTENSIONS.includes(ext)) {
        errors.push(`${file.name}: unsupported format (.${ext || "none"}). Allowed: PDF, JPG, JPEG, PNG, TXT.`);
        return;
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        errors.push(`${file.name}: exceeds 10 MB size limit (${formatBytes(file.size)}).`);
        return;
      }
      accepted.push({
        id: `${file.name}-${file.size}-${Date.now()}-${Math.random()}`,
        name: file.name,
        size: file.size,
        ext: ext.toUpperCase(),
        progress: 0,
        status: "Ready",
      });
    });

    setValidationErrors(errors);
    if (accepted.length > 0) {
      setSelectedFiles((prev) => [...prev, ...accepted]);
    }
  };

  const simulateUpload = (id) => {
    setSelectedFiles((prev) =>
      prev.map((item) =>
        item.id === id ? { ...item, progress: 15, status: "Simulating Transfer" } : item
      )
    );

    [45, 75, 100].forEach((pct, idx) => {
      setTimeout(() => {
        setSelectedFiles((prev) =>
          prev.map((item) => {
            if (item.id !== id) return item;
            return {
              ...item,
              progress: pct,
              status:
                pct === 100
                  ? "Queued — Backend Extraction Pending (Day 2)"
                  : "Simulating Transfer",
            };
          })
        );
      }, (idx + 1) * 280);
    });
  };

  const simulateAll = () => {
    selectedFiles.forEach((f) => {
      if (f.progress === 0) simulateUpload(f.id);
    });
  };

  const removeFile = (id) => {
    setSelectedFiles((prev) => prev.filter((item) => item.id !== id));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Upload Documents</h1>
        <p className="text-sm text-slate-300">
          Validate document formats locally and preview the ingestion pipeline workflow.
        </p>
      </div>

      {/* Honest Day 2 Backend Notice */}
      <GlassCard className="border-sky-400/25 bg-sky-500/10 p-4">
        <div className="flex items-start gap-3 text-xs sm:text-sm text-sky-100">
          <Info className="h-5 w-5 shrink-0 text-sky-300 mt-0.5" />
          <div className="space-y-1">
            <p className="font-semibold">Day 1 Frontend Upload Validation &amp; Simulation</p>
            <p className="text-slate-200/90 leading-relaxed">
              Client-side format and size validation is active. Real PyMuPDF text extraction,
              Tesseract OCR, ML document classification, metadata extraction, and PostgreSQL storage
              require the <strong>Day 2 FastAPI backend</strong> and are intentionally not faked
              here.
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
          Supported formats: <span className="font-mono text-indigo-200">PDF, JPG, JPEG, PNG, TXT</span> • Max size: 10 MB per file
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

      {/* Selected Files List */}
      <GlassCard className="p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-white">
              Selected Files ({selectedFiles.length})
            </h2>
            <p className="text-xs text-slate-400">
              Files stay strictly in browser memory during this Day 1 demo
            </p>
          </div>
          {selectedFiles.length > 0 ? (
            <button
              type="button"
              onClick={simulateAll}
              className="rounded-xl border border-indigo-400/40 bg-indigo-500/20 px-4 py-2 text-xs font-semibold text-indigo-100 transition hover:bg-indigo-500/30"
            >
              Simulate Upload Progress
            </button>
          ) : null}
        </div>

        {selectedFiles.length === 0 ? (
          <p className="rounded-xl border border-white/10 bg-slate-950/40 p-6 text-center text-xs text-slate-400">
            No files selected yet. Drop or select a PDF, image, or TXT file above to test client
            validation.
          </p>
        ) : (
          <div className="space-y-3">
            {selectedFiles.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-white/10 bg-slate-950/50 p-4 space-y-2.5"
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
                      {item.progress === 100 ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-400" />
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
                    className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-sky-400 transition-all duration-300"
                    style={{ width: `${item.progress}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
