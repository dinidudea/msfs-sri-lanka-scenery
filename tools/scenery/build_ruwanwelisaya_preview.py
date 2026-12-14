"""Build OSM-accurate 3D glTF preview models & Blender scene for Ruwanweli Maha Seya."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.grid.projection import wgs84_to_utm44n
from tools.scenery.aerial_cgl import TILE_SIZE, _download_esri_tile, latlon_to_tile_xy
from tools.scenery.gltf_builder import GltfModelBuilder, MacroLightDef, MaterialDef
from tools.scenery.textures import _fbm_noise, _save_pbr_set, generate_srilanka_pbr_textures

DEFAULT_BLENDER = Path(r"C:\X\blender\blender.exe")
PREVIEW_DIR = REPO_ROOT / "grid" / ".cache" / "ruwanwelisaya_preview"
TEXTURE_DIR = PREVIEW_DIR / "texture"
BLEND_OUT = REPO_ROOT / "grid" / ".cache" / "ruwanwelisaya_preview.blend"
RENDER_OUT = PREVIEW_DIR / "render_preview.png"
ASSEMBLE_SCRIPT = REPO_ROOT / "tools" / "scenery" / "blender_assemble_ruwanwelisaya.py"

# Canonical Ruwanweli Maha Seya center (OSM WAY 247453300)
ORIGIN_LAT = 8.349990
ORIGIN_LON = 80.396388
# Compound azimuth measured directly from OSM Eth Paura walls (-2.5 deg CCW = heading -2.5)
COMPOUND_HEADING_DEG = -2.5

# Key real-world coordinates from OSM (lat, lon)
OSM_PLACEMENTS = {
    "corner_nw": (8.350553, 80.395864),
    "corner_ne": (8.350613, 80.396861),
    "corner_sw": (8.349454, 80.395913),
    "corner_se": (8.349499, 80.396900),
    "nissankamala_stupa": (8.349664, 80.396095),
    "se_shrine_hall": (8.349808, 80.396864),
    "ne_pavilion": (8.350482, 80.396571),
    "west_gate": (8.349994, 80.395492),
    "north_gate": (8.350948, 80.396365),
    "east_gate": (8.350072, 80.397270),
    "south_gate": (8.349130, 80.396425),
    "dhathu_mandiraya": (8.350412, 80.397375),
    "north_pond": (8.350409, 80.397578),
    "east_shrine_hall": (8.350193, 80.397405),
    "east_pillared_pavilion": (8.350210, 80.397223),
    "east_temple_annex": (8.350266, 80.397668),
}


def generate_ruwanweli_pbr_textures(tex_dir: Path) -> None:
    """Generate crisp PBR textures tailored for Anuradhapura stupas & compound."""
    generate_srilanka_pbr_textures(tex_dir)

    # 1. Pure luminous lime-plaster stupa whitewash (2048x2048)
    sz = 2048
    n = _fbm_noise(sz, seed=501, octaves=[(12, 0.4), (64, 0.35), (256, 0.25)])
    y_idx, _ = np.mgrid[0:sz, 0:sz]
    subtle_ring = 0.015 * np.sin((y_idx / sz) * 2.0 * math.pi * 24.0)
    shade = 0.94 + 0.06 * n + subtle_ring
    alb = np.stack([250.0 * shade, 248.0 * shade, 244.0 * shade], axis=-1)
    ao = np.clip(0.84 + 0.16 * n, 0.5, 1.0)
    rough = np.clip(0.68 + 0.14 * n, 0.45, 0.88)
    metal = np.zeros((sz, sz), dtype=np.float32)
    emiss = np.stack([255.0 * (0.28 + 0.08 * n), 220.0 * (0.28 + 0.08 * n), 165.0 * (0.28 + 0.08 * n)], axis=-1)
    _save_pbr_set(tex_dir, "lk_stupa_whitewash", alb, ao, rough, metal, n, normal_strength=1.4, emissive=emiss)

    # 2. Gilded gold alloy for Koth Karalla rings & Kotha spire (1024x1024)
    sz = 1024
    n = _fbm_noise(sz, seed=502, octaves=[(16, 0.4), (128, 0.6)])
    alb = np.stack([242.0 - 18.0 * n, 196.0 - 20.0 * n, 68.0 - 12.0 * n], axis=-1)
    ao = np.clip(0.88 + 0.12 * n, 0.6, 1.0)
    rough = np.clip(0.20 + 0.12 * n, 0.12, 0.42)
    metal = np.full((sz, sz), 0.92, dtype=np.float32)
    emiss = np.stack([180.0 * np.ones_like(n), 135.0 * np.ones_like(n), 55.0 * np.ones_like(n)], axis=-1)
    _save_pbr_set(tex_dir, "lk_gilded_gold", alb, ao, rough, metal, n, normal_strength=1.2, emissive=emiss)

    # 3. Carved Anuradhapura pale cream limestone (Wahalkadas & Eth Paura elephants)
    sz = 1024
    n = _fbm_noise(sz, seed=503, octaves=[(16, 0.35), (64, 0.35), (256, 0.30)])
    alb = np.stack([224.0 + 18.0 * n, 217.0 + 17.0 * n, 202.0 + 16.0 * n], axis=-1)
    ao = np.clip(0.75 + 0.25 * n, 0.45, 1.0)
    rough = np.clip(0.78 + 0.12 * n, 0.5, 0.95)
    metal = np.zeros((sz, sz), dtype=np.float32)
    _save_pbr_set(tex_dir, "lk_carved_limestone", alb, ao, rough, metal, n, normal_strength=2.8)

    # 4. Granite flagstone courtyard paving (Salapatala Maluwa)
    sz = 1024
    n = _fbm_noise(sz, seed=504, octaves=[(16, 0.4), (128, 0.6)])
    y_i, x_i = np.mgrid[0:sz, 0:sz]
    bh, bw = 64, 64
    dy = np.minimum(y_i % bh, bh - (y_i % bh)).astype(np.float32)
    dx = np.minimum(x_i % bw, bw - (x_i % bw)).astype(np.float32)
    joint = (np.minimum(dy, dx) < 2.5).astype(np.float32)
    slab_tint = 0.90 + 0.08 * _fbm_noise(sz, seed=505, octaves=[(8, 1.0)])
    base_v = 205.0 * slab_tint * (1.0 - 0.18 * joint) + 14.0 * n
    alb = np.stack([base_v, base_v * 0.98, base_v * 0.94], axis=-1)
    ao = np.clip(0.85 - 0.35 * joint + 0.12 * n, 0.35, 1.0)
    rough = np.clip(0.82 + 0.10 * n, 0.6, 0.96)
    metal = np.zeros((sz, sz), dtype=np.float32)
    _save_pbr_set(tex_dir, "lk_granite_paving", alb, ao, rough, metal, np.clip(n - 0.3 * joint, 0, 1), normal_strength=2.6)

    # 5. Warm golden-buff river sand for Weli Maluwa (contrasts clearly against whitewashed Eth Paura & grey granite)
    sz = 1024
    n = _fbm_noise(sz, seed=506, octaves=[(16, 0.3), (128, 0.4), (512, 0.3)])
    alb = np.stack([204.0 + 18.0 * n, 182.0 + 16.0 * n, 142.0 + 14.0 * n], axis=-1)
    ao = np.clip(0.86 + 0.14 * n, 0.6, 1.0)
    rough = np.clip(0.94 + 0.05 * n, 0.85, 0.99)
    metal = np.zeros((sz, sz), dtype=np.float32)
    _save_pbr_set(tex_dir, "lk_sacred_sand", alb, ao, rough, metal, n, normal_strength=1.7)

    # 6. Sacred pond clear turquoise-blue water
    sz = 512
    n = _fbm_noise(sz, seed=507, octaves=[(16, 0.5), (64, 0.5)])
    alb = np.stack([34.0 + 14.0 * n, 118.0 + 22.0 * n, 138.0 + 26.0 * n], axis=-1)
    ao = np.ones((sz, sz), dtype=np.float32)
    rough = np.full((sz, sz), 0.10, dtype=np.float32)
    metal = np.full((sz, sz), 0.05, dtype=np.float32)
    _save_pbr_set(tex_dir, "lk_pond_water", alb, ao, rough, metal, n, normal_strength=0.8)


def _ruwanweli_materials() -> list[MaterialDef]:
    return [
        MaterialDef(  # 0: Stupa luminous whitewash
            name="lk_stupa_whitewash",
            albedo_uri="texture/lk_stupa_whitewash_ALB.png",
            comp_uri="texture/lk_stupa_whitewash_COMP.png",
            normal_uri="texture/lk_stupa_whitewash_NORM.png",
            emissive_uri="texture/lk_stupa_whitewash_EMISS.png",
            emissive_factor=[0.18, 0.15, 0.11],
        ),
        MaterialDef(  # 1: Gilded gold pinnacle
            name="lk_gilded_gold",
            albedo_uri="texture/lk_gilded_gold_ALB.png",
            comp_uri="texture/lk_gilded_gold_COMP.png",
            normal_uri="texture/lk_gilded_gold_NORM.png",
            emissive_uri="texture/lk_gilded_gold_EMISS.png",
            emissive_factor=[0.22, 0.17, 0.06],
        ),
        MaterialDef(  # 2: Carved limestone (Wahalkadas, Hathares Kotuwa relief, Eth Paura elephants)
            name="lk_carved_limestone",
            albedo_uri="texture/lk_carved_limestone_ALB.png",
            comp_uri="texture/lk_carved_limestone_COMP.png",
            normal_uri="texture/lk_carved_limestone_NORM.png",
        ),
        MaterialDef(  # 3: Granite slab terrace paving
            name="lk_granite_paving",
            albedo_uri="texture/lk_granite_paving_ALB.png",
            comp_uri="texture/lk_granite_paving_COMP.png",
            normal_uri="texture/lk_granite_paving_NORM.png",
        ),
        MaterialDef(  # 4: Weli Maluwa sacred sand
            name="lk_sacred_sand",
            albedo_uri="texture/lk_sacred_sand_ALB.png",
            comp_uri="texture/lk_sacred_sand_COMP.png",
            normal_uri="texture/lk_sacred_sand_NORM.png",
        ),
        MaterialDef(  # 5: Shrine walls / temple cream stucco
            name="lk_colonial_wall",
            albedo_uri="texture/lk_colonial_wall_ALB.png",
            comp_uri="texture/lk_colonial_wall_COMP.png",
            normal_uri="texture/lk_colonial_wall_NORM.png",
            emissive_uri="texture/lk_colonial_wall_EMISS.png",
            emissive_factor=[0.85, 0.72, 0.52],
        ),
        MaterialDef(  # 6: Terracotta clay tile roof
            name="lk_clay_tile_roof",
            albedo_uri="texture/lk_clay_tile_roof_ALB.png",
            comp_uri="texture/lk_clay_tile_roof_COMP.png",
            normal_uri="texture/lk_clay_tile_roof_NORM.png",
        ),
        MaterialDef(  # 7: Dark granite/timber columns
            name="lk_weathered_stone",
            albedo_uri="texture/lk_weathered_stone_ALB.png",
            comp_uri="texture/lk_weathered_stone_COMP.png",
            normal_uri="texture/lk_weathered_stone_NORM.png",
        ),
        MaterialDef(  # 8: Sacred pond water
            name="lk_pond_water",
            albedo_uri="texture/lk_pond_water_ALB.png",
            comp_uri="texture/lk_pond_water_COMP.png",
            normal_uri="texture/lk_pond_water_NORM.png",
        ),
        MaterialDef(  # 9: Crystal Chuda Manikyaya beacon tip
            name="lk_chuda_crystal",
            base_color=[1.0, 0.95, 0.78, 1.0],
            metallic=0.1,
            roughness=0.06,
            emissive_factor=[4.5, 3.8, 2.2],
        ),
    ]


def _add_wahalkada(b: GltfModelBuilder, angle_rad: float, dist: float) -> None:
    """Add an ornate cardinal Wahalkada frontispiece facing outward at distance dist."""
    cx = dist * math.cos(angle_rad)
    cz = dist * math.sin(angle_rad)
    yaw = -angle_rad + math.pi * 0.5

    # Stepped plinth, main carved frieze tiers, flanking pilaster wings & offering table
    b.add_rotated_box(7, cx, 0.6, cz, 12.8, 1.8, 4.6, yaw, uv_tile_m=3.0)
    b.add_rotated_box(2, cx, 2.6, cz, 11.4, 2.4, 3.6, yaw, uv_tile_m=2.5)
    b.add_rotated_box(2, cx, 4.5, cz, 9.4, 1.6, 2.8, yaw, uv_tile_m=2.5)
    b.add_rotated_box(0, cx, 5.9, cz, 7.2, 1.3, 2.1, yaw, uv_tile_m=2.5)
    b.add_rotated_box(2, cx, 7.0, cz, 4.6, 1.0, 1.5, yaw, uv_tile_m=2.0)

    # Side wing pillars, tall ayaka stelae, & protruding flower altar
    ux, uz = math.cos(yaw), -math.sin(yaw)
    fx, fz = math.cos(angle_rad), math.sin(angle_rad)
    for side in (-1.0, 1.0):
        px = cx + side * 6.0 * ux
        pz = cz + side * 6.0 * uz
        b.add_rotated_box(2, px, 2.5, pz, 1.2, 5.0, 1.8, yaw, uv_tile_m=2.0)
        # Paired Ayaka stelae flanking each cardinal Wahalkada
        ax = cx + side * 4.5 * ux + fx * 1.4
        az = cz + side * 4.5 * uz + fz * 1.4
        b.add_rotated_box(2, ax, 4.6, az, 0.72, 9.2, 0.72, yaw, uv_tile_m=1.5)
    b.add_rotated_box(3, cx + fx * 2.9, 0.55, cz + fz * 2.9, 8.8, 1.1, 1.8, yaw, uv_tile_m=2.0)


def build_main_stupa_gltf(out_dir: Path) -> Path:
    """Build 103m tall x 91m diameter Ruwanweli Maha Seya (canonical Bubbulakara stupa)."""
    b = GltfModelBuilder(_ruwanweli_materials())
    seg = 64

    # 1. Foundation skirt (-2.5 m) & broad circular plinth
    b.add_frustum(7, 46.2, 45.8, -2.5, 1.2, segments=seg, cap_top=True)

    # 2. Three concentric Pesavalalu basal terraces with molding cornices (y = 1.2 .. 7.8m)
    pesavalalu = [
        (45.2, 44.5, 1.2, 3.4),
        (43.7, 43.0, 3.4, 5.6),
        (42.2, 41.5, 5.6, 7.8),
    ]
    for rb, rt, yb, yt in pesavalalu:
        b.add_frustum(0, rb, rt, yb, yt, segments=seg, cap_top=True)
        b.add_frustum(2, rb + 0.35, rb + 0.15, yt - 0.35, yt + 0.05, segments=seg, cap_top=True)

    # 3. Four cardinal Wahalkadas with Ayaka stelae
    for k in range(4):
        _add_wahalkada(b, k * (math.pi * 0.5), 42.8)

    # 4. Canonical Bubbulakara (water-bubble hemisphere: height = radius = 41.5m, y = 7.8 .. 49.3m)
    b.add_canonical_stupa_dome(
        0, shape="bubbulakara", radius=41.5, y_base=7.8, height=41.5, rings=32, segments=seg
    )

    # 5. Hathares Kotuwa (broader 21.4m x 21.4m whitewashed relic box, y = 46.2 .. 58.0m)
    b.add_box(0, 0.0, 52.1, 0.0, 21.4, 11.8, 21.4, uv_tile_m=4.0)
    b.add_box(0, 0.0, 46.6, 0.0, 22.8, 1.3, 22.8, uv_tile_m=3.0)
    b.add_box(0, 0.0, 57.9, 0.0, 22.6, 1.1, 22.6, uv_tile_m=3.0)
    # Vedika railing vertical pilasters & central Sun/Dharmachakra relief medallion per face
    for ang in (0.0, math.pi * 0.5, math.pi, 1.5 * math.pi):
        dx = math.sin(ang) * 10.75
        dz = math.cos(ang) * 10.75
        ux, uz = math.cos(ang), -math.sin(ang)
        b.add_rotated_box(2, dx, 52.3, dz, 16.4, 7.6, 0.45, ang, uv_tile_m=2.5)
        for p_off in np.linspace(-7.4, 7.4, 7):
            if abs(float(p_off)) < 1.8:
                continue
            b.add_rotated_box(0, dx + float(p_off) * ux, 52.3, dz + float(p_off) * uz, 0.65, 7.2, 0.72, ang, uv_tile_m=1.5)
        # Sculpted circular Sun / Wheel medallion (subtle white/limestone relief, no flat yellow box)
        b.add_rotated_box(0, dx * 1.015, 52.3, dz * 1.015, 2.8, 2.8, 0.55, ang, uv_tile_m=1.5)
        b.add_rotated_box(2, dx * 1.022, 52.3, dz * 1.022, 1.7, 1.7, 0.60, ang + math.pi * 0.25, uv_tile_m=1.5)

    # 6. Devata Kotuwa (fuller whitewashed cylindrical drum, y = 58.3 .. 66.2m)
    b.add_frustum(0, 6.9, 6.6, 58.3, 66.2, segments=32, cap_top=True)
    for k in range(16):
        ang = k * (2.0 * math.pi / 16.0)
        b.add_rotated_box(0, 6.75 * math.sin(ang), 62.2, 6.75 * math.cos(ang), 0.72, 6.6, 0.72, ang, uv_tile_m=1.5)
    b.add_frustum(0, 7.3, 6.9, 65.8, 66.6, segments=32, cap_top=True)

    # 7. Whitewashed Koth Karalla (y = 66.6 .. 95.0m) with 13 pronounced concentric white rings
    b.add_frustum(0, 6.3, 1.20, 66.6, 95.0, segments=36, cap_top=True)
    n_rings = 13
    for i in range(n_rings):
        t = i / n_rings
        ry = 67.1 + t * 26.8
        r_base = 6.3 * (1.0 - t) + 1.20 * t
        r_lip = r_base + 0.55 * (1.0 - 0.55 * t)
        b.add_frustum(0, r_lip, r_lip * 0.94, ry, ry + 1.15, segments=32, cap_top=True)
        b.add_frustum(2, r_lip * 0.99, r_lip * 0.92, ry - 0.12, ry + 0.05, segments=32)

    # 8. Gilded Ran Kotha (~7.8m / 25ft above Koth Karalla, y = 95.0 .. 101.6m) + Chuda Manikyaya (y = 101.6 .. 103.0m)
    b.add_frustum(1, 1.85, 1.35, 95.0, 96.4, segments=24, cap_top=True)
    b.add_frustum(1, 1.35, 0.26, 96.4, 101.6, segments=24, cap_top=True)
    b.add_frustum(9, 0.42, 0.04, 101.6, 103.0, segments=20, cap_top=True)

    # Night illumination (pinnacle crystal beacon + 4 warm dome floodlights)
    b.add_light(
        MacroLightDef(
            name="chuda_manikyaya_beacon",
            translation=(0.0, 102.6, 0.0),
            color=(1.0, 0.90, 0.55),
            intensity=2200.0,
            cone_angle=360.0,
            day_night_cycle=True,
        )
    )
    for k, (lx, lz) in enumerate([(44.0, 0.0), (-44.0, 0.0), (0.0, 44.0), (0.0, -44.0)]):
        b.add_light(
            MacroLightDef(
                name=f"dome_floodlight_{k}",
                translation=(lx, 12.0, lz),
                color=(1.0, 0.86, 0.62),
                intensity=900.0,
                cone_angle=120.0,
                day_night_cycle=True,
            )
        )

    out_path = out_dir / "ruwanweli_main_stupa.gltf"
    b.write(out_path)
    return out_path


def build_salapatala_eth_paura_gltf(out_dir: Path) -> Path:
    """Build 146m x 146m Salapatala Maluwa terrace + Eth Paura elephant wall + 4 cardinal stairs."""
    b = GltfModelBuilder(_ruwanweli_materials())
    half = 73.0
    terrace_top = 2.20

    # Granite terrace platform (-2.5m foundation skirt to +2.20m courtyard deck)
    b.add_box(3, 0.0, (-2.5 + terrace_top) * 0.5, 0.0, half * 2.0, terrace_top + 2.5, half * 2.0, uv_tile_m=6.0)

    # Eth Paura perimeter wall + dense row of sculpted elephant protosomes along each side
    wall_y0 = 0.25
    wall_top = terrace_top + 1.55
    wall_h = wall_top - wall_y0
    wall_mid_y = (wall_y0 + wall_top) * 0.5
    gap_half = 5.5

    # 8 wall segments (2 per side separated by cardinal staircase gap), bright whitewashed masonry
    seg_len = half - gap_half
    seg_center = (half + gap_half) * 0.5
    for sign in (-1.0, 1.0):
        for x_side in (-1.0, 1.0):
            b.add_box(0, x_side * seg_center, wall_mid_y, sign * (half - 0.55), seg_len, wall_h, 1.1, uv_tile_m=3.0)
        for z_side in (-1.0, 1.0):
            b.add_box(0, sign * (half - 0.55), wall_mid_y, z_side * seg_center, 1.1, wall_h, seg_len, uv_tile_m=3.0)

    # Exact 344 life-size whitewashed elephant protosomes: 43 per half-wall = 86 per side x 4 sides = 344
    half_wall_coords: list[float] = []
    for half_sign in (-1.0, 1.0):
        start_c = half_sign * (gap_half + 1.15)
        end_c = half_sign * (half - 1.35)
        for c in np.linspace(start_c, end_c, 43):
            half_wall_coords.append(float(c))

    for coord in half_wall_coords:
        # South (+Z outward) & North (-Z outward)
        for sign_z in (-1.0, 1.0):
            ez = sign_z * (half + 0.20)
            b.add_box(0, coord, 1.48, ez, 1.02, 1.75, 0.72, uv_tile_m=2.0)  # Forequarters + legs
            b.add_box(0, coord, 2.38, ez + sign_z * 0.25, 0.74, 0.65, 0.56, uv_tile_m=1.5)  # Head & brow
            b.add_box(0, coord, 1.55, ez + sign_z * 0.56, 0.24, 1.18, 0.26, uv_tile_m=1.5)  # Trunk
            for tusk_s in (-0.24, 0.24):
                b.add_box(2, coord + tusk_s, 1.88, ez + sign_z * 0.60, 0.08, 0.14, 0.40, uv_tile_m=1.0)
        # East (+X outward) & West (-X outward)
        for sign_x in (-1.0, 1.0):
            ex = sign_x * (half + 0.20)
            b.add_box(0, ex, 1.48, coord, 0.72, 1.75, 1.02, uv_tile_m=2.0)
            b.add_box(0, ex + sign_x * 0.25, 2.38, coord, 0.56, 0.65, 0.74, uv_tile_m=1.5)
            b.add_box(0, ex + sign_x * 0.56, 1.55, coord, 0.26, 1.18, 0.24, uv_tile_m=1.5)
            for tusk_s in (-0.24, 0.24):
                b.add_box(2, ex + sign_x * 0.60, 1.88, coord + tusk_s, 0.40, 0.14, 0.08, uv_tile_m=1.0)

    # Four grand cardinal stairways descending from Eth Paura openings to Weli Maluwa (y=0.25m)
    for k in range(4):
        ang = k * math.pi * 0.5
        fx, fz = math.cos(ang), math.sin(ang)
        yaw = -ang + math.pi * 0.5
        for s_idx in range(6):
            frac = s_idx / 6.0
            sy = terrace_top - frac * (terrace_top - 0.35)
            d = half + 0.4 + s_idx * 0.95
            b.add_rotated_box(7, d * fx, sy * 0.5, d * fz, 10.6, sy, 1.1, yaw, uv_tile_m=2.0)
        # Flanking carved balustrade wing walls
        ux, uz = math.cos(yaw), -math.sin(yaw)
        for side in (-1.0, 1.0):
            bx = (half + 2.8) * fx + side * 5.6 * ux
            bz = (half + 2.8) * fz + side * 5.6 * uz
            b.add_rotated_box(2, bx, 1.55, bz, 0.85, 2.6, 5.8, yaw, uv_tile_m=2.0)

    out_path = out_dir / "ruwanweli_salapatala_eth_paura.gltf"
    b.write(out_path)
    return out_path


def build_corner_chaitya_gltf(out_dir: Path) -> Path:
    """Build 11.3m diameter corner mini-chaitya (canonical Bubbulakara with white ringed spire)."""
    b = GltfModelBuilder(_ruwanweli_materials())
    seg = 32
    b.add_frustum(7, 5.8, 5.65, -0.5, 0.9, segments=seg, cap_top=True)
    b.add_frustum(0, 5.5, 5.1, 0.9, 2.3, segments=seg, cap_top=True)
    b.add_canonical_stupa_dome(0, shape="bubbulakara", radius=4.9, y_base=2.3, height=4.9, rings=16, segments=seg)
    b.add_box(0, 0.0, 7.6, 0.0, 2.6, 1.6, 2.6, uv_tile_m=2.0)
    b.add_frustum(0, 0.90, 0.84, 8.4, 9.4, segments=16, cap_top=True)
    b.add_frustum(0, 0.82, 0.22, 9.4, 12.8, segments=16, cap_top=True)
    for i in range(7):
        t = i / 7.0
        ry = 9.5 + t * 3.1
        rr = 0.82 * (1.0 - t) + 0.22 * t + 0.09
        b.add_frustum(0, rr, rr * 0.95, ry, ry + 0.24, segments=16, cap_top=True)
    b.add_frustum(1, 0.25, 0.05, 12.8, 14.3, segments=14, cap_top=True)
    b.add_frustum(9, 0.08, 0.02, 14.3, 14.6, segments=12, cap_top=True)
    out_path = out_dir / "ruwanweli_corner_chaitya.gltf"
    b.write(out_path)
    return out_path


def build_nissankamala_stupa_gltf(out_dir: Path) -> Path:
    """Build King Nissankamala's carved ancient limestone stone stupa (6.1m x 6.0m)."""
    b = GltfModelBuilder(_ruwanweli_materials())
    b.add_box(7, 0.0, 0.35, 0.0, 6.1, 1.1, 6.0, uv_tile_m=2.0)
    b.add_frustum(2, 2.3, 2.1, 0.9, 1.8, segments=24, cap_top=True)
    b.add_dome(2, 2.0, 1.8, 2.2, rings=10, segments=24)
    b.add_box(2, 0.0, 4.3, 0.0, 1.1, 0.8, 1.1, uv_tile_m=1.5)
    b.add_frustum(7, 0.45, 0.12, 4.7, 6.1, segments=16, cap_top=True)
    out_path = out_dir / "ruwanweli_nissankamala_stupa.gltf"
    b.write(out_path)
    return out_path


def build_shrine_building_gltf(
    out_dir: Path,
    slug: str,
    sx: float,
    sz: float,
    wall_h: float = 4.2,
    double_tier: bool = True,
) -> Path:
    """Build a Sri Lankan Sri Maha Vihara / pavilion building with double-tier clay tile roof."""
    b = GltfModelBuilder(_ruwanweli_materials())
    # Stone plinth & core temple hall
    b.add_box(7, 0.0, 0.0, 0.0, sx + 1.2, 1.4, sz + 1.2, uv_tile_m=3.0)
    b.add_box(5, 0.0, 0.7 + wall_h * 0.5, 0.0, sx, wall_h, sz, uv_tile_m=3.5)

    # Outer colonnade pillars along perimeter
    nx = max(2, int(round(sx / 3.2)))
    nz = max(2, int(round(sz / 3.2)))
    for i in range(nx + 1):
        px = -sx * 0.5 + (i / nx) * sx
        for sz_sign in (-1.0, 1.0):
            b.add_box(2, px, 0.7 + wall_h * 0.5, sz_sign * (sz * 0.5 + 0.35), 0.38, wall_h, 0.38, uv_tile_m=2.0)
    for k in range(nz + 1):
        pz = -sz * 0.5 + (k / nz) * sz
        for sx_sign in (-1.0, 1.0):
            b.add_box(2, sx_sign * (sx * 0.5 + 0.35), 0.7 + wall_h * 0.5, pz, 0.38, wall_h, 0.38, uv_tile_m=2.0)

    eave_y = 0.7 + wall_h
    if double_tier:
        lower_h = max(1.6, min(sx, sz) * 0.22)
        b.add_hip_roof(6, 0.0, eave_y, 0.0, sx + 0.8, sz + 0.8, lower_h, overhang=0.65, uv_tile_m=2.6)
        b.add_box(5, 0.0, eave_y + lower_h * 0.75, 0.0, sx * 0.58, 1.2, sz * 0.58, uv_tile_m=2.5)
        b.add_hip_roof(
            6,
            0.0,
            eave_y + lower_h * 0.75 + 0.6,
            0.0,
            sx * 0.62,
            sz * 0.62,
            max(1.4, lower_h * 0.85),
            overhang=0.45,
            uv_tile_m=2.2,
        )
        finial_y = eave_y + lower_h * 0.75 + 0.6 + max(1.4, lower_h * 0.85)
    else:
        rh = max(1.6, min(sx, sz) * 0.25)
        b.add_hip_roof(6, 0.0, eave_y, 0.0, sx + 0.6, sz + 0.6, rh, overhang=0.55, uv_tile_m=2.6)
        finial_y = eave_y + rh

    # Golden Kandyan roof finials (Koth)
    ridge_span = max(0.5, abs(sx - sz) * 0.28)
    for offset in (-ridge_span, ridge_span) if sx >= sz else (-ridge_span, ridge_span):
        fx = offset if sx >= sz else 0.0
        fz = 0.0 if sx >= sz else offset
        b.add_frustum(1, 0.24, 0.04, finial_y - 0.1, finial_y + 0.9, segments=12, center_x=fx, center_z=fz, cap_top=True)

    out_path = out_dir / f"{slug}.gltf"
    b.write(out_path)
    return out_path


def build_weli_maluwa_gltf(out_dir: Path) -> Path:
    """Build ~196m x 202m outer Weli Maluwa sand terrace + white boundary wall with gate openings."""
    b = GltfModelBuilder(_ruwanweli_materials())
    w, d = 196.0, 202.0
    b.add_box(4, 0.0, -1.1, 0.0, w, 2.7, d, uv_tile_m=10.0)

    hx, hz = w * 0.5, d * 0.5
    gap = 6.5
    wall_y = 1.15
    for sign in (-1.0, 1.0):
        seg_x = hx - gap
        cx_seg = (hx + gap) * 0.5
        for side in (-1.0, 1.0):
            b.add_box(0, side * cx_seg, wall_y, sign * (hz - 0.4), seg_x, 1.8, 0.8, uv_tile_m=3.0)
        seg_z = hz - gap
        cz_seg = (hz + gap) * 0.5
        for side in (-1.0, 1.0):
            b.add_box(0, sign * (hx - 0.4), wall_y, side * cz_seg, 0.8, 1.8, seg_z, uv_tile_m=3.0)

    out_path = out_dir / "ruwanweli_weli_maluwa.gltf"
    b.write(out_path)
    return out_path


def build_north_pond_gltf(out_dir: Path) -> Path:
    """Build 12.2m circular stone-stepped Ruwanweliseya North Pond."""
    b = GltfModelBuilder(_ruwanweli_materials())
    b.add_frustum(7, 7.2, 6.9, -0.8, 0.45, segments=32, cap_top=True)
    b.add_frustum(3, 6.7, 6.2, 0.20, 0.55, segments=32, cap_top=True)
    b.add_disc(8, radius=5.8, y=0.58, segments=32, up=True)
    out_path = out_dir / "ruwanweli_north_pond.gltf"
    b.write(out_path)
    return out_path


def _tile_xy_to_latlon_nw(tx: int, ty: int, zoom: int) -> tuple[float, float]:
    n = float(1 << zoom)
    lon = tx / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1.0 - 2.0 * ty / n)))
    return (math.degrees(lat_rad), lon)


def build_ground_aerial(out_png: Path, origin_e: float, origin_n: float) -> dict[str, float]:
    zoom = 18
    tx0, ty0 = latlon_to_tile_xy(8.3522, 80.3940, zoom)
    tx1, ty1 = latlon_to_tile_xy(8.3478, 80.3988, zoom)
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


def _rel_xy(lat: float, lon: float, origin_e: float, origin_n: float) -> tuple[float, float]:
    e, n = wgs84_to_utm44n(lat, lon)
    return (e - origin_e, n - origin_n)


def main() -> int:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    print("1/4 Generating Anuradhapura PBR textures...")
    generate_ruwanweli_pbr_textures(TEXTURE_DIR)

    print("2/4 Building 3D glTF models for Ruwanweli Maha Seya compound...")
    main_stupa = build_main_stupa_gltf(PREVIEW_DIR)
    salapatala = build_salapatala_eth_paura_gltf(PREVIEW_DIR)
    weli_maluwa = build_weli_maluwa_gltf(PREVIEW_DIR)
    corner_chaitya = build_corner_chaitya_gltf(PREVIEW_DIR)
    nissankamala = build_nissankamala_stupa_gltf(PREVIEW_DIR)
    se_hall = build_shrine_building_gltf(PREVIEW_DIR, "ruwanweli_se_shrine_hall", sx=10.6, sz=21.8, wall_h=4.6, double_tier=True)
    ne_pavilion = build_shrine_building_gltf(PREVIEW_DIR, "ruwanweli_ne_pavilion", sx=9.0, sz=8.1, wall_h=3.6, double_tier=False)
    cardinal_gate = build_shrine_building_gltf(PREVIEW_DIR, "ruwanweli_cardinal_gate", sx=9.8, sz=6.8, wall_h=4.2, double_tier=True)
    dhathu_mandiraya = build_shrine_building_gltf(PREVIEW_DIR, "ruwanweli_dhathu_mandiraya", sx=10.2, sz=20.2, wall_h=4.5, double_tier=True)
    east_hall = build_shrine_building_gltf(PREVIEW_DIR, "ruwanweli_east_hall", sx=18.5, sz=18.8, wall_h=4.2, double_tier=True)
    east_annex = build_shrine_building_gltf(PREVIEW_DIR, "ruwanweli_east_annex", sx=22.0, sz=12.0, wall_h=3.8, double_tier=False)
    north_pond = build_north_pond_gltf(PREVIEW_DIR)

    origin_e, origin_n = wgs84_to_utm44n(ORIGIN_LAT, ORIGIN_LON)

    print("3/4 Downloading Esri Z18 aerial ground texture...")
    ground_png = PREVIEW_DIR / "ruwanweli_aerial_ground.png"
    ground_bounds = build_ground_aerial(ground_png, origin_e, origin_n)

    def place(name: str, gltf: Path, lat: float, lon: float, dz: float, heading: float) -> dict[str, Any]:
        dx, dy = _rel_xy(lat, lon, origin_e, origin_n)
        return {"name": name, "gltf": str(gltf), "dx": dx, "dy": dy, "dz": dz, "heading": heading}

    placements = [
        place("Weli_Maluwa_Courtyard", weli_maluwa, 8.35004, 80.39638, 0.0, COMPOUND_HEADING_DEG),
        place("Salapatala_Maluwa_&_Eth_Paura", salapatala, ORIGIN_LAT, ORIGIN_LON, 0.0, COMPOUND_HEADING_DEG),
        place("Ruwanweli_Maha_Seya_Stupa", main_stupa, ORIGIN_LAT, ORIGIN_LON, 2.20, COMPOUND_HEADING_DEG),
        place("Corner_Chaitya_NW", corner_chaitya, *OSM_PLACEMENTS["corner_nw"], 2.20, COMPOUND_HEADING_DEG),
        place("Corner_Chaitya_NE", corner_chaitya, *OSM_PLACEMENTS["corner_ne"], 2.20, COMPOUND_HEADING_DEG),
        place("Corner_Chaitya_SW", corner_chaitya, *OSM_PLACEMENTS["corner_sw"], 2.20, COMPOUND_HEADING_DEG),
        place("Corner_Chaitya_SE", corner_chaitya, *OSM_PLACEMENTS["corner_se"], 2.20, COMPOUND_HEADING_DEG),
        place("King_Nissankamala_Stone_Stupa", nissankamala, *OSM_PLACEMENTS["nissankamala_stupa"], 2.20, COMPOUND_HEADING_DEG),
        place("SE_Shrine_Hall", se_hall, *OSM_PLACEMENTS["se_shrine_hall"], 2.20, 27.0),
        place("NE_Terrace_Pavilion", ne_pavilion, *OSM_PLACEMENTS["ne_pavilion"], 2.20, COMPOUND_HEADING_DEG),
        place("West_Gate", cardinal_gate, *OSM_PLACEMENTS["west_gate"], 0.25, 90.0 + COMPOUND_HEADING_DEG),
        place("North_Gate", cardinal_gate, *OSM_PLACEMENTS["north_gate"], 0.25, COMPOUND_HEADING_DEG),
        place("East_Gate", cardinal_gate, *OSM_PLACEMENTS["east_gate"], 0.25, 90.0 + COMPOUND_HEADING_DEG),
        place("South_Gate", cardinal_gate, *OSM_PLACEMENTS["south_gate"], 0.25, COMPOUND_HEADING_DEG),
        place("Dhathu_Mandiraya", dhathu_mandiraya, *OSM_PLACEMENTS["dhathu_mandiraya"], 0.0, 0.0),
        place("Ruwanweliseya_North_Pond", north_pond, *OSM_PLACEMENTS["north_pond"], 0.0, 0.0),
        place("East_Precinct_Shrine", east_hall, *OSM_PLACEMENTS["east_shrine_hall"], 0.0, 0.0),
        place("East_Temple_Annex", east_annex, *OSM_PLACEMENTS["east_temple_annex"], 0.0, 0.0),
    ]

    manifest_path = PREVIEW_DIR / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "origin_lat": ORIGIN_LAT,
                "origin_lon": ORIGIN_LON,
                "ground_image": str(ground_png),
                "ground_bounds": ground_bounds,
                "placements": placements,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("4/4 Assembling Blender preview (.blend + render PNG)...")
    subprocess.run(
        [
            str(DEFAULT_BLENDER),
            "--background",
            "--python",
            str(ASSEMBLE_SCRIPT),
            "--",
            str(manifest_path),
            str(BLEND_OUT),
            str(RENDER_OUT),
        ],
        check=True,
    )
    print(f"Saved Blender file: {BLEND_OUT}")
    print(f"Saved render preview: {RENDER_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
