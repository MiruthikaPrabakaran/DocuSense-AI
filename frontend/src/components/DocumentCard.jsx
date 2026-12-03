import { Calendar, Eye, FileText, Trash2, User } from "lucide-react";
import { CategoryBadge, ConfirmedBadge, getCategoryMeta, StatusBadge } from "./Badges";
import GlassCard from "./GlassCard";

export default function DocumentCard({ doc, onPreview, onDelete, viewMode = "grid" }) {
  const { accent } = getCategoryMeta(doc.category);

  if (viewMode === "list") {
    return (
      <GlassCard
        hover
        className={`border-l-4 ${accent} flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between`}
      >
        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="truncate text-sm font-semibold text-[#FBF7F0]">{doc.title}</h3>
            <ConfirmedBadge confirmed={doc.confirmedByUser} />
          </div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[#E7DDD0]">
            <span className="inline-flex items-center gap-1 truncate text-[#CBB8A0]/80">
              <FileText className="h-3.5 w-3.5 shrink-0" />
              {doc.filename}
            </span>
            <span className="inline-flex items-center gap-1">
              <User className="h-3.5 w-3.5 text-[#CBB8A0]/80" />
              {doc.holderName}
            </span>
            <span className="font-mono text-[#F6D579]/90">{doc.maskedNumber}</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <CategoryBadge category={doc.category} />
          <StatusBadge status={doc.status} />
          <span className="text-xs text-[#CBB8A0]/80">
            {doc.expiryDate ? `Exp: ${doc.expiryDate}` : `Up: ${doc.uploadDate}`}
          </span>
          <div className="flex items-center gap-1.5 pl-1">
            <button
              type="button"
              onClick={() => onPreview(doc)}
              className="inline-flex items-center gap-1 rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/35 px-3 py-1.5 text-xs font-medium text-[#FBF7F0] transition hover:border-[#ECB914]/45 hover:bg-[#ECB914]/15 hover:text-[#F6D579]"
            >
              <Eye className="h-3.5 w-3.5" />
              Preview
            </button>
            <button
              type="button"
              onClick={() => onDelete(doc)}
              aria-label={`Delete ${doc.title}`}
              className="rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/30 p-1.5 text-[#CBB8A0] transition hover:border-rose-400/40 hover:bg-rose-500/20 hover:text-rose-200"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </GlassCard>
    );
  }

  return (
    <GlassCard hover className={`border-l-4 ${accent} flex flex-col justify-between p-5`}>
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <CategoryBadge category={doc.category} />
          <StatusBadge status={doc.status} />
        </div>

        <div>
          <h3 className="text-base font-semibold text-[#FBF7F0] line-clamp-1">{doc.title}</h3>
          <p className="mt-0.5 truncate text-xs text-[#CBB8A0]/80">{doc.filename}</p>
        </div>

        <div className="rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/60 p-3 space-y-2 text-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="text-[#CBB8A0]/80">Holder</span>
            <span className="font-medium text-[#FBF7F0] truncate">{doc.holderName}</span>
          </div>
          <div className="flex items-center justify-between gap-2">
            <span className="text-[#CBB8A0]/80">Masked ID</span>
            <span className="font-mono text-[#F6D579]">{doc.maskedNumber}</span>
          </div>
          <div className="flex items-center justify-between gap-2">
            <span className="text-[#CBB8A0]/80">Issue / Expiry</span>
            <span className="inline-flex items-center gap-1 text-[#E7DDD0]">
              <Calendar className="h-3 w-3 text-[#CBB8A0]/80" />
              {doc.issueDate || "—"} {doc.expiryDate ? `→ ${doc.expiryDate}` : ""}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-[#CBB8A0]/15 pt-3">
        <ConfirmedBadge confirmed={doc.confirmedByUser} />
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onPreview(doc)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/35 px-3 py-1.5 text-xs font-medium text-[#FBF7F0] transition hover:border-[#ECB914]/45 hover:bg-[#ECB914]/15 hover:text-[#F6D579]"
          >
            <Eye className="h-3.5 w-3.5" />
            Details
          </button>
          <button
            type="button"
            onClick={() => onDelete(doc)}
            aria-label={`Delete ${doc.title}`}
            className="rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/30 p-1.5 text-[#CBB8A0] transition hover:border-rose-400/40 hover:bg-rose-500/20 hover:text-rose-200"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </GlassCard>
  );
}
