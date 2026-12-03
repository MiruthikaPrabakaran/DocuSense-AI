import { AlertTriangle, X } from "lucide-react";
import GlassCard from "./GlassCard";

export default function DeleteConfirmModal({ doc, onCancel, onConfirm }) {
  if (!doc) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-modal-title"
    >
      <GlassCard className="w-full max-w-md border-rose-400/25 bg-slate-900/95 p-6 space-y-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-rose-500/15 text-rose-300 border border-rose-400/25">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <div>
              <h2 id="delete-modal-title" className="text-base font-bold text-white">
                Delete Document Card?
              </h2>
              <p className="text-xs text-slate-400">Vault document removal</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Cancel deletion"
            className="rounded-lg p-1 text-slate-400 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="text-sm text-slate-300">
          Are you sure you want to remove{" "}
          <span className="font-semibold text-white">{doc.title}</span> (
          <span className="font-mono text-xs text-slate-400">{doc.filename}</span>) from
          your personal vault?
        </p>

        <div className="flex justify-end gap-2.5 pt-2">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-slate-200 transition hover:bg-white/10"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => onConfirm(doc.id)}
            className="rounded-xl bg-rose-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-rose-400"
          >
            Delete Document
          </button>
        </div>
      </GlassCard>
    </div>
  );
}
