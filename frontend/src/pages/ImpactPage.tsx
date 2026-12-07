import { useEffect, useState } from "react";
import { getImpact } from "../api/client";
import type { ImpactResponse } from "../api/types";

export function ImpactPage() {
  const [impact, setImpact] = useState<ImpactResponse | null>(null);

  useEffect(() => {
    getImpact().then((res) => setImpact(res.data));
  }, []);

  if (!impact) {
    return <div className="p-4 text-sm text-slate-500">Loading impact estimates...</div>;
  }

  return (
    <div className="mx-auto max-w-md space-y-4 p-4">
      <div>
        <h2 className="text-base font-bold text-slate-900">Impact Summary</h2>
        <p className="text-xs text-slate-500">
          All impact figures are heuristic estimates, not hydraulic modelling or weighed waste.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-xl border bg-white p-4 shadow-sm">
          <div className="text-xs text-slate-500">Drains Cleared</div>
          <div className="mt-1 text-2xl font-bold text-teal-700">{impact.drains_cleared}</div>
        </div>
        <div className="rounded-xl border bg-white p-4 shadow-sm">
          <div className="text-xs text-slate-500">Homes Protected (Estimate)</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">
            ~{impact.homes_protected_estimate}
          </div>
        </div>
        <div className="rounded-xl border bg-white p-4 shadow-sm">
          <div className="text-xs text-slate-500">Waste Removed (Estimate)</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">
            ~{impact.waste_removed_kg_estimate} kg
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-slate-100 p-3 text-xs text-slate-600">
        <b>Assumptions:</b> {String(impact.assumptions.note ?? "Heuristic estimate")} (assumed{" "}
        {String(impact.assumptions.drain_volume_assumption_kg ?? 75)} kg per fully blocked drain).
      </div>
    </div>
  );
}
