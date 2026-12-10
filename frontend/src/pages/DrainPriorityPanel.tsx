import { useEffect, useMemo, useRef, useState } from "react";
import { Camera, CheckCircle2, ImageOff, MapPin, ShieldAlert } from "lucide-react";
import { completeCleanup, createCleanup } from "../api/client";
import type { CleanupResponse, Drain } from "../api/types";
import { riskColor, riskLabel } from "../lib/riskColors";

type SortKey = "risk" | "severity" | "homes" | "rainfall";

export function DrainPriorityPanel({ drains, onVerified }: { drains: Drain[]; onVerified?: () => void }) {
  const [sortBy, setSortBy] = useState<SortKey>("risk");
  const [selectedDrainId, setSelectedDrainId] = useState<string | null>(drains[0]?.id ?? null);
  const detailRef = useRef<HTMLDivElement | null>(null);

  const rankedDrains = useMemo(() => {
    const getValue = (drain: Drain) => {
      switch (sortBy) {
        case "severity": return drain.severity ?? 0;
        case "homes": return drain.homes_exposed;
        case "rainfall": return drain.risk_breakdown.rainfall;
        default: return drain.risk;
      }
    };
    return [...drains].sort((a, b) => getValue(b) - getValue(a));
  }, [drains, sortBy]);

  useEffect(() => {
    if (!rankedDrains.some((drain) => drain.id === selectedDrainId)) {
      setSelectedDrainId(rankedDrains[0]?.id ?? null);
    }
  }, [rankedDrains, selectedDrainId]);

  const selectedDrain = rankedDrains.find((drain) => drain.id === selectedDrainId) ?? null;

  return (
    <section className="space-y-3" aria-labelledby="ranked-drains-heading">
      <div className="flex flex-wrap items-end justify-between gap-3 px-1">
        <div>
          <h3 id="ranked-drains-heading" className="text-base font-bold text-slate-900">Ranked drains</h3>
          <p className="mt-0.5 text-xs text-slate-500">Select a location to see why it is prioritised.</p>
        </div>
        <label className="flex items-center gap-2 text-xs font-medium text-slate-600">
          Sort by
          <select value={sortBy} onChange={(event) => setSortBy(event.target.value as SortKey)} className="min-h-11 rounded-lg border border-slate-300 bg-white px-2.5 text-base text-slate-800 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100 sm:text-sm">
            <option value="risk">Risk score</option>
            <option value="severity">Severity</option>
            <option value="homes">Homes exposed</option>
            <option value="rainfall">Rain factor</option>
          </select>
        </label>
      </div>

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <div className="max-h-[270px] space-y-2 overflow-y-auto rounded-2xl border border-slate-200 bg-slate-100/70 p-2 lg:max-h-[460px]" role="list" aria-label="Ranked drains">
          {rankedDrains.length === 0 && <p className="p-4 text-sm text-slate-500">No drain locations are available.</p>}
          {rankedDrains.map((drain, index) => {
            const active = selectedDrainId === drain.id;
            return (
              <button
                key={drain.id}
                type="button"
                role="listitem"
                aria-pressed={active}
                onClick={() => {
                  setSelectedDrainId(drain.id);
                  if (window.innerWidth < 1024) {
                    window.requestAnimationFrame(() =>
                      detailRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }),
                    );
                  }
                }}
                className={`flex min-h-[68px] w-full items-center gap-2.5 rounded-xl border p-2.5 text-left transition sm:gap-3 sm:p-3 ${active ? "border-teal-300 bg-white shadow-sm ring-1 ring-teal-100" : "border-transparent bg-white/70 hover:border-slate-300 hover:bg-white"}`}
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold text-white" style={{ backgroundColor: riskColor(drain.risk) }}>{index + 1}</span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-bold text-slate-900">{drain.name || drain.id}</span>
                  <span className="mt-1 block truncate text-xs text-slate-500">{drain.id} · {drain.status} · ~{drain.homes_exposed} homes</span>
                </span>
                <span className="shrink-0 text-right">
                  <span className="block text-base font-bold text-slate-900">{drain.risk.toFixed(1)}</span>
                  <span className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">{riskLabel(drain.risk)}</span>
                </span>
              </button>
            );
          })}
        </div>

        <div ref={detailRef} className="min-w-0">
          {selectedDrain ? (
            <DrainDetail
              drain={selectedDrain}
              rank={rankedDrains.findIndex((drain) => drain.id === selectedDrain.id) + 1}
              onVerified={onVerified}
            />
          ) : (
            <div className="flex min-h-56 items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white p-5 text-center text-sm text-slate-500">Select a drain to view its risk details.</div>
          )}
        </div>
      </div>
    </section>
  );
}

function DrainDetail({ drain, rank, onVerified }: { drain: Drain; rank: number; onVerified?: () => void }) {
  const [afterFile, setAfterFile] = useState<File | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [verifyResult, setVerifyResult] = useState<{ data: CleanupResponse; usingMock: boolean } | null>(null);
  const [verifyError, setVerifyError] = useState<string | null>(null);

  useEffect(() => {
    setAfterFile(null);
    setVerifyResult(null);
    setVerifyError(null);
  }, [drain.id]);

  async function handleVerify(withPhoto: boolean) {
    if (withPhoto && !afterFile) {
      setVerifyError("Choose an after-cleanup photo first.");
      return;
    }
    setVerifyError(null);
    setVerifying(true);
    try {
      const created = await createCleanup(drain.id, "Crew 1");
      const completed = await completeCleanup(
        created.data.id,
        drain.id,
        withPhoto && afterFile ? afterFile : undefined,
      );
      setVerifyResult({
        data: completed.data,
        usingMock: created.usingMock || completed.usingMock,
      });
      onVerified?.();
    } catch {
      setVerifyError("Could not submit cleanup verification. Please retry.");
    } finally {
      setVerifying(false);
    }
  }
  const breakdownEntries: [string, number][] = [
    ["Severity", drain.risk_breakdown.severity],
    ["Criticality", drain.risk_breakdown.criticality],
    ["Rain factor", drain.risk_breakdown.rainfall],
  ];
  const percent = (value: number) => `${Math.round(Math.max(0, Math.min(value <= 1 ? value * 100 : value, 100)))}%`;

  return (
    <article className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-start justify-between gap-3 border-b border-slate-100 p-4">
        <div className="min-w-0">
          <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-teal-700">Priority #{rank} · {drain.id}</p>
          <h4 className="mt-1 truncate text-base font-bold text-slate-950">{drain.name || drain.id}</h4>
          <p className="mt-1 text-xs capitalize text-slate-500">{drain.status} · {drain.blockage_type} blockage</p>
        </div>
        <span className="shrink-0 rounded-xl px-3 py-2 text-center text-sm font-bold text-white" style={{ backgroundColor: riskColor(drain.risk) }}>
          {drain.risk.toFixed(1)}<span className="block text-[10px] font-semibold uppercase tracking-wide">{riskLabel(drain.risk)} risk</span>
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 p-4 pb-2">
        <Metric label="Severity" value={`${drain.severity ?? 0}/100`} />
        <Metric label="Homes exposed" value={`~${drain.homes_exposed}`} />
        <Metric label="Confidence" value={`${Math.round(drain.confidence * 100)}%`} />
        <Metric label="Criticality" value={percent(drain.criticality)} />
      </div>

      <div className="space-y-3 p-4 pt-2">
        <div>
          <div className="mb-2 flex items-center justify-between">
            <h5 className="text-xs font-bold uppercase tracking-wide text-slate-600">Risk factors</h5>
            <span className="text-[10px] text-slate-600">Model inputs · estimates</span>
          </div>
          {breakdownEntries.map(([label, value]) => (
            <div key={label} className="mb-2 last:mb-0">
              <div className="mb-1 flex justify-between text-xs text-slate-600"><span>{label}</span><b className="text-slate-800">{percent(value)}</b></div>
              <div className="h-1.5 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-teal-700" style={{ width: percent(value) }} /></div>
            </div>
          ))}
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-bold text-slate-800">Before / After Cleanup Verification</p>
            <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-slate-600 ring-1 ring-slate-200">{drain.status}</span>
          </div>
          <label className="flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-lg border border-dashed border-teal-300 bg-white px-3 py-2 text-xs font-semibold text-teal-800 hover:bg-teal-50">
            <Camera className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span className="truncate">{afterFile ? afterFile.name : "Choose after-cleanup photo"}</span>
            <input
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(event) => {
                setAfterFile(event.currentTarget.files?.[0] ?? null);
                setVerifyError(null);
              }}
              className="sr-only"
            />
          </label>
          <div className="grid grid-cols-1 gap-2 sm:flex sm:flex-wrap">
            <button
              type="button"
              disabled={verifying || !afterFile}
              onClick={() => handleVerify(true)}
              className="inline-flex min-h-11 flex-1 items-center justify-center gap-1.5 rounded-lg bg-teal-800 px-3 text-xs font-bold text-white hover:bg-teal-900 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              {verifying ? "Verifying…" : "Verify with photo"}
            </button>
            <button
              type="button"
              disabled={verifying}
              onClick={() => handleVerify(false)}
              className="inline-flex min-h-11 items-center justify-center rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-60"
            >
              Mark cleared
            </button>
          </div>
          {verifyError && <p role="alert" className="text-xs text-rose-700">{verifyError}</p>}
          {verifyResult && (
            <div className={`rounded-lg border p-2.5 text-xs ${verifyResult.data.verified ? "border-emerald-200 bg-emerald-50 text-emerald-950" : "border-amber-200 bg-amber-50 text-amber-950"}`}>
              <p className="flex items-center gap-1.5 font-bold">
                {verifyResult.data.verified ? (
                  <><CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" /> Verified clear · Risk dropped to {verifyResult.data.new_risk ?? 0}</>
                ) : (
                  <><ShieldAlert className="h-4 w-4 text-amber-700" aria-hidden="true" /> {verifyResult.data.needs_review ? "Routed to needs review" : "Completed (unverified)"}</>
                )}
              </p>
              {verifyResult.data.after_reason && (
                <p className="mt-1 text-[11px] leading-relaxed">{verifyResult.data.after_reason}</p>
              )}
              {verifyResult.usingMock && <p className="mt-1 text-[10px] font-medium">Demo fallback response</p>}
            </div>
          )}
        </div>

        <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
          <ImageOff className="mt-0.5 h-5 w-5 shrink-0 text-slate-400" aria-hidden="true" />
          <div>
            <p className="text-xs font-semibold text-slate-700">No drain photo available</p>
            <p className="mt-0.5 text-[11px] leading-relaxed text-slate-500">The current API does not expose stored report photos. Photo uploads are not retained by this demo.</p>
          </div>
        </div>

        <a href={`https://www.openstreetmap.org/?mlat=${drain.lat}&mlon=${drain.lon}#map=17/${drain.lat}/${drain.lon}`} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-2 rounded-lg px-1 text-xs font-semibold text-teal-800 hover:text-teal-950 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2">
          <MapPin className="h-4 w-4" aria-hidden="true" /> {drain.lat.toFixed(5)}, {drain.lon.toFixed(5)} · Open map
        </a>
      </div>
    </article>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div className="rounded-xl bg-slate-50 p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">{label}</p><p className="mt-1 text-sm font-bold text-slate-900">{value}</p></div>;
}
