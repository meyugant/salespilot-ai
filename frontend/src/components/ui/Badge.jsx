const VARIANTS = {
  HIGH: "bg-red-50 text-red-700 border-red-200",
  MEDIUM: "bg-amber-50 text-amber-700 border-amber-200",
  LOW: "bg-slate-100 text-slate-600 border-slate-200",
  NEW: "bg-blue-50 text-blue-700 border-blue-200",
  ANALYZED: "bg-violet-50 text-violet-700 border-violet-200",
  CONTACTED: "bg-cyan-50 text-cyan-700 border-cyan-200",
  WON: "bg-emerald-50 text-emerald-700 border-emerald-200",
  LOST: "bg-slate-100 text-slate-500 border-slate-200",
  default: "bg-slate-100 text-slate-600 border-slate-200",
};

export default function Badge({ children, variant }) {
  const classes = VARIANTS[variant] ?? VARIANTS.default;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${classes}`}
    >
      {children}
    </span>
  );
}
