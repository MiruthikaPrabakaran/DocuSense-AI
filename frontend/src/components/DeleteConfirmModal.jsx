import { AlertTriangle, X } from "lucide-react";
import GlassCard from "./GlassCard";

export default function DeleteConfirmModal({ doc, onCancel, onConfirm }) {
  if (!doc) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#120C08]/80 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-modal-title"
    >
      <GlassCard className="w-full max-w-md border-rose-400/25 bg-[#241912]/95 p-6 space-y-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-rose-500/15 text-rose-300 border border-rose-400/25">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <div>
              <h2 id="delete-modal-title" className="text-base font-bold text-[#FBF7F0]">
                Delete Document Card?
              </h2>
              <p className="text-xs text-[#CBB8A0]/80">Vault document removal</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Cancel deletion"
            className="rounded-lg p-1 text-[#CBB8A0] hover:bg-[#4F3D35]/50 hover:text-[#FBF7F0]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="text-sm text-[#E7DDD0]">
          Are you sure you want to remove{" "}
          <span className="font-semibold text-[#FBF7F0]">{doc.title}</span> (
          <span className="font-mono text-xs text-[#CBB8A0]">{doc.filename}</span>) from
          your personal vault?
        </p>

        <div className="flex justify-end gap-2.5 pt-2">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/40 px-4 py-2 text-xs font-medium text-[#E7DDD0] transition hover:bg-[#4F3D35]/60"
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
