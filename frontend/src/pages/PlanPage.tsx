import { useState, type FormEvent } from "react";
import { runOptimise } from "../api/client";
import type { Drain, OptimiseResponse } from "../api/types";
import { DrainPriorityPanel } from "./DrainPriorityPanel";

export function PlanPage({ drains }: { drains: Drain[] }) {
  const [crews, setCrews] = useState(3);
  const [hours, setHours] = useState(8);
  const [plan, setPlan] = useState<OptimiseResponse | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleOptimise(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    try {
      const response = await runOptimise(crews, hours);
      setPlan(response.data);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-6xl space-y-5 p-3 pb-5 sm:p-5">
      <header className="px-1 pt-1">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Operations</p>
        <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Drain priorities & crew plan</h2>
        <p className="mt-1 text-sm text-slate-500">Review the risk factors, then plan the next cleanup run.</p>
      </header>

      <DrainPriorityPanel drains={drains} />

      <section className="space-y-3 border-t border-slate-200 pt-5" aria-labelledby="crew-planner-heading">
        <div className="px-1">
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Dispatch</p>
          <h3 id="crew-planner-heading" className="mt-1 text-base font-bold text-slate-900">Crew cleanup planner</h3>
          <p className="mt-0.5 text-xs text-slate-500">Choose your available crews and shift length to generate a route.</p>
        </div>

        <form onSubmit={handleOptimise} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs font-medium text-slate-700">Crews
              <input type="number" min={1} max={20} value={crews} onChange={(event) => setCrews(Number(event.target.value))} className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block text-xs font-medium text-slate-700">Hours
              <input type="number" min={1} max={24} value={hours} onChange={(event) => setHours(Number(event.target.value))} className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
          </div>
          <button type="submit" disabled={loading} className="w-full rounded-xl bg-teal-800 px-4 py-3 text-sm font-bold text-white disabled:opacity-60">{loading ? "Optimising…" : "Generate cleanup plan"}</button>
        </form>

        {plan && (
          <div className="space-y-3">
            <div className="rounded-xl border border-teal-200 bg-teal-50 p-3 text-xs text-teal-900">
              Estimated homes protected: <b>~{plan.homes_protected_estimate}</b> · Total risk reduced (estimate): <b>{plan.risk_reduced}</b>
            </div>
            {plan.plan.map((crew) => (
              <div key={crew.crew} className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
                <div className="mb-2 text-sm font-bold text-slate-800">{crew.crew}</div>
                {crew.order.length === 0 ? <p className="text-xs text-slate-500">No stops assigned.</p> : (
                  <ol className="space-y-1 text-xs text-slate-700">
                    {crew.order.map((stop, index) => <li key={stop.drain_id} className="flex justify-between gap-3"><span>{index + 1}. <b>{drains.find((drain) => drain.id === stop.drain_id)?.name || stop.drain_id}</b></span><span className="shrink-0">ETA {stop.eta_min}m · {stop.duration_min}m work</span></li>)}
                  </ol>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
