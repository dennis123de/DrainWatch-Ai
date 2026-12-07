export type BlockageType =
  | "plastic"
  | "sediment"
  | "mixed"
  | "vegetation"
  | "other"
  | "none";

export type DrainStatus = "reported" | "scheduled" | "cleared" | "unverified";

export interface RiskBreakdown {
  severity: number;
  criticality: number;
  rainfall: number;
}

export interface Drain {
  id: string;
  lat: number;
  lon: number;
  name?: string | null;
  severity: number | null;
  blockage_type: BlockageType;
  confidence: number;
  homes_exposed: number;
  criticality: number;
  risk: number;
  risk_breakdown: RiskBreakdown;
  status: DrainStatus;
  last_report_at?: string | null;
  mock: boolean;
}

export interface ReportCreateResponse {
  report_id: string;
  drain_id: string | null;
  severity: number;
  blockage_type: BlockageType;
  confidence: number;
  reason: string;
  needs_review: boolean;
  new_risk: number;
  rank_before: number | null;
  rank_after: number | null;
  mock: boolean;
}

export interface OptimisedStop {
  drain_id: string;
  eta_min: number;
  duration_min: number;
}

export interface CrewPlan {
  crew: string;
  order: OptimisedStop[];
}

export interface OptimiseResponse {
  plan: CrewPlan[];
  homes_protected_estimate: number;
  risk_reduced: number;
  unscheduled: string[];
  assumptions: Record<string, string | number>;
}

export interface ZoneFeature {
  type: "Feature";
  properties: {
    id: string;
    name: string;
    risk: number;
    homes_exposed: number;
    drain_count?: number;
    mock?: boolean;
  };
  geometry: {
    type: "Polygon";
    coordinates: number[][][];
  };
}

export interface ZonesGeoJSON {
  type: "FeatureCollection";
  features: ZoneFeature[];
}

export interface SimulateResponse {
  zones_before: ZonesGeoJSON;
  zones_after: ZonesGeoJSON;
  summary: {
    rainfall_mm: number;
    cleaned_count: number;
    avg_risk_before: number;
    avg_risk_after: number;
    homes_protected_estimate: number;
    note: string;
  };
}

export interface ImpactResponse {
  drains_cleared: number;
  homes_protected_estimate: number;
  waste_removed_kg_estimate: number;
  assumptions: Record<string, string | number>;
}
