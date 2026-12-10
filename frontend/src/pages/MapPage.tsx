import { useEffect, useMemo, useRef } from "react";
import L from "leaflet";
import type { Drain, ZonesGeoJSON } from "../api/types";
import { riskColor, riskLabel } from "../lib/riskColors";
import { toValidLatLng } from "../lib/mapCoordinates";

interface MapPageProps {
  drains: Drain[];
  zones: ZonesGeoJSON;
}

function extendGeoJsonBounds(bounds: L.LatLngBounds, coordinates: unknown) {
  if (!Array.isArray(coordinates)) return;

  if (typeof coordinates[0] === "number" && typeof coordinates[1] === "number") {
    const position = toValidLatLng(coordinates[1], coordinates[0]);
    if (position) bounds.extend(position);
    return;
  }

  coordinates.forEach((coordinate) => extendGeoJsonBounds(bounds, coordinate));
}

export function MapPage({ drains, zones }: MapPageProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const canvasRenderer = useMemo(() => L.canvas({ padding: 0.5 }), []);

  useEffect(() => {
    if (!containerRef.current) return;
    if (mapRef.current) {
      mapRef.current.remove();
    }

    const map = L.map(containerRef.current, { preferCanvas: true, zoomControl: false });
    mapRef.current = map;
    L.control.zoom({ position: "topright" }).addTo(map);

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    const escapeHtml = (value: unknown) =>
      String(value ?? "—").replace(/[&<>"']/g, (char) =>
        ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]!,
      );

    L.geoJSON(zones as unknown as GeoJSON.GeoJsonObject, {
      style: (feature) => {
        const risk = Number(feature?.properties?.risk ?? 0);
        return {
          color: riskColor(risk),
          weight: 2,
          fillOpacity: 0.15,
        };
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties || {};
        layer.bindPopup(
          `<strong>${escapeHtml(p.name || p.id)}</strong><br/>Zone risk (estimate): ${escapeHtml(p.risk)}/100<br/>Homes exposed: ~${escapeHtml(p.homes_exposed)}<br/>Drains tracked: ${escapeHtml(p.drain_count ?? "—")}`,
        );
      },
    }).addTo(map);

    const markerLayer = L.layerGroup().addTo(map);
    drains.forEach((d) => {
      const position = toValidLatLng(d.lat, d.lon);
      if (!position) return;

      const color = riskColor(d.risk);
      const marker = L.circleMarker(position, {
        radius: 9,
        renderer: canvasRenderer,
        color: "#ffffff",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.9,
      });

      marker.bindPopup(
        `<div style="min-width:170px">
          <strong>${escapeHtml(d.name || d.id)}</strong><br/>
          <span>Risk estimate: <b>${escapeHtml(d.risk)}/100</b> (${escapeHtml(riskLabel(d.risk))})</span><br/>
          <span>Severity: ${escapeHtml(d.severity ?? 0)}/100 (${escapeHtml(d.blockage_type)})</span><br/>
          <span>Homes exposed: ~${escapeHtml(d.homes_exposed)}</span><br/>
          <span>Rain factor: ${escapeHtml(d.risk_breakdown.rainfall)}</span><br/>
          <span>Status: ${escapeHtml(d.status)}</span>
        </div>`,
      );
      marker.addTo(markerLayer);
    });

    const bounds = L.latLngBounds([]);
    zones.features.forEach((feature) => extendGeoJsonBounds(bounds, feature.geometry.coordinates));
    drains.forEach((drain) => {
      const position = toValidLatLng(drain.lat, drain.lon);
      if (position) bounds.extend(position);
    });

    if (mapRef.current === map && map.getContainer().isConnected) {
      if (bounds.isValid()) map.fitBounds(bounds.pad(0.12), { maxZoom: 15 });
      else map.setView([6.5, 3.35], 14);
    }

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [canvasRenderer, drains, zones]);

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-4 p-3 pb-5 sm:p-5">
      <section className="flex items-end justify-between gap-3 px-1 pt-1">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-teal-700">Surulere · Lagos</p>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Drain risk map</h2>
          <p className="mt-1 text-sm text-slate-500">Locations and catchment zones ranked by estimated flood risk.</p>
        </div>
        <div className="shrink-0 rounded-xl border border-slate-200 bg-white px-3 py-2 text-right shadow-sm">
          <div className="text-lg font-bold leading-none text-slate-900">{drains.length}</div>
          <div className="mt-1 text-[10px] font-medium uppercase tracking-wide text-slate-500">drains</div>
        </div>
      </section>

      <div className="relative h-[46dvh] min-h-[300px] w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-sm sm:h-[58vh] sm:min-h-[420px]">
        <div ref={containerRef} role="region" aria-label="Interactive map of drain locations and catchment zones by estimated risk. Ranked drain details follow." className="h-full w-full" />
        <details open className="group absolute bottom-2.5 left-2.5 z-[400] max-w-[calc(100%-20px)] rounded-xl border border-white/80 bg-white/95 px-2.5 py-2 text-xs shadow-lg backdrop-blur sm:bottom-3 sm:left-3 sm:px-3 sm:py-2.5">
          <summary className="flex min-h-7 cursor-pointer list-none items-center justify-between gap-2 font-semibold text-slate-800 [&::-webkit-details-marker]:hidden">
            <span>Risk index · estimate</span>
            <span className="text-[10px] font-medium text-teal-800 sm:hidden group-open:hidden">Show</span>
            <span className="hidden text-[10px] font-medium text-slate-500 sm:hidden group-open:inline">Hide</span>
          </summary>
          <div className="mt-1.5 flex flex-wrap gap-x-2.5 gap-y-1 sm:mt-2 sm:gap-x-3 sm:gap-y-1.5">
            <span className="flex items-center gap-1.5"><span aria-hidden="true" className="h-3 w-3 rounded-full ring-1 ring-white" style={{ backgroundColor: riskColor(70) }} /> 70+ Critical</span>
            <span className="flex items-center gap-1.5"><span aria-hidden="true" className="h-3 w-3 rounded-full ring-1 ring-white" style={{ backgroundColor: riskColor(45) }} /> 45–69 High</span>
            <span className="flex items-center gap-1.5"><span aria-hidden="true" className="h-3 w-3 rounded-full ring-1 ring-white" style={{ backgroundColor: riskColor(20) }} /> 20–44 Moderate</span>
            <span className="flex items-center gap-1.5"><span aria-hidden="true" className="h-3 w-3 rounded-full ring-1 ring-white" style={{ backgroundColor: riskColor(0) }} /> &lt;20 Low</span>
            <span className="flex items-center gap-1.5"><span className="h-2.5 w-3 rounded-sm border border-slate-500 bg-slate-300/70" /> Catchment zone</span>
          </div>
        </details>
      </div>

      <section className="space-y-3">
        <div className="flex items-center justify-between px-1">
          <div>
            <h2 className="text-base font-bold text-slate-900">Priority drains</h2>
            <p className="mt-0.5 text-xs text-slate-500">Highest estimated risk first</p>
          </div>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600">{drains.length} locations</span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {drains.map((d, idx) => (
            <div
              key={d.id}
              className="flex min-w-0 items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3 shadow-sm"
            >
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-semibold text-slate-900">
                  #{idx + 1} {d.name || d.id}
                </div>
                <div className="mt-1 truncate text-xs text-slate-500">
                  Severity {d.severity ?? 0} · ~{d.homes_exposed} homes · {d.status}
                </div>
              </div>
              <span
                className="shrink-0 rounded-lg px-2.5 py-1 text-xs font-bold text-white"
                style={{ backgroundColor: riskColor(d.risk) }}
              >
                {d.risk} <span className="ml-1">{riskLabel(d.risk)}</span>
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
