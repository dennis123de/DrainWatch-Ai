import type {
  Drain,
  ImpactResponse,
  OptimiseResponse,
  SimulateResponse,
  ZonesGeoJSON,
} from "../api/types";

export const MOCK_DRAINS: Drain[] = [
  {
    id: "DRN-004",
    lat: 6.5068,
    lon: 3.3445,
    name: "MOCK - Lawanson Bus Stop Inlet",
    severity: 90,
    blockage_type: "plastic",
    confidence: 0.94,
    homes_exposed: 165,
    criticality: 0.98,
    risk: 78.6,
    risk_breakdown: { severity: 0.9, criticality: 0.98, rainfall: 0.84 },
    status: "reported",
    last_report_at: "2026-12-06T16:10:00Z",
    mock: true,
  },
  {
    id: "DRN-001",
    lat: 6.4972,
    lon: 3.3521,
    name: "MOCK - Bode Thomas Junction Culvert",
    severity: 85,
    blockage_type: "plastic",
    confidence: 0.91,
    homes_exposed: 142,
    criticality: 0.92,
    risk: 70.9,
    risk_breakdown: { severity: 0.85, criticality: 0.92, rainfall: 0.84 },
    status: "reported",
    last_report_at: "2026-12-06T14:20:00Z",
    mock: true,
  },
  {
    id: "DRN-007",
    lat: 6.4998,
    lon: 3.3542,
    name: "MOCK - Shitta Roundabout Culvert",
    severity: 78,
    blockage_type: "mixed",
    confidence: 0.84,
    homes_exposed: 130,
    criticality: 0.85,
    risk: 61.5,
    risk_breakdown: { severity: 0.78, criticality: 0.85, rainfall: 0.84 },
    status: "reported",
    last_report_at: "2026-12-06T13:50:00Z",
    mock: true,
  },
  {
    id: "DRN-002",
    lat: 6.4945,
    lon: 3.3568,
    name: "MOCK - Adeniran Ogunsanya Market Drain",
    severity: 72,
    blockage_type: "mixed",
    confidence: 0.86,
    homes_exposed: 118,
    criticality: 0.78,
    risk: 53.3,
    risk_breakdown: { severity: 0.72, criticality: 0.78, rainfall: 0.84 },
    status: "reported",
    last_report_at: "2026-12-06T15:05:00Z",
    mock: true,
  },
  {
    id: "DRN-003",
    lat: 6.5021,
    lon: 3.3492,
    name: "MOCK - Ogunlana Drive Channel",
    severity: 64,
    blockage_type: "sediment",
    confidence: 0.82,
    homes_exposed: 88,
    criticality: 0.65,
    risk: 41.8,
    risk_breakdown: { severity: 0.64, criticality: 0.65, rainfall: 0.84 },
    status: "scheduled",
    last_report_at: "2026-12-06T11:40:00Z",
    mock: true,
  },
  {
    id: "DRN-006",
    lat: 6.4988,
    lon: 3.3618,
    name: "MOCK - Randle Avenue Grate",
    severity: 20,
    blockage_type: "sediment",
    confidence: 0.88,
    homes_exposed: 38,
    criticality: 0.31,
    risk: 0.0,
    risk_breakdown: { severity: 0.0, criticality: 0.31, rainfall: 0.84 },
    status: "cleared",
    last_report_at: "2026-12-05T17:30:00Z",
    mock: true,
  },
];

export const MOCK_ZONES: ZonesGeoJSON = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: {
        id: "ZONE-A",
        name: "MOCK - Surulere South Catchment",
        risk: 61.9,
        homes_exposed: 390,
        drain_count: 3,
        mock: true,
      },
      geometry: {
        type: "Polygon",
        coordinates: [
          [
            [3.35, 6.492],
            [3.359, 6.492],
            [3.359, 6.501],
            [3.35, 6.501],
            [3.35, 6.492],
          ],
        ],
      },
    },
    {
      type: "Feature",
      properties: {
        id: "ZONE-B",
        name: "MOCK - Lawanson-Itire Catchment",
        risk: 53.5,
        homes_exposed: 325,
        drain_count: 3,
        mock: true,
      },
      geometry: {
        type: "Polygon",
        coordinates: [
          [
            [3.342, 6.499],
            [3.351, 6.499],
            [3.351, 6.509],
            [3.342, 6.509],
            [3.342, 6.499],
          ],
        ],
      },
    },
  ],
};

export const MOCK_OPTIMISE: OptimiseResponse = {
  plan: [
    {
      crew: "Crew 1",
      order: [
        { drain_id: "DRN-004", eta_min: 5, duration_min: 111 },
        { drain_id: "DRN-003", eta_min: 119, duration_min: 88 },
      ],
    },
    {
      crew: "Crew 2",
      order: [
        { drain_id: "DRN-001", eta_min: 4, duration_min: 106.5 },
        { drain_id: "DRN-007", eta_min: 113, duration_min: 100.2 },
      ],
    },
  ],
  homes_protected_estimate: 525,
  risk_reduced: 252.8,
  unscheduled: ["DRN-002"],
  assumptions: {
    travel_speed_kmh: 15,
    note: "MOCK offline fallback — heuristic estimate only.",
  },
};

export const MOCK_SIMULATE: SimulateResponse = {
  zones_before: MOCK_ZONES,
  zones_after: {
    ...MOCK_ZONES,
    features: MOCK_ZONES.features.map((f) => ({
      ...f,
      properties: { ...f.properties, risk: Math.round(f.properties.risk * 0.4 * 10) / 10 },
    })),
  },
  summary: {
    rainfall_mm: 42,
    cleaned_count: 3,
    avg_risk_before: 57.7,
    avg_risk_after: 23.1,
    homes_protected_estimate: 437,
    note: "MOCK offline fallback — heuristic estimate only.",
  },
};

export const MOCK_IMPACT: ImpactResponse = {
  drains_cleared: 1,
  homes_protected_estimate: 38,
  waste_removed_kg_estimate: 15.0,
  assumptions: {
    drain_volume_assumption_kg: 75,
    note: "MOCK offline fallback — heuristic estimates only.",
  },
};
