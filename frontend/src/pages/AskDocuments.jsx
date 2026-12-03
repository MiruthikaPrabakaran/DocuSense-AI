import { useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  Loader2,
  Send,
  Sparkles,
  User,
} from "lucide-react";
import { SUGGESTED_QUESTIONS } from "../data/mockData";
import { askRagDocuments } from "../services/api";
import GlassCard from "../components/GlassCard";

const INITIAL_MESSAGES = [
  {
    id: "msg-welcome",
    role: "assistant",
    grounded: true,
    content:
      "Ask natural-language questions about your uploaded documents. Queries retrieve page-aware chunks from your personal FAISS index and return answers strictly grounded in your own files with document and page citations.",
    citations: [],
  },
];

export default function AskDocuments({
  documents,
  onPreviewDoc,
  backendConnected,
  currentUser,
  onOpenAuth,
}) {
  const [scopeId, setScopeId] = useState("all");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState(INITIAL_MESSAGES);
  const [loading, setLoading] = useState(false);

  const liveRagActive = Boolean(backendConnected && currentUser);

  const handleAsk = async (textToAsk) => {
    const trimmed = textToAsk.trim();
    if (!trimmed || loading) return;

    const userMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMessage]);
    setQuestion("");

    if (!liveRagActive) {
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now() + 1}`,
          role: "assistant",
          grounded: false,
          content: backendConnected
            ? "Please sign in to query your personal document vault with FAISS + Sentence Transformers RAG."
            : "The FastAPI backend is currently offline. Start the backend server and sign in to query your documents.",
          citations: [],
        },
      ]);
      return;
    }

    setLoading(true);
    try {
      const res = await askRagDocuments({
        question: trimmed,
        documentId: scopeId === "all" ? null : scopeId,
        topK: 4,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now() + 1}`,
          role: "assistant",
          grounded: res.grounded,
          content: res.answer,
          citations: res.citations.map((c) => ({
            documentId: c.document_id,
            documentName: c.document_name,
            page: c.page,
            snippet: c.snippet,
            score: c.score,
          })),
          modelName: res.model_name,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now() + 1}`,
          role: "assistant",
          grounded: false,
          content: `RAG query failed: ${err?.message || "Unexpected error"}`,
          citations: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold text-[#FBF7F0]">Ask My Documents</h1>
            <span
              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                liveRagActive
                  ? "border-emerald-400/35 bg-emerald-500/15 text-emerald-200"
                  : "border-[#ECB914]/35 bg-[#ECB914]/15 text-[#F6D579]"
              }`}
            >
              {liveRagActive
                ? "Live FAISS + SentenceTransformers RAG"
                : backendConnected
                  ? "Sign In Required"
                  : "Backend Offline"}
            </span>
          </div>
          <p className="text-sm text-[#E7DDD0]/90">
            Grounded Q&amp;A interface with page-level citations and explicit abstention.
          </p>
        </div>

        {/* Scope Selector */}
        <div className="w-full sm:w-72">
          <label className="mb-1 block text-[11px] font-medium uppercase tracking-wider text-[#CBB8A0]/80">
            Query Scope
          </label>
          <select
            value={scopeId}
            onChange={(e) => setScopeId(e.target.value)}
            aria-label="Document scope selector"
            className="w-full rounded-xl border border-[#CBB8A0]/20 bg-[#1B130E]/85 px-3 py-2 text-sm text-[#FBF7F0] outline-none focus:border-[#ECB914]/65"
          >
            <option value="all">Entire Document Vault ({documents.length} docs)</option>
            {documents.map((doc) => (
              <option key={doc.id} value={doc.id}>
                {doc.title} ({doc.filename})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Mode Banner */}
      {!liveRagActive ? (
        <GlassCard className="border-[#ECB914]/30 bg-[#ECB914]/10 p-3.5 text-xs text-[#F6D579] flex flex-wrap items-center justify-between gap-2.5">
          <span className="inline-flex items-start gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-[#ECB914] mt-0.5" />
            <span>
              {backendConnected
                ? "Sign in to query your own uploaded documents with real FAISS + Sentence Transformers RAG."
                : "FastAPI backend is offline. Start the backend server to query your documents."}
            </span>
          </span>
          {backendConnected && onOpenAuth ? (
            <button
              type="button"
              onClick={onOpenAuth}
              className="rounded-lg border border-[#ECB914]/40 bg-[#ECB914]/20 px-3 py-1 font-semibold text-[#F6D579] hover:bg-[#ECB914]/30"
            >
              Sign In
            </button>
          ) : null}
        </GlassCard>
      ) : null}

      {/* Suggested Questions */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_QUESTIONS.map((item) => (
          <button
            key={item.label}
            type="button"
            disabled={loading}
            onClick={() => handleAsk(item.label)}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#CBB8A0]/20 bg-[#4F3D35]/35 px-3.5 py-1.5 text-xs text-[#E7DDD0] transition hover:border-[#ECB914]/45 hover:bg-[#ECB914]/15 hover:text-[#F6D579] disabled:opacity-50"
          >
            <Sparkles className="h-3 w-3 text-[#ECB914] shrink-0" />
            <span>{item.label}</span>
          </button>
        ))}
      </div>

      {/* Chat History */}
      <GlassCard className="flex flex-col overflow-hidden">
        <div className="max-h-[460px] overflow-y-auto p-5 space-y-4">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {msg.role === "assistant" ? (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-[#ECB914]/35 bg-[#ECB914]/15 text-[#F6D579]">
                  <Bot className="h-4 w-4" />
                </div>
              ) : null}

              <div
                className={`max-w-2xl rounded-2xl p-4 text-sm space-y-3 ${
                  msg.role === "user"
                    ? "bg-[#ECB914]/18 border border-[#ECB914]/35 text-[#FBF7F0]"
                    : msg.grounded === false
                    ? "bg-[#1B130E]/75 border border-amber-400/35 text-[#FBF7F0]"
                    : "bg-[#1B130E]/70 border border-[#CBB8A0]/15 text-[#FBF7F0]"
                }`}
              >
                <p className="leading-relaxed">{msg.content}</p>

                {msg.citations && msg.citations.length > 0 ? (
                  <div className="border-t border-[#CBB8A0]/15 pt-2.5 space-y-2">
                    <p className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#F6D579]">
                      <BookOpen className="h-3.5 w-3.5" />
                      Source References
                    </p>
                    <div className="space-y-2">
                      {msg.citations.map((cite, idx) => {
                        const targetDoc = documents.find((d) => d.id === cite.documentId);
                        return (
                          <div
                            key={`${cite.documentId}-${cite.page}-${idx}`}
                            className="rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/30 p-2.5 text-xs space-y-1"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <button
                                type="button"
                                onClick={() => targetDoc && onPreviewDoc(targetDoc)}
                                className="font-semibold text-[#F6D579] hover:underline text-left"
                              >
                                {cite.documentName}
                              </button>
                              <div className="flex items-center gap-1.5">
                                {typeof cite.score === "number" ? (
                                  <span className="text-[11px] text-[#CBB8A0]/80">
                                    sim {cite.score.toFixed(2)}
                                  </span>
                                ) : null}
                                <span className="rounded-md border border-[#9D8108]/45 bg-[#ECB914]/15 px-2 py-0.5 text-[11px] font-mono text-[#F6D579]">
                                  Page {cite.page}
                                </span>
                              </div>
                            </div>
                            <p className="text-[#E7DDD0]/90 leading-relaxed">“{cite.snippet}”</p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ) : null}
              </div>

              {msg.role === "user" ? (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/45 text-[#FBF7F0]">
                  <User className="h-4 w-4" />
                </div>
              ) : null}
            </div>
          ))}

          {loading ? (
            <div className="flex items-center gap-2 text-xs text-[#E7DDD0]">
              <Loader2 className="h-4 w-4 animate-spin text-[#ECB914]" />
              <span>Searching your documents and generating grounded answer...</span>
            </div>
          ) : null}
        </div>

        {/* Input Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleAsk(question);
          }}
          className="border-t border-[#CBB8A0]/15 bg-[#1B130E]/70 p-4 flex gap-2.5"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your documents (e.g. rent, balance, expiry dates)..."
            className="flex-1 rounded-xl border border-[#CBB8A0]/20 bg-[#241912]/85 px-4 py-2.5 text-sm text-[#FBF7F0] placeholder-[#CBB8A0]/50 outline-none focus:border-[#ECB914]/65"
          />
          <button
            type="submit"
            disabled={!question.trim() || loading}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#ECB914] px-5 py-2.5 text-sm font-semibold text-[#1D1511] transition hover:bg-[#F6D579] disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <Send className="h-4 w-4" />
            Ask
          </button>
        </form>
      </GlassCard>
    </div>
  );
}
