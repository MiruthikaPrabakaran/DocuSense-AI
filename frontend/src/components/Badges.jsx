import {
  AlertTriangle,
  BadgeCheck,
  CreditCard,
  FileText,
  Landmark,
  ShieldCheck,
  ShieldAlert,
  User,
} from "lucide-react";

const CATEGORY_STYLES = {
  "Identity & KYC": {
    pill: "bg-indigo-500/15 text-indigo-200 border-indigo-400/25",
    accent: "border-l-indigo-400/80",
    bar: "bg-indigo-400",
    Icon: ShieldCheck,
  },
  "Banking & Finance": {
    pill: "bg-sky-500/15 text-sky-200 border-sky-400/25",
    accent: "border-l-sky-400/80",
    bar: "bg-sky-400",
    Icon: CreditCard,
  },
  "Land & Legal / Property": {
    pill: "bg-violet-500/15 text-violet-200 border-violet-400/25",
    accent: "border-l-violet-400/80",
    bar: "bg-violet-400",
    Icon: Landmark,
  },
  "Personal Documents": {
    pill: "bg-teal-500/15 text-teal-200 border-teal-400/25",
    accent: "border-l-teal-400/80",
    bar: "bg-teal-400",
    Icon: User,
  },
  "Spam / Junk": {
    pill: "bg-rose-500/15 text-rose-200 border-rose-400/25",
    accent: "border-l-rose-400/80",
    bar: "bg-rose-400",
    Icon: ShieldAlert,
  },
};

const STATUS_STYLES = {
  Valid: "bg-emerald-500/15 text-emerald-300 border-emerald-400/25",
  "Expiring Soon": "bg-amber-500/15 text-amber-300 border-amber-400/25",
  Expired: "bg-rose-500/15 text-rose-300 border-rose-400/25",
  "Needs Review": "bg-orange-500/15 text-orange-300 border-orange-400/25",
  Stored: "bg-slate-400/15 text-slate-200 border-slate-400/25",
};

export function getCategoryMeta(category) {
  return (
    CATEGORY_STYLES[category] || {
      pill: "bg-slate-500/15 text-slate-200 border-slate-400/25",
      accent: "border-l-slate-400/60",
      bar: "bg-slate-400",
      Icon: FileText,
    }
  );
}

export function CategoryBadge({ category }) {
  const { pill, Icon } = getCategoryMeta(category);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${pill}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span>{category}</span>
    </span>
  );
}

export function StatusBadge({ status }) {
  const style = STATUS_STYLES[status] || STATUS_STYLES.Stored;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${style}`}
    >
      {status === "Expiring Soon" || status === "Expired" ? (
        <AlertTriangle className="h-3 w-3 shrink-0" />
      ) : null}
      <span>{status}</span>
    </span>
  );
}

export function ConfirmedBadge({ confirmed }) {
  if (!confirmed) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/5 px-2 py-0.5 text-[11px] font-medium text-slate-300">
        Draft Preview
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-emerald-400/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-200">
      <BadgeCheck className="h-3 w-3 text-emerald-300" />
      Confirmed by You
    </span>
  );
}
