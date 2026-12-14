"""Assemble and optionally open a Blender 5.3 preview of Barberyn Island."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from PIL import Image

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.grid.projection import wgs84_to_utm44n
from tools.scenery.aerial_cgl import TILE_SIZE, _download_esri_tile, latlon_to_tile_xy

DEFAULT_BLENDER = Path(r"C:\X\blender\blender.exe")
SCENERY_XML = REPO_ROOT / "msfs-project" / "PackageSources" / "data" / "lk_r068_c135_barberyn_island.xml"
MODELLIB_DIR = REPO_ROOT / "msfs-project" / "PackageSources" / "modelLib"
CACHE_DIR = REPO_ROOT / "grid" / ".cache"

ORIGIN_LAT = 6.463344
ORIGIN_LON = 79.968327


def _tile_xy_to_latlon_nw(tx: int, ty: int, zoom: int) -> tuple[float, float]:
    n = float(1 << zoom)
    lon = tx / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1.0 - 2.0 * ty / n)))
    return (math.degrees(lat_rad), lon)


def _guid_to_lod0_map(modellib_dir: Path) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    for xml_path in sorted(modellib_dir.glob("*.xml")):
        root = ET.parse(xml_path).getroot()
        guid = root.attrib.get("guid", "").upper()
        lod0 = root.find("./LODS/LOD")
        if guid and lod0 is not None:
            gltf_name = lod0.attrib["ModelFile"]
            mapping[guid] = modellib_dir / gltf_name
    return mapping


def _build_ground_reference(out_png: Path, origin_e: float, origin_n: float) -> dict[str, float]:
    zoom = 18
    tx0, ty0 = latlon_to_tile_xy(6.4650, 79.9670, zoom)
    tx1, ty1 = latlon_to_tile_xy(6.4612, 79.9712, zoom)

    mosaic = Image.new("RGB", ((tx1 - tx0 + 1) * TILE_SIZE, (ty1 - ty0 + 1) * TILE_SIZE))
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            mosaic.paste(_download_esri_tile(tx, ty, zoom), ((tx - tx0) * TILE_SIZE, (ty - ty0) * TILE_SIZE))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    mosaic.save(out_png, format="PNG")

    lat_n, lon_w = _tile_xy_to_latlon_nw(tx0, ty0, zoom)
    lat_s, lon_e = _tile_xy_to_latlon_nw(tx1 + 1, ty1 + 1, zoom)
    e_min, n_min = wgs84_to_utm44n(lat_s, lon_w)
    e_max, n_max = wgs84_to_utm44n(lat_n, lon_e)

    return {
        "x_min": e_min - origin_e,
        "x_max": e_max - origin_e,
        "y_min": n_min - origin_n,
        "y_max": n_max - origin_n,
    }


def build_scene_manifest() -> Path:
    origin_e, origin_n = wgs84_to_utm44n(ORIGIN_LAT, ORIGIN_LON)
    guid_map = _guid_to_lod0_map(MODELLIB_DIR)

    ground_png = CACHE_DIR / "barberyn_ground_ref.png"
    ground_bounds = _build_ground_reference(ground_png, origin_e, origin_n)

    root = ET.parse(SCENERY_XML).getroot()
    placements: list[dict[str, Any]] = []
    for obj in root.findall("./SceneryObject"):
        lib = obj.find("./LibraryObject")
        if lib is None:
            continue
        guid = lib.attrib["name"].upper()
        gltf_path = guid_map.get(guid)
        if gltf_path is None or not gltf_path.is_file():
            continue
        lat = float(obj.attrib["lat"])
        lon = float(obj.attrib["lon"])
        heading = float(obj.attrib.get("heading", "0.0"))
        e, n = wgs84_to_utm44n(lat, lon)
        # Approximate cliff elevation drop for SE coastal landing house/jetty
        dz = -10.0 if "landing_house" in gltf_path.name else 0.0
        placements.append(
            {
                "name": obj.attrib.get("displayName", gltf_path.stem),
                "gltf": str(gltf_path),
                "dx": round(e - origin_e, 3),
                "dy": round(n - origin_n, 3),
                "dz": dz,
                "heading": heading,
            }
        )

    manifest = {
        "origin_lat": ORIGIN_LAT,
        "origin_lon": ORIGIN_LON,
        "ground_image": str(ground_png),
        "ground_bounds": ground_bounds,
        "placements": placements,
    }
    manifest_path = CACHE_DIR / "barberyn_scene_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble Barberyn Island scene in Blender.")
    parser.add_argument("--blender", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--no-open", action="store_true", help="Build .blend without launching Blender GUI")
    args = parser.parse_args()

    if not args.blender.is_file():
        print(f"Blender executable not found: {args.blender}", file=sys.stderr)
        return 1

    manifest_path = build_scene_manifest()
    blend_path = CACHE_DIR / "barberyn_island_preview.blend"
    assemble_script = Path(__file__).resolve().parent / "blender_assemble_scene.py"

    cmd = [
        str(args.blender),
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(assemble_script),
        "--",
        str(manifest_path),
        str(blend_path),
    ]
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0 or not blend_path.is_file():
        print("Blender background assembly failed.", file=sys.stderr)
        return res.returncode or 1

    print(f"Saved Blender preview scene: {blend_path}")
    if not args.no_open:
        DETACHED = 0x00000008
        NEW_GROUP = 0x00000200
        subprocess.Popen(
            [str(args.blender), str(blend_path)],
            cwd=str(args.blender.parent),
            creationflags=DETACHED | NEW_GROUP,
        )
        print("Launched Blender GUI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
