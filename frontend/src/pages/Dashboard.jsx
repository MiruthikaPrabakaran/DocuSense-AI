import { Link } from "react-router-dom";
import {
  Activity,
  ArrowUpRight,
  CalendarClock,
  CreditCard,
  FileText,
  FolderLock,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import { CATEGORIES } from "../data/mockData";
import { CategoryBadge, getCategoryMeta, StatusBadge } from "../components/Badges";
import GlassCard from "../components/GlassCard";

export default function Dashboard({ documents, activity, onPreviewDoc }) {
  const totalDocs = documents.length;
  const kycCount = documents.filter((d) => d.category === "Identity & KYC").length;
  const financeCount = documents.filter((d) => d.category === "Banking & Finance").length;
  const expiringDocs = documents.filter(
    (d) => d.status === "Expiring Soon" || d.status === "Expired"
  );

  const recentDocs = [...documents]
    .sort((a, b) => b.uploadDate.localeCompare(a.uploadDate))
    .slice(0, 5);

  const categoryBreakdown = CATEGORIES.map((cat) => {
    const count = documents.filter((d) => d.category === cat).length;
    const pct = totalDocs > 0 ? Math.round((count / totalDocs) * 100) : 0;
    return { category: cat, count, pct, ...getCategoryMeta(cat) };
  });

  const statCards = [
    {
      label: "Total Documents",
      value: totalDocs,
      sub: "Documents in your vault",
      icon: FolderLock,
      tone: "text-indigo-300 bg-indigo-500/15 border-indigo-400/25",
    },
    {
      label: "Identity & KYC",
      value: kycCount,
      sub: "Masked IDs & forms",
      icon: ShieldCheck,
      tone: "text-violet-300 bg-violet-500/15 border-violet-400/25",
    },
    {
      label: "Banking & Finance",
      value: financeCount,
      sub: "Statements & deposits",
      icon: CreditCard,
      tone: "text-sky-300 bg-sky-500/15 border-sky-400/25",
    },
    {
      label: "Expiring / Attention",
      value: expiringDocs.length,
      sub: "Expiring soon or expired",
      icon: CalendarClock,
      tone: "text-amber-300 bg-amber-500/15 border-amber-400/25",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <GlassCard className="p-6 sm:p-7">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-1.5 max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/30 bg-indigo-500/10 px-3 py-0.5 text-xs font-medium text-indigo-200">
              Personal Intelligence Vault
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Welcome back to DocuSense AI
            </h1>
            <p className="text-sm leading-relaxed text-slate-300">
              Organize your important documents, track expiry dates, and ask questions across your
              personal document vault with AI-powered, source-grounded answers.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link
              to="/upload"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-sky-500 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:brightness-110"
            >
              <UploadCloud className="h-4 w-4" />
              Quick Upload
            </Link>
            <Link
              to="/vault"
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-4 py-2.5 text-sm font-medium text-slate-100 transition hover:bg-white/10"
            >
              Open Vault
              <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </GlassCard>

      {/* Statistics Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map(({ label, value, sub, icon: Icon, tone }) => (
          <GlassCard key={label} hover className="p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-medium text-slate-400">{label}</p>
                <p className="mt-2 text-3xl font-bold text-white">{value}</p>
                <p className="mt-1 text-xs text-slate-400">{sub}</p>
              </div>
              <div className={`flex h-11 w-11 items-center justify-center rounded-xl border ${tone}`}>
                <Icon className="h-5 w-5" />
              </div>
            </div>
          </GlassCard>
        ))}
      </section>

      {/* Main Grid: Category Distribution + Expiring Soon */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <GlassCard className="p-6 lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Documents by Category</h2>
              <p className="text-xs text-slate-400">Distribution across five vault classes</p>
            </div>
            <Link to="/vault" className="text-xs font-medium text-indigo-300 hover:text-indigo-200">
              Filter Vault →
            </Link>
          </div>
          <div className="space-y-3.5 pt-1">
            {categoryBreakdown.map(({ category, count, pct, bar }) => (
              <div key={category} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-200">{category}</span>
                  <span className="text-slate-400">
                    {count} doc(s) • {pct}%
                  </span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-white/10">
                  <div
                    className={`h-full rounded-full ${bar} transition-all duration-300`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="p-6 lg:col-span-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Expiring Soon &amp; Expired</h2>
              <p className="text-xs text-slate-400">Date-based renewal alerts</p>
            </div>
            <Link to="/expiry" className="text-xs font-medium text-amber-300 hover:text-amber-200">
              View Tracker →
            </Link>
          </div>
          {expiringDocs.length === 0 ? (
            <p className="rounded-xl border border-white/10 bg-white/5 p-4 text-xs text-slate-400">
              All tracked documents are currently valid.
            </p>
          ) : (
            <div className="space-y-2.5">
              {expiringDocs.map((doc) => (
                <button
                  key={doc.id}
                  type="button"
                  onClick={() => onPreviewDoc(doc)}
                  className="w-full rounded-xl border border-white/10 bg-slate-950/45 p-3.5 text-left transition hover:border-amber-400/35 hover:bg-white/[0.06]"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-sm font-medium text-white">{doc.title}</span>
                    <StatusBadge status={doc.status} />
                  </div>
                  <div className="mt-1.5 flex items-center justify-between text-xs text-slate-400">
                    <span>{doc.category}</span>
                    <span>Expiry: {doc.expiryDate}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </GlassCard>
      </section>

      {/* Bottom Grid: Recently Added + Recent Activity */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <GlassCard className="p-6 lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Recently Added Documents</h2>
              <p className="text-xs text-slate-400">Click any row to inspect smart card preview</p>
            </div>
          </div>
          {recentDocs.length === 0 ? (
            <div className="rounded-xl border border-white/10 bg-slate-950/45 p-6 text-center text-sm text-slate-400">
              No documents in your vault yet. Upload your first document to get started.
            </div>
          ) : (
            <div className="divide-y divide-white/10">
              {recentDocs.map((doc) => (
                <button
                  key={doc.id}
                  type="button"
                  onClick={() => onPreviewDoc(doc)}
                  className="flex w-full flex-col gap-2 py-3 text-left transition hover:bg-white/[0.03] px-2 rounded-lg sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-indigo-300">
                      <FileText className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-white">{doc.title}</p>
                      <p className="truncate text-xs text-slate-400">
                        {doc.filename} • Uploaded {doc.uploadDate}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <CategoryBadge category={doc.category} />
                    <StatusBadge status={doc.status} />
                  </div>
                </button>
              ))}
            </div>
          )}
        </GlassCard>

        <GlassCard className="p-6 lg:col-span-5 space-y-4">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-sky-300" />
            <div>
              <h2 className="text-base font-semibold text-white">Recent Activity</h2>
              <p className="text-xs text-slate-400">Audit trail &amp; user confirmations</p>
            </div>
          </div>
          {activity.length === 0 ? (
            <div className="rounded-xl border border-white/10 bg-slate-950/45 p-6 text-center text-sm text-slate-400">
              No recent activity yet.
            </div>
          ) : (
            <ol className="space-y-3">
              {activity.map((item) => (
                <li
                  key={item.id}
                  className="rounded-xl border border-white/10 bg-slate-950/45 p-3.5 space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-indigo-200">{item.action}</span>
                    <span className="text-[11px] text-slate-400">{item.timestamp}</span>
                  </div>
                  <p className="text-sm font-medium text-white">{item.documentTitle}</p>
                  <p className="text-xs text-slate-400">{item.detail}</p>
                </li>
              ))}
            </ol>
          )}
        </GlassCard>
      </section>
    </div>
  );
}
