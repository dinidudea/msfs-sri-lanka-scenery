"""Generate deterministic 435x450 km Sri Lanka grid reference files and local SQLite cache."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.grid.model import (
    CELL_SIZE_M,
    COLS,
    MAX_EASTING_M,
    MAX_NORTHING_M,
    ORIGIN_EASTING_M,
    ORIGIN_NORTHING_M,
    ROWS,
    SECTOR_CELLS,
    SECTOR_COLS,
    SECTOR_ROWS,
    TOTAL_CELLS,
    cell_bounds,
    cell_from_latlon,
    cell_id,
    sector_id,
)
from tools.grid.projection import utm44n_to_wgs84

GRID_DIR = REPO_ROOT / "grid"
CACHE_DIR = GRID_DIR / ".cache"
SQLITE_PATH = CACHE_DIR / "cells_195750.sqlite"

# Pure coordinate reference points across Sri Lanka (no scenery content).
_SEED_PLACES: list[dict[str, Any]] = [
    {"id": "VCBI", "name": "Bandaranaike International Airport (Katunayake)", "type": "airport", "icao": "VCBI", "lat": 7.180759, "lon": 79.884117, "default_radius_km": 3.0},
    {"id": "VCRI", "name": "Mattala Rajapaksa International Airport", "type": "airport", "icao": "VCRI", "lat": 6.284467, "lon": 81.124128, "default_radius_km": 3.0},
    {"id": "VCCC", "name": "Colombo Ratmalana Airport", "type": "airport", "icao": "VCCC", "lat": 6.821994, "lon": 79.886208, "default_radius_km": 2.0},
    {"id": "VCCJ", "name": "Jaffna International Airport (Palaly)", "type": "airport", "icao": "VCCJ", "lat": 9.792250, "lon": 80.070028, "default_radius_km": 2.0},
    {"id": "VCCB", "name": "Batticaloa Airport", "type": "airport", "icao": "VCCB", "lat": 7.705283, "lon": 81.677756, "default_radius_km": 2.0},
    {"id": "VCCT", "name": "China Bay Airport (Trincomalee)", "type": "airport", "icao": "VCCT", "lat": 8.538514, "lon": 81.181850, "default_radius_km": 2.0},
    {"id": "VCCK", "name": "Koggala Airport", "type": "airport", "icao": "VCCK", "lat": 5.993744, "lon": 80.320356, "default_radius_km": 2.0},
    {"id": "VCCS", "name": "Sigiriya Air Force Base", "type": "airport", "icao": "VCCS", "lat": 7.956283, "lon": 80.728133, "default_radius_km": 2.0},
    {"id": "VCCW", "name": "Weerawila Airport", "type": "airport", "icao": "VCCW", "lat": 6.254486, "lon": 81.235231, "default_radius_km": 2.0},
    {"id": "VCCH", "name": "Hingurakgoda Air Force Base (Minneriya)", "type": "airport", "icao": "VCCH", "lat": 8.049708, "lon": 80.981508, "default_radius_km": 2.0},
    {"id": "VCCA", "name": "Anuradhapura Air Force Base", "type": "airport", "icao": "VCCA", "lat": 8.301433, "lon": 80.428236, "default_radius_km": 2.0},
    {"id": "VCCV", "name": "Vavuniya Air Force Base", "type": "airport", "icao": "VCCV", "lat": 8.741008, "lon": 80.497942, "default_radius_km": 2.0},
    {"id": "VCCG", "name": "Ampara Airport (Gal Oya)", "type": "airport", "icao": "VCCG", "lat": 7.337167, "lon": 81.625417, "default_radius_km": 2.0},
    {"id": "COLOMBO", "name": "Colombo (Fort / Port City)", "type": "city", "icao": None, "lat": 6.934444, "lon": 79.842778, "default_radius_km": 5.0},
    {"id": "KANDY", "name": "Kandy (Sri Dalada Maligawa / Lake)", "type": "city", "icao": None, "lat": 7.293611, "lon": 80.641389, "default_radius_km": 4.0},
    {"id": "GALLE", "name": "Galle (Fort)", "type": "city", "icao": None, "lat": 6.026667, "lon": 80.217500, "default_radius_km": 3.0},
    {"id": "JAFFNA", "name": "Jaffna (Fort / Lagoon)", "type": "city", "icao": None, "lat": 9.662222, "lon": 80.008056, "default_radius_km": 4.0},
    {"id": "TRINCO", "name": "Trincomalee (Harbor / Koneswaram)", "type": "city", "icao": None, "lat": 8.582500, "lon": 81.245556, "default_radius_km": 4.0},
    {"id": "ANURADHAPURA", "name": "Anuradhapura (Sacred City)", "type": "heritage", "icao": None, "lat": 8.350000, "lon": 80.396389, "default_radius_km": 4.0},
    {"id": "POLONNARUWA", "name": "Polonnaruwa (Ancient City)", "type": "heritage", "icao": None, "lat": 7.940338, "lon": 81.002222, "default_radius_km": 4.0},
    {"id": "SIGIRIYA_ROCK", "name": "Sigiriya Lion Rock", "type": "landmark", "icao": None, "lat": 7.957000, "lon": 80.760278, "default_radius_km": 2.0},
    {"id": "NUWARA_ELIYA", "name": "Nuwara Eliya (Gregory Lake)", "type": "city", "icao": None, "lat": 6.956944, "lon": 80.779167, "default_radius_km": 3.0},
    {"id": "ELLA", "name": "Ella (Nine Arch Bridge)", "type": "landmark", "icao": None, "lat": 6.876810, "lon": 81.060850, "default_radius_km": 2.0},
    {"id": "HAMBANTOTA", "name": "Hambantota (Port)", "type": "city", "icao": None, "lat": 6.120000, "lon": 81.106944, "default_radius_km": 4.0},
    {"id": "MANNAR", "name": "Mannar (Causeway / Fort)", "type": "city", "icao": None, "lat": 8.977222, "lon": 79.914444, "default_radius_km": 3.0},
    {"id": "ADAMS_PEAK", "name": "Sri Pada (Adam's Peak)", "type": "landmark", "icao": None, "lat": 6.809643, "lon": 80.499388, "default_radius_km": 2.0},
    {"id": "DONDRA", "name": "Dondra Head Lighthouse", "type": "landmark", "icao": None, "lat": 5.920000, "lon": 80.590556, "default_radius_km": 1.0},
    {"id": "POINT_PEDRO", "name": "Point Pedro", "type": "landmark", "icao": None, "lat": 9.832500, "lon": 80.214722, "default_radius_km": 1.0},
    {"id": "BARBERYN_ISLAND", "name": "Barberyn Island (Beruwala Lighthouse)", "type": "landmark", "icao": None, "lat": 6.463344, "lon": 79.968327, "default_radius_km": 1.0},
]


def build_grid_spec() -> dict[str, Any]:
    sw = utm44n_to_wgs84(ORIGIN_EASTING_M, ORIGIN_NORTHING_M)
    se = utm44n_to_wgs84(MAX_EASTING_M, ORIGIN_NORTHING_M)
    ne = utm44n_to_wgs84(MAX_EASTING_M, MAX_NORTHING_M)
    nw = utm44n_to_wgs84(ORIGIN_EASTING_M, MAX_NORTHING_M)
    return {
        "schema_version": "1.0.0",
        "name": "Sri Lanka 435x450 km 1 km Reference Grid",
        "crs": {
            "epsg": 32644,
            "name": "WGS 84 / UTM zone 44N",
            "datum": "WGS84",
            "units": "meter",
        },
        "dimensions": {
            "cols_ew": COLS,
            "rows_ns": ROWS,
            "cell_size_m": int(CELL_SIZE_M),
            "width_km": COLS,
            "height_km": ROWS,
            "total_cells": TOTAL_CELLS,
        },
        "origin_utm_sw": {
            "easting_m": int(ORIGIN_EASTING_M),
            "northing_m": int(ORIGIN_NORTHING_M),
        },
        "extent_utm": {
            "easting_min_m": int(ORIGIN_EASTING_M),
            "easting_max_m": int(MAX_EASTING_M),
            "northing_min_m": int(ORIGIN_NORTHING_M),
            "northing_max_m": int(MAX_NORTHING_M),
        },
        "extent_wgs84_corners": {
            "sw": {"lat": round(sw[0], 6), "lon": round(sw[1], 6)},
            "se": {"lat": round(se[0], 6), "lon": round(se[1], 6)},
            "ne": {"lat": round(ne[0], 6), "lon": round(ne[1], 6)},
            "nw": {"lat": round(nw[0], 6), "lon": round(nw[1], 6)},
        },
        "sectors": {
            "sector_cells": SECTOR_CELLS,
            "sector_cols": SECTOR_COLS,
            "sector_rows": SECTOR_ROWS,
            "total_sectors": SECTOR_COLS * SECTOR_ROWS,
            "edge_note": "Eastmost sector column (scol=08) spans 35 km (cols 400..434).",
        },
        "naming": {
            "cell_id_pattern": "LK_R{row:03d}_C{col:03d}",
            "sector_id_pattern": "S_{srow:02d}_{scol:02d}",
            "indexing": "row 0..449 South->North, col 0..434 West->East",
        },
    }


def build_sectors_geojson() -> dict[str, Any]:
    features: list[dict[str, Any]] = []
    for srow in range(SECTOR_ROWS):
        r0 = srow * SECTOR_CELLS
        r1 = min(ROWS, r0 + SECTOR_CELLS)
        n_min = ORIGIN_NORTHING_M + r0 * CELL_SIZE_M
        n_max = ORIGIN_NORTHING_M + r1 * CELL_SIZE_M
        for scol in range(SECTOR_COLS):
            c0 = scol * SECTOR_CELLS
            c1 = min(COLS, c0 + SECTOR_CELLS)
            e_min = ORIGIN_EASTING_M + c0 * CELL_SIZE_M
            e_max = ORIGIN_EASTING_M + c1 * CELL_SIZE_M

            sw = utm44n_to_wgs84(e_min, n_min)
            se = utm44n_to_wgs84(e_max, n_min)
            ne = utm44n_to_wgs84(e_max, n_max)
            nw = utm44n_to_wgs84(e_min, n_max)

            sid = f"S_{srow:02d}_{scol:02d}"
            features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "sector_id": sid,
                        "srow": srow,
                        "scol": scol,
                        "row_start": r0,
                        "row_end": r1 - 1,
                        "col_start": c0,
                        "col_end": c1 - 1,
                        "cell_count": (r1 - r0) * (c1 - c0),
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[
                            [round(sw[1], 6), round(sw[0], 6)],
                            [round(se[1], 6), round(se[0], 6)],
                            [round(ne[1], 6), round(ne[0], 6)],
                            [round(nw[1], 6), round(nw[0], 6)],
                            [round(sw[1], 6), round(sw[0], 6)],
                        ]],
                    },
                }
            )

    return {
        "type": "FeatureCollection",
        "name": "Sri_Lanka_50km_Sectors",
        "features": features,
    }


def build_places_index() -> dict[str, Any]:
    enriched: list[dict[str, Any]] = []
    for place in _SEED_PLACES:
        row, col = cell_from_latlon(place["lat"], place["lon"])
        cid = cell_id(row, col)
        sid = sector_id(row, col)
        enriched.append(
            {
                **place,
                "cell_id": cid,
                "row": row,
                "col": col,
                "sector_id": sid,
            }
        )
    return {
        "schema_version": "1.0.0",
        "description": "Coordinate reference gazetteer mapping key Sri Lanka places to 435x450 grid cells (no scenery content).",
        "places": enriched,
    }


def build_sqlite_cache(db_path: Path = SQLITE_PATH) -> int:
    """Materialize all 195,750 cell references into a local indexed SQLite cache."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE cells (
                cell_id TEXT PRIMARY KEY,
                row INTEGER NOT NULL,
                col INTEGER NOT NULL,
                sector_id TEXT NOT NULL,
                easting_min REAL NOT NULL,
                northing_min REAL NOT NULL,
                easting_max REAL NOT NULL,
                northing_max REAL NOT NULL,
                center_lat REAL NOT NULL,
                center_lon REAL NOT NULL,
                south REAL NOT NULL,
                west REAL NOT NULL,
                north REAL NOT NULL,
                east REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'unpopulated'
            )
            """
        )

        batch: list[tuple[Any, ...]] = []
        for r in range(ROWS):
            for c in range(COLS):
                b = cell_bounds(r, c)
                utm = b["utm"]
                wgs = b["wgs84"]
                batch.append(
                    (
                        b["cell_id"],
                        r,
                        c,
                        b["sector_id"],
                        utm["easting_min"],
                        utm["northing_min"],
                        utm["easting_max"],
                        utm["northing_max"],
                        wgs["center_lat"],
                        wgs["center_lon"],
                        wgs["south"],
                        wgs["west"],
                        wgs["north"],
                        wgs["east"],
                        "unpopulated",
                    )
                )
            if len(batch) >= 5000:
                cur.executemany(
                    "INSERT INTO cells VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    batch,
                )
                batch.clear()

        if batch:
            cur.executemany(
                "INSERT INTO cells VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                batch,
            )

        cur.execute("CREATE INDEX idx_cells_row_col ON cells (row, col)")
        cur.execute("CREATE INDEX idx_cells_sector ON cells (sector_id)")
        cur.execute("CREATE INDEX idx_cells_lat_lon ON cells (center_lat, center_lon)")
        conn.commit()

        count = cur.execute("SELECT COUNT(*) FROM cells").fetchone()[0]
        return int(count)
    finally:
        conn.close()


def main() -> None:
    GRID_DIR.mkdir(parents=True, exist_ok=True)

    spec_path = GRID_DIR / "grid_spec.json"
    spec_path.write_text(json.dumps(build_grid_spec(), indent=2) + "\n", encoding="utf-8")

    sectors_path = GRID_DIR / "sectors.geojson"
    sectors_path.write_text(json.dumps(build_sectors_geojson(), indent=2) + "\n", encoding="utf-8")

    places_path = GRID_DIR / "places_index.json"
    places_path.write_text(json.dumps(build_places_index(), indent=2) + "\n", encoding="utf-8")

    active_path = GRID_DIR / "active_cells.json"
    if not active_path.exists():
        active_path.write_text(
            json.dumps(
                {
                    "schema_version": "1.0.0",
                    "description": "Registry of grid cells with authored scenery (populated on demand).",
                    "cells": {},
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    count = build_sqlite_cache()
    print(f"Generated grid references in {GRID_DIR}")
    print(f"  - grid_spec.json ({COLS}x{ROWS} = {TOTAL_CELLS} cells)")
    print(f"  - sectors.geojson ({SECTOR_COLS * SECTOR_ROWS} macro-sectors)")
    print(f"  - places_index.json ({len(_SEED_PLACES)} reference locations)")
    print(f"  - active_cells.json (initialized)")
    print(f"  - {SQLITE_PATH.relative_to(REPO_ROOT)} ({count} indexed rows)")


if __name__ == "__main__":
    main()
