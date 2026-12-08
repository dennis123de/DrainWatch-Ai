import { useState, type FormEvent } from "react";
import { Clock3, Route, Users } from "lucide-react";
import { runOptimise } from "../api/client";
import type { Drain, OptimiseResponse } from "../api/types";

interface GeneratedPlan {
  data: OptimiseResponse;
  usingMock: boolean;
}

export function CrewPlanner({ drains }: { drains: Drain[] }) {
  const [crews, setCrews] = useState(3);
  const [hours, setHours] = useState(8);
  const [plan, setPlan] = useState<GeneratedPlan | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleOptimise(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const response = await runOptimise(crews, hours);
      setPlan({ data: response.data, usingMock: response.usingMock });
    } catch {
      setError("The crew plan could not be generated. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="space-y-3 border-t border-slate-200 pt-5" aria-labelledby="crew-planner-heading">
      <div className="px-1">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Dispatch</p>
        <h3 id="crew-planner-heading" className="mt-1 text-base font-bold text-slate-900">Crew cleanup planner</h3>
        <p className="mt-0.5 text-xs text-slate-500">Choose your available crews and shift length to generate a route.</p>
      </div>

      <form onSubmit={handleOptimise} className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <label className="block text-xs font-semibold text-slate-700">
          <span className="mb-1.5 flex items-center gap-1.5"><Users className="h-4 w-4 text-slate-400" aria-hidden="true" /> Available crews</span>
          <input type="number" min={1} max={20} required value={crews} onChange={(event) => setCrews(Number(event.target.value))} className="min-h-11 w-full rounded-lg border border-slate-300 px-3 text-base outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100" />
        </label>
        <label className="block text-xs font-semibold text-slate-700">
          <span className="mb-1.5 flex items-center gap-1.5"><Clock3 className="h-4 w-4 text-slate-400" aria-hidden="true" /> Shift hours</span>
          <input type="number" min={1} max={24} step={0.5} required value={hours} onChange={(event) => setHours(Number(event.target.value))} className="min-h-11 w-full rounded-lg border border-slate-300 px-3 text-base outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100" />
        </label>
        <button type="submit" disabled={loading} className="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-teal-800 px-5 text-sm font-bold text-white shadow-sm hover:bg-teal-900 disabled:cursor-wait disabled:opacity-70 sm:col-span-1">
          <Route className="h-4 w-4" aria-hidden="true" /> {loading ? "Planning route…" : "Generate plan"}
        </button>
        {error && <p role="alert" className="text-sm text-rose-700 sm:col-span-3">{error}</p>}
      </form>

      {plan && <PlanResults plan={plan} drains={drains} />}
    </section>
  );
}

function PlanResults({ plan, drains }: { plan: GeneratedPlan; drains: Drain[] }) {
  return (
    <div className="space-y-4">
      {plan.usingMock && <p role="status" className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs font-medium text-amber-900">Demo plan · optimiser API unavailable, showing sample routes.</p>}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        <div className="rounded-xl border border-teal-200 bg-teal-50 p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-teal-800">Homes protected</p><p className="mt-1 text-xl font-bold text-teal-950">~{plan.data.homes_protected_estimate}</p></div>
        <div className="rounded-xl border border-slate-200 bg-white p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Risk reduction</p><p className="mt-1 text-xl font-bold text-slate-950">{plan.data.risk_reduced.toFixed(1)}</p></div>
        <div className="col-span-2 rounded-xl border border-slate-200 bg-white p-3 sm:col-span-1"><p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Stops assigned</p><p className="mt-1 text-xl font-bold text-slate-950">{plan.data.plan.reduce((total, crew) => total + crew.order.length, 0)}</p></div>
      </div>

      <div className="space-y-2">
        {plan.data.plan.map((crew) => (
          <section key={crew.crew} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <h4 className="mb-3 text-sm font-bold text-slate-900">{crew.crew}<span className="ml-2 text-xs font-medium text-slate-500">{crew.order.length} stops</span></h4>
            {crew.order.length === 0 ? <p className="text-xs text-slate-500">No stops assigned.</p> : (
              <ol className="space-y-2">
                {crew.order.map((stop, index) => {
                  const drain = drains.find((item) => item.id === stop.drain_id);
                  return <li key={`${crew.crew}-${stop.drain_id}`} className="flex items-start gap-2.5 text-xs">
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-teal-800 text-[10px] font-bold text-white">{index + 1}</span>
                    <span className="min-w-0 flex-1"><b className="block truncate text-slate-800">{drain?.name || stop.drain_id}</b><span className="text-slate-500">ETA {stop.eta_min} min · {stop.duration_min} min work</span></span>
                  </li>;
                })}
              </ol>
            )}
          </section>
        ))}
        {plan.data.unscheduled.length > 0 && <div className="rounded-xl border border-amber-200 bg-amber-50 p-3"><h4 className="text-xs font-bold text-amber-900">Unscheduled · {plan.data.unscheduled.length}</h4><p className="mt-1 text-xs text-amber-800">{plan.data.unscheduled.map((id) => drains.find((drain) => drain.id === id)?.name || id).join(" · ")}</p></div>}
      </div>
      {Object.keys(plan.data.assumptions).length > 0 && <p className="text-[11px] leading-relaxed text-slate-500">Assumptions: {Object.entries(plan.data.assumptions).map(([key, value]) => `${key.replace(/_/g, " ")} ${value}`).join(" · ")}</p>}
    </div>
  );
}
