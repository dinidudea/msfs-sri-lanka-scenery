"""Build MSFS 2020 + 2024 assets (12 3-LOD glTF models, textures, ZL20 CGL, BGL XML) for Ruwanweli Maha Seya."""

from __future__ import annotations

import argparse
import json
import math
import sys
import uuid
from pathlib import Path
from typing import Any

import numpy as np

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.scenery.aerial_cgl import build_feathered_zl20_cgl_tiles
from tools.scenery.build_ruwanwelisaya_preview import (
    COMPOUND_HEADING_DEG,
    ORIGIN_LAT,
    ORIGIN_LON,
    OSM_PLACEMENTS,
    _ruwanweli_materials,
    generate_ruwanweli_pbr_textures,
)
from tools.scenery.gltf_builder import GltfModelBuilder, MacroLightDef, write_model_xml

PKG_SOURCES = REPO_ROOT / "msfs-project" / "PackageSources"
MODELLIB_DIR = PKG_SOURCES / "modelLib"
TEXTURE_DIR = MODELLIB_DIR / "texture"
DATA_DIR = PKG_SOURCES / "data"
CGL_TILES_DIR = PKG_SOURCES / "CGL" / "aerial_images"
AERIAL_META_PATH = REPO_ROOT / "grid" / "ruwanwelisaya_aerial_metadata.json"

_NS = uuid.UUID("c2e94170-6a8f-441b-9c3d-82e7a1305411")

TERRACE_Y = 2.20
WELI_Y = 0.25

# Precinct & East Dhathu Mandiraya bounding polygons for feathered ZL20 aerial orthophoto
RUWANWELI_CGL_POLYGONS: list[list[tuple[float, float]]] = [
    [
        (8.35118, 80.39515),
        (8.35124, 80.39798),
        (8.34886, 80.39802),
        (8.34882, 80.39518),
        (8.35118, 80.39515),
    ]
]


def _guid(name: str) -> str:
    return "{" + str(uuid.uuid5(_NS, name)).upper() + "}"


def _add_wahalkada(b: GltfModelBuilder, angle_rad: float, dist: float, y0: float, detail: bool) -> None:
    cx = dist * math.cos(angle_rad)
    cz = dist * math.sin(angle_rad)
    yaw = -angle_rad + math.pi * 0.5

    b.add_rotated_box(7, cx, y0 + 0.6, cz, 12.8, 1.8, 4.6, yaw, uv_tile_m=3.0)
    b.add_rotated_box(2, cx, y0 + 2.6, cz, 11.4, 2.4, 3.6, yaw, uv_tile_m=2.5)
    b.add_rotated_box(2, cx, y0 + 4.5, cz, 9.4, 1.6, 2.8, yaw, uv_tile_m=2.5)
    b.add_rotated_box(0, cx, y0 + 5.9, cz, 7.2, 1.3, 2.1, yaw, uv_tile_m=2.5)
    b.add_rotated_box(2, cx, y0 + 7.0, cz, 4.6, 1.0, 1.5, yaw, uv_tile_m=2.0)

    if detail:
        ux, uz = math.cos(yaw), -math.sin(yaw)
        fx, fz = math.cos(angle_rad), math.sin(angle_rad)
        for side in (-1.0, 1.0):
            b.add_rotated_box(2, cx + side * 6.0 * ux, y0 + 2.5, cz + side * 6.0 * uz, 1.2, 5.0, 1.8, yaw, uv_tile_m=2.0)
            b.add_rotated_box(
                2,
                cx + side * 4.5 * ux + fx * 1.4,
                y0 + 4.6,
                cz + side * 4.5 * uz + fz * 1.4,
                0.72,
                9.2,
                0.72,
                yaw,
                uv_tile_m=1.5,
            )
        b.add_rotated_box(3, cx + fx * 2.9, y0 + 0.55, cz + fz * 2.9, 8.8, 1.1, 1.8, yaw, uv_tile_m=2.0)


def _export_with_lods(base_name: str, builders_by_lod: list[tuple[int, int, GltfModelBuilder]]) -> dict[str, Any]:
    guid = _guid(base_name)
    lods_meta: list[tuple[int, str]] = []
    for lod_idx, min_size, b in builders_by_lod:
        filename = f"{base_name}_LOD{lod_idx}.gltf"
        b.write(MODELLIB_DIR / filename)
        lods_meta.append((min_size, filename))
    write_model_xml(MODELLIB_DIR / f"{base_name}.xml", guid, lods_meta)
    return {"name": base_name, "guid": guid}


def build_main_stupa_model() -> dict[str, Any]:
    base_name = "lk_r277_c183_ruwanweli_stupa"
    mats = _ruwanweli_materials()
    y0 = TERRACE_Y

    lod_specs = [
        (0, 35, 64, 32, True, True),
        (1, 8, 32, 16, True, True),
        (2, 0, 16, 10, False, True),
    ]
    built: list[tuple[int, int, GltfModelBuilder]] = []

    for lod_idx, min_size, seg, rings, detail, add_lights in lod_specs:
        b = GltfModelBuilder(mats)
        # Foundation extends well into terrace (-0.3m) so snapToGround has zero gap
        b.add_frustum(7, 46.2, 45.8, -0.3, y0 + 1.2, segments=seg, cap_top=True)

        pesavalalu = [
            (45.2, 44.5, y0 + 1.2, y0 + 3.4),
            (43.7, 43.0, y0 + 3.4, y0 + 5.6),
            (42.2, 41.5, y0 + 5.6, y0 + 7.8),
        ]
        for rb, rt, yb, yt in pesavalalu:
            b.add_frustum(0, rb, rt, yb, yt, segments=seg, cap_top=True)
            if detail:
                b.add_frustum(2, rb + 0.35, rb + 0.15, yt - 0.35, yt + 0.05, segments=seg, cap_top=True)

        for k in range(4):
            _add_wahalkada(b, k * (math.pi * 0.5), 42.8, y0, detail=detail)

        b.add_canonical_stupa_dome(
            0, shape="bubbulakara", radius=41.5, y_base=y0 + 7.8, height=41.5, rings=rings, segments=seg
        )

        # Hathares Kotuwa
        b.add_box(0, 0.0, y0 + 52.1, 0.0, 21.4, 11.8, 21.4, uv_tile_m=4.0)
        b.add_box(0, 0.0, y0 + 46.6, 0.0, 22.8, 1.3, 22.8, uv_tile_m=3.0)
        b.add_box(0, 0.0, y0 + 57.9, 0.0, 22.6, 1.1, 22.6, uv_tile_m=3.0)
        if detail:
            for ang in (0.0, math.pi * 0.5, math.pi, 1.5 * math.pi):
                dx = math.sin(ang) * 10.75
                dz = math.cos(ang) * 10.75
                ux, uz = math.cos(ang), -math.sin(ang)
                b.add_rotated_box(2, dx, y0 + 52.3, dz, 16.4, 7.6, 0.45, ang, uv_tile_m=2.5)
                for p_off in np.linspace(-7.4, 7.4, 7):
                    if abs(float(p_off)) < 1.8:
                        continue
                    b.add_rotated_box(
                        0, dx + float(p_off) * ux, y0 + 52.3, dz + float(p_off) * uz, 0.65, 7.2, 0.72, ang, uv_tile_m=1.5
                    )
                b.add_rotated_box(0, dx * 1.015, y0 + 52.3, dz * 1.015, 2.8, 2.8, 0.55, ang, uv_tile_m=1.5)
                b.add_rotated_box(2, dx * 1.022, y0 + 52.3, dz * 1.022, 1.7, 1.7, 0.60, ang + math.pi * 0.25, uv_tile_m=1.5)

        # Devata Kotuwa
        b.add_frustum(0, 6.9, 6.6, y0 + 58.3, y0 + 66.2, segments=max(12, seg // 2), cap_top=True)
        if detail:
            for k in range(16):
                ang = k * (2.0 * math.pi / 16.0)
                b.add_rotated_box(0, 6.75 * math.sin(ang), y0 + 62.2, 6.75 * math.cos(ang), 0.72, 6.6, 0.72, ang, uv_tile_m=1.5)
        b.add_frustum(0, 7.3, 6.9, y0 + 65.8, y0 + 66.6, segments=max(12, seg // 2), cap_top=True)

        # Whitewashed Koth Karalla with 13 rings on LOD0/LOD1
        b.add_frustum(0, 6.3, 1.20, y0 + 66.6, y0 + 95.0, segments=max(12, seg // 2), cap_top=True)
        if detail:
            n_rings = 13
            for i in range(n_rings):
                t = i / n_rings
                ry = y0 + 67.1 + t * 26.8
                r_base = 6.3 * (1.0 - t) + 1.20 * t
                r_lip = r_base + 0.55 * (1.0 - 0.55 * t)
                b.add_frustum(0, r_lip, r_lip * 0.94, ry, ry + 1.15, segments=max(12, seg // 2), cap_top=True)
                b.add_frustum(2, r_lip * 0.99, r_lip * 0.92, ry - 0.12, ry + 0.05, segments=max(12, seg // 2))

        # Gilded Ran Kotha + crystal Chuda Manikyaya
        b.add_frustum(1, 1.85, 1.35, y0 + 95.0, y0 + 96.4, segments=16, cap_top=True)
        b.add_frustum(1, 1.35, 0.26, y0 + 96.4, y0 + 101.6, segments=16, cap_top=True)
        b.add_frustum(9, 0.42, 0.04, y0 + 101.6, y0 + 103.0, segments=12, cap_top=True)

        if add_lights:
            b.add_light(
                MacroLightDef(
                    name="chuda_manikyaya_beacon",
                    translation=(0.0, y0 + 102.6, 0.0),
                    color=(1.0, 0.90, 0.55),
                    intensity=4500.0,
                    cone_angle=360.0,
                    has_simmetry=True,
                    day_night_cycle=True,
                )
            )
            for k, (lx, lz) in enumerate([(45.0, 0.0), (-45.0, 0.0), (0.0, 45.0), (0.0, -45.0)]):
                b.add_light(
                    MacroLightDef(
                        name=f"dome_floodlight_{k}",
                        translation=(lx, y0 + 14.0, lz),
                        color=(1.0, 0.86, 0.62),
                        intensity=2200.0,
                        cone_angle=360.0,
                        has_simmetry=True,
                        day_night_cycle=True,
                    )
                )

        built.append((lod_idx, min_size, b))

    return _export_with_lods(base_name, built)


def build_salapatala_model() -> dict[str, Any]:
    base_name = "lk_r277_c183_ruwanweli_salapatala"
    mats = _ruwanweli_materials()
    half = 73.0
    terrace_top = TERRACE_Y
    wall_y0 = WELI_Y
    wall_top = terrace_top + 1.55
    wall_h = wall_top - wall_y0
    wall_mid_y = (wall_y0 + wall_top) * 0.5
    gap_half = 5.5
    seg_len = half - gap_half
    seg_center = (half + gap_half) * 0.5

    half_wall_coords: list[float] = []
    for half_sign in (-1.0, 1.0):
        for c in np.linspace(half_sign * (gap_half + 1.15), half_sign * (half - 1.35), 43):
            half_wall_coords.append(float(c))

    lod_specs = [
        (0, 50, True, True),    # All 344 sculpted elephants + cardinal stair steps
        (1, 15, False, True),   # Continuous relief frieze + stairs
        (2, 1, False, False),   # Clean courtyard & parapet silhouette
    ]
    built: list[tuple[int, int, GltfModelBuilder]] = []

    for lod_idx, min_size, full_elephants, add_stairs in lod_specs:
        b = GltfModelBuilder(mats)
        b.add_box(3, 0.0, (-2.5 + terrace_top) * 0.5, 0.0, half * 2.0, terrace_top + 2.5, half * 2.0, uv_tile_m=6.0)

        for sign in (-1.0, 1.0):
            for x_side in (-1.0, 1.0):
                b.add_box(0, x_side * seg_center, wall_mid_y, sign * (half - 0.55), seg_len, wall_h, 1.1, uv_tile_m=3.0)
            for z_side in (-1.0, 1.0):
                b.add_box(0, sign * (half - 0.55), wall_mid_y, z_side * seg_center, 1.1, wall_h, seg_len, uv_tile_m=3.0)

        if full_elephants:
            for coord in half_wall_coords:
                for sign_z in (-1.0, 1.0):
                    ez = sign_z * (half + 0.20)
                    b.add_box(0, coord, 1.48, ez, 1.02, 1.75, 0.72, uv_tile_m=2.0)
                    b.add_box(0, coord, 2.38, ez + sign_z * 0.25, 0.74, 0.65, 0.56, uv_tile_m=1.5)
                    b.add_box(0, coord, 1.55, ez + sign_z * 0.56, 0.24, 1.18, 0.26, uv_tile_m=1.5)
                    for tusk_s in (-0.24, 0.24):
                        b.add_box(2, coord + tusk_s, 1.88, ez + sign_z * 0.60, 0.08, 0.14, 0.40, uv_tile_m=1.0)
                for sign_x in (-1.0, 1.0):
                    ex = sign_x * (half + 0.20)
                    b.add_box(0, ex, 1.48, coord, 0.72, 1.75, 1.02, uv_tile_m=2.0)
                    b.add_box(0, ex + sign_x * 0.25, 2.38, coord, 0.56, 0.65, 0.74, uv_tile_m=1.5)
                    b.add_box(0, ex + sign_x * 0.56, 1.55, coord, 0.26, 1.18, 0.24, uv_tile_m=1.5)
                    for tusk_s in (-0.24, 0.24):
                        b.add_box(2, ex + sign_x * 0.60, 1.88, coord + tusk_s, 0.40, 0.14, 0.08, uv_tile_m=1.0)
        else:
            for sign in (-1.0, 1.0):
                for s2 in (-1.0, 1.0):
                    b.add_box(0, s2 * seg_center, 1.5, sign * (half + 0.15), seg_len, 1.65, 0.45, uv_tile_m=2.0)
                    b.add_box(0, sign * (half + 0.15), 1.5, s2 * seg_center, 0.45, 1.65, seg_len, uv_tile_m=2.0)

        if add_stairs:
            for k in range(4):
                ang = k * math.pi * 0.5
                fx, fz = math.cos(ang), math.sin(ang)
                yaw = -ang + math.pi * 0.5
                for s_idx in range(6):
                    frac = s_idx / 6.0
                    sy = terrace_top - frac * (terrace_top - 0.35)
                    d = half + 0.4 + s_idx * 0.95
                    b.add_rotated_box(7, d * fx, sy * 0.5, d * fz, 10.6, sy, 1.1, yaw, uv_tile_m=2.0)
                ux, uz = math.cos(yaw), -math.sin(yaw)
                for side in (-1.0, 1.0):
                    b.add_rotated_box(
                        2, (half + 2.8) * fx + side * 5.6 * ux, 1.55, (half + 2.8) * fz + side * 5.6 * uz, 0.85, 2.6, 5.8, yaw, uv_tile_m=2.0
                    )

        built.append((lod_idx, min_size, b))

    return _export_with_lods(base_name, built)


def build_weli_maluwa_model() -> dict[str, Any]:
    base_name = "lk_r277_c183_ruwanweli_weli_maluwa"
    mats = _ruwanweli_materials()
    w, d = 196.0, 202.0
    hx, hz = w * 0.5, d * 0.5
    gap = 6.5

    built: list[tuple[int, int, GltfModelBuilder]] = []
    for lod_idx, min_size in [(0, 50), (1, 15), (2, 1)]:
        b = GltfModelBuilder(mats)
        b.add_box(4, 0.0, -1.1, 0.0, w, 2.7, d, uv_tile_m=10.0)
        for sign in (-1.0, 1.0):
            seg_x = hx - gap
            cx_seg = (hx + gap) * 0.5
            for side in (-1.0, 1.0):
                b.add_box(0, side * cx_seg, 1.15, sign * (hz - 0.4), seg_x, 1.8, 0.8, uv_tile_m=3.0)
            seg_z = hz - gap
            cz_seg = (hz + gap) * 0.5
            for side in (-1.0, 1.0):
                b.add_box(0, sign * (hx - 0.4), 1.15, side * cz_seg, 0.8, 1.8, seg_z, uv_tile_m=3.0)
        built.append((lod_idx, min_size, b))
    return _export_with_lods(base_name, built)


def build_corner_chaitya_model() -> dict[str, Any]:
    base_name = "lk_r277_c183_ruwanweli_corner_chaitya"
    mats = _ruwanweli_materials()
    y0 = TERRACE_Y
    built: list[tuple[int, int, GltfModelBuilder]] = []

    for lod_idx, min_size, seg, rings, detail in [
        (0, 45, 32, 16, True),
        (1, 15, 18, 10, True),
        (2, 1, 10, 6, False),
    ]:
        b = GltfModelBuilder(mats)
        b.add_frustum(7, 5.8, 5.65, -0.3, y0 + 0.9, segments=seg, cap_top=True)
        b.add_frustum(0, 5.5, 5.1, y0 + 0.9, y0 + 2.3, segments=seg, cap_top=True)
        b.add_canonical_stupa_dome(0, shape="bubbulakara", radius=4.9, y_base=y0 + 2.3, height=4.9, rings=rings, segments=seg)
        b.add_box(0, 0.0, y0 + 7.6, 0.0, 2.6, 1.6, 2.6, uv_tile_m=2.0)
        b.add_frustum(0, 0.90, 0.84, y0 + 8.4, y0 + 9.4, segments=max(8, seg // 2), cap_top=True)
        b.add_frustum(0, 0.82, 0.22, y0 + 9.4, y0 + 12.8, segments=max(8, seg // 2), cap_top=True)
        if detail:
            for i in range(7):
                t = i / 7.0
                ry = y0 + 9.5 + t * 3.1
                rr = 0.82 * (1.0 - t) + 0.22 * t + 0.09
                b.add_frustum(0, rr, rr * 0.95, ry, ry + 0.24, segments=max(8, seg // 2), cap_top=True)
        b.add_frustum(1, 0.25, 0.05, y0 + 12.8, y0 + 14.3, segments=10, cap_top=True)
        b.add_frustum(9, 0.08, 0.02, y0 + 14.3, y0 + 14.6, segments=8, cap_top=True)
        built.append((lod_idx, min_size, b))

    return _export_with_lods(base_name, built)


def build_nissankamala_model() -> dict[str, Any]:
    base_name = "lk_r277_c183_ruwanweli_nissankamala"
    mats = _ruwanweli_materials()
    y0 = TERRACE_Y
    built: list[tuple[int, int, GltfModelBuilder]] = []

    for lod_idx, min_size, seg, rings in [(0, 45, 24, 10), (1, 15, 16, 8), (2, 1, 10, 6)]:
        b = GltfModelBuilder(mats)
        b.add_box(7, 0.0, (y0 + 1.1 - 0.3) * 0.5, 0.0, 6.1, y0 + 1.4, 6.0, uv_tile_m=2.0)
        b.add_frustum(2, 2.3, 2.1, y0 + 0.9, y0 + 1.8, segments=seg, cap_top=True)
        b.add_canonical_stupa_dome(2, shape="bubbulakara", radius=2.0, y_base=y0 + 1.8, height=2.1, rings=rings, segments=seg)
        b.add_box(2, 0.0, y0 + 4.3, 0.0, 1.1, 0.8, 1.1, uv_tile_m=1.5)
        b.add_frustum(7, 0.45, 0.12, y0 + 4.7, y0 + 6.1, segments=max(8, seg // 2), cap_top=True)
        built.append((lod_idx, min_size, b))

    return _export_with_lods(base_name, built)


def build_shrine_model(
    base_name: str,
    sx: float,
    sz: float,
    wall_h: float,
    y_offset: float,
    double_tier: bool,
) -> dict[str, Any]:
    mats = _ruwanweli_materials()
    built: list[tuple[int, int, GltfModelBuilder]] = []

    for lod_idx, min_size, pillars in [(0, 45, True), (1, 15, True), (2, 1, False)]:
        b = GltfModelBuilder(mats)
        skirt_bottom = -1.5
        plinth_top = y_offset + 0.7
        b.add_box(
            7,
            0.0,
            (skirt_bottom + plinth_top) * 0.5,
            0.0,
            sx + 1.2,
            plinth_top - skirt_bottom,
            sz + 1.2,
            uv_tile_m=3.0,
        )
        b.add_box(5, 0.0, plinth_top + wall_h * 0.5, 0.0, sx, wall_h, sz, uv_tile_m=3.5)

        if pillars:
            nx = max(2, int(round(sx / 3.2)))
            nz = max(2, int(round(sz / 3.2)))
            for i in range(nx + 1):
                px = -sx * 0.5 + (i / nx) * sx
                for sz_sign in (-1.0, 1.0):
                    b.add_box(2, px, plinth_top + wall_h * 0.5, sz_sign * (sz * 0.5 + 0.35), 0.38, wall_h, 0.38, uv_tile_m=2.0)
            for k in range(nz + 1):
                pz = -sz * 0.5 + (k / nz) * sz
                for sx_sign in (-1.0, 1.0):
                    b.add_box(2, sx_sign * (sx * 0.5 + 0.35), plinth_top + wall_h * 0.5, pz, 0.38, wall_h, 0.38, uv_tile_m=2.0)

        eave_y = plinth_top + wall_h
        if double_tier:
            lower_h = max(1.6, min(sx, sz) * 0.22)
            b.add_hip_roof(6, 0.0, eave_y, 0.0, sx + 0.8, sz + 0.8, lower_h, overhang=0.65, uv_tile_m=2.6)
            b.add_box(5, 0.0, eave_y + lower_h * 0.75, 0.0, sx * 0.58, 1.2, sz * 0.58, uv_tile_m=2.5)
            upper_h = max(1.4, lower_h * 0.85)
            b.add_hip_roof(6, 0.0, eave_y + lower_h * 0.75 + 0.6, 0.0, sx * 0.62, sz * 0.62, upper_h, overhang=0.45, uv_tile_m=2.2)
            finial_y = eave_y + lower_h * 0.75 + 0.6 + upper_h
        else:
            rh = max(1.6, min(sx, sz) * 0.25)
            b.add_hip_roof(6, 0.0, eave_y, 0.0, sx + 0.6, sz + 0.6, rh, overhang=0.55, uv_tile_m=2.6)
            finial_y = eave_y + rh

        if pillars:
            ridge_span = max(0.5, abs(sx - sz) * 0.28)
            for offset in (-ridge_span, ridge_span):
                fx = offset if sx >= sz else 0.0
                fz = 0.0 if sx >= sz else offset
                b.add_frustum(1, 0.24, 0.04, finial_y - 0.1, finial_y + 0.9, segments=10, center_x=fx, center_z=fz, cap_top=True)

        built.append((lod_idx, min_size, b))

    return _export_with_lods(base_name, built)


def build_north_pond_model() -> dict[str, Any]:
    base_name = "lk_r277_c183_ruwanweli_north_pond"
    mats = _ruwanweli_materials()
    built: list[tuple[int, int, GltfModelBuilder]] = []

    for lod_idx, min_size, seg in [(0, 45, 32), (1, 15, 20), (2, 1, 12)]:
        b = GltfModelBuilder(mats)
        b.add_frustum(7, 7.2, 6.9, -1.5, 0.45, segments=seg, cap_top=True)
        b.add_frustum(3, 6.7, 6.2, 0.20, 0.55, segments=seg, cap_top=True)
        b.add_disc(8, radius=5.8, y=0.58, segments=seg, up=True)
        built.append((lod_idx, min_size, b))

    return _export_with_lods(base_name, built)


def write_scenery_xml(guids: dict[str, str]) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    xml_path = DATA_DIR / "lk_r277_c183_ruwanwelisaya.xml"

    placements = [
        ("lk_r277_c183_ruwanweli_weli_maluwa", 8.350040, 80.396380, COMPOUND_HEADING_DEG, "Weli Maluwa Courtyard"),
        ("lk_r277_c183_ruwanweli_salapatala", ORIGIN_LAT, ORIGIN_LON, COMPOUND_HEADING_DEG, "Salapatala Maluwa and Eth Paura"),
        ("lk_r277_c183_ruwanweli_stupa", ORIGIN_LAT, ORIGIN_LON, COMPOUND_HEADING_DEG, "Ruwanweli Maha Seya Stupa"),
        ("lk_r277_c183_ruwanweli_corner_chaitya", *OSM_PLACEMENTS["corner_nw"], COMPOUND_HEADING_DEG, "Northwestern Corner Chaitya"),
        ("lk_r277_c183_ruwanweli_corner_chaitya", *OSM_PLACEMENTS["corner_ne"], COMPOUND_HEADING_DEG, "Northeastern Corner Chaitya"),
        ("lk_r277_c183_ruwanweli_corner_chaitya", *OSM_PLACEMENTS["corner_sw"], COMPOUND_HEADING_DEG, "Southwestern Corner Chaitya"),
        ("lk_r277_c183_ruwanweli_corner_chaitya", *OSM_PLACEMENTS["corner_se"], COMPOUND_HEADING_DEG, "Southeastern Corner Chaitya"),
        ("lk_r277_c183_ruwanweli_nissankamala", *OSM_PLACEMENTS["nissankamala_stupa"], COMPOUND_HEADING_DEG, "King Nissankamala Stone Stupa"),
        ("lk_r277_c183_ruwanweli_se_hall", *OSM_PLACEMENTS["se_shrine_hall"], 27.0, "SE Shrine Hall"),
        ("lk_r277_c183_ruwanweli_ne_pavilion", *OSM_PLACEMENTS["ne_pavilion"], COMPOUND_HEADING_DEG, "NE Terrace Pavilion"),
        ("lk_r277_c183_ruwanweli_gate", *OSM_PLACEMENTS["west_gate"], 90.0 + COMPOUND_HEADING_DEG, "West Gate"),
        ("lk_r277_c183_ruwanweli_gate", *OSM_PLACEMENTS["north_gate"], COMPOUND_HEADING_DEG, "North Gate"),
        ("lk_r277_c183_ruwanweli_gate", *OSM_PLACEMENTS["east_gate"], 90.0 + COMPOUND_HEADING_DEG, "East Gate"),
        ("lk_r277_c183_ruwanweli_gate", *OSM_PLACEMENTS["south_gate"], COMPOUND_HEADING_DEG, "South Gate"),
        ("lk_r277_c183_ruwanweli_dhathu_mandiraya", *OSM_PLACEMENTS["dhathu_mandiraya"], 0.0, "Dhathu Mandiraya"),
        ("lk_r277_c183_ruwanweli_north_pond", *OSM_PLACEMENTS["north_pond"], 0.0, "Ruwanweliseya North Pond"),
        ("lk_r277_c183_ruwanweli_east_hall", *OSM_PLACEMENTS["east_shrine_hall"], 0.0, "East Precinct Shrine Hall"),
        ("lk_r277_c183_ruwanweli_east_annex", *OSM_PLACEMENTS["east_temple_annex"], 0.0, "East Temple Annex"),
    ]

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<FSData version="9.0">',
        '  <!-- Full exclusion replacing stock MSFS 2020/2024 assets over Ruwanweli Maha Seya sacred precinct -->',
        '  <ExclusionRectangle',
        '      displayName="Ruwanweli Maha Seya Stock Asset Exclusion"',
        '      latitudeMinimum="8.348900"',
        '      latitudeMaximum="8.351150"',
        '      longitudeMinimum="80.395250"',
        '      longitudeMaximum="80.397900"',
        '      excludeAllObjects="TRUE" />',
        '',
        '  <!-- Sacred compound flatten + clear stock autogen buildings and trees -->',
        '  <Polygon displayName="Ruwanweli Maha Seya Compound Flatten and Clearing" altitude="87.500000">',
        f'    <Attribute name="UniqueGUID" guid="{{359C73E8-06BE-4FB2-ABCB-EC942F7761D0}}" type="GUID" value="{_guid("poly_ruwanweli_flatten")}"/>',
        '    <Attribute name="FlattenFalloff" guid="{5548FDB5-2267-4328-8E6F-FD0A45ADEC8F}" type="FLOAT32" value="30.000000"/>',
        '    <Attribute name="FlattenMode" guid="{065E9D4D-6984-4D2A-91FD-3C33C4F53B22}" type="UINT8" value="1"/>',
        '    <Attribute name="ExcludeDetectedBuildings" guid="{5C1A2387-1F07-47DF-A569-962CF6258E55}" type="UINT8" value="1"/>',
        '    <Attribute name="VegetationScale" guid="{6A043F59-E6F2-4117-A2E4-D510E7317C29}" type="UINT32" value="0"/>',
        '    <Attribute name="VegetationDensity" guid="{41EFF715-C392-4B31-A457-50A504353A90}" type="UINT32" value="0"/>',
        '    <Vertex lat="8.351100" lon="80.395300"/>',
        '    <Vertex lat="8.351100" lon="80.397850"/>',
        '    <Vertex lat="8.348950" lon="80.397850"/>',
        '    <Vertex lat="8.348950" lon="80.395300"/>',
        '  </Polygon>',
        '',
    ]

    for idx, (model_key, lat, lon, heading, disp) in enumerate(placements):
        lines.extend(
            [
                f'  <SceneryObject displayName="{disp}" instanceId="{_guid(f"inst_{idx}_{model_key}")}" lat="{lat:.6f}" lon="{lon:.6f}" alt="0.000" pitch="0.0" bank="0.0" heading="{heading:.2f}" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE" imageComplexity="NORMAL">',
                f'    <LibraryObject name="{guids[model_key]}" scale="1.000"/>',
                '  </SceneryObject>',
            ]
        )

    lines.extend(
        [
            '',
            '  <!-- In-Sim & World Map POI Marker -->',
            f'  <LandmarkLocation instanceId="{_guid("poi_ruwanweli_maha_seya")}" displayName="Ruwanweli Maha Seya" lat="{ORIGIN_LAT:.6f}" lon="{ORIGIN_LON:.6f}" alt="108.000" name="Ruwanweli Maha Seya" type="POI" offset="15.0" owner="dinidu"/>',
            '</FSData>',
            '',
        ]
    )

    xml_path.write_text("\n".join(lines), encoding="utf-8")
    return xml_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Ruwanweli Maha Seya MSFS scenery assets.")
    parser.add_argument("--refresh-aerial", action="store_true", help="Force re-download of Esri aerial tiles")
    args = parser.parse_args()

    print("1/4 Generating Anuradhapura PBR textures in PackageSources/modelLib/texture...")
    generate_ruwanweli_pbr_textures(TEXTURE_DIR)

    print("2/4 Building 12 Ruwanweli Maha Seya 3-LOD glTF models...")
    models = [
        build_main_stupa_model(),
        build_salapatala_model(),
        build_weli_maluwa_model(),
        build_corner_chaitya_model(),
        build_nissankamala_model(),
        build_shrine_model("lk_r277_c183_ruwanweli_se_hall", sx=10.6, sz=21.8, wall_h=4.6, y_offset=TERRACE_Y, double_tier=True),
        build_shrine_model("lk_r277_c183_ruwanweli_ne_pavilion", sx=9.0, sz=8.1, wall_h=3.6, y_offset=TERRACE_Y, double_tier=False),
        build_shrine_model("lk_r277_c183_ruwanweli_gate", sx=9.8, sz=6.8, wall_h=4.2, y_offset=WELI_Y, double_tier=True),
        build_shrine_model("lk_r277_c183_ruwanweli_dhathu_mandiraya", sx=10.2, sz=20.2, wall_h=4.5, y_offset=0.0, double_tier=True),
        build_shrine_model("lk_r277_c183_ruwanweli_east_hall", sx=18.5, sz=18.8, wall_h=4.2, y_offset=0.0, double_tier=True),
        build_shrine_model("lk_r277_c183_ruwanweli_east_annex", sx=22.0, sz=12.0, wall_h=3.8, y_offset=0.0, double_tier=False),
        build_north_pond_model(),
    ]
    guids = {m["name"]: m["guid"] for m in models}

    if AERIAL_META_PATH.is_file() and not args.refresh_aerial:
        meta = json.loads(AERIAL_META_PATH.read_text(encoding="utf-8"))
        qks = meta.get("quadkeys", [])
        if qks and all((CGL_TILES_DIR / f"{qk}.png").is_file() for qk in qks):
            print(f"3/4 Keeping existing {len(qks)} Ruwanweli ZL20 quadkey PNG tiles.")
        else:
            args.refresh_aerial = True
    else:
        args.refresh_aerial = True

    if args.refresh_aerial:
        print("3/4 Fetching Esri Z18 aerial tiles & merging ZL20 quadkey PNGs into PackageSources/CGL...")
        meta = build_feathered_zl20_cgl_tiles(
            polygons_latlon=RUWANWELI_CGL_POLYGONS,
            output_tiles_dir=CGL_TILES_DIR,
            metadata_path=AERIAL_META_PATH,
            clear_existing=False,
        )
        print(f"    Added {meta['target_tile_count']} Ruwanweli ZL20 quadkey PNG tiles.")

    print("4/4 Writing MSFS scenery XML (stock asset exclusions + compound placements)...")
    xml_path = write_scenery_xml(guids)
    print(f"    Wrote {xml_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
