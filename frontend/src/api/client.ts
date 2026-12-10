import {
  MOCK_DRAINS,
  MOCK_IMPACT,
  MOCK_OPTIMISE,
  MOCK_ZONES,
} from "../mock/data";
import type {
  CleanupResponse,
  Drain,
  ImpactResponse,
  OptimiseResponse,
  ReportCreateResponse,
  SimulateResponse,
  ZonesGeoJSON,
} from "./types";

const BASE_URL = import.meta.env.VITE_API_URL || "";
const API_TIMEOUT_MS = 12_000;

async function fetchWithFallback<T>(
  path: string,
  init: RequestInit | undefined,
  fallback: T,
): Promise<{ data: T; usingMock: boolean }> {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), API_TIMEOUT_MS);
  try {
    const res = await fetch(`${BASE_URL}${path}`, { ...init, signal: controller.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as T;
    return { data, usingMock: false };
  } catch {
    return { data: fallback, usingMock: true };
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export async function getDrains(): Promise<{ data: Drain[]; usingMock: boolean }> {
  return fetchWithFallback("/api/drains?sort=risk", undefined, MOCK_DRAINS);
}

export async function getZones(): Promise<{ data: ZonesGeoJSON; usingMock: boolean }> {
  return fetchWithFallback("/api/zones", undefined, MOCK_ZONES);
}

export async function submitReport(
  file: File,
  lat: number,
  lon: number,
  note?: string,
): Promise<{ data: ReportCreateResponse; usingMock: boolean }> {
  const form = new FormData();
  form.append("image", file);
  form.append("lat", String(lat));
  form.append("lon", String(lon));
  if (note) form.append("note", note);

  const fallback: ReportCreateResponse = {
    report_id: "RPT-MOCK",
    drain_id: "DRN-004",
    severity: 86,
    blockage_type: "plastic",
    confidence: 0.9,
    reason: "MOCK offline fallback: heavy plastic accumulation.",
    needs_review: false,
    new_risk: 75.1,
    rank_before: 1,
    rank_after: 1,
    mock: true,
  };
  return fetchWithFallback("/api/reports", { method: "POST", body: form }, fallback);
}

export async function runOptimise(
  crews: number,
  hours: number,
): Promise<{ data: OptimiseResponse; usingMock: boolean }> {
  return fetchWithFallback(
    "/api/optimise",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ crews, hours }),
    },
    MOCK_OPTIMISE,
  );
}

export async function runSimulate(
  rainfallMm: number,
  cleanedDrainIds: string[],
): Promise<{ data: SimulateResponse; usingMock: boolean }> {
  const rainFactor = (rain: number) => 0.3 + 0.7 * Math.max(0, Math.min(rain / 50, 1));
  const currentRainFactor = rainFactor(rainfallMm);
  const referenceRainFactor = rainFactor(42);
  const zonesBefore: ZonesGeoJSON = {
    ...MOCK_ZONES,
    features: MOCK_ZONES.features.map((feature) => ({
      ...feature,
      properties: {
        ...feature.properties,
        risk: Math.round(feature.properties.risk * currentRainFactor / referenceRainFactor * 10) / 10,
      },
    })),
  };
  const cleanupFactor = Math.max(0, 1 - cleanedDrainIds.length * 0.2);
  const zonesAfter: ZonesGeoJSON = {
    ...zonesBefore,
    features: zonesBefore.features.map((feature) => ({
      ...feature,
      properties: {
        ...feature.properties,
        risk: Math.round(feature.properties.risk * cleanupFactor * 10) / 10,
      },
    })),
  };
  const averageRisk = (zones: ZonesGeoJSON) => zones.features.length
    ? Math.round(zones.features.reduce((total, feature) => total + feature.properties.risk, 0) / zones.features.length * 10) / 10
    : 0;
  const selectedIds = new Set(cleanedDrainIds);
  const mockResponse: SimulateResponse = {
    zones_before: zonesBefore,
    zones_after: zonesAfter,
    summary: {
      rainfall_mm: rainfallMm,
      cleaned_count: selectedIds.size,
      avg_risk_before: averageRisk(zonesBefore),
      avg_risk_after: averageRisk(zonesAfter),
      homes_protected_estimate: MOCK_DRAINS.reduce((total, drain) => total + (selectedIds.has(drain.id) ? drain.homes_exposed : 0), 0),
      note: "MOCK offline fallback — heuristic estimate only, not hydraulic modelling.",
    },
  };
  return fetchWithFallback(
    "/api/simulate",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rainfall_mm: rainfallMm, cleaned_drain_ids: cleanedDrainIds }),
    },
    mockResponse,
  );
}

export async function getImpact(): Promise<{ data: ImpactResponse; usingMock: boolean }> {
  return fetchWithFallback("/api/impact", undefined, MOCK_IMPACT);
}

export async function listCleanups(): Promise<{ data: CleanupResponse[]; usingMock: boolean }> {
  return fetchWithFallback("/api/cleanups", undefined, []);
}

export async function createCleanup(
  drainId: string,
  crew?: string,
): Promise<{ data: CleanupResponse; usingMock: boolean }> {
  const fallback: CleanupResponse = {
    id: `CLN-MOCK-${drainId}`,
    drain_id: drainId,
    crew_name: crew ?? "Crew 1",
    status: "scheduled",
    verified: false,
    created_at: new Date().toISOString(),
    completed_at: null,
    mock: true,
  };
  return fetchWithFallback(
    "/api/cleanups",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ drain_id: drainId, crew: crew ?? "Crew 1" }),
    },
    fallback,
  );
}

export async function completeCleanup(
  cleanupId: string,
  drainId: string,
  afterImage?: File,
): Promise<{ data: CleanupResponse; usingMock: boolean }> {
  const form = new FormData();
  if (afterImage) form.append("after_image", afterImage);
  const fallback: CleanupResponse = {
    id: cleanupId,
    drain_id: drainId,
    crew_name: "Crew 1",
    status: afterImage ? "completed" : "completed",
    verified: Boolean(afterImage),
    created_at: new Date().toISOString(),
    completed_at: new Date().toISOString(),
    needs_review: false,
    after_severity: afterImage ? 0 : null,
    after_blockage_type: afterImage ? "none" : null,
    after_confidence: afterImage ? 0.9 : null,
    after_reason: afterImage
      ? "MOCK demo fixture: after-cleanup photo shows clear drain."
      : "Completed without after-photo.",
    new_risk: 0,
    mock: true,
  };
  return fetchWithFallback(
    `/api/cleanups/${encodeURIComponent(cleanupId)}/complete`,
    afterImage ? { method: "PATCH", body: form } : { method: "PATCH" },
    fallback,
  );
}

export function getCleanupReportPdfUrl(): string {
  return `${BASE_URL}/api/cleanups/report.pdf`;
}
