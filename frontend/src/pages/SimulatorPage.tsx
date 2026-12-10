import { useEffect, useState } from "react";
import { Info, SlidersHorizontal, Sparkles } from "lucide-react";
import { runSimulate } from "../api/client";
import type { Drain, SimulateResponse } from "../api/types";
import { riskColor, riskLabel } from "../lib/riskColors";

interface SimulatorPageProps {
  drains: Drain[];
}

export function SimulatorPage({ drains }: SimulatorPageProps) {
  const [rainfallMm, setRainfallMm] = useState(45);
  const [withCleanup, setWithCleanup] = useState(true);
  const [sim, setSim] = useState<SimulateResponse | null>(null);
  const [usingMock, setUsingMock] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      const topPriorityIds = drains.slice(0, 3).map((drain) => drain.id);
      runSimulate(rainfallMm, topPriorityIds).then((response) => {
        if (!active) return;
        setSim(response.data);
        setUsingMock(response.usingMock);
        setLoading(false);
      });
    }, 140);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [drains, rainfallMm]);

  const beforeZones = sim?.zones_before.features ?? [];
  const afterZones = sim?.zones_after.features ?? [];
  const visibleZones = withCleanup ? afterZones : beforeZones;
  const beforeAverage = sim?.summary.avg_risk_before ?? 0;
  const afterAverage = withCleanup ? (sim?.summary.avg_risk_after ?? 0) : beforeAverage;
  const riskChange = Math.max(0, beforeAverage - afterAverage);
  const cleanedCount = withCleanup ? (sim?.summary.cleaned_count ?? 0) : 0;
  const homesProtected = withCleanup ? (sim?.summary.homes_protected_estimate ?? 0) : 0;

  const summaryLine = withCleanup
    ? `At ${rainfallMm} mm of rain, clearing ${sim?.summary.cleaned_count ?? 3} priority drains changes average zone risk from ${beforeAverage.toFixed(1)} to ${afterAverage.toFixed(1)} and may protect about ${sim?.summary.homes_protected_estimate ?? 0} homes.`
    : `At ${rainfallMm} mm of rain with no cleanup, average zone risk stays near ${beforeAverage.toFixed(1)}; clearing the top 3 could lower it to ${sim?.summary.avg_risk_after.toFixed(1) ?? "—"}.`;

  return (
    <div className="mx-auto w-full max-w-5xl space-y-5 p-3 pb-5 sm:p-5">
      <header className="flex items-start justify-between gap-3 px-1 pt-1">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Scenario planning</p>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">What-if simulator</h2>
          <p className="mt-1 text-sm text-slate-500">Explore how rainfall and drain cleanup could change catchment risk.</p>
        </div>
        <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-1.5 text-[10px] font-semibold text-amber-800 ring-1 ring-amber-200">
          <Info className="h-3.5 w-3.5" aria-hidden="true" /> Heuristic estimates
        </span>
      </header>

      <section className="grid grid-cols-1 gap-3 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div>
            <div className="mb-2 flex items-end justify-between gap-3">
              <label htmlFor="rainfall-range" className="text-sm font-bold text-slate-900">24-hour rainfall</label>
              <span className="rounded-lg bg-teal-50 px-2.5 py-1 text-lg font-bold tabular-nums text-teal-900">{rainfallMm}<span className="ml-1 text-xs font-semibold">mm</span></span>
            </div>
            <input
              id="rainfall-range"
              type="range"
              min={0}
              max={120}
              step={5}
              value={rainfallMm}
              aria-valuetext={`${rainfallMm} millimeters of rain`}
              onChange={(event) => setRainfallMm(Number(event.target.value))}
              className="h-11 w-full cursor-pointer accent-teal-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2"
            />
            <div className="mt-1 flex justify-between text-[10px] font-medium text-slate-600"><span>0 mm · Dry</span><span>60 mm</span><span>120 mm · Heavy</span></div>
          </div>

          <div className="border-t border-slate-100 pt-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm font-bold text-slate-900">Cleanup scenario</p>
                <p className="mt-0.5 text-xs text-slate-500">Compare conditions with the top 3 drains cleared.</p>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={withCleanup}
                aria-label="Include cleanup of the three highest-risk drains"
                onClick={() => setWithCleanup((enabled) => !enabled)}
                className={`relative inline-flex h-11 w-16 shrink-0 items-center rounded-full transition-colors focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2 ${withCleanup ? "bg-teal-700" : "bg-slate-300"}`}
              >
                <span className={`inline-block h-6 w-6 transform rounded-full bg-white shadow transition-transform ${withCleanup ? "translate-x-9" : "translate-x-1"}`} />
              </button>
            </div>
            <div className="mt-3 flex items-center gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
              <SlidersHorizontal className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              {withCleanup ? "Top 3 priority drains included in cleanup" : "No drains cleared in this scenario"}
            </div>
          </div>

          <div className="rounded-xl border border-teal-100 bg-teal-50/70 p-3" aria-live="polite">
            <div className="mb-1 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wide text-teal-800"><Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> Scenario summary</div>
            <p className="text-sm leading-relaxed text-teal-950">{summaryLine}</p>
          </div>
        </div>

        <section aria-labelledby="zone-impact-heading" className="space-y-3">
          <div className="flex items-end justify-between gap-3 px-1">
            <div>
              <h3 id="zone-impact-heading" className="text-base font-bold text-slate-900">Catchment zone impact</h3>
              <p className="mt-0.5 text-xs text-slate-500">Estimated risk under this scenario</p>
            </div>
            {loading && <span role="status" className="text-xs font-medium text-slate-500">Updating…</span>}
          </div>

          {usingMock && <p role="status" className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">Demo simulation · estimates update offline.</p>}
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {visibleZones.map((zone) => {
              const before = beforeZones.find((feature) => feature.properties.id === zone.properties.id)?.properties.risk ?? zone.properties.risk;
              const after = afterZones.find((feature) => feature.properties.id === zone.properties.id)?.properties.risk ?? zone.properties.risk;
              return (
                <article key={zone.properties.id} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h4 className="truncate text-sm font-bold text-slate-900">{zone.properties.name}</h4>
                      <p className="mt-1 text-xs text-slate-500">~{zone.properties.homes_exposed} homes exposed</p>
                    </div>
                    <span className="shrink-0 rounded-lg px-2.5 py-1.5 text-sm font-bold text-white" style={{ backgroundColor: riskColor(zone.properties.risk) }}>
                      {zone.properties.risk.toFixed(1)}<span className="ml-1 text-[10px] font-semibold">{riskLabel(zone.properties.risk)}</span>
                    </span>
                  </div>
                  <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2 text-[10px] text-slate-500">
                    <span>Without cleanup <b className="text-slate-700">{before.toFixed(1)}</b></span>
                    <span>With cleanup <b className="text-slate-700">{after.toFixed(1)}</b></span>
                  </div>
                </article>
              );
            })}
            {!loading && visibleZones.length === 0 && <p className="rounded-xl border border-dashed border-slate-300 bg-white p-4 text-sm text-slate-500">No zone data available.</p>}
          </div>

          {sim && (
            <div className="grid grid-cols-2 gap-2">
              <EstimateTile label="Average risk change" value={withCleanup ? `−${riskChange.toFixed(1)}` : "No change"} detail={`Without ${beforeAverage.toFixed(1)} · With ${sim.summary.avg_risk_after.toFixed(1)}`} />
              <EstimateTile label="Homes protected" value={`~${homesProtected}`} detail={withCleanup ? `${cleanedCount} drains included` : "No cleanup selected"} />
            </div>
          )}
        </section>
      </section>

      <p className="px-1 text-[11px] leading-relaxed text-slate-500">These are heuristic estimates, not hydraulic modelling. Rainfall affects the modeled risk index; cleanup reflects an assumed reduction in blockage severity.</p>
    </div>
  );
}

function EstimateTile({ label, value, detail }: { label: string; value: string; detail: string }) {
  return <div className="min-w-0 rounded-xl border border-slate-200 bg-white p-3 shadow-sm"><p className="truncate text-[10px] font-semibold uppercase tracking-wide text-slate-500">{label} · estimate</p><p className="mt-1 text-lg font-bold text-slate-900">{value}</p><p className="mt-0.5 text-[10px] text-slate-500">{detail}</p></div>;
}
