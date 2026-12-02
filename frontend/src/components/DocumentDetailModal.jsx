import { BadgeCheck, ExternalLink, FileText, X } from "lucide-react";
import { getPrivateDocumentFileUrl } from "../services/api";
import { CategoryBadge, ConfirmedBadge, StatusBadge } from "./Badges";
import GlassCard from "./GlassCard";

export default function DocumentDetailModal({ doc, onClose, onConfirmReview }) {
  if (!doc) return null;

  const displayText = doc.extractedText || doc.previewExcerpt;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="doc-detail-title"
    >
      <GlassCard className="w-full max-w-2xl border-white/15 bg-slate-900/90 p-6 space-y-5 max-h-[90vh] overflow-y-auto">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <CategoryBadge category={doc.category} />
              <StatusBadge status={doc.status} />
              <ConfirmedBadge confirmed={doc.confirmedByUser} />
            </div>
            <h2 id="doc-detail-title" className="text-xl font-bold text-white">
              {doc.title}
            </h2>
            <p className="inline-flex items-center gap-1.5 text-xs text-slate-400">
              <FileText className="h-3.5 w-3.5" />
              {doc.filename} • {doc.fileType} • {doc.fileSizeKb} KB • {doc.pages} page(s)
              {doc.extractionMethod ? ` • ${doc.extractionMethod}` : ""}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close document preview"
            className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-white/10 bg-slate-950/50 p-3.5 text-xs space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Smart Card Metadata
            </p>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Holder Name</span>
              <span className="font-medium text-slate-100">{doc.holderName}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Masked Reference</span>
              <span className="font-mono text-indigo-200">{doc.maskedNumber}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Issuing Authority</span>
              <span className="text-slate-200 text-right">{doc.issuingOrg}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Model Confidence</span>
              <span className="font-medium text-sky-200">
                {Math.round(doc.confidence * 100)}%
              </span>
            </div>
          </div>

          <div className="rounded-xl border border-white/10 bg-slate-950/50 p-3.5 text-xs space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Dates &amp; Extracted Fields
            </p>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Issue Date</span>
              <span className="text-slate-100">{doc.issueDate || "Not detected"}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Expiry Date</span>
              <span className="text-slate-100">{doc.expiryDate || "No expiry"}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Upload Date</span>
              <span className="text-slate-100">{doc.uploadDate}</span>
            </div>
            {Object.entries(doc.extraMetadata || {}).map(([key, value]) => (
              <div key={key} className="flex justify-between gap-2">
                <span className="capitalize text-slate-400">
                  {key.replace(/([A-Z])/g, " $1")}
                </span>
                <span className="font-mono text-slate-200">{value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-white/10 bg-slate-950/60 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              {doc.extractedText ? "Extracted Document Text" : "Extracted Text Preview (Sample)"}
            </span>
            <span className="text-[11px] text-slate-400">
              Not government verified
            </span>
          </div>
          <p className="max-h-48 overflow-y-auto whitespace-pre-wrap font-mono text-xs leading-relaxed text-slate-200">
            {displayText}
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2.5 border-t border-white/10 pt-3">
          {doc.fromBackend ? (
            <a
              href={getPrivateDocumentFileUrl(doc.id)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-sky-200 transition hover:bg-white/10"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              Open Stored File
            </a>
          ) : null}
          {!doc.confirmedByUser ? (
            <button
              type="button"
              onClick={() => onConfirmReview(doc.id)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-400"
            >
              <BadgeCheck className="h-4 w-4" />
              Mark as Confirmed by You
            </button>
          ) : null}
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-slate-200 transition hover:bg-white/10"
          >
            Close
          </button>
        </div>
      </GlassCard>
    </div>
  );
}
