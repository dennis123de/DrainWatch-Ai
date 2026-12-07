"""Heuristic flood-risk index calculation (docs/RISK_MODEL.md)."""

from app.config import get_settings
from app.schemas import RiskBreakdown


def clamp(val: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, val))


def compute_risk(
    severity: float | None,
    criticality: float,
    forecast_24h_mm: float,
) -> tuple[float, RiskBreakdown]:
    """Return (risk_score_0_100, RiskBreakdown) using configured heuristic weights."""
    settings = get_settings()
    s = clamp((severity or 0.0) / 100.0)
    c = clamp(criticality)
    r = clamp(forecast_24h_mm / max(settings.RAIN_REF_MM, 1e-6))

    crit_term = settings.RISK_CRIT_BASE + settings.RISK_CRIT_WEIGHT * c
    rain_term = settings.RISK_RAIN_BASE + settings.RISK_RAIN_WEIGHT * r
    risk = round(100.0 * s * crit_term * rain_term, 1)

    return risk, RiskBreakdown(
        severity=round(s, 3),
        criticality=round(c, 3),
        rainfall=round(r, 3),
    )
