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
    <div className="flex min-h-dvh w-full max-w-full flex-col overflow-x-clip bg-slate-50">
      <header className="sticky top-0 z-[500] flex w-full items-center justify-between gap-2 border-b border-slate-200/80 bg-white/95 px-3 py-2.5 shadow-sm backdrop-blur sm:px-4 sm:py-3 print:hidden">
        <div className="flex items-center gap-2">
          <img src="/drainwatch-mark.svg" alt="" className="h-9 w-9 shrink-0" />
          <div>
            <h1 className="text-sm font-bold leading-tight text-slate-900">DrainWatch AI</h1>
            <p className="hidden text-[11px] text-slate-500 sm:block">Heuristic flood-risk prioritisation</p>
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

      <main className="w-full min-w-0 flex-1 pb-[calc(5.5rem+env(safe-area-inset-bottom))] print:pb-4">{children}</main>

      <nav
        aria-label="Primary navigation"
        className="fixed inset-x-0 bottom-0 z-[500] grid w-full grid-cols-5 border-t border-slate-200 bg-white/95 px-1 pt-1.5 shadow-[0_-8px_24px_rgba(15,23,42,0.08)] backdrop-blur print:hidden"
      >
        {NAV_ITEMS.map(({ key, label, icon: Icon }) => {
          const active = activePage === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => onNavigate(key)}
              aria-current={active ? "page" : undefined}
              className={`flex min-h-11 min-w-[56px] flex-col items-center justify-center gap-1 rounded-xl px-2 py-1.5 text-[11px] font-semibold transition-colors ${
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
