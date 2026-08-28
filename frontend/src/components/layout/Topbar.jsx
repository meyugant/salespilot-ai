import { Menu, User } from "lucide-react";

export default function Topbar({ onMenuClick, title }) {
  return (
    <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-4 lg:px-6 sticky top-0 z-20">
      <div className="flex items-center gap-3">
        <button
          className="lg:hidden text-slate-500 hover:text-slate-700"
          onClick={onMenuClick}
          aria-label="Open menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <h1 className="text-lg font-semibold text-slate-900">{title}</h1>
      </div>

      <div className="flex items-center gap-2">
        <div className="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center">
          <User className="w-4 h-4 text-slate-500" />
        </div>
        <span className="text-sm font-medium text-slate-700 hidden sm:inline">Sales Rep</span>
      </div>
    </header>
  );
}
