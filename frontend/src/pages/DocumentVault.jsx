import { useMemo, useState } from "react";
import { LayoutGrid, List, Search, SlidersHorizontal } from "lucide-react";
import { CATEGORIES, STATUSES } from "../data/mockData";
import DocumentCard from "../components/DocumentCard";
import GlassCard from "../components/GlassCard";

export default function DocumentVault({ documents, onPreviewDoc, onRequestDelete }) {
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortBy, setSortBy] = useState("newest");
  const [viewMode, setViewMode] = useState("grid");

  const filteredDocs = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = documents.filter((doc) => {
      const matchesSearch =
        !q ||
        doc.filename.toLowerCase().includes(q) ||
        doc.title.toLowerCase().includes(q) ||
        doc.holderName.toLowerCase().includes(q) ||
        doc.maskedNumber.toLowerCase().includes(q);
      const matchesCat = categoryFilter === "All" || doc.category === categoryFilter;
      const matchesStatus = statusFilter === "All" || doc.status === statusFilter;
      return matchesSearch && matchesCat && matchesStatus;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "newest") return b.uploadDate.localeCompare(a.uploadDate);
      if (sortBy === "filename") return a.filename.localeCompare(b.filename);
      if (sortBy === "expiry") {
        if (!a.expiryDate && !b.expiryDate) return 0;
        if (!a.expiryDate) return 1;
        if (!b.expiryDate) return -1;
        return a.expiryDate.localeCompare(b.expiryDate);
      }
      return b.confidence - a.confidence;
    });
  }, [documents, searchQuery, categoryFilter, statusFilter, sortBy]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Document Vault</h1>
          <p className="text-sm text-slate-300">
            Browse smart document cards with masked identifiers, status badges, and quick preview.
          </p>
        </div>
        <div className="flex items-center gap-2 self-start">
          <button
            type="button"
            onClick={() => setViewMode("grid")}
            aria-label="Grid view"
            className={`rounded-xl border px-3 py-2 text-xs font-medium inline-flex items-center gap-1.5 transition ${
              viewMode === "grid"
                ? "border-indigo-400/40 bg-indigo-500/20 text-white"
                : "border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
            }`}
          >
            <LayoutGrid className="h-4 w-4" />
            Grid
          </button>
          <button
            type="button"
            onClick={() => setViewMode("list")}
            aria-label="List view"
            className={`rounded-xl border px-3 py-2 text-xs font-medium inline-flex items-center gap-1.5 transition ${
              viewMode === "list"
                ? "border-indigo-400/40 bg-indigo-500/20 text-white"
                : "border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
            }`}
          >
            <List className="h-4 w-4" />
            List
          </button>
        </div>
      </div>

      {/* Search, Filter & Sort Bar */}
      <GlassCard className="p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-5">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by filename, title, holder, or masked ID..."
              className="w-full rounded-xl border border-white/15 bg-slate-950/60 py-2.5 pl-10 pr-3 text-sm text-white placeholder-slate-400 outline-none focus:border-indigo-400/60"
            />
          </div>

          <div className="md:col-span-3">
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              aria-label="Filter by category"
              className="w-full rounded-xl border border-white/15 bg-slate-950/80 px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-indigo-400/60"
            >
              <option value="All">All Categories</option>
              {CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by status"
              className="w-full rounded-xl border border-white/15 bg-slate-950/80 px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-indigo-400/60"
            >
              <option value="All">All Statuses</option>
              {STATUSES.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2 flex items-center gap-1.5">
            <SlidersHorizontal className="h-4 w-4 shrink-0 text-slate-400 hidden sm:block" />
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              aria-label="Sort documents"
              className="w-full rounded-xl border border-white/15 bg-slate-950/80 px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-indigo-400/60"
            >
              <option value="newest">Newest Upload</option>
              <option value="filename">Filename (A–Z)</option>
              <option value="expiry">Expiry Soonest</option>
              <option value="confidence">Confidence</option>
            </select>
          </div>
        </div>
      </GlassCard>

      {/* Results */}
      {filteredDocs.length === 0 ? (
        <GlassCard className="p-10 text-center space-y-2">
          <p className="text-base font-semibold text-white">No matching documents found</p>
          <p className="text-xs text-slate-400">
            Try clearing your filename search or switching category/status filters.
          </p>
          <button
            type="button"
            onClick={() => {
              setSearchQuery("");
              setCategoryFilter("All");
              setStatusFilter("All");
            }}
            className="mt-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-indigo-200 hover:bg-white/10"
          >
            Reset Filters
          </button>
        </GlassCard>
      ) : (
        <div
          className={
            viewMode === "grid"
              ? "grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
              : "space-y-3"
          }
        >
          {filteredDocs.map((doc) => (
            <DocumentCard
              key={doc.id}
              doc={doc}
              viewMode={viewMode}
              onPreview={onPreviewDoc}
              onDelete={onRequestDelete}
            />
          ))}
        </div>
      )}
    </div>
  );
}
