"""Unit tests for the 435x450 km Sri Lanka UTM Zone 44N grid reference system."""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.grid.generate_references import SQLITE_PATH, build_sqlite_cache
from tools.grid.model import (
    COLS,
    ROWS,
    TOTAL_CELLS,
    cell_bounds,
    cell_from_latlon,
    cell_id,
    cells_around_latlon,
    cells_in_bbox,
    parse_cell_id,
    sector_id,
)
from tools.grid.projection import utm44n_to_wgs84, wgs84_to_utm44n


class TestGridSystem(unittest.TestCase):
    def test_dimensions_and_spec(self) -> None:
        self.assertEqual(COLS, 435)
        self.assertEqual(ROWS, 450)
        self.assertEqual(TOTAL_CELLS, 195750)

        spec = json.loads((REPO_ROOT / "grid" / "grid_spec.json").read_text(encoding="utf-8"))
        self.assertEqual(spec["dimensions"]["total_cells"], 195750)
        self.assertEqual(spec["sectors"]["total_sectors"], 81)

        sectors = json.loads((REPO_ROOT / "grid" / "sectors.geojson").read_text(encoding="utf-8"))
        self.assertEqual(len(sectors["features"]), 81)
        total_sector_cells = sum(f["properties"]["cell_count"] for f in sectors["features"])
        self.assertEqual(total_sector_cells, 195750)

    def test_utm44n_roundtrip_accuracy(self) -> None:
        test_coords = [
            (6.934444, 79.842778),  # Colombo
            (6.284467, 81.124128),  # Mattala
            (9.792250, 80.070028),  # Jaffna Palaly
            (7.705283, 81.677756),  # Batticaloa
            (5.920000, 80.590556),  # Dondra Head
            (9.832500, 80.214722),  # Point Pedro
            (7.293611, 80.641389),  # Kandy
            (8.582500, 81.245556),  # Trincomalee
            (6.809643, 80.499388),  # Adam's Peak
            (7.957000, 80.760278),  # Sigiriya
        ]
        for lat, lon in test_coords:
            e, n = wgs84_to_utm44n(lat, lon)
            lat2, lon2 = utm44n_to_wgs84(e, n)
            e2, n2 = wgs84_to_utm44n(lat2, lon2)
            self.assertLess(abs(e - e2), 0.001)
            self.assertLess(abs(n - n2), 0.001)

    def test_places_index_all_within_grid(self) -> None:
        places_data = json.loads((REPO_ROOT / "grid" / "places_index.json").read_text(encoding="utf-8"))
        places = places_data["places"]
        self.assertGreaterEqual(len(places), 25)
        for p in places:
            row, col = cell_from_latlon(p["lat"], p["lon"])
            self.assertEqual(p["cell_id"], cell_id(row, col))
            self.assertEqual(p["sector_id"], sector_id(row, col))
            self.assertEqual(parse_cell_id(p["cell_id"]), (row, col))

    def test_cell_bounds_and_spatial_queries(self) -> None:
        b = cell_bounds(0, 0)
        self.assertEqual(b["cell_id"], "LK_R000_C000")
        self.assertEqual(b["sector_id"], "S_00_00")

        # Mattala radius query returns primary cell + neighbors
        nearby = cells_around_latlon(6.284467, 81.124128, 2.0)
        mattala_rc = cell_from_latlon(6.284467, 81.124128)
        self.assertIn(mattala_rc, nearby)
        self.assertGreater(len(nearby), 5)

        bbox_cells = cells_in_bbox(6.27, 81.11, 6.30, 81.14)
        self.assertIn(mattala_rc, bbox_cells)

    def test_sqlite_cache_row_count(self) -> None:
        if SQLITE_PATH.exists():
            db_path = SQLITE_PATH
        else:
            tmp_dir = Path(tempfile.mkdtemp())
            db_path = tmp_dir / "cells.sqlite"
            build_sqlite_cache(db_path)

        conn = sqlite3.connect(str(db_path))
        try:
            count = conn.execute("SELECT COUNT(*) FROM cells").fetchone()[0]
            self.assertEqual(count, 195750)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
