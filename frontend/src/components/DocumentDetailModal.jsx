import { BadgeCheck, ExternalLink, FileText, X } from "lucide-react";
import { openPrivateDocumentFile } from "../services/api";
import { CategoryBadge, ConfirmedBadge, StatusBadge } from "./Badges";
import GlassCard from "./GlassCard";

export default function DocumentDetailModal({ doc, onClose, onConfirmReview }) {
  if (!doc) return null;

  const displayText = doc.extractedText || doc.previewExcerpt;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#120C08]/80 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="doc-detail-title"
    >
      <GlassCard className="w-full max-w-2xl border-[#CBB8A0]/20 bg-[#241912]/92 p-6 space-y-5 max-h-[90vh] overflow-y-auto">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <CategoryBadge category={doc.category} />
              <StatusBadge status={doc.status} />
              <ConfirmedBadge confirmed={doc.confirmedByUser} />
            </div>
            <h2 id="doc-detail-title" className="text-xl font-bold text-[#FBF7F0]">
              {doc.title}
            </h2>
            <p className="inline-flex items-center gap-1.5 text-xs text-[#CBB8A0]/80">
              <FileText className="h-3.5 w-3.5" />
              {doc.filename} • {doc.fileType} • {doc.fileSizeKb} KB • {doc.pages} page(s)
              {doc.extractionMethod ? ` • ${doc.extractionMethod}` : ""}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close document preview"
            className="rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/40 p-2 text-[#CBB8A0] transition hover:bg-[#4F3D35]/60 hover:text-[#FBF7F0]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/65 p-3.5 text-xs space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#CBB8A0]/75">
              Smart Card Metadata
            </p>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Holder Name</span>
              <span className="font-medium text-[#FBF7F0]">{doc.holderName}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Masked Reference</span>
              <span className="font-mono text-[#F6D579]">{doc.maskedNumber}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Issuing Authority</span>
              <span className="text-[#E7DDD0] text-right">{doc.issuingOrg}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Model Confidence</span>
              <span className="font-medium text-[#F6D579]">
                {Math.round(doc.confidence * 100)}%
              </span>
            </div>
          </div>

          <div className="rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/65 p-3.5 text-xs space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#CBB8A0]/75">
              Dates &amp; Extracted Fields
            </p>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Issue Date</span>
              <span className="text-[#FBF7F0]">{doc.issueDate || "Not detected"}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Expiry Date</span>
              <span className="text-[#FBF7F0]">{doc.expiryDate || "No expiry"}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-[#CBB8A0]/80">Upload Date</span>
              <span className="text-[#FBF7F0]">{doc.uploadDate}</span>
            </div>
            {Object.entries(doc.extraMetadata || {}).map(([key, value]) => (
              <div key={key} className="flex justify-between gap-2">
                <span className="capitalize text-[#CBB8A0]/80">
                  {key.replace(/([A-Z])/g, " $1")}
                </span>
                <span className="font-mono text-[#E7DDD0]">{value}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/70 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#CBB8A0]/80">
              {doc.extractedText ? "Extracted Document Text" : "Extracted Text Preview"}
            </span>
            <span className="text-[11px] text-[#CBB8A0]/70">
              Not government verified
            </span>
          </div>
          <p className="max-h-48 overflow-y-auto whitespace-pre-wrap font-mono text-xs leading-relaxed text-[#E7DDD0]">
            {displayText}
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2.5 border-t border-[#CBB8A0]/15 pt-3">
          {doc.fromBackend ? (
            <button
              type="button"
              onClick={() => openPrivateDocumentFile(doc.id)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/40 px-4 py-2 text-xs font-medium text-[#F6D579] transition hover:bg-[#4F3D35]/60"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              Open Stored File
            </button>
          ) : null}
          {!doc.confirmedByUser ? (
            <button
              type="button"
              onClick={() => onConfirmReview(doc.id)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#ECB914] px-4 py-2 text-xs font-semibold text-[#1D1511] transition hover:bg-[#F6D579]"
            >
              <BadgeCheck className="h-4 w-4" />
              Mark as Confirmed by You
            </button>
          ) : null}
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/40 px-4 py-2 text-xs font-medium text-[#E7DDD0] transition hover:bg-[#4F3D35]/60"
          >
            Close
          </button>
        </div>
      </GlassCard>
    </div>
  );
}
