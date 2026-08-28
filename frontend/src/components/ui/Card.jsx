// Plain rounded-border container. Reused everywhere (KPI cards, tables,
// detail panels) so spacing/borders/shadow stay consistent across the app.
export default function Card({ children, className = "", padded = true }) {
  return (
    <div
      className={`bg-white border border-slate-200 rounded-xl shadow-sm ${
        padded ? "p-5" : ""
      } ${className}`}
    >
      {children}
    </div>
  );
}
