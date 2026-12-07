import { useEffect, useState } from "react";
import { runSimulate } from "../api/client";
import type { Drain, SimulateResponse } from "../api/types";
import { riskColor } from "../lib/riskColors";

interface SimulatorPageProps {
  drains: Drain[];
}

export function SimulatorPage({ drains }: SimulatorPageProps) {
  const [rainfallMm, setRainfallMm] = useState(45);
  const [withCleanup, setWithCleanup] = useState(true);
  const [sim, setSim] = useState<SimulateResponse | null>(null);

  useEffect(() => {
    const topIds = withCleanup ? drains.slice(0, 3).map((d) => d.id) : [];
    runSimulate(rainfallMm, topIds).then((res) => setSim(res.data));
  }, [rainfallMm, withCleanup, drains]);

  const activeZones = sim
    ? withCleanup
      ? sim.zones_after.features
      : sim.zones_before.features
    : [];

  return (
    <div className="mx-auto max-w-md space-y-4 p-4">
      <h2 className="text-base font-bold text-slate-900">What-If Rainfall Simulator</h2>

      <div className="space-y-4 rounded-xl border bg-white p-4 shadow-sm">
        <div>
          <div className="mb-1 flex justify-between text-xs font-medium text-slate-700">
            <span>24h Forecast Rainfall</span>
            <span className="font-bold">{rainfallMm} mm</span>
          </div>
          <input
            type="range"
            min={0}
            max={120}
            step={5}
            value={rainfallMm}
            onChange={(e) => setRainfallMm(Number(e.target.value))}
            className="w-full accent-teal-700"
          />
        </div>

        <label className="flex items-center justify-between text-sm font-medium text-slate-800">
          <span>Clear top 3 priority drains first</span>
          <input
            type="checkbox"
            checked={withCleanup}
            onChange={(e) => setWithCleanup(e.target.checked)}
            className="h-4 w-4 accent-teal-700"
          />
        </label>
      </div>

      {sim && (
        <div className="space-y-3">
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            Avg zone risk (heuristic est.): <b>{sim.summary.avg_risk_before}</b> →{" "}
            <b>{withCleanup ? sim.summary.avg_risk_after : sim.summary.avg_risk_before}</b> ·
            Homes protected (est.):{" "}
            <b>~{withCleanup ? sim.summary.homes_protected_estimate : 0}</b>
          </div>

          <div className="space-y-2">
            {activeZones.map((z) => (
              <div
                key={z.properties.id}
                className="flex items-center justify-between rounded-xl border bg-white p-3 shadow-sm"
              >
                <div>
                  <div className="text-sm font-semibold text-slate-800">{z.properties.name}</div>
                  <div className="text-xs text-slate-500">
                    ~{z.properties.homes_exposed} homes exposed
                  </div>
                </div>
                <span
                  className="rounded-lg px-2.5 py-1 text-xs font-bold text-white"
                  style={{ backgroundColor: riskColor(z.properties.risk) }}
                >
                  {z.properties.risk}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
