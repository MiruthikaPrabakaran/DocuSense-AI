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
    pill: "bg-[#ECB914]/15 text-[#F6D579] border-[#ECB914]/30",
    accent: "border-l-[#ECB914]/80",
    bar: "bg-[#ECB914]",
    Icon: ShieldCheck,
  },
  "Banking & Finance": {
    pill: "bg-[#CBB8A0]/15 text-[#E7DDD0] border-[#CBB8A0]/30",
    accent: "border-l-[#CBB8A0]/80",
    bar: "bg-[#CBB8A0]",
    Icon: CreditCard,
  },
  "Land & Legal / Property": {
    pill: "bg-amber-700/20 text-amber-200 border-amber-500/30",
    accent: "border-l-amber-500/80",
    bar: "bg-amber-500",
    Icon: Landmark,
  },
  "Personal Documents": {
    pill: "bg-emerald-500/15 text-emerald-200 border-emerald-400/30",
    accent: "border-l-emerald-400/80",
    bar: "bg-emerald-400",
    Icon: User,
  },
  "Spam / Junk": {
    pill: "bg-rose-500/15 text-rose-200 border-rose-400/30",
    accent: "border-l-rose-400/80",
    bar: "bg-rose-400",
    Icon: ShieldAlert,
  },
};

const STATUS_STYLES = {
  Valid: "bg-emerald-500/15 text-emerald-300 border-emerald-400/30",
  "Expiring Soon": "bg-[#ECB914]/15 text-[#F6D579] border-[#ECB914]/35",
  Expired: "bg-rose-500/15 text-rose-300 border-rose-400/30",
  "Needs Review": "bg-orange-500/15 text-orange-300 border-orange-400/30",
  Stored: "bg-[#CBB8A0]/15 text-[#E7DDD0] border-[#CBB8A0]/25",
};

export function getCategoryMeta(category) {
  return (
    CATEGORY_STYLES[category] || {
      pill: "bg-[#CBB8A0]/15 text-[#E7DDD0] border-[#CBB8A0]/25",
      accent: "border-l-[#CBB8A0]/60",
      bar: "bg-[#CBB8A0]",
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
      <span className="inline-flex items-center gap-1 rounded-full border border-[#CBB8A0]/20 bg-[#4F3D35]/40 px-2 py-0.5 text-[11px] font-medium text-[#CBB8A0]">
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
