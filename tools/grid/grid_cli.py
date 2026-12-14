"""CLI for inspecting and querying the 435x450 km Sri Lanka scenery grid."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.grid.generate_references import SQLITE_PATH, build_sqlite_cache
from tools.grid.model import (
    CELL_SIZE_M,
    COLS,
    ROWS,
    SECTOR_COLS,
    SECTOR_ROWS,
    TOTAL_CELLS,
    cell_bounds,
    cell_from_latlon,
    cell_id,
    cells_around_latlon,
    cells_in_bbox,
    parse_cell_id,
)

GRID_DIR = REPO_ROOT / "grid"
PLACES_PATH = GRID_DIR / "places_index.json"
ACTIVE_PATH = GRID_DIR / "active_cells.json"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def cmd_stats(_args: argparse.Namespace) -> int:
    active_data = _load_json(ACTIVE_PATH)
    places_data = _load_json(PLACES_PATH)
    active_cells = active_data.get("cells", {})
    payload = {
        "grid_dimensions": f"{COLS}x{ROWS} km",
        "cell_size_m": int(CELL_SIZE_M),
        "total_cells": TOTAL_CELLS,
        "sectors": SECTOR_COLS * SECTOR_ROWS,
        "reference_places": len(places_data.get("places", [])),
        "active_cells": len(active_cells),
        "sqlite_cache_present": SQLITE_PATH.exists(),
    }
    print(json.dumps(payload, indent=2))
    return 0


def cmd_build_db(_args: argparse.Namespace) -> int:
    count = build_sqlite_cache()
    print(f"Rebuilt {SQLITE_PATH} with {count} cells.")
    return 0


def cmd_lookup(args: argparse.Namespace) -> int:
    if args.cell:
        row, col = parse_cell_id(args.cell)
        info = cell_bounds(row, col)
        if args.radius_km is not None and args.radius_km > 0:
            wgs = info["wgs84"]
            nearby = cells_around_latlon(wgs["center_lat"], wgs["center_lon"], args.radius_km)
            info["nearby_cells"] = [cell_id(r, c) for r, c in nearby]
            info["nearby_count"] = len(nearby)
        print(json.dumps(info, indent=2))
        return 0

    if args.lat is not None and args.lon is not None:
        row, col = cell_from_latlon(args.lat, args.lon)
        info = cell_bounds(row, col)
        if args.radius_km is not None and args.radius_km > 0:
            nearby = cells_around_latlon(args.lat, args.lon, args.radius_km)
            info["nearby_cells"] = [cell_id(r, c) for r, c in nearby]
            info["nearby_count"] = len(nearby)
        print(json.dumps(info, indent=2))
        return 0

    if args.place:
        q = args.place.strip().lower()
        places = _load_json(PLACES_PATH).get("places", [])
        matches = [
            p
            for p in places
            if q in p["id"].lower()
            or q in p["name"].lower()
            or (p.get("icao") and q == p["icao"].lower())
        ]
        if not matches:
            print(f"No reference place matching '{args.place}' in {PLACES_PATH}.", file=sys.stderr)
            return 1

        results: list[dict[str, Any]] = []
        for match in matches:
            radius = args.radius_km if args.radius_km is not None else match.get("default_radius_km", 1.0)
            row, col = cell_from_latlon(match["lat"], match["lon"])
            bounds = cell_bounds(row, col)
            nearby = cells_around_latlon(match["lat"], match["lon"], radius)
            results.append(
                {
                    "place": match,
                    "primary_cell": bounds,
                    "radius_km": radius,
                    "cells_in_radius": [cell_id(r, c) for r, c in nearby],
                    "cells_count": len(nearby),
                }
            )
        print(json.dumps(results[0] if len(results) == 1 else results, indent=2))
        return 0

    print("Provide --cell, --lat/--lon, or --place.", file=sys.stderr)
    return 2


def cmd_bbox(args: argparse.Namespace) -> int:
    coords = cells_in_bbox(args.south, args.west, args.north, args.east)
    out = {
        "bbox": {
            "south": args.south,
            "west": args.west,
            "north": args.north,
            "east": args.east,
        },
        "count": len(coords),
        "cells": [cell_id(r, c) for r, c in coords],
    }
    print(json.dumps(out, indent=2))
    return 0


def cmd_register_cell(args: argparse.Namespace) -> int:
    row, col = parse_cell_id(args.cell_id)
    cid = cell_id(row, col)
    active = _load_json(ACTIVE_PATH)
    cells = active.setdefault("cells", {})
    categories = [c.strip() for c in args.categories.split(",") if c.strip()] if args.categories else []
    cells[cid] = {
        "row": row,
        "col": col,
        "status": args.status,
        "categories": categories,
        "notes": args.notes or "",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_json(ACTIVE_PATH, active)
    print(f"Registered {cid} as '{args.status}' in {ACTIVE_PATH}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sri Lanka 435x450 km MSFS Grid CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("stats", help="Show grid summary statistics")
    sub.add_parser("build-db", help="Rebuild the 195,750-cell local SQLite index")

    p_lookup = sub.add_parser("lookup", help="Look up grid cell(s) by cell ID, lat/lon, or place name")
    p_lookup.add_argument("--cell", help="Cell ID, e.g. LK_R000_C000")
    p_lookup.add_argument("--lat", type=float, help="WGS84 latitude")
    p_lookup.add_argument("--lon", type=float, help="WGS84 longitude")
    p_lookup.add_argument("--place", help="Place name or ICAO code, e.g. Mattala or VCRI")
    p_lookup.add_argument("--radius-km", type=float, default=None, help="Include all cells within radius (km)")

    p_bbox = sub.add_parser("bbox", help="List all cells intersecting a WGS84 bounding box")
    p_bbox.add_argument("--south", type=float, required=True)
    p_bbox.add_argument("--west", type=float, required=True)
    p_bbox.add_argument("--north", type=float, required=True)
    p_bbox.add_argument("--east", type=float, required=True)

    p_reg = sub.add_parser("register-cell", help="Register or update an authored cell in active_cells.json")
    p_reg.add_argument("cell_id", help="Cell ID, e.g. LK_R123_C045")
    p_reg.add_argument("--status", required=True, choices=["planned", "wip", "built", "published"])
    p_reg.add_argument("--categories", default="", help="Comma-separated standard IDs")
    p_reg.add_argument("--notes", default="", help="Short description")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    handlers = {
        "stats": cmd_stats,
        "build-db": cmd_build_db,
        "lookup": cmd_lookup,
        "bbox": cmd_bbox,
        "register-cell": cmd_register_cell,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
