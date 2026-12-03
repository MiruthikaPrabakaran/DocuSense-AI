import { useState } from "react";
import { Lock, Loader2, ShieldCheck, X } from "lucide-react";
import { loginUser, registerUser } from "../services/api";
import GlassCard from "./GlassCard";

export default function AuthModal({ isOpen, onClose, onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const user =
        mode === "login"
          ? await loginUser({ email, password })
          : await registerUser({ email, fullName, password });
      await onAuthenticated(user);
      onClose();
    } catch (err) {
      setError(err?.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#120C08]/80 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
    >
      <GlassCard className="w-full max-w-md border-[#CBB8A0]/20 bg-[#241912]/95 p-6 space-y-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#ECB914]/15 border border-[#ECB914]/30 text-[#F6D579]">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h2 id="auth-modal-title" className="text-lg font-bold text-[#FBF7F0]">
                {mode === "login" ? "Sign In to Your Vault" : "Create Vault Account"}
              </h2>
              <p className="text-xs text-[#CBB8A0]/80">
                Owner-scoped documents, FAISS embeddings &amp; RAG queries
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close authentication modal"
            className="rounded-lg p-1.5 text-[#CBB8A0] hover:bg-[#4F3D35]/50 hover:text-[#F6D579]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-2 gap-2 rounded-xl border border-[#CBB8A0]/15 bg-[#1B130E]/75 p-1 text-xs font-medium">
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError(null);
            }}
            className={`rounded-lg py-2 transition ${
              mode === "login" ? "bg-[#ECB914] text-[#1D1511] font-semibold" : "text-[#CBB8A0] hover:text-[#FBF7F0]"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("register");
              setError(null);
            }}
            className={`rounded-lg py-2 transition ${
              mode === "register" ? "bg-[#ECB914] text-[#1D1511] font-semibold" : "text-[#CBB8A0] hover:text-[#FBF7F0]"
            }`}
          >
            Register
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === "register" ? (
            <div>
              <label className="mb-1 block text-xs font-medium text-[#CBB8A0]">Full Name</label>
              <input
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Miruthika Prabakaran"
                className="w-full rounded-xl border border-[#CBB8A0]/20 bg-[#1B130E]/80 px-3.5 py-2.5 text-sm text-[#FBF7F0] placeholder-[#CBB8A0]/45 outline-none focus:border-[#ECB914]/65"
              />
            </div>
          ) : null}

          <div>
            <label className="mb-1 block text-xs font-medium text-[#CBB8A0]">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              className="w-full rounded-xl border border-[#CBB8A0]/20 bg-[#1B130E]/80 px-3.5 py-2.5 text-sm text-[#FBF7F0] placeholder-[#CBB8A0]/45 outline-none focus:border-[#ECB914]/65"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-[#CBB8A0]">
              Password {mode === "register" ? "(min 8 characters)" : ""}
            </label>
            <input
              type="password"
              required
              minLength={mode === "register" ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-[#CBB8A0]/20 bg-[#1B130E]/80 px-3.5 py-2.5 text-sm text-[#FBF7F0] placeholder-[#CBB8A0]/45 outline-none focus:border-[#ECB914]/65"
            />
          </div>

          {error ? (
            <p className="rounded-xl border border-rose-400/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
              {error}
            </p>
          ) : null}

          <button
            type="submit"
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[#ECB914] px-4 py-2.5 text-sm font-semibold text-[#1D1511] transition hover:bg-[#F6D579] disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Lock className="h-4 w-4" />}
            {mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>
      </GlassCard>
    </div>
  );
}
