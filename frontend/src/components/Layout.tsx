import type { ReactNode } from "react";
import { BarChart3, Camera, Map, Route, Sliders } from "lucide-react";
import { ReportShare } from "./ReportShare";

export type PageKey = "map" | "report" | "plan" | "simulator" | "impact";

interface LayoutProps {
  activePage: PageKey;
  onNavigate: (page: PageKey) => void;
  usingMock: boolean;
  children: ReactNode;
}

const NAV_ITEMS: { key: PageKey; label: string; icon: typeof Map }[] = [
  { key: "map", label: "Map", icon: Map },
  { key: "report", label: "Report", icon: Camera },
  { key: "plan", label: "Plan", icon: Route },
  { key: "simulator", label: "Simulate", icon: Sliders },
  { key: "impact", label: "Impact", icon: BarChart3 },
];

export function Layout({ activePage, onNavigate, usingMock, children }: LayoutProps) {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="sticky top-0 z-[500] flex items-center justify-between border-b border-slate-200/80 bg-white/95 px-4 py-3 shadow-sm backdrop-blur">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-teal-700 text-xs font-bold text-white">
            DW
          </span>
          <div>
            <h1 className="text-sm font-bold leading-tight text-slate-900">DrainWatch AI</h1>
            <p className="text-[11px] text-slate-500">Heuristic flood-risk prioritisation</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {usingMock && (
            <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-medium text-amber-800">
              Demo data
            </span>
          )}
          <ReportShare />
        </div>
      </header>

      <main className="flex-1 pb-24">{children}</main>

      <nav
        aria-label="Primary navigation"
        className="fixed bottom-0 left-0 right-0 z-[500] flex justify-around border-t border-slate-200 bg-white/95 px-1 pt-2 shadow-[0_-8px_24px_rgba(15,23,42,0.08)] backdrop-blur"
      >
        {NAV_ITEMS.map(({ key, label, icon: Icon }) => {
          const active = activePage === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => onNavigate(key)}
              aria-current={active ? "page" : undefined}
              className={`flex min-w-[56px] flex-col items-center gap-1 rounded-xl px-2 py-1.5 text-[11px] font-semibold transition-colors ${
                active ? "bg-teal-50 text-teal-800" : "text-slate-500 hover:bg-slate-50 hover:text-slate-800"
              }`}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              <span>{label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
