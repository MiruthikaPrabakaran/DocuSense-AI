import { useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  Send,
  Sparkles,
  User,
} from "lucide-react";
import { buildDemoRagResponse, DEMO_RAG_SUGGESTIONS } from "../data/mockData";
import GlassCard from "../components/GlassCard";

const INITIAL_MESSAGES = [
  {
    id: "msg-welcome",
    role: "assistant",
    grounded: true,
    content:
      "Ask natural-language questions about the sample vault below. You can scope queries to your entire vault or a single document. Responses here use local demo matching until Day 2 FAISS + Sentence Transformers RAG is connected.",
    citations: [],
  },
];

export default function AskDocuments({ documents, onPreviewDoc }) {
  const [scopeId, setScopeId] = useState("all");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState(INITIAL_MESSAGES);

  const handleAsk = (textToAsk) => {
    const trimmed = textToAsk.trim();
    if (!trimmed) return;

    const userMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };

    const result = buildDemoRagResponse(trimmed, scopeId, documents);
    const assistantMessage = {
      id: `a-${Date.now() + 1}`,
      role: "assistant",
      grounded: result.grounded,
      content: result.answer,
      citations: result.citations,
    };

    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setQuestion("");
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white">Ask My Documents</h1>
            <span className="rounded-full border border-amber-400/35 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-200">
              RAG Demo Mode
            </span>
          </div>
          <p className="text-sm text-slate-300">
            Grounded Q&amp;A interface with page-level citations and explicit abstention.
          </p>
        </div>

        {/* Scope Selector */}
        <div className="w-full sm:w-72">
          <label className="mb-1 block text-[11px] font-medium uppercase tracking-wider text-slate-400">
            Query Scope
          </label>
          <select
            value={scopeId}
            onChange={(e) => setScopeId(e.target.value)}
            aria-label="Document scope selector"
            className="w-full rounded-xl border border-white/15 bg-slate-950/85 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-400/60"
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

      {/* Demo Banner */}
      <GlassCard className="border-amber-400/25 bg-amber-500/10 p-3.5 text-xs text-amber-100 flex items-start gap-2.5">
        <AlertTriangle className="h-4 w-4 shrink-0 text-amber-300 mt-0.5" />
        <p className="leading-relaxed">
          <strong>Interactive UI Demo:</strong> Answers below are matched deterministically against
          local mock records. Full PyTorch embeddings (`all-MiniLM-L6-v2`), FAISS vector retrieval,
          user isolation, and local Hugging Face answer generation will be integrated in{" "}
          <strong>Day 2</strong>.
        </p>
      </GlassCard>

      {/* Suggested Questions */}
      <div className="flex flex-wrap gap-2">
        {DEMO_RAG_SUGGESTIONS.map((item) => (
          <button
            key={item.label}
            type="button"
            onClick={() => handleAsk(item.label)}
            className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.04] px-3.5 py-1.5 text-xs text-slate-200 transition hover:border-indigo-400/45 hover:bg-indigo-500/20 hover:text-white"
          >
            <Sparkles className="h-3 w-3 text-indigo-300 shrink-0" />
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
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-indigo-400/30 bg-indigo-500/20 text-indigo-200">
                  <Bot className="h-4 w-4" />
                </div>
              ) : null}

              <div
                className={`max-w-2xl rounded-2xl p-4 text-sm space-y-3 ${
                  msg.role === "user"
                    ? "bg-indigo-500/25 border border-indigo-400/35 text-white"
                    : msg.grounded === false
                    ? "bg-slate-950/70 border border-amber-400/30 text-slate-100"
                    : "bg-slate-950/65 border border-white/10 text-slate-100"
                }`}
              >
                <p className="leading-relaxed">{msg.content}</p>

                {msg.citations && msg.citations.length > 0 ? (
                  <div className="border-t border-white/10 pt-2.5 space-y-2">
                    <p className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-sky-300">
                      <BookOpen className="h-3.5 w-3.5" />
                      Source References
                    </p>
                    <div className="space-y-2">
                      {msg.citations.map((cite, idx) => {
                        const targetDoc = documents.find((d) => d.id === cite.documentId);
                        return (
                          <div
                            key={`${cite.documentId}-${cite.page}-${idx}`}
                            className="rounded-xl border border-white/10 bg-white/[0.03] p-2.5 text-xs space-y-1"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <button
                                type="button"
                                onClick={() => targetDoc && onPreviewDoc(targetDoc)}
                                className="font-semibold text-indigo-200 hover:underline text-left"
                              >
                                {cite.documentName}
                              </button>
                              <span className="rounded-md border border-sky-400/25 bg-sky-500/15 px-2 py-0.5 text-[11px] font-mono text-sky-200">
                                Page {cite.page}
                              </span>
                            </div>
                            <p className="text-slate-300/90 leading-relaxed">“{cite.snippet}”</p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ) : null}
              </div>

              {msg.role === "user" ? (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-white/15 bg-white/10 text-slate-200">
                  <User className="h-4 w-4" />
                </div>
              ) : null}
            </div>
          ))}
        </div>

        {/* Input Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleAsk(question);
          }}
          className="border-t border-white/10 bg-slate-950/60 p-4 flex gap-2.5"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your documents (e.g. rent, balance, expiry dates)..."
            className="flex-1 rounded-xl border border-white/15 bg-slate-900/80 px-4 py-2.5 text-sm text-white placeholder-slate-400 outline-none focus:border-indigo-400/60"
          />
          <button
            type="submit"
            disabled={!question.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <Send className="h-4 w-4" />
            Ask
          </button>
        </form>
      </GlassCard>
    </div>
  );
}
