import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  AlertCircle,
  CalendarClock,
  ChevronLeft,
  ChevronRight,
  FolderLock,
  LayoutDashboard,
  Loader2,
  LogIn,
  LogOut,
  Menu,
  MessageSquareText,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/vault", label: "Document Vault", icon: FolderLock },
  { to: "/upload", label: "Upload Documents", icon: UploadCloud },
  { to: "/ask", label: "Ask My Documents", icon: MessageSquareText },
  { to: "/expiry", label: "Expiry Tracker", icon: CalendarClock },
];

export default function AppLayout({
  documentCount,
  backendConnected,
  loadingBackend,
  backendError,
  healthInfo,
  currentUser,
  onOpenAuth,
  onLogout,
  onRetryBackend,
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const renderLinks = (isCollapsed = false, onNavigate) => (
    <nav className="space-y-1.5" aria-label="Primary Navigation">
      {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          title={isCollapsed ? label : undefined}
          className={({ isActive }) =>
            `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all ${
              isActive
                ? "bg-indigo-500/20 text-white border border-indigo-400/35 shadow-[0_0_24px_-8px_rgba(99,102,241,0.65)]"
                : "text-slate-300 border border-transparent hover:bg-white/[0.06] hover:text-white"
            }`
          }
        >
          <Icon className="h-4.5 w-4.5 shrink-0 text-indigo-300 group-hover:text-indigo-200" />
          {!isCollapsed ? <span className="truncate">{label}</span> : null}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Desktop Persistent Sidebar */}
      <aside
        className={`hidden lg:flex lg:flex-col lg:justify-between border-r border-white/10 bg-slate-950/65 backdrop-blur-2xl transition-all duration-200 ${
          collapsed ? "w-20 p-3" : "w-68 p-5"
        }`}
      >
        <div className="space-y-7">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-sky-500 text-white shadow-lg shadow-indigo-500/25">
                <ShieldCheck className="h-5 w-5" />
              </div>
              {!collapsed ? (
                <div className="min-w-0">
                  <p className="text-sm font-bold tracking-tight text-white">DocuSense AI</p>
                  <p className="text-[11px] text-slate-400">Personal Document Vault</p>
                </div>
              ) : null}
            </div>
            <button
              type="button"
              onClick={() => setCollapsed((v) => !v)}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="rounded-lg border border-white/10 bg-white/5 p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
            >
              {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            </button>
          </div>

          {renderLinks(collapsed)}
        </div>

        <div className="space-y-3">
          {!collapsed ? (
            <div
              className={`rounded-2xl border p-3.5 text-xs space-y-2 ${
                backendConnected
                  ? "border-emerald-400/25 bg-emerald-500/10"
                  : "border-indigo-400/20 bg-indigo-500/10"
              }`}
            >
              <div className="flex items-center justify-between gap-1.5 font-semibold text-white">
                <span className="inline-flex items-center gap-1.5">
                  <Sparkles className="h-3.5 w-3.5 text-indigo-300" />
                  {backendConnected ? "FastAPI Connected" : "Backend Offline"}
                </span>
                <button
                  type="button"
                  onClick={onRetryBackend}
                  title="Refresh backend status"
                  className="rounded-md p-1 text-slate-300 hover:bg-white/10 hover:text-white"
                >
                  <RefreshCw className={`h-3 w-3 ${loadingBackend ? "animate-spin" : ""}`} />
                </button>
              </div>
              <p className="leading-relaxed text-slate-300/90">
                {backendConnected
                  ? `${documentCount} vault record(s) • DB: ${healthInfo?.database_dialect}`
                  : "Start the backend server to view your vault."}
              </p>
              {backendConnected ? (
                currentUser ? (
                  <div className="flex items-center justify-between border-t border-white/10 pt-2">
                    <div className="min-w-0">
                      <p className="truncate font-medium text-white">{currentUser.full_name}</p>
                      <p className="truncate text-[11px] text-slate-400">{currentUser.email}</p>
                    </div>
                    <button
                      type="button"
                      onClick={onLogout}
                      title="Sign out"
                      className="rounded-lg border border-white/10 bg-white/5 p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
                    >
                      <LogOut className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={onOpenAuth}
                    className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-indigo-500 px-3 py-1.5 font-semibold text-white hover:bg-indigo-400"
                  >
                    <LogIn className="h-3.5 w-3.5" />
                    Sign In / Register
                  </button>
                )
              ) : null}
            </div>
          ) : null}
          {!collapsed ? (
            <p className="px-1 text-[11px] leading-snug text-slate-500">
              Independent app • Not DigiLocker or government verified.
            </p>
          ) : null}
        </div>
      </aside>

      {/* Mobile Header + Drawer */}
      <header className="flex items-center justify-between border-b border-white/10 bg-slate-950/75 px-4 py-3 backdrop-blur-xl lg:hidden">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-sky-500 text-white">
            <ShieldCheck className="h-4 w-4" />
          </div>
          <span className="text-sm font-bold text-white">DocuSense AI</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-label="Open navigation menu"
          className="rounded-xl border border-white/10 bg-white/5 p-2 text-slate-200"
        >
          <Menu className="h-5 w-5" />
        </button>
      </header>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/75 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-72 flex-col justify-between border-r border-white/10 bg-slate-950 p-5">
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-sky-500 text-white">
                    <ShieldCheck className="h-4 w-4" />
                  </div>
                  <span className="text-sm font-bold text-white">DocuSense AI</span>
                </div>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Close navigation menu"
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              {renderLinks(false, () => setMobileOpen(false))}
            </div>
            {backendConnected && !currentUser ? (
              <button
                type="button"
                onClick={() => {
                  setMobileOpen(false);
                  onOpenAuth();
                }}
                className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-indigo-500 px-3 py-2 text-xs font-semibold text-white"
              >
                <LogIn className="h-3.5 w-3.5" />
                Sign In / Register
              </button>
            ) : (
              <p className="text-[11px] text-slate-500">
                {backendConnected ? "FastAPI Connected" : "Backend Offline"} • Not DigiLocker
                verified.
              </p>
            )}
          </aside>
        </div>
      ) : null}

      {/* Main Content */}
      <main className="flex-1 px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
        <div className="mx-auto max-w-7xl space-y-6">
          {loadingBackend ? (
            <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-xs text-slate-300">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-300" />
              <span>Connecting to DocuSense AI backend...</span>
            </div>
          ) : !backendConnected && backendError ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-400/25 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-100">
              <span className="inline-flex items-center gap-2">
                <AlertCircle className="h-4 w-4 text-amber-300 shrink-0" />
                Backend unreachable ({backendError}). Start the FastAPI server to access your vault.
              </span>
              <button
                type="button"
                onClick={onRetryBackend}
                className="rounded-lg border border-amber-400/35 bg-amber-500/20 px-3 py-1 font-medium text-amber-100 hover:bg-amber-500/30"
              >
                Retry Connection
              </button>
            </div>
          ) : backendConnected && !currentUser ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-400/25 bg-indigo-500/10 px-4 py-2.5 text-xs text-indigo-100">
              <span>
                FastAPI backend is online. Sign in or create an account to upload, store, and
                query your own documents.
              </span>
              <button
                type="button"
                onClick={onOpenAuth}
                className="rounded-lg bg-indigo-500 px-3 py-1 font-semibold text-white hover:bg-indigo-400"
              >
                Sign In / Register
              </button>
            </div>
          ) : null}

          <Outlet />
        </div>
      </main>
    </div>
  );
}
