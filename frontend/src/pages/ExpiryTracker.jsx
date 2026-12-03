import { useMemo, useState } from "react";
import { CalendarClock, CheckCircle2, Eye, Search } from "lucide-react";
import { CategoryBadge, StatusBadge } from "../components/Badges";
import GlassCard from "../components/GlassCard";

const TRACKED_STATUSES = ["All", "Valid", "Expiring Soon", "Expired", "Needs Review"];

function computeDaysLabel(expiryDate) {
  if (!expiryDate) return "No expiry date";
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const target = new Date(`${expiryDate}T00:00:00`);
  const diffDays = Math.round((target - today) / (1000 * 60 * 60 * 24));
  if (diffDays < 0) return `Expired ${Math.abs(diffDays)} day(s) ago`;
  if (diffDays === 0) return "Expires today";
  return `${diffDays} day(s) remaining`;
}

export default function ExpiryTracker({ documents, onPreviewDoc, onConfirmReview }) {
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortOrder, setSortOrder] = useState("expiry_asc");

  const statusCounts = useMemo(() => {
    const map = { Valid: 0, "Expiring Soon": 0, Expired: 0, "Needs Review": 0 };
    documents.forEach((doc) => {
      if (doc.status in map) map[doc.status] += 1;
    });
    return map;
  }, [documents]);

  const rows = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const filtered = documents.filter((doc) => {
      if (doc.status === "Stored" && statusFilter === "All" && !doc.expiryDate) {
        return false;
      }
      const matchesStatus = statusFilter === "All" || doc.status === statusFilter;
      const matchesSearch =
        !q ||
        doc.title.toLowerCase().includes(q) ||
        doc.filename.toLowerCase().includes(q) ||
        doc.category.toLowerCase().includes(q);
      return matchesStatus && matchesSearch;
    });

    return [...filtered].sort((a, b) => {
      if (sortOrder === "title") return a.title.localeCompare(b.title);
      if (!a.expiryDate && !b.expiryDate) return 0;
      if (!a.expiryDate) return 1;
      if (!b.expiryDate) return -1;
      return sortOrder === "expiry_asc"
        ? a.expiryDate.localeCompare(b.expiryDate)
        : b.expiryDate.localeCompare(a.expiryDate);
    });
  }, [documents, searchQuery, statusFilter, sortOrder]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#FBF7F0]">Expiry Tracker</h1>
        <p className="text-sm text-[#E7DDD0]/90">
          Deterministic date-based tracking for Valid, Expiring Soon, Expired, and Needs Review
          documents.
        </p>
      </div>

      {/* Status Summary Cards */}
      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {["Valid", "Expiring Soon", "Expired", "Needs Review"].map((st) => (
          <button
            key={st}
            type="button"
            onClick={() => setStatusFilter(statusFilter === st ? "All" : st)}
            className="text-left"
          >
            <GlassCard
              hover
              className={`p-4 ${
                statusFilter === st ? "border-[#ECB914]/55 bg-[#ECB914]/12" : ""
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <StatusBadge status={st} />
                <span className="text-2xl font-bold text-[#FBF7F0]">{statusCounts[st]}</span>
              </div>
            </GlassCard>
          </button>
        ))}
      </section>

      {/* Filter & Search Bar */}
      <GlassCard className="p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-5">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#CBB8A0]/75" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search tracked documents..."
              className="w-full rounded-xl border border-[#CBB8A0]/20 bg-[#1B130E]/75 py-2.5 pl-10 pr-3 text-sm text-[#FBF7F0] placeholder-[#CBB8A0]/50 outline-none focus:border-[#ECB914]/65"
            />
          </div>
          <div className="md:col-span-4 flex flex-wrap gap-1.5 items-center">
            {TRACKED_STATUSES.map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`rounded-xl border px-3 py-1.5 text-xs font-medium transition ${
                  statusFilter === st
                    ? "border-[#ECB914]/45 bg-[#ECB914]/15 text-[#F6D579]"
                    : "border-[#CBB8A0]/15 bg-[#4F3D35]/35 text-[#CBB8A0] hover:bg-[#4F3D35]/55 hover:text-[#FBF7F0]"
                }`}
              >
                {st}
              </button>
            ))}
          </div>
          <div className="md:col-span-3">
            <select
              value={sortOrder}
              onChange={(e) => setSortOrder(e.target.value)}
              aria-label="Sort expiry records"
              className="w-full rounded-xl border border-[#CBB8A0]/20 bg-[#1B130E]/85 px-3 py-2.5 text-sm text-[#FBF7F0] outline-none focus:border-[#ECB914]/65"
            >
              <option value="expiry_asc">Expiry Date (Soonest)</option>
              <option value="expiry_desc">Expiry Date (Latest)</option>
              <option value="title">Title (A–Z)</option>
            </select>
          </div>
        </div>
      </GlassCard>

      {/* Tracked Table */}
      <GlassCard className="overflow-hidden">
        {rows.length === 0 ? (
          <div className="p-10 text-center text-sm text-[#CBB8A0]/80">
            No documents match the selected expiry filter.
          </div>
        ) : (
          <div className="divide-y divide-[#CBB8A0]/15">
            {rows.map((doc) => (
              <div
                key={doc.id}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between hover:bg-[#4F3D35]/25"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-[#FBF7F0] text-sm">{doc.title}</span>
                    <StatusBadge status={doc.status} />
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-xs text-[#CBB8A0]/80">
                    <CategoryBadge category={doc.category} />
                    <span>{doc.filename}</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <div className="text-right text-xs">
                    <p className="inline-flex items-center gap-1 font-medium text-[#FBF7F0]">
                      <CalendarClock className="h-3.5 w-3.5 text-[#ECB914]" />
                      {doc.expiryDate || "No expiry"}
                    </p>
                    <p className="text-[#CBB8A0]/80">{computeDaysLabel(doc.expiryDate)}</p>
                  </div>

                  {doc.status === "Needs Review" && !doc.confirmedByUser ? (
                    <button
                      type="button"
                      onClick={() => onConfirmReview(doc.id)}
                      className="inline-flex items-center gap-1 rounded-xl border border-emerald-400/35 bg-emerald-500/15 px-3 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/25"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Confirm
                    </button>
                  ) : null}

                  <button
                    type="button"
                    onClick={() => onPreviewDoc(doc)}
                    className="inline-flex items-center gap-1 rounded-xl border border-[#CBB8A0]/20 bg-[#4F3D35]/35 px-3 py-1.5 text-xs font-medium text-[#FBF7F0] hover:border-[#ECB914]/45 hover:bg-[#ECB914]/15 hover:text-[#F6D579]"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Inspect
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
