"""Deterministic 435x450 km (1 km x 1 km) grid model for Sri Lanka in UTM Zone 44N."""

from __future__ import annotations

import math
import re
from typing import Any

from .projection import utm44n_to_wgs84, wgs84_to_utm44n

COLS = 435
ROWS = 450
TOTAL_CELLS = COLS * ROWS  # 195,750
CELL_SIZE_M = 1000.0
SECTOR_CELLS = 50
SECTOR_COLS = math.ceil(COLS / SECTOR_CELLS)  # 9
SECTOR_ROWS = math.ceil(ROWS / SECTOR_CELLS)  # 9

ORIGIN_EASTING_M = 250000.0
ORIGIN_NORTHING_M = 646000.0
MAX_EASTING_M = ORIGIN_EASTING_M + COLS * CELL_SIZE_M  # 685,000 m
MAX_NORTHING_M = ORIGIN_NORTHING_M + ROWS * CELL_SIZE_M  # 1,096,000 m

_CELL_ID_RE = re.compile(r"^LK_R(\d{3})_C(\d{3})$")


def validate_row_col(row: int, col: int) -> None:
    """Validate that (row, col) falls inside the 450x435 grid."""
    if not (0 <= row < ROWS):
        raise ValueError(f"Row {row} out of bounds [0, {ROWS - 1}].")
    if not (0 <= col < COLS):
        raise ValueError(f"Col {col} out of bounds [0, {COLS - 1}].")


def cell_id(row: int, col: int) -> str:
    """Return canonical cell identifier `LK_R{row:03d}_C{col:03d}`."""
    validate_row_col(row, col)
    return f"LK_R{row:03d}_C{col:03d}"


def parse_cell_id(cid: str) -> tuple[int, int]:
    """Parse `LK_Rxxx_Cyyy` into `(row, col)` and validate grid bounds."""
    match = _CELL_ID_RE.match(cid.strip())
    if not match:
        raise ValueError(f"Invalid cell ID '{cid}'. Expected format LK_Rxxx_Cyyy.")
    row, col = int(match.group(1)), int(match.group(2))
    validate_row_col(row, col)
    return (row, col)


def sector_id(row: int, col: int) -> str:
    """Return macro-sector identifier `S_{srow:02d}_{scol:02d}` (50x50 km blocks)."""
    validate_row_col(row, col)
    return f"S_{row // SECTOR_CELLS:02d}_{col // SECTOR_CELLS:02d}"


def cell_from_utm(easting: float, northing: float) -> tuple[int, int]:
    """Map UTM Zone 44N coordinates (meters) to `(row, col)`."""
    if not (ORIGIN_EASTING_M <= easting < MAX_EASTING_M):
        raise ValueError(
            f"Easting {easting:.2f} m outside grid [{ORIGIN_EASTING_M}, {MAX_EASTING_M})."
        )
    if not (ORIGIN_NORTHING_M <= northing < MAX_NORTHING_M):
        raise ValueError(
            f"Northing {northing:.2f} m outside grid [{ORIGIN_NORTHING_M}, {MAX_NORTHING_M})."
        )
    col = int((easting - ORIGIN_EASTING_M) // CELL_SIZE_M)
    row = int((northing - ORIGIN_NORTHING_M) // CELL_SIZE_M)
    return (row, col)


def cell_from_latlon(lat: float, lon: float) -> tuple[int, int]:
    """Map WGS84 (lat, lon) in degrees to `(row, col)`."""
    easting, northing = wgs84_to_utm44n(lat, lon)
    return cell_from_utm(easting, northing)


def cell_bounds(row: int, col: int) -> dict[str, Any]:
    """Compute exact UTM and WGS84 bounds, center, and polygon corners for `(row, col)`."""
    validate_row_col(row, col)
    e_min = ORIGIN_EASTING_M + col * CELL_SIZE_M
    e_max = e_min + CELL_SIZE_M
    n_min = ORIGIN_NORTHING_M + row * CELL_SIZE_M
    n_max = n_min + CELL_SIZE_M

    sw_lat, sw_lon = utm44n_to_wgs84(e_min, n_min)
    se_lat, se_lon = utm44n_to_wgs84(e_max, n_min)
    ne_lat, ne_lon = utm44n_to_wgs84(e_max, n_max)
    nw_lat, nw_lon = utm44n_to_wgs84(e_min, n_max)
    c_lat, c_lon = utm44n_to_wgs84((e_min + e_max) * 0.5, (n_min + n_max) * 0.5)

    return {
        "cell_id": cell_id(row, col),
        "row": row,
        "col": col,
        "sector_id": sector_id(row, col),
        "utm": {
            "epsg": 32644,
            "easting_min": e_min,
            "easting_max": e_max,
            "northing_min": n_min,
            "northing_max": n_max,
        },
        "wgs84": {
            "center_lat": round(c_lat, 7),
            "center_lon": round(c_lon, 7),
            "south": round(min(sw_lat, se_lat), 7),
            "north": round(max(nw_lat, ne_lat), 7),
            "west": round(min(sw_lon, nw_lon), 7),
            "east": round(max(se_lon, ne_lon), 7),
            "corners": [
                [round(sw_lon, 7), round(sw_lat, 7)],
                [round(se_lon, 7), round(se_lat, 7)],
                [round(ne_lon, 7), round(ne_lat, 7)],
                [round(nw_lon, 7), round(nw_lat, 7)],
            ],
        },
    }


def cells_in_bbox(south: float, west: float, north: float, east: float) -> list[tuple[int, int]]:
    """Return sorted list of `(row, col)` cells intersecting a WGS84 bounding box."""
    if south > north or west > east:
        raise ValueError("Invalid bbox: ensure south <= north and west <= east.")

    corners = [
        wgs84_to_utm44n(south, west),
        wgs84_to_utm44n(south, east),
        wgs84_to_utm44n(north, west),
        wgs84_to_utm44n(north, east),
    ]
    e_min = min(c[0] for c in corners)
    e_max = max(c[0] for c in corners)
    n_min = min(c[1] for c in corners)
    n_max = max(c[1] for c in corners)

    col_start = max(0, int((e_min - ORIGIN_EASTING_M) // CELL_SIZE_M))
    col_end = min(COLS - 1, int((e_max - ORIGIN_EASTING_M) // CELL_SIZE_M))
    row_start = max(0, int((n_min - ORIGIN_NORTHING_M) // CELL_SIZE_M))
    row_end = min(ROWS - 1, int((n_max - ORIGIN_NORTHING_M) // CELL_SIZE_M))

    if col_start > col_end or row_start > row_end:
        return []

    return [(r, c) for r in range(row_start, row_end + 1) for c in range(col_start, col_end + 1)]


def cells_around_latlon(lat: float, lon: float, radius_km: float) -> list[tuple[int, int]]:
    """Return all `(row, col)` cells whose centers are within `radius_km` of `(lat, lon)`."""
    if radius_km < 0:
        raise ValueError("radius_km must be >= 0.")

    center_e, center_n = wgs84_to_utm44n(lat, lon)
    center_row, center_col = cell_from_utm(center_e, center_n)
    if radius_km == 0:
        return [(center_row, center_col)]

    radius_m = radius_km * 1000.0
    cell_radius = int(math.ceil(radius_km)) + 1

    results: list[tuple[int, int]] = []
    r_lo = max(0, center_row - cell_radius)
    r_hi = min(ROWS - 1, center_row + cell_radius)
    c_lo = max(0, center_col - cell_radius)
    c_hi = min(COLS - 1, center_col + cell_radius)

    for r in range(r_lo, r_hi + 1):
        cn = ORIGIN_NORTHING_M + (r + 0.5) * CELL_SIZE_M
        dn = cn - center_n
        for c in range(c_lo, c_hi + 1):
            ce = ORIGIN_EASTING_M + (c + 0.5) * CELL_SIZE_M
            de = ce - center_e
            if math.hypot(de, dn) <= radius_m + (CELL_SIZE_M * 0.5):
                results.append((r, c))

    return results
