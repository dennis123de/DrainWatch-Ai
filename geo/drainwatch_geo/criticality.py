"""Per-drain downstream building exposure & criticality stub (GEO-05)."""

from pathlib import Path


def compute_criticality(
    drains_path: Path,
    buildings_path: Path,
    catchments_path: Path,
    rel_elev_m: float,
    out_dir: Path,
) -> Path:
    """Compute homes_exposed and normalised criticality [0,1] per drain."""
    # TODO (GEO-05): count downstream low-lying buildings and normalise within AOI
    target = out_dir / "drains.geojson"
    print(
        f"[STUB] compute_criticality: drains={drains_path}, buildings={buildings_path}, "
        f"catchments={catchments_path}, rel_elev_m={rel_elev_m} -> {target}"
    )
    return target
