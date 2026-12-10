"""D8 flow routing, accumulation, catchments, and QA exports."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import TYPE_CHECKING

from drainwatch_geo.config import GeoConfig
from drainwatch_geo.qa import render_flow_qa

if TYPE_CHECKING:
    import numpy as np


D8_OFFSETS = {
    64: (-1, 0),
    128: (-1, 1),
    1: (0, 1),
    2: (1, 1),
    4: (1, 0),
    8: (1, -1),
    16: (0, -1),
    32: (-1, -1),
}
D8_NODATA_CODES = {-1, -2}


def _accumulate_d8(
    flow_direction: np.ndarray,
    valid: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, list[list[int]]]:
    """Accumulate upstream cell counts without relying on removed NumPy APIs."""
    import numpy as np

    if flow_direction.shape != valid.shape:
        raise ValueError("Flow direction and valid-data mask must have the same shape")

    height, width = flow_direction.shape
    valid_flat = valid.ravel()
    flow_flat = flow_direction.ravel()
    supported_codes = np.array([*D8_OFFSETS, *D8_NODATA_CODES])
    unsupported = valid_flat & ~np.isin(flow_flat, supported_codes)
    if np.any(unsupported):
        codes = np.unique(flow_flat[unsupported]).tolist()
        raise ValueError(f"Flow direction raster contains unsupported codes: {codes}")

    downstream = np.full(flow_flat.size, -1, dtype=np.int64)
    indegree = np.zeros(flow_flat.size, dtype=np.int32)
    for code, (delta_row, delta_column) in D8_OFFSETS.items():
        rows, columns = np.where(valid & (flow_direction == code))
        next_rows = rows + delta_row
        next_columns = columns + delta_column
        in_bounds = (
            (next_rows >= 0) & (next_rows < height) & (next_columns >= 0) & (next_columns < width)
        )
        sources = rows[in_bounds] * width + columns[in_bounds]
        destinations = next_rows[in_bounds] * width + next_columns[in_bounds]
        flows_to_valid = valid_flat[destinations]
        sources = sources[flows_to_valid]
        destinations = destinations[flows_to_valid]
        downstream[sources] = destinations
        np.add.at(indegree, destinations, 1)

    upstream: list[list[int]] = [[] for _ in range(flow_flat.size)]
    for source, destination in enumerate(downstream):
        if destination >= 0:
            upstream[destination].append(source)

    pending = deque(np.flatnonzero(valid_flat & (indegree == 0)).tolist())
    accumulation = np.zeros(flow_flat.size, dtype=np.int64)
    accumulation[valid_flat] = 1
    processed = 0
    while pending:
        source = pending.popleft()
        processed += 1
        destination = downstream[source]
        if destination >= 0:
            accumulation[destination] += accumulation[source]
            indegree[destination] -= 1
            if indegree[destination] == 0:
                pending.append(int(destination))

    valid_count = int(np.count_nonzero(valid_flat))
    if processed != valid_count:
        raise RuntimeError(
            f"D8 flow graph contains a cycle ({valid_count - processed} cell(s) unresolved)"
        )

    return accumulation.reshape(flow_direction.shape), downstream, upstream


def _upstream_cells(outlet: int, upstream: list[list[int]]) -> np.ndarray:
    import numpy as np

    selected = np.zeros(len(upstream), dtype=bool)
    pending = [outlet]
    while pending:
        cell = pending.pop()
        if selected[cell]:
            continue
        selected[cell] = True
        pending.extend(upstream[cell])
    return selected


def _write_geojson(path: Path, features: list[dict]) -> None:
    path.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": features},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def compute_flow(
    dem_path: Path,
    threshold: int,
    out_dir: Path,
    aoi_path: Path | None = None,
) -> Path:
    """Condition the DEM, derive D8 flow products, and create a satellite QA map."""
    if threshold < 1:
        raise ValueError("Flow accumulation threshold must be at least one cell")
    if not dem_path.is_file():
        raise FileNotFoundError(f"Clipped DEM not found: {dem_path}")

    try:
        import numpy as np
        import rasterio
        from pysheds.grid import Grid
        from rasterio.features import shapes
        from rasterio.transform import xy
        from rasterio.warp import transform, transform_geom
        from shapely.geometry import mapping, shape
        from shapely.ops import unary_union
    except ImportError as exc:
        raise RuntimeError(
            "Flow routing requires the geo spatial extra; install with "
            '`python -m pip install -e "./geo[spatial]"`.'
        ) from exc

    aoi_path = aoi_path or GeoConfig().aoi_path
    buildings_path = out_dir / "buildings.geojson"
    if not buildings_path.is_file():
        raise FileNotFoundError(
            f"Building footprints not found: {buildings_path}; run fetch-buildings first"
        )

    with rasterio.open(dem_path) as source:
        source_profile = source.profile.copy()
        source_transform = source.transform
        source_crs = source.crs
        source_nodata = source.nodata if source.nodata is not None else -32768
        source_data = source.read(1, masked=True)
        valid = ~np.ma.getmaskarray(source_data) & np.isfinite(source_data.data)
    if source_crs is None:
        raise ValueError(f"DEM has no coordinate reference system: {dem_path}")

    grid = Grid.from_raster(str(dem_path))
    elevation = grid.read_raster(str(dem_path))
    pit_filled = grid.fill_pits(elevation)
    depression_filled = grid.fill_depressions(pit_filled)
    conditioned = grid.resolve_flats(depression_filled)
    flow_direction = np.asarray(grid.flowdir(conditioned))
    accumulation, downstream, upstream = _accumulate_d8(flow_direction, valid)

    height, width = flow_direction.shape
    edge = np.zeros(flow_direction.shape, dtype=bool)
    edge[0, :] = True
    edge[-1, :] = True
    edge[:, 0] = True
    edge[:, -1] = True
    outlets = np.flatnonzero(
        valid.ravel() & edge.ravel() & (downstream < 0) & (accumulation.ravel() >= threshold)
    )
    if not outlets.size:
        raise ValueError(
            "No AOI-edge outlet meets the accumulation threshold; inspect the DEM "
            "and threshold before claiming catchments"
        )

    ordered_outlets = sorted(
        (int(outlet) for outlet in outlets),
        key=lambda outlet: (-int(accumulation.ravel()[outlet]), outlet),
    )
    labels = np.zeros(flow_direction.shape, dtype=np.int32)
    outlet_properties: dict[int, dict[str, int | str | bool]] = {}
    for label, outlet in enumerate(ordered_outlets, start=1):
        cells = _upstream_cells(outlet, upstream).reshape(flow_direction.shape)
        if np.any(labels[cells] != 0):
            raise RuntimeError("D8 catchment masks overlap at separate AOI outlets")
        labels[cells] = label
        outlet_properties[label] = {
            "outlet_accumulation_cells": int(accumulation.ravel()[outlet]),
            "outlet_row": outlet // width,
            "outlet_column": outlet % width,
        }

    catchment_parts: dict[int, list] = {}
    for geometry, value in shapes(labels, mask=labels > 0, transform=source_transform):
        catchment_parts.setdefault(int(value), []).append(shape(geometry))

    catchment_features = []
    for label in sorted(catchment_parts):
        geometry = unary_union(catchment_parts[label])
        properties = outlet_properties[label]
        catchment_features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": f"CAT-{label:03d}",
                    "name": f"Provisional flow basin {label:03d}",
                    "flow_accumulation_cells": properties["outlet_accumulation_cells"],
                    "flow_threshold_cells": threshold,
                    "method": "D8 flow direction from depression-filled and flat-resolved DEM",
                    "status": "provisional; requires drainage and imagery QA",
                    "mock": False,
                },
                "geometry": transform_geom(source_crs, "EPSG:4326", mapping(geometry)),
            }
        )

    stream_sources = np.flatnonzero(
        valid.ravel() & (accumulation.ravel() >= threshold) & (downstream >= 0)
    )
    source_x: list[float] = []
    source_y: list[float] = []
    stream_counts: list[int] = []
    for source_cell in stream_sources:
        row, column = divmod(int(source_cell), width)
        destination_row, destination_column = divmod(int(downstream[source_cell]), width)
        x1, y1 = xy(source_transform, row, column, offset="center")
        x2, y2 = xy(source_transform, destination_row, destination_column, offset="center")
        source_x.extend([x1, x2])
        source_y.extend([y1, y2])
        stream_counts.append(int(accumulation.ravel()[source_cell]))

    geographic_x, geographic_y = transform(source_crs, "EPSG:4326", source_x, source_y)
    stream_features = []
    for index, (cell_count, source_index) in enumerate(
        zip(stream_counts, range(0, len(geographic_x), 2), strict=True),
        start=1,
    ):
        stream_features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": f"STR-{index:04d}",
                    "accumulation_cells": cell_count,
                    "threshold_cells": threshold,
                    "method": "D8 segment derived from terrain cells",
                    "mock": False,
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [geographic_x[source_index], geographic_y[source_index]],
                        [geographic_x[source_index + 1], geographic_y[source_index + 1]],
                    ],
                },
            }
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    raster_profile = source_profile.copy()
    raster_profile.pop("blockxsize", None)
    raster_profile.pop("blockysize", None)
    raster_profile.pop("tiled", None)
    raster_profile.update(
        count=1,
        height=height,
        width=width,
        transform=source_transform,
        compress="deflate",
    )

    conditioned_data = np.where(valid, np.asarray(conditioned), source_nodata).astype(np.float32)
    conditioned_profile = raster_profile.copy()
    conditioned_profile.update(dtype="float32", nodata=source_nodata)
    with rasterio.open(out_dir / "dem_conditioned.tif", "w", **conditioned_profile) as output:
        output.write(conditioned_data, 1)

    flow_output = np.where(valid, flow_direction, 0).astype(np.int16)
    flow_profile = raster_profile.copy()
    flow_profile.update(dtype="int16", nodata=0)
    with rasterio.open(out_dir / "flow_direction.tif", "w", **flow_profile) as output:
        output.write(flow_output, 1)

    accumulation_output = np.where(valid, accumulation, 0)
    if np.max(accumulation_output) > np.iinfo(np.uint32).max:
        raise OverflowError("Flow accumulation exceeds the UInt32 GeoTIFF output limit")
    accumulation_profile = raster_profile.copy()
    accumulation_profile.update(dtype="uint32", nodata=0)
    with rasterio.open(
        out_dir / "flow_accumulation.tif",
        "w",
        **accumulation_profile,
    ) as output:
        output.write(accumulation_output.astype(np.uint32), 1)

    catchments_path = out_dir / "catchments.geojson"
    streams_path = out_dir / "streams.geojson"
    _write_geojson(catchments_path, catchment_features)
    _write_geojson(streams_path, stream_features)
    stats_path = out_dir / "flow_stats.json"
    stats_path.write_text(
        json.dumps(
            {
                "method": "D8 terrain routing",
                "flow_accumulation_threshold_cells": threshold,
                "valid_dem_cells": int(np.count_nonzero(valid)),
                "stream_segments": len(stream_features),
                "catchments": len(catchment_features),
                "maximum_accumulation_cells": int(np.max(accumulation)),
                "status": "provisional; manual imagery and drainage QA required",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    render_flow_qa(
        aoi_path,
        catchments_path,
        streams_path,
        buildings_path,
        out_dir / "flow_qa.png",
        threshold,
    )
    print(
        f"Created {len(catchment_features)} provisional catchment(s) and "
        f"{len(stream_features)} stream segment(s) at {out_dir}"
    )
    return catchments_path
