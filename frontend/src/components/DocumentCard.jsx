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
            <h3 className="truncate text-sm font-semibold text-white">{doc.title}</h3>
            <ConfirmedBadge confirmed={doc.confirmedByUser} />
          </div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-300">
            <span className="inline-flex items-center gap-1 truncate text-slate-400">
              <FileText className="h-3.5 w-3.5 shrink-0" />
              {doc.filename}
            </span>
            <span className="inline-flex items-center gap-1">
              <User className="h-3.5 w-3.5 text-slate-400" />
              {doc.holderName}
            </span>
            <span className="font-mono text-indigo-200/90">{doc.maskedNumber}</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <CategoryBadge category={doc.category} />
          <StatusBadge status={doc.status} />
          <span className="text-xs text-slate-400">
            {doc.expiryDate ? `Exp: ${doc.expiryDate}` : `Up: ${doc.uploadDate}`}
          </span>
          <div className="flex items-center gap-1.5 pl-1">
            <button
              type="button"
              onClick={() => onPreview(doc)}
              className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-100 transition hover:border-indigo-400/40 hover:bg-indigo-500/20"
            >
              <Eye className="h-3.5 w-3.5" />
              Preview
            </button>
            <button
              type="button"
              onClick={() => onDelete(doc)}
              aria-label={`Delete ${doc.title}`}
              className="rounded-xl border border-white/10 bg-white/5 p-1.5 text-slate-300 transition hover:border-rose-400/40 hover:bg-rose-500/20 hover:text-rose-200"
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
          <h3 className="text-base font-semibold text-white line-clamp-1">{doc.title}</h3>
          <p className="mt-0.5 truncate text-xs text-slate-400">{doc.filename}</p>
        </div>

        <div className="rounded-xl border border-white/10 bg-slate-950/45 p-3 space-y-2 text-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="text-slate-400">Holder</span>
            <span className="font-medium text-slate-100 truncate">{doc.holderName}</span>
          </div>
          <div className="flex items-center justify-between gap-2">
            <span className="text-slate-400">Masked ID</span>
            <span className="font-mono text-indigo-200">{doc.maskedNumber}</span>
          </div>
          <div className="flex items-center justify-between gap-2">
            <span className="text-slate-400">Issue / Expiry</span>
            <span className="inline-flex items-center gap-1 text-slate-200">
              <Calendar className="h-3 w-3 text-slate-400" />
              {doc.issueDate || "—"} {doc.expiryDate ? `→ ${doc.expiryDate}` : ""}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-3">
        <ConfirmedBadge confirmed={doc.confirmedByUser} />
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onPreview(doc)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-100 transition hover:border-indigo-400/40 hover:bg-indigo-500/20"
          >
            <Eye className="h-3.5 w-3.5" />
            Details
          </button>
          <button
            type="button"
            onClick={() => onDelete(doc)}
            aria-label={`Delete ${doc.title}`}
            className="rounded-xl border border-white/10 bg-white/5 p-1.5 text-slate-300 transition hover:border-rose-400/40 hover:bg-rose-500/20 hover:text-rose-200"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </GlassCard>
  );
}
