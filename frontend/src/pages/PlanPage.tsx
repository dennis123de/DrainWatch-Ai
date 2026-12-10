import type { Drain } from "../api/types";
import { CrewPlanner } from "./CrewPlanner";
import { DrainPriorityPanel } from "./DrainPriorityPanel";

export function PlanPage({ drains, onDrainsChanged }: { drains: Drain[]; onDrainsChanged?: () => void }) {
  return (
    <div className="mx-auto w-full max-w-6xl space-y-5 p-3 pb-5 sm:p-5">
      <header className="px-1 pt-1">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Operations</p>
        <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Drain priorities & crew plan</h2>
        <p className="mt-1 text-sm text-slate-500">Review the risk factors, then plan and verify the cleanup run.</p>
      </header>
      <DrainPriorityPanel drains={drains} onVerified={onDrainsChanged} />
      <CrewPlanner drains={drains} onVerified={onDrainsChanged} />
    </div>
  );
}
