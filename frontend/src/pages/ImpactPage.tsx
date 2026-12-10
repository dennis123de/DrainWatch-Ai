import { useEffect, useState } from "react";
import { Info } from "lucide-react";
import { getImpact } from "../api/client";
import type { ImpactResponse } from "../api/types";

export function ImpactPage() {
  const [impact, setImpact] = useState<ImpactResponse | null>(null);
  const [usingMock, setUsingMock] = useState(false);

  useEffect(() => {
    let active = true;
    getImpact().then((response) => {
      if (!active) return;
      setImpact(response.data);
      setUsingMock(response.usingMock);
    });
    return () => { active = false; };
  }, []);

  if (!impact) {
    return <div role="status" className="p-4 text-sm text-slate-500">Loading impact estimates…</div>;
  }

  const assumptions = Object.entries(impact.assumptions)
    .filter(([key]) => key !== "note")
    .map(([key, value]) => `${key.replace(/_/g, " ")}: ${String(value)}`)
    .join(" · ");
  const tooltipText = `${String(impact.assumptions.note ?? "Heuristic estimates only.")} ${assumptions}`.trim();

  return (
    <div className="mx-auto w-full max-w-5xl space-y-5 p-3 pb-5 sm:p-5">
      <header className="flex flex-wrap items-start justify-between gap-2 px-1 pt-1">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Community outcomes</p>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Impact summary</h2>
          <p className="mt-1 text-sm text-slate-500">Estimated results from recorded drain cleanups.</p>
        </div>
        <span className="shrink-0 rounded-full bg-amber-50 px-2.5 py-1.5 text-[10px] font-semibold text-amber-800 ring-1 ring-amber-200">Heuristic estimates</span>
      </header>

      {usingMock && <p role="status" className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-900">Demo impact data · live impact endpoint unavailable.</p>}

      <section aria-label="Estimated impact metrics" className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <ImpactTile label="Drains cleared" value={String(impact.drains_cleared)} assumptions={tooltipText} />
        <ImpactTile label="Homes protected" value={`~${impact.homes_protected_estimate}`} assumptions={tooltipText} />
        <ImpactTile label="Waste removed" value={`~${impact.waste_removed_kg_estimate} kg`} assumptions={tooltipText} />
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
        <div className="flex items-start gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-teal-50 text-teal-800"><Info className="h-5 w-5" aria-hidden="true" /></span>
          <div>
            <h3 className="text-sm font-bold text-slate-900">How these estimates are calculated</h3>
            <p className="mt-1 text-sm leading-relaxed text-slate-600">{String(impact.assumptions.note ?? "All figures use heuristic assumptions and should be treated as estimates.")}</p>
            {impact.assumptions.drain_volume_assumption_kg !== undefined && <p className="mt-2 text-xs text-slate-500">Waste estimate assumes {String(impact.assumptions.drain_volume_assumption_kg)} kg per fully blocked drain.</p>}
            <p className="mt-2 text-xs font-medium text-slate-500">These figures are not measured totals or hydraulic modelling.</p>
          </div>
        </div>
      </section>
    </div>
  );
}

function ImpactTile({ label, value, assumptions }: { label: string; value: string; assumptions: string }) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-semibold text-slate-500">{label} <span className="text-[10px] uppercase tracking-wide text-slate-600">· estimate</span></p>
        <details className="group relative shrink-0">
          <summary title="Show assumptions" aria-label={`Show assumptions for ${label}`} className="flex h-11 w-11 cursor-pointer list-none items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-600 [&::-webkit-details-marker]:hidden">
            <Info className="h-4 w-4" aria-hidden="true" />
          </summary>
          <p className="absolute right-0 top-full z-30 mt-2 w-56 max-w-[calc(100vw-2.5rem)] rounded-xl border border-slate-200 bg-white p-3 text-xs leading-relaxed text-slate-700 shadow-xl">{assumptions}</p>
        </details>
      </div>
      <p className="mt-3 text-3xl font-bold tracking-tight text-slate-950">{value}</p>
    </article>
  );
}
