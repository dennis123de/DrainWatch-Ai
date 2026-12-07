"""Unit tests for the heuristic flood-risk index formula."""

from app.services.risk import compute_risk


def test_zero_severity_scores_zero() -> None:
    risk, breakdown = compute_risk(severity=0.0, criticality=1.0, forecast_24h_mm=100.0)
    assert risk == 0.0
    assert breakdown.severity == 0.0


def test_none_severity_scores_zero() -> None:
    risk, _ = compute_risk(severity=None, criticality=0.9, forecast_24h_mm=50.0)
    assert risk == 0.0


def test_no_rain_scales_by_base_weight() -> None:
    # s=1.0, c=1.0 -> (0.25+0.75)=1.0, r=0 -> (0.30+0)=0.30 -> risk=30.0
    risk, breakdown = compute_risk(severity=100.0, criticality=1.0, forecast_24h_mm=0.0)
    assert risk == 30.0
    assert breakdown.rainfall == 0.0


def test_max_inputs_score_100() -> None:
    risk, breakdown = compute_risk(severity=100.0, criticality=1.0, forecast_24h_mm=50.0)
    assert risk == 100.0
    assert breakdown.severity == 1.0
    assert breakdown.criticality == 1.0
    assert breakdown.rainfall == 1.0
