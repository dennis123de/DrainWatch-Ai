"""Greedy crew route optimiser (docs/RISK_MODEL.md)."""

from app.config import get_settings
from app.models import Drain
from app.schemas import CrewPlan, GeoPoint, OptimisedStop, OptimiseOut
from app.services.matching import haversine_km
from app.services.risk import clamp, compute_risk


def estimate_cleanup_minutes(severity: float | None) -> float:
    settings = get_settings()
    s = clamp((severity or 0.0) / 100.0)
    return round(settings.CLEANUP_BASE_MIN + settings.CLEANUP_SEVERITY_MIN * s, 1)


def optimise_crews(
    drains: list[Drain],
    crews: int,
    hours: float,
    rainfall_mm: float,
    start: GeoPoint | None = None,
) -> OptimiseOut:
    """Assign blocked drains greedily by value per minute within each crew's budget."""
    settings = get_settings()
    budget_min = hours * 60.0
    r = clamp(rainfall_mm / max(settings.RAIN_REF_MM, 1e-6))

    candidates = [d for d in drains if (d.severity or 0) > 0 and d.status != "cleared"]
    if crews <= 0 or not candidates:
        return OptimiseOut(
            plan=[],
            homes_protected_estimate=0,
            risk_reduced=0.0,
            unscheduled=sorted(d.id for d in candidates),
            assumptions={
                "travel_speed_kmh": settings.TRAVEL_SPEED_KMH,
                "cleanup_base_min": settings.CLEANUP_BASE_MIN,
                "cleanup_severity_min": settings.CLEANUP_SEVERITY_MIN,
                "note": "Heuristic estimate only, not hydraulic modelling.",
            },
        )

    default_lat = sum(d.lat for d in candidates) / len(candidates)
    default_lon = sum(d.lon for d in candidates) / len(candidates)
    origin_lat = start.lat if start else default_lat
    origin_lon = start.lon if start else default_lon

    remaining = {d.id: d for d in candidates}
    plans: list[CrewPlan] = []
    homes_protected = 0
    risk_reduced = 0.0

    for idx in range(crews):
        cur_lat, cur_lon = origin_lat, origin_lon
        elapsed = 0.0
        stops: list[OptimisedStop] = []

        while remaining:
            best_id = None
            best_priority = None
            best_travel = 0.0
            best_dur = 0.0

            for did, d in remaining.items():
                dist_km = haversine_km(cur_lat, cur_lon, d.lat, d.lon)
                travel_min = (dist_km / max(settings.TRAVEL_SPEED_KMH, 1e-6)) * 60.0
                dur_min = estimate_cleanup_minutes(d.severity)
                total_min = travel_min + dur_min
                if elapsed + total_min > budget_min:
                    continue
                s = clamp((d.severity or 0.0) / 100.0)
                value = (
                    d.homes_exposed * s * (settings.RISK_RAIN_BASE + settings.RISK_RAIN_WEIGHT * r)
                )
                score = value / max(total_min, 1.0)
                priority = (-score, travel_min, did)
                if best_priority is None or priority < best_priority:
                    best_priority = priority
                    best_id = did
                    best_travel = travel_min
                    best_dur = dur_min

            if best_id is None:
                break

            chosen = remaining.pop(best_id)
            elapsed += best_travel
            stops.append(
                OptimisedStop(
                    drain_id=chosen.id,
                    eta_min=round(elapsed, 1),
                    duration_min=best_dur,
                )
            )
            elapsed += best_dur
            cur_lat, cur_lon = chosen.lat, chosen.lon
            homes_protected += chosen.homes_exposed
            drain_risk, _ = compute_risk(chosen.severity, chosen.criticality, rainfall_mm)
            risk_reduced += drain_risk

        plans.append(CrewPlan(crew=f"Crew {idx + 1}", order=stops))

    return OptimiseOut(
        plan=plans,
        homes_protected_estimate=homes_protected,
        risk_reduced=round(risk_reduced, 1),
        unscheduled=sorted(remaining),
        assumptions={
            "travel_speed_kmh": settings.TRAVEL_SPEED_KMH,
            "cleanup_base_min": settings.CLEANUP_BASE_MIN,
            "cleanup_severity_min": settings.CLEANUP_SEVERITY_MIN,
            "note": "Heuristic estimate only, not hydraulic modelling.",
        },
    )
