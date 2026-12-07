import type { ReactNode } from "react";
import { BarChart3, Camera, Map, Route, Sliders } from "lucide-react";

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
      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 shadow-sm">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-teal-700 text-xs font-bold text-white">
            DW
          </span>
          <div>
            <h1 className="text-sm font-bold leading-tight text-slate-900">DrainWatch AI</h1>
            <p className="text-[11px] text-slate-500">Heuristic flood-risk prioritisation</p>
          </div>
        </div>
        {usingMock && (
          <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-medium text-amber-800">
            Demo data
          </span>
        )}
      </header>

      <main className="flex-1 pb-20">{children}</main>

      <nav
        aria-label="Primary navigation"
        className="fixed bottom-0 left-0 right-0 z-20 flex justify-around border-t border-slate-200 bg-white py-2 shadow-lg"
      >
        {NAV_ITEMS.map(({ key, label, icon: Icon }) => {
          const active = activePage === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => onNavigate(key)}
              className={`flex min-w-[56px] flex-col items-center gap-0.5 rounded-lg px-2 py-1 text-xs font-medium transition ${
                active ? "text-teal-700" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              <Icon className="h-5 w-5" />
              <span>{label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
