import { useState, type FormEvent } from "react";
import { runOptimise } from "../api/client";
import type { OptimiseResponse } from "../api/types";

export function PlanPage() {
  const [crews, setCrews] = useState(3);
  const [hours, setHours] = useState(8);
  const [plan, setPlan] = useState<OptimiseResponse | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleOptimise(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await runOptimise(crews, hours);
      setPlan(res.data);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-md space-y-4 p-4">
      <h2 className="text-base font-bold text-slate-900">Crew Cleanup Planner</h2>

      <form onSubmit={handleOptimise} className="space-y-3 rounded-xl border bg-white p-4 shadow-sm">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Crews</label>
            <input
              type="number"
              min={1}
              max={20}
              value={crews}
              onChange={(e) => setCrews(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Hours</label>
            <input
              type="number"
              min={1}
              max={24}
              value={hours}
              onChange={(e) => setHours(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white"
        >
          {loading ? "Optimising..." : "Generate Cleanup Plan"}
        </button>
      </form>

      {plan && (
        <div className="space-y-3">
          <div className="rounded-xl border border-teal-200 bg-teal-50 p-3 text-xs text-teal-900">
            Estimated homes protected: <b>~{plan.homes_protected_estimate}</b> · Total risk reduced
            (est.): <b>{plan.risk_reduced}</b>
          </div>
          {plan.plan.map((c) => (
            <div key={c.crew} className="rounded-xl border bg-white p-3 shadow-sm">
              <div className="mb-2 text-sm font-bold text-slate-800">{c.crew}</div>
              {c.order.length === 0 ? (
                <p className="text-xs text-slate-500">No stops assigned.</p>
              ) : (
                <ol className="space-y-1 text-xs text-slate-700">
                  {c.order.map((s, idx) => (
                    <li key={s.drain_id} className="flex justify-between">
                      <span>
                        {idx + 1}. <b>{s.drain_id}</b>
                      </span>
                      <span>
                        ETA {s.eta_min}m · {s.duration_min}m work
                      </span>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
