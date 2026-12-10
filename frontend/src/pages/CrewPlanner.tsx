import { useEffect, useRef, useState, type FormEvent } from "react";
import { Camera, CheckCircle2, ClipboardCheck, Clock3, FileDown, MapPin, Printer, Route, ShieldAlert, Users } from "lucide-react";
import L from "leaflet";
import { completeCleanup, createCleanup, getCleanupReportPdfUrl, runOptimise } from "../api/client";
import type { CleanupResponse, Drain, OptimiseResponse } from "../api/types";
import { toValidLatLng } from "../lib/mapCoordinates";

interface GeneratedPlan {
  data: OptimiseResponse;
  usingMock: boolean;
}

const ROUTE_COLORS = ["#005b96", "#8f426f", "#8a4b00", "#006b50", "#475569"];

function escapeHtml(value: unknown) {
  return String(value ?? "").replace(/[&<>"']/g, (char) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]!,
  );
}

export function CrewPlanner({ drains, onVerified }: { drains: Drain[]; onVerified?: () => void }) {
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

      <form onSubmit={handleOptimise} className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <label className="block text-xs font-semibold text-slate-700">
          <span className="mb-1.5 flex items-center gap-1.5"><Users className="h-4 w-4 text-slate-400" aria-hidden="true" /> Available crews</span>
          <input type="number" min={1} max={20} required value={crews} onChange={(event) => setCrews(Number(event.target.value))} className="min-h-11 w-full rounded-lg border border-slate-300 px-3 text-base outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100" />
        </label>
        <label className="block text-xs font-semibold text-slate-700">
          <span className="mb-1.5 flex items-center gap-1.5"><Clock3 className="h-4 w-4 text-slate-400" aria-hidden="true" /> Shift hours</span>
          <input type="number" min={1} max={24} step={0.5} required value={hours} onChange={(event) => setHours(Number(event.target.value))} className="min-h-11 w-full rounded-lg border border-slate-300 px-3 text-base outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100" />
        </label>
        <button type="submit" disabled={loading} className="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-teal-800 px-5 text-sm font-bold text-white shadow-sm hover:bg-teal-900 focus:outline-none focus:ring-2 focus:ring-teal-700 focus:ring-offset-2 disabled:cursor-wait disabled:opacity-70 sm:col-span-1">
          <Route className="h-4 w-4" aria-hidden="true" /> {loading ? "Planning route…" : "Generate plan"}
        </button>
        {error && <p role="alert" className="text-sm text-rose-700 sm:col-span-3">{error}</p>}
      </form>

      {plan && <PlanResults plan={plan} drains={drains} onVerified={onVerified} />}
    </section>
  );
}

function PlanResults({
  plan,
  drains,
  onVerified,
}: {
  plan: GeneratedPlan;
  drains: Drain[];
  onVerified?: () => void;
}) {
  const [workOrderStatus, setWorkOrderStatus] = useState<Record<string, CleanupResponse>>({});
  const [busyStop, setBusyStop] = useState<string | null>(null);
  const totalStops = plan.data.plan.reduce((total, crew) => total + crew.order.length, 0);
  const doneCount = Object.values(workOrderStatus).filter((item) => item.verified || item.status === "completed").length;

  async function handleStopVerify(crewName: string, drainId: string, file?: File) {
    setBusyStop(drainId);
    try {
      const created = await createCleanup(drainId, crewName);
      const completed = await completeCleanup(created.data.id, drainId, file);
      setWorkOrderStatus((prev) => ({ ...prev, [drainId]: completed.data }));
      onVerified?.();
    } finally {
      setBusyStop(null);
    }
  }

  return (
    <div className="space-y-4">
      {plan.usingMock && <p role="status" className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs font-medium text-amber-900">Demo plan · optimiser API unavailable, showing sample routes.</p>}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        <div className="rounded-xl border border-teal-200 bg-teal-50 p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-teal-800">Homes protected</p><p className="mt-1 text-xl font-bold text-teal-950">~{plan.data.homes_protected_estimate}</p></div>
        <div className="rounded-xl border border-slate-200 bg-white p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Risk reduction</p><p className="mt-1 text-xl font-bold text-slate-950">{plan.data.risk_reduced.toFixed(1)}</p></div>
        <div className="col-span-2 rounded-xl border border-slate-200 bg-white p-3 sm:col-span-1"><p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">Stops assigned</p><p className="mt-1 text-xl font-bold text-slate-950">{totalStops}</p></div>
      </div>

      <div className="flex flex-col gap-2.5 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
          <ClipboardCheck className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
          <span>Crew work-order checklist · {doneCount}/{totalStops} stops completed</span>
        </div>
        <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap print:hidden">
          <a
            href={getCleanupReportPdfUrl()}
            download="drainwatch-cleanup-report.pdf"
            className="inline-flex min-h-11 items-center justify-center gap-1.5 rounded-lg bg-teal-800 px-3 text-xs font-bold text-white hover:bg-teal-900"
          >
            <FileDown className="h-4 w-4 shrink-0" aria-hidden="true" /> PDF report
          </a>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex min-h-11 items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Printer className="h-4 w-4 shrink-0" aria-hidden="true" /> Print checklist
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
        <div className="space-y-2">
          {plan.data.plan.map((crew, index) => {
            const color = ROUTE_COLORS[index % ROUTE_COLORS.length];
            return (
              <section key={crew.crew} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <h4 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900"><span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: color }} />{crew.crew}<span className="ml-auto text-xs font-medium text-slate-500">{crew.order.length} stops</span></h4>
                {crew.order.length === 0 ? <p className="text-xs text-slate-500">No stops assigned.</p> : (
                  <ol className="space-y-2.5">
                    {crew.order.map((stop, stopIndex) => {
                      const drain = drains.find((item) => item.id === stop.drain_id);
                      const status = workOrderStatus[stop.drain_id];
                      const isBusy = busyStop === stop.drain_id;
                      return (
                        <li key={`${crew.crew}-${stop.drain_id}`} className="rounded-xl border border-slate-100 bg-slate-50/80 p-2.5 text-xs">
                          <div className="flex items-start gap-2.5">
                            <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold text-white" style={{ backgroundColor: color }}>{stopIndex + 1}</span>
                            <div className="min-w-0 flex-1">
                              <b className="block truncate text-slate-800">{drain?.name || stop.drain_id}</b>
                              <span className="text-slate-500">ETA {stop.eta_min} min · {stop.duration_min} min work · ~{drain?.homes_exposed ?? 0} homes</span>
                            </div>
                            {status ? (
                              <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold ${status.verified ? "bg-emerald-100 text-emerald-900" : status.needs_review ? "bg-amber-100 text-amber-900" : "bg-slate-200 text-slate-800"}`}>
                                {status.verified ? <><CheckCircle2 className="h-3 w-3" /> Verified</> : status.needs_review ? <><ShieldAlert className="h-3 w-3" /> Review</> : "Cleared"}
                              </span>
                            ) : (
                              <span className="shrink-0 rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-500 ring-1 ring-slate-200">Pending</span>
                            )}
                          </div>
                          <div className="mt-2.5 grid grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:items-center sm:pl-7 print:hidden">
                            <label className="inline-flex min-h-11 cursor-pointer items-center justify-center gap-1.5 rounded-lg border border-teal-200 bg-white px-2.5 text-xs font-semibold text-teal-800 hover:bg-teal-50">
                              <Camera className="h-4 w-4 shrink-0" aria-hidden="true" />
                              <span className="truncate">{isBusy ? "Scoring…" : "After-photo"}</span>
                              <input
                                type="file"
                                accept="image/*"
                                capture="environment"
                                disabled={isBusy}
                                onChange={(event) => {
                                  const file = event.currentTarget.files?.[0];
                                  if (file) void handleStopVerify(crew.crew, stop.drain_id, file);
                                }}
                                className="sr-only"
                              />
                            </label>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => void handleStopVerify(crew.crew, stop.drain_id)}
                              className="inline-flex min-h-11 items-center justify-center rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-60"
                            >
                              Mark done
                            </button>
                          </div>
                        </li>
                      );
                    })}
                  </ol>
                )}
              </section>
            );
          })}
          {plan.data.unscheduled.length > 0 && <div className="rounded-xl border border-amber-200 bg-amber-50 p-3"><h4 className="text-xs font-bold text-amber-900">Unscheduled · {plan.data.unscheduled.length}</h4><p className="mt-1 text-xs text-amber-800">{plan.data.unscheduled.map((id) => drains.find((drain) => drain.id === id)?.name || id).join(" · ")}</p></div>}
        </div>
        <CrewRouteMap crews={plan.data.plan} drains={drains} />
      </div>
      {Object.keys(plan.data.assumptions).length > 0 && <p className="text-[11px] leading-relaxed text-slate-500">Assumptions: {Object.entries(plan.data.assumptions).map(([key, value]) => `${key.replace(/_/g, " ")} ${value}`).join(" · ")}</p>}
    </div>
  );
}

function CrewRouteMap({ crews, drains }: { crews: OptimiseResponse["plan"]; drains: Drain[] }) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const routeLayerRef = useRef<L.LayerGroup | null>(null);
  const [selectedCrew, setSelectedCrew] = useState(crews[0]?.crew ?? "");
  const activeCrew = crews.findIndex((crew) => crew.crew === selectedCrew);

  useEffect(() => {
    if (!containerRef.current) return;
    const map = L.map(containerRef.current, { zoomControl: false }).setView([6.5, 3.35], 13);
    mapRef.current = map;
    L.control.zoom({ position: "topright" }).addTo(map);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);
    routeLayerRef.current = L.layerGroup().addTo(map);
    const resizeFrame = window.requestAnimationFrame(() => map.invalidateSize());
    return () => {
      window.cancelAnimationFrame(resizeFrame);
      map.remove();
      mapRef.current = null;
      routeLayerRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!crews.some((crew) => crew.crew === selectedCrew)) setSelectedCrew(crews[0]?.crew ?? "");
  }, [crews, selectedCrew]);

  useEffect(() => {
    const map = mapRef.current;
    const layer = routeLayerRef.current;
    if (!map || !layer || mapRef.current !== map || !map.getContainer().isConnected) return;
    layer.clearLayers();
    const crew = crews.find((item) => item.crew === selectedCrew);
    const routeColor = ROUTE_COLORS[Math.max(activeCrew, 0) % ROUTE_COLORS.length];
    const stops = crew?.order.flatMap((stop, index) => {
      const drain = drains.find((item) => item.id === stop.drain_id);
      const position = drain ? toValidLatLng(drain.lat, drain.lon) : null;
      return drain && position ? [{ drain, stop, index, position }] : [];
    }) ?? [];

    if (stops.length > 0) {
      const latLngs = stops.map(({ position }) => L.latLng(position));
      if (latLngs.length > 1) L.polyline(latLngs, { color: routeColor, weight: 4, opacity: 0.8 }).addTo(layer);
      stops.forEach(({ drain, stop, index, position }) => {
        const marker = L.circleMarker(position, { radius: 11, color: "white", weight: 2, fillColor: routeColor, fillOpacity: 1 }).addTo(layer);
        marker.bindTooltip(String(index + 1), { permanent: true, direction: "center", className: "route-number-tooltip" });
        marker.bindPopup(`<strong>${escapeHtml(drain.name || drain.id)}</strong><br/>Stop ${index + 1}<br/>ETA ${stop.eta_min} min · ${stop.duration_min} min work`);
      });
      const bounds = L.latLngBounds(latLngs);
      if (mapRef.current === map && bounds.isValid()) map.fitBounds(bounds.pad(0.2), { maxZoom: 15 });
    } else {
      if (mapRef.current === map) map.setView([6.5, 3.35], 13);
    }
  }, [activeCrew, crews, drains, selectedCrew]);

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm print:hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 p-3">
        <h4 className="text-sm font-bold text-slate-900">Crew route</h4>
        <label className="flex items-center gap-2 text-xs font-medium text-slate-500">Show
          <select value={selectedCrew} onChange={(event) => setSelectedCrew(event.target.value)} className="min-h-11 rounded-lg border border-slate-300 bg-white px-2 text-base font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-600 focus:ring-offset-2 sm:text-sm">
            {crews.map((crew, index) => <option key={crew.crew} value={crew.crew}>{crew.crew} · {index + 1}</option>)}
          </select>
        </label>
      </div>
      <div ref={containerRef} className="h-64 w-full bg-slate-100 sm:h-72" />
      <p className="flex items-center gap-1.5 border-t border-slate-100 px-3 py-2 text-[11px] text-slate-500"><MapPin className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" /> Tap a numbered stop to see its ETA and work time.</p>
    </section>
  );
}
