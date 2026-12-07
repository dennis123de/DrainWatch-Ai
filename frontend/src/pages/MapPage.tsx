import { useEffect, useRef } from "react";
import L from "leaflet";
import type { Drain, ZonesGeoJSON } from "../api/types";
import { riskColor, riskLabel } from "../lib/riskColors";

interface MapPageProps {
  drains: Drain[];
  zones: ZonesGeoJSON;
}

export function MapPage({ drains, zones }: MapPageProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    if (mapRef.current) {
      mapRef.current.remove();
    }

    const center: [number, number] = drains.length
      ? [drains[0].lat, drains[0].lon]
      : [6.5, 3.35];

    const map = L.map(containerRef.current).setView(center, 14);
    mapRef.current = map;

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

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
          `<strong>${p.name || p.id}</strong><br/>Zone risk (est.): ${p.risk}/100<br/>Homes exposed: ~${p.homes_exposed}`,
        );
      },
    }).addTo(map);

    drains.forEach((d) => {
      const color = riskColor(d.risk);
      const marker = L.circleMarker([d.lat, d.lon], {
        radius: 9,
        color: "#ffffff",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.9,
      }).addTo(map);

      marker.bindPopup(
        `<div style="min-width:170px">
          <strong>${d.name || d.id}</strong><br/>
          <span>Risk (est.): <b>${d.risk}/100</b> (${riskLabel(d.risk)})</span><br/>
          <span>Severity: ${d.severity ?? 0}/100 (${d.blockage_type})</span><br/>
          <span>Homes exposed: ~${d.homes_exposed}</span><br/>
          <span>Rain factor: ${d.risk_breakdown.rainfall}</span>
        </div>`,
      );
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [drains, zones]);

  return (
    <div className="flex flex-col">
      <div className="relative h-[55vh] w-full">
        <div ref={containerRef} className="h-full w-full" />
        <div className="absolute bottom-3 left-3 z-10 rounded-lg bg-white/95 px-3 py-2 text-xs shadow">
          <div className="mb-1 font-semibold text-slate-700">Risk Index (Estimate)</div>
          <div className="flex flex-wrap gap-2">
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-red-700" /> 70+
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-amber-600" /> 45–69
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-yellow-500" /> 20–44
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-teal-700" /> &lt;20
            </span>
          </div>
        </div>
      </div>

      <section className="space-y-2 p-4">
        <h2 className="text-sm font-semibold text-slate-800">
          Priority Drains ({drains.length})
        </h2>
        <div className="space-y-2">
          {drains.map((d, idx) => (
            <div
              key={d.id}
              className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-3 shadow-sm"
            >
              <div>
                <div className="text-sm font-semibold text-slate-900">
                  #{idx + 1} {d.name || d.id}
                </div>
                <div className="text-xs text-slate-500">
                  Severity {d.severity ?? 0} · ~{d.homes_exposed} homes exposed · {d.status}
                </div>
              </div>
              <span
                className="rounded-lg px-2.5 py-1 text-xs font-bold text-white"
                style={{ backgroundColor: riskColor(d.risk) }}
              >
                {d.risk}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
