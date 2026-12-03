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
                ? "bg-[#ECB914]/15 text-[#F6D579] border border-[#ECB914]/35 shadow-[0_0_24px_-10px_rgba(236,185,20,0.45)]"
                : "text-[#CBB8A0] border border-transparent hover:bg-[#4F3D35]/40 hover:text-[#FBF7F0]"
            }`
          }
        >
          {({ isActive }) => (
            <>
              <Icon
                className={`h-4.5 w-4.5 shrink-0 ${
                  isActive
                    ? "text-[#ECB914]"
                    : "text-[#CBB8A0]/80 group-hover:text-[#F6D579]"
                }`}
              />
              {!isCollapsed ? <span className="truncate">{label}</span> : null}
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Desktop Persistent Sidebar */}
      <aside
        className={`hidden lg:flex lg:flex-col lg:justify-between border-r border-[#CBB8A0]/15 bg-[#1B130E]/75 backdrop-blur-2xl transition-all duration-200 ${
          collapsed ? "w-20 p-3" : "w-68 p-5"
        }`}
      >
        <div className="space-y-7">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#ECB914] to-[#9D8108] text-[#1D1511] shadow-lg shadow-[#ECB914]/20">
                <ShieldCheck className="h-5 w-5" />
              </div>
              {!collapsed ? (
                <div className="min-w-0">
                  <p className="text-sm font-bold tracking-tight text-[#FBF7F0]">DocuSense AI</p>
                  <p className="text-[11px] text-[#CBB8A0]/80">Personal Document Vault</p>
                </div>
              ) : null}
            </div>
            <button
              type="button"
              onClick={() => setCollapsed((v) => !v)}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="rounded-lg border border-[#CBB8A0]/15 bg-[#4F3D35]/35 p-1.5 text-[#CBB8A0] hover:bg-[#4F3D35]/55 hover:text-[#F6D579]"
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
                  : "border-[#9D8108]/35 bg-[#4F3D35]/35"
              }`}
            >
              <div className="flex items-center justify-between gap-1.5 font-semibold text-[#FBF7F0]">
                <span className="inline-flex items-center gap-1.5">
                  <Sparkles className="h-3.5 w-3.5 text-[#ECB914]" />
                  {backendConnected ? "FastAPI Connected" : "Backend Offline"}
                </span>
                <button
                  type="button"
                  onClick={onRetryBackend}
                  title="Refresh backend status"
                  className="rounded-md p-1 text-[#CBB8A0] hover:bg-[#4F3D35]/50 hover:text-[#F6D579]"
                >
                  <RefreshCw className={`h-3 w-3 ${loadingBackend ? "animate-spin" : ""}`} />
                </button>
              </div>
              <p className="leading-relaxed text-[#E7DDD0]/90">
                {backendConnected
                  ? `${documentCount} vault record(s) • DB: ${healthInfo?.database_dialect}`
                  : "Start the backend server to view your vault."}
              </p>
              {backendConnected ? (
                currentUser ? (
                  <div className="flex items-center justify-between border-t border-[#CBB8A0]/15 pt-2">
                    <div className="min-w-0">
                      <p className="truncate font-medium text-[#FBF7F0]">{currentUser.full_name}</p>
                      <p className="truncate text-[11px] text-[#CBB8A0]/80">{currentUser.email}</p>
                    </div>
                    <button
                      type="button"
                      onClick={onLogout}
                      title="Sign out"
                      className="rounded-lg border border-[#CBB8A0]/15 bg-[#4F3D35]/40 p-1.5 text-[#CBB8A0] hover:bg-[#4F3D35]/60 hover:text-[#F6D579]"
                    >
                      <LogOut className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={onOpenAuth}
                    className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#ECB914] px-3 py-1.5 font-semibold text-[#1D1511] hover:bg-[#F6D579]"
                  >
                    <LogIn className="h-3.5 w-3.5" />
                    Sign In / Register
                  </button>
                )
              ) : null}
            </div>
          ) : null}
          {!collapsed ? (
            <p className="px-1 text-[11px] leading-snug text-[#CBB8A0]/65">
              Independent app • Not DigiLocker or government verified.
            </p>
          ) : null}
        </div>
      </aside>

      {/* Mobile Header + Drawer */}
      <header className="flex items-center justify-between border-b border-[#CBB8A0]/15 bg-[#1B130E]/85 px-4 py-3 backdrop-blur-xl lg:hidden">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-[#ECB914] to-[#9D8108] text-[#1D1511]">
            <ShieldCheck className="h-4 w-4" />
          </div>
          <span className="text-sm font-bold text-[#FBF7F0]">DocuSense AI</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-label="Open navigation menu"
          className="rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/40 p-2 text-[#E7DDD0]"
        >
          <Menu className="h-5 w-5" />
        </button>
      </header>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#120C08]/80 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-72 flex-col justify-between border-r border-[#CBB8A0]/15 bg-[#1D1511] p-5">
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-[#ECB914] to-[#9D8108] text-[#1D1511]">
                    <ShieldCheck className="h-4 w-4" />
                  </div>
                  <span className="text-sm font-bold text-[#FBF7F0]">DocuSense AI</span>
                </div>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Close navigation menu"
                  className="rounded-lg p-1.5 text-[#CBB8A0] hover:bg-[#4F3D35]/50 hover:text-[#FBF7F0]"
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
                className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#ECB914] px-3 py-2 text-xs font-semibold text-[#1D1511] hover:bg-[#F6D579]"
              >
                <LogIn className="h-3.5 w-3.5" />
                Sign In / Register
              </button>
            ) : (
              <p className="text-[11px] text-[#CBB8A0]/70">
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
            <div className="flex items-center gap-2 rounded-xl border border-[#CBB8A0]/15 bg-[#4F3D35]/30 px-4 py-2.5 text-xs text-[#E7DDD0]">
              <Loader2 className="h-4 w-4 animate-spin text-[#ECB914]" />
              <span>Connecting to DocuSense AI backend...</span>
            </div>
          ) : !backendConnected && backendError ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#ECB914]/30 bg-[#ECB914]/10 px-4 py-2.5 text-xs text-[#F6D579]">
              <span className="inline-flex items-center gap-2">
                <AlertCircle className="h-4 w-4 text-[#ECB914] shrink-0" />
                Backend unreachable ({backendError}). Start the FastAPI server to access your vault.
              </span>
              <button
                type="button"
                onClick={onRetryBackend}
                className="rounded-lg border border-[#ECB914]/35 bg-[#ECB914]/15 px-3 py-1 font-medium text-[#F6D579] hover:bg-[#ECB914]/25"
              >
                Retry Connection
              </button>
            </div>
          ) : backendConnected && !currentUser ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#9D8108]/40 bg-[#4F3D35]/40 px-4 py-2.5 text-xs text-[#F6D579]">
              <span>
                FastAPI backend is online. Sign in or create an account to upload, store, and
                query your own documents.
              </span>
              <button
                type="button"
                onClick={onOpenAuth}
                className="rounded-lg bg-[#ECB914] px-3 py-1 font-semibold text-[#1D1511] hover:bg-[#F6D579]"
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
