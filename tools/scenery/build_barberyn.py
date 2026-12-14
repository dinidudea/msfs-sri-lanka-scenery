"""Build all Barberyn Island (Beruwala Lighthouse) 3D models, textures, ZL20 CGL tiles, and XML."""

from __future__ import annotations

import argparse
import json
import math
import sys
import uuid
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.scenery.aerial_cgl import build_feathered_zl20_cgl_tiles
from tools.scenery.gltf_builder import GltfModelBuilder, MacroLightDef, MaterialDef, write_model_xml
from tools.scenery.textures import generate_srilanka_pbr_textures

PKG_SOURCES = REPO_ROOT / "msfs-project" / "PackageSources"
MODELLIB_DIR = PKG_SOURCES / "modelLib"
TEXTURE_DIR = MODELLIB_DIR / "texture"
DATA_DIR = PKG_SOURCES / "data"
CGL_TILES_DIR = PKG_SOURCES / "CGL" / "aerial_images"
AERIAL_META_PATH = REPO_ROOT / "grid" / "barberyn_aerial_metadata.json"

# Deterministic UUID namespace for Barberyn Island assets
_NS = uuid.UUID("a4f38f90-2c7b-4f8e-9b34-19c6b4d21889")


def _guid(name: str) -> str:
    return "{" + str(uuid.uuid5(_NS, name)).upper() + "}"


# Exact OSM coastline polygon (WAY 151632529) + 3 rocky islets (WAY 707555448, 707555449, 707555450)
BARBERYN_ISLAND_POLYGONS: list[list[tuple[float, float]]] = [
    [
        (6.4637867, 79.9678893), (6.4637002, 79.9676639), (6.4634081, 79.9677373),
        (6.4632564, 79.9675415), (6.4628927, 79.9674761), (6.4627785, 79.9676936),
        (6.4628021, 79.9678999), (6.4625942, 79.9679509), (6.4625195, 79.9681220),
        (6.4623490, 79.9683022), (6.4623197, 79.9681842), (6.4621738, 79.9682528),
        (6.4620185, 79.9687126), (6.4620516, 79.9690116), (6.4619385, 79.9689674),
        (6.4620185, 79.9692303), (6.4619652, 79.9693376), (6.4618533, 79.9693885),
        (6.4613922, 79.9692276), (6.4614482, 79.9693912), (6.4617813, 79.9695870),
        (6.4620238, 79.9696997), (6.4624012, 79.9696931), (6.4624263, 79.9699358),
        (6.4621808, 79.9700123), (6.4621833, 79.9700758), (6.4621362, 79.9700960),
        (6.4621171, 79.9701107), (6.4620409, 79.9701247), (6.4620839, 79.9702481),
        (6.4623727, 79.9703906), (6.4629432, 79.9707815), (6.4629783, 79.9706956),
        (6.4623790, 79.9703309), (6.4627190, 79.9701920), (6.4630936, 79.9702334),
        (6.4631178, 79.9705592), (6.4631881, 79.9705552), (6.4631910, 79.9701990),
        (6.4635033, 79.9700618), (6.4636176, 79.9698123), (6.4638575, 79.9698284),
        (6.4639647, 79.9696803), (6.4640307, 79.9696192), (6.4641027, 79.9693778),
        (6.4640791, 79.9691302), (6.4644053, 79.9689198), (6.4643786, 79.9683754),
        (6.4642706, 79.9680877), (6.4641264, 79.9680282), (6.4637867, 79.9678893),
    ],
    [
        (6.4646943, 79.9687394), (6.4645504, 79.9686617),
        (6.4645504, 79.9687663), (6.4646703, 79.9688172),
    ],
    [
        (6.4626022, 79.9708638), (6.4625782, 79.9707672),
        (6.4624556, 79.9707913), (6.4624876, 79.9708584),
    ],
    [
        (6.4615574, 79.9690077), (6.4615015, 79.9690318),
        (6.4615174, 79.9690774), (6.4615841, 79.9690479),
    ],
]


def _shared_materials() -> list[MaterialDef]:
    return [
        MaterialDef(  # 0: Whitewashed granite masonry
            name="lk_granite_whitewash",
            albedo_uri="texture/lk_granite_whitewash_ALB.png",
            comp_uri="texture/lk_granite_whitewash_COMP.png",
            normal_uri="texture/lk_granite_whitewash_NORM.png",
        ),
        MaterialDef(  # 1: Dark painted cast iron
            name="lk_dark_iron",
            albedo_uri="texture/lk_dark_iron_ALB.png",
            comp_uri="texture/lk_dark_iron_COMP.png",
            normal_uri="texture/lk_dark_iron_NORM.png",
        ),
        MaterialDef(  # 2: Lantern glass
            name="lk_lantern_glass",
            base_color=[0.78, 0.90, 0.94, 0.32],
            metallic=0.05,
            roughness=0.08,
            alpha_mode="BLEND",
            double_sided=True,
            is_glass=True,
            glass_reflection_mask=0.75,
        ),
        MaterialDef(  # 3: Fresnel optic glowing core
            name="lk_fresnel_optic",
            base_color=[1.0, 0.96, 0.85, 1.0],
            metallic=0.1,
            roughness=0.15,
            emissive_factor=[3.2, 2.9, 2.2],
        ),
        MaterialDef(  # 4: Colonial stucco walls + night windows
            name="lk_colonial_wall",
            albedo_uri="texture/lk_colonial_wall_ALB.png",
            comp_uri="texture/lk_colonial_wall_COMP.png",
            normal_uri="texture/lk_colonial_wall_NORM.png",
            emissive_uri="texture/lk_colonial_wall_EMISS.png",
            emissive_factor=[1.0, 0.85, 0.65],
        ),
        MaterialDef(  # 5: Terracotta clay roof tiles
            name="lk_clay_tile_roof",
            albedo_uri="texture/lk_clay_tile_roof_ALB.png",
            comp_uri="texture/lk_clay_tile_roof_COMP.png",
            normal_uri="texture/lk_clay_tile_roof_NORM.png",
        ),
        MaterialDef(  # 6: Colonial sage-grey corrugated metal roof
            name="lk_colonial_metal_roof",
            albedo_uri="texture/lk_colonial_metal_roof_ALB.png",
            comp_uri="texture/lk_colonial_metal_roof_COMP.png",
            normal_uri="texture/lk_colonial_metal_roof_NORM.png",
        ),
        MaterialDef(  # 7: Weathered stone plinth & landing jetty
            name="lk_weathered_stone",
            albedo_uri="texture/lk_weathered_stone_ALB.png",
            comp_uri="texture/lk_weathered_stone_COMP.png",
            normal_uri="texture/lk_weathered_stone_NORM.png",
        ),
        MaterialDef(  # 8: Golden-ochre louvered wooden shutters (staircase windows)
            name="lk_ochre_shutter",
            albedo_uri="texture/lk_ochre_shutter_ALB.png",
            comp_uri="texture/lk_ochre_shutter_COMP.png",
            normal_uri="texture/lk_ochre_shutter_NORM.png",
            emissive_uri="texture/lk_ochre_shutter_EMISS.png",
            emissive_factor=[0.9, 0.75, 0.5],
        ),
        MaterialDef(  # 9: Stark white painted metal (cupola dome, ventilator ball & weathervane)
            name="lk_white_painted_metal",
            albedo_uri="texture/lk_white_painted_metal_ALB.png",
            comp_uri="texture/lk_white_painted_metal_COMP.png",
            normal_uri="texture/lk_white_painted_metal_NORM.png",
        ),
    ]


def build_lighthouse_model() -> dict[str, Any]:
    """Build Barberyn Lighthouse (34 m granite tower + diamond-lattice lantern + white cupola)."""
    base_name = "lk_r068_c135_barberyn_lighthouse"
    mats = _shared_materials()
    guid = _guid(base_name)

    lod_specs = [
        (0, 50, 32, True),
        (1, 15, 16, True),
        (2, 1, 10, False),
    ]
    lods_xml: list[tuple[int, str]] = []

    for lod_idx, min_size, segs, with_railing in lod_specs:
        b = GltfModelBuilder(mats)
        # Stone plinth skirt (-2.5 m to 0.7 m)
        b.add_frustum(7, 4.75, 4.55, -2.5, 0.7, segments=segs, uv_scale_u=6.0, uv_scale_v=1.0, cap_top=True)

        # Main tapered rusticated whitewashed granite shaft (0.7 m to 26.8 m)
        r_shaft_bot, r_shaft_top = 4.45, 2.45
        y_shaft_bot, y_shaft_top = 0.7, 26.8
        b.add_frustum(0, r_shaft_bot, r_shaft_top, y_shaft_bot, y_shaft_top, segments=segs, uv_scale_u=4.5, uv_scale_v=5.5)

        # Entrance porch alcove on east face (+X)
        b.add_box(0, cx=4.2, cy=0.6, cz=0.0, sx=2.4, sy=5.0, sz=2.8, uv_tile_m=3.5)
        b.add_box(1, cx=5.38, cy=0.9, cz=0.0, sx=0.15, sy=2.4, sz=1.2, uv_tile_m=2.0)

        # 5 staggered spiraling recessed tower windows with golden-ochre louvers & white sills
        if lod_idx <= 1:
            window_levels = [
                (5.5, math.radians(40.0), 0.85, 1.55),
                (10.5, math.radians(135.0), 0.80, 1.45),
                (15.5, math.radians(230.0), 0.75, 1.35),
                (20.5, math.radians(325.0), 0.70, 1.25),
                (25.0, math.radians(60.0), 0.65, 0.85),
            ]
            for wy, ang, win_w, win_h in window_levels:
                t = (wy - y_shaft_bot) / (y_shaft_top - y_shaft_bot)
                r_at_y = r_shaft_bot + (r_shaft_top - r_shaft_bot) * t
                nx, nz = math.cos(ang), math.sin(ang)
                yaw = math.atan2(nx, nz)
                # Recessed dark outer frame
                b.add_rotated_box(
                    1,
                    cx=nx * (r_at_y + 0.02),
                    cy=wy,
                    cz=nz * (r_at_y + 0.02),
                    sx=win_w + 0.14,
                    sy=win_h + 0.14,
                    sz=0.22,
                    yaw_rad=yaw,
                )
                # Golden-ochre louvered shutter face (full 0..1 UV mapping)
                b.add_rotated_box(
                    8,
                    cx=nx * (r_at_y + 0.06),
                    cy=wy,
                    cz=nz * (r_at_y + 0.06),
                    sx=win_w,
                    sy=win_h,
                    sz=0.14,
                    yaw_rad=yaw,
                    uv_tile_m=-1.0,
                )
                # Projecting white stone sill
                b.add_rotated_box(
                    0,
                    cx=nx * (r_at_y + 0.10),
                    cy=wy - win_h * 0.5 - 0.10,
                    cz=nz * (r_at_y + 0.10),
                    sx=win_w + 0.24,
                    sy=0.14,
                    sz=0.28,
                    yaw_rad=yaw,
                )

        # 3-tier stepped white stone corbelled cornice (26.8 m to 28.0 m)
        b.add_frustum(0, 2.45, 2.85, 26.8, 27.2, segments=segs, uv_scale_u=4.0, uv_scale_v=0.3)
        b.add_frustum(0, 2.85, 3.25, 27.2, 27.6, segments=segs, uv_scale_u=4.0, uv_scale_v=0.3)
        b.add_frustum(0, 3.25, 3.65, 27.6, 28.0, segments=segs, uv_scale_u=4.0, uv_scale_v=0.3)

        # Gallery deck (28.0 m to 28.3 m)
        b.add_frustum(7, 3.65, 3.65, 28.0, 28.3, segments=segs, uv_scale_u=4.0, uv_scale_v=0.2, cap_top=True, cap_bottom=True)

        if with_railing:
            # Thin dark-iron gallery railings
            post_count = 24 if lod_idx == 0 else 12
            for i in range(post_count):
                ang = (i / post_count) * 2.0 * math.pi
                px = 3.52 * math.cos(ang)
                pz = 3.52 * math.sin(ang)
                b.add_box(1, cx=px, cy=28.85, cz=pz, sx=0.05, sy=1.1, sz=0.05, uv_tile_m=1.0)
            b.add_frustum(1, 3.55, 3.55, 29.36, 29.42, segments=segs)
            b.add_frustum(1, 3.55, 3.55, 28.82, 28.87, segments=segs)

            # Slender gallery lattice DGPS / horn mast (matching real photos)
            mx0, mz0 = 2.65, -0.55
            mast_pts = [
                (mx0 + 0.16, 28.3, mz0),
                (mx0 - 0.12, 28.3, mz0 + 0.14),
                (mx0 - 0.12, 28.3, mz0 - 0.14),
            ]
            mast_top = [
                (mx0 + 0.10, 33.4, mz0),
                (mx0 - 0.08, 33.4, mz0 + 0.09),
                (mx0 - 0.08, 33.4, mz0 - 0.09),
            ]
            for p_bot, p_top in zip(mast_pts, mast_top):
                b.add_strut(1, p_bot, p_top, radius=0.025, segments=6)
            if lod_idx == 0:
                for k in range(5):
                    frac = k / 5.0
                    frac_n = (k + 1) / 5.0
                    for idx_c in range(3):
                        nxt_c = (idx_c + 1) % 3
                        pa = tuple(mast_pts[idx_c][m] * (1 - frac) + mast_top[idx_c][m] * frac for m in range(3))
                        pb = tuple(mast_pts[nxt_c][m] * (1 - frac_n) + mast_top[nxt_c][m] * frac_n for m in range(3))
                        b.add_strut(1, pa, pb, radius=0.015, segments=5)
            # 3 small circular emitter/horn dishes at top of lattice mast
            for dx_h, dy_h, dz_h in [(0.18, 33.1, 0.0), (-0.12, 32.85, 0.18), (-0.12, 33.25, -0.18)]:
                b.add_frustum(9, 0.14, 0.14, dy_h, dy_h + 0.18, segments=8, center_x=mx0 + dx_h, center_z=mz0 + dz_h, cap_top=True, cap_bottom=True)

        # Dark cast-iron lantern murette sitting directly on the gallery deck (28.3 m to 29.5 m)
        b.add_frustum(1, 2.02, 1.95, 28.3, 29.5, segments=segs, cap_top=True)

        # Glass lantern enclosure (29.5 m to 31.9 m)
        b.add_frustum(2, 1.88, 1.88, 29.5, 31.9, segments=16)
        if lod_idx <= 1:
            # Chance Brothers diagonal diamond-lattice helical glazing mullions (12 CW + 12 CCW)
            n_mull = 12
            r_m = 1.90
            twist = 2.0 * math.pi / n_mull
            for i in range(n_mull):
                a0 = (i / n_mull) * 2.0 * math.pi
                a_cw = a0 + twist * 1.5
                a_ccw = a0 - twist * 1.5
                p_bot = (r_m * math.cos(a0), 29.5, r_m * math.sin(a0))
                p_cw = (r_m * math.cos(a_cw), 31.9, r_m * math.sin(a_cw))
                p_ccw = (r_m * math.cos(a_ccw), 31.9, r_m * math.sin(a_ccw))
                b.add_strut(1, p_bot, p_cw, radius=0.032, segments=6)
                b.add_strut(1, p_bot, p_ccw, radius=0.032, segments=6)

        # Internal glowing Fresnel lens drum (29.9 m to 31.4 m)
        b.add_frustum(3, 0.72, 0.72, 29.9, 31.4, segments=12, cap_top=True, cap_bottom=True)

        # Stark WHITE painted cupola dome + ventilator ball + lightning spire & arrow weathervane
        b.add_frustum(9, 2.02, 1.98, 31.9, 32.12, segments=segs, cap_bottom=True)
        b.add_dome(9, radius=1.98, y_base=32.12, height=1.28, rings=7, segments=segs)
        # Ventilator ball neck & sphere
        b.add_frustum(9, 0.32, 0.38, 33.32, 33.60, segments=12)
        b.add_dome(9, radius=0.38, y_base=33.60, height=0.36, rings=5, segments=12)
        # Spire + arrow weathervane
        b.add_frustum(9, 0.07, 0.025, 33.92, 35.15, segments=8)
        if lod_idx == 0:
            b.add_strut(9, (-0.55, 34.85, 0.0), (0.55, 34.85, 0.0), radius=0.02, segments=5)
            b.add_box(9, cx=-0.48, cy=34.85, cz=0.0, sx=0.22, sy=0.14, sz=0.03)

        # Working Fl W 20s maritime beacon (LOD0 only to avoid duplicate macro lights across LODs)
        if lod_idx == 0:
            b.add_light(
                MacroLightDef(
                    name="Barberyn_Beacon_Rotating_Beam",
                    translation=(0.0, 30.7, 0.0),
                    color=(1.0, 0.97, 0.86),
                    intensity=1800.0,
                    cone_angle=16.0,
                    has_simmetry=False,
                    flash_frequency=0.0,
                    flash_duration=0.0,
                    flash_phase=0.0,
                    rotation_speed=3.0,  # 3 RPM -> 20s sweep
                    day_night_cycle=True,
                )
            )
            b.add_light(
                MacroLightDef(
                    name="Barberyn_Beacon_Flash_Core",
                    translation=(0.0, 30.7, 0.0),
                    color=(1.0, 0.98, 0.90),
                    intensity=650.0,
                    cone_angle=360.0,
                    has_simmetry=True,
                    flash_frequency=3.0,  # 3 flashes/min -> Fl W 20s
                    flash_duration=0.6,
                    flash_phase=0.0,
                    rotation_speed=0.0,
                    day_night_cycle=True,
                )
            )

        filename = f"{base_name}_LOD{lod_idx}.gltf"
        b.write(MODELLIB_DIR / filename)
        lods_xml.append((min_size, filename))

    write_model_xml(MODELLIB_DIR / f"{base_name}.xml", guid=guid, lods=lods_xml)
    return {"name": base_name, "guid": guid}


def build_colonial_building(
    base_name: str,
    sx: float,
    sz: float,
    wall_h: float,
    roof_h: float,
    roof_mat_idx: int,
    has_jetty_east: bool = False,
    has_veranda_posts: bool = False,
) -> dict[str, Any]:
    """Build an OSM-matched Sri Lankan colonial building (with optional veranda & stone jetty)."""
    mats = _shared_materials()
    guid = _guid(base_name)
    lods_xml: list[tuple[int, str]] = []

    for lod_idx, min_size in [(0, 40), (1, 10), (2, 1)]:
        b = GltfModelBuilder(mats)
        # Weathered stone plinth skirt (-1.5 m to 0.35 m)
        b.add_box(7, cx=0.0, cy=-0.575, cz=0.0, sx=sx + 0.40, sy=1.85, sz=sz + 0.40, uv_tile_m=3.0)
        # Main whitewashed colonial stucco body
        b.add_box(4, cx=0.0, cy=0.35 + wall_h * 0.5, cz=0.0, sx=sx, sy=wall_h, sz=sz, uv_tile_m=4.5)
        # Dark timber eaves fascia trim under hip roof
        eave_y = 0.35 + wall_h
        overhang = 0.48 if lod_idx == 0 else 0.28
        b.add_box(1, cx=0.0, cy=eave_y - 0.08, cz=0.0, sx=sx + 0.16, sy=0.16, sz=sz + 0.16, uv_tile_m=2.0)
        # Overhanging hip roof
        b.add_hip_roof(
            roof_mat_idx,
            cx=0.0,
            y_eave=eave_y,
            cz=0.0,
            sx=sx,
            sz=sz,
            roof_height=roof_h,
            overhang=overhang,
            uv_tile_m=3.0,
        )
        if has_veranda_posts and lod_idx == 0:
            px_edge = sx * 0.5 + 0.25
            for pz in [-sz * 0.42, 0.0, sz * 0.42]:
                b.add_box(0, cx=px_edge, cy=0.35 + wall_h * 0.5, cz=pz, sx=0.20, sy=wall_h, sz=0.20)
        if has_jetty_east and lod_idx <= 1:
            # Stone boat landing quay extending east from the landing house
            b.add_box(7, cx=sx * 0.5 + 8.0, cy=-0.75, cz=0.0, sx=16.0, sy=2.2, sz=3.6, uv_tile_m=3.5)
            # Small timber/iron mooring bollards on jetty
            if lod_idx == 0:
                for bx in [sx * 0.5 + 3.0, sx * 0.5 + 9.0, sx * 0.5 + 15.0]:
                    b.add_box(1, cx=bx, cy=0.55, cz=1.4, sx=0.22, sy=0.45, sz=0.22)
                    b.add_box(1, cx=bx, cy=0.55, cz=-1.4, sx=0.22, sy=0.45, sz=0.22)

        filename = f"{base_name}_LOD{lod_idx}.gltf"
        b.write(MODELLIB_DIR / filename)
        lods_xml.append((min_size, filename))

    write_model_xml(MODELLIB_DIR / f"{base_name}.xml", guid=guid, lods=lods_xml)
    return {"name": base_name, "guid": guid}


def write_scenery_xml(guids: dict[str, str]) -> Path:
    """Write XSD-compliant MSFS scenery placement, POI, exclusion & polygon XML."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    xml_path = DATA_DIR / "lk_r068_c135_barberyn_island.xml"

    placements = [
        # (model_key, lat, lon, heading, alt, displayName)
        ("lk_r068_c135_barberyn_lighthouse", 6.463344, 79.968327, 0.0, 0.0, "Barberyn Lighthouse"),
        ("lk_r068_c135_barberyn_quarters_main", 6.463534, 79.968353, 0.0, 0.0, "Keeper Quarters Main"),
        ("lk_r068_c135_barberyn_quarters_east", 6.463562, 79.968538, 0.0, 0.0, "Keeper Quarters East (Clay Roof)"),
        ("lk_r068_c135_barberyn_quarters_north", 6.463681, 79.968440, 0.0, 0.0, "Keeper Quarters North"),
        ("lk_r068_c135_barberyn_entry_house", 6.463375, 79.968402, 0.0, 0.0, "Lighthouse Entry Annex"),
        ("lk_r068_c135_barberyn_store_annex", 6.463498, 79.968463, 0.0, 0.0, "Compound Store Annex"),
        ("lk_r068_c135_barberyn_pavilion", 6.463830, 79.968469, 35.0, 0.0, "North Compound Pavilion"),
        ("lk_r068_c136_barberyn_landing_house", 6.462552, 79.970013, 0.0, 0.0, "SE Boat Landing House and Jetty"),
    ]

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<FSData version="9.0">',
        '  <!-- Exclusion rectangle clearing autogen buildings over Barberyn Island -->',
        '  <ExclusionRectangle',
        '      displayName="Barberyn Island Autogen Exclusion"',
        '      latitudeMinimum="6.462000"',
        '      latitudeMaximum="6.464100"',
        '      longitudeMinimum="79.967800"',
        '      longitudeMaximum="79.970400"',
        '      excludeAllObjects="FALSE"',
        '      excludeGenericBuildingObjects="TRUE"',
        '      excludeLibraryObjects="TRUE" />',
        '',
        '  <!-- Lighthouse compound pad: clear stray autogen & gently feather plateau -->',
        '  <Polygon displayName="Barberyn Lighthouse Compound Pad" altitude="12.000000">',
        f'    <Attribute name="UniqueGUID" guid="{{359C73E8-06BE-4FB2-ABCB-EC942F7761D0}}" type="GUID" value="{_guid("poly_compound_pad")}"/>',
        '    <Attribute name="FlattenFalloff" guid="{5548FDB5-2267-4328-8E6F-FD0A45ADEC8F}" type="FLOAT32" value="25.000000"/>',
        '    <Attribute name="FlattenMode" guid="{065E9D4D-6984-4D2A-91FD-3C33C4F53B22}" type="UINT8" value="1"/>',
        '    <Attribute name="ExcludeDetectedBuildings" guid="{5C1A2387-1F07-47DF-A569-962CF6258E55}" type="UINT8" value="1"/>',
        '    <Attribute name="VegetationScale" guid="{6A043F59-E6F2-4117-A2E4-D510E7317C29}" type="UINT32" value="0"/>',
        '    <Attribute name="VegetationDensity" guid="{41EFF715-C392-4B31-A457-50A504353A90}" type="UINT32" value="0"/>',
        '    <Vertex lat="6.463870" lon="79.968250"/>',
        '    <Vertex lat="6.463870" lon="79.968610"/>',
        '    <Vertex lat="6.463280" lon="79.968610"/>',
        '    <Vertex lat="6.463280" lon="79.968250"/>',
        '  </Polygon>',
        '',
        '  <!-- SE Boat Landing clearing: keep jetty & landing house clear of trees -->',
        '  <Polygon displayName="Barberyn SE Boat Landing Clearing">',
        f'    <Attribute name="UniqueGUID" guid="{{359C73E8-06BE-4FB2-ABCB-EC942F7761D0}}" type="GUID" value="{_guid("poly_landing_clear")}"/>',
        '    <Attribute name="ExcludeDetectedBuildings" guid="{5C1A2387-1F07-47DF-A569-962CF6258E55}" type="UINT8" value="1"/>',
        '    <Attribute name="VegetationScale" guid="{6A043F59-E6F2-4117-A2E4-D510E7317C29}" type="UINT32" value="0"/>',
        '    <Attribute name="VegetationDensity" guid="{41EFF715-C392-4B31-A457-50A504353A90}" type="UINT32" value="0"/>',
        '    <Vertex lat="6.462660" lon="79.969850"/>',
        '    <Vertex lat="6.462660" lon="79.970300"/>',
        '    <Vertex lat="6.462440" lon="79.970300"/>',
        '    <Vertex lat="6.462440" lon="79.969850"/>',
        '  </Polygon>',
        '',
        '  <!-- Coastal tropical/coconut palm canopy framing the tower & island ridge -->',
        '  <Polygon displayName="Barberyn Coastal Palm Canopy">',
        f'    <Attribute name="UniqueGUID" guid="{{359C73E8-06BE-4FB2-ABCB-EC942F7761D0}}" type="GUID" value="{_guid("poly_coastal_palms")}"/>',
        '    <Attribute name="VegetationScale" guid="{6A043F59-E6F2-4117-A2E4-D510E7317C29}" type="UINT32" value="115"/>',
        '    <Attribute name="VegetationDensity" guid="{41EFF715-C392-4B31-A457-50A504353A90}" type="UINT32" value="40"/>',
        '    <Vertex lat="6.463800" lon="79.967700"/>',
        '    <Vertex lat="6.464250" lon="79.968900"/>',
        '    <Vertex lat="6.463450" lon="79.970050"/>',
        '    <Vertex lat="6.462000" lon="79.969750"/>',
        '    <Vertex lat="6.462100" lon="79.968200"/>',
        '  </Polygon>',
        '',
    ]

    for key, lat, lon, heading, alt, disp in placements:
        lines.extend(
            [
                f'  <SceneryObject displayName="{disp}" instanceId="{_guid("inst_" + key)}" lat="{lat:.6f}" lon="{lon:.6f}" alt="{alt:.3f}" pitch="0.0" bank="0.0" heading="{heading:.2f}" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE" imageComplexity="NORMAL">',
                f'    <LibraryObject name="{guids[key]}" scale="1.000"/>',
                "  </SceneryObject>",
            ]
        )

    lines.extend(
        [
            '',
            '  <!-- In-Sim & World Map POI Marker -->',
            f'  <LandmarkLocation instanceId="{_guid("poi_barberyn_lighthouse")}" displayName="Barberyn Island Lighthouse" lat="6.463344" lon="79.968327" alt="46.000" name="Barberyn Island Lighthouse" type="POI" offset="12.0" owner="dinidu"/>',
            '</FSData>',
            '',
        ]
    )

    xml_path.write_text("\n".join(lines), encoding="utf-8")
    return xml_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Barberyn Island scenery assets.")
    parser.add_argument("--refresh-aerial", action="store_true", help="Force re-download of Esri tiles")
    args = parser.parse_args()

    print("1/4 Generating Sri Lanka PBR textures...")
    generate_srilanka_pbr_textures(TEXTURE_DIR)

    print("2/4 Building Barberyn Island 3D glTF models & LODs...")
    models = [
        build_lighthouse_model(),
        build_colonial_building("lk_r068_c135_barberyn_quarters_main", sx=11.1, sz=15.4, wall_h=3.6, roof_h=2.0, roof_mat_idx=6, has_veranda_posts=True),
        build_colonial_building("lk_r068_c135_barberyn_quarters_east", sx=8.9, sz=10.7, wall_h=3.4, roof_h=1.9, roof_mat_idx=5, has_veranda_posts=True),
        build_colonial_building("lk_r068_c135_barberyn_quarters_north", sx=11.4, sz=10.9, wall_h=3.5, roof_h=1.9, roof_mat_idx=6, has_veranda_posts=True),
        build_colonial_building("lk_r068_c135_barberyn_entry_house", sx=7.3, sz=9.5, wall_h=3.2, roof_h=1.6, roof_mat_idx=6),
        build_colonial_building("lk_r068_c135_barberyn_store_annex", sx=6.8, sz=7.1, wall_h=3.0, roof_h=1.4, roof_mat_idx=6),
        build_colonial_building("lk_r068_c135_barberyn_pavilion", sx=5.5, sz=5.0, wall_h=2.8, roof_h=1.3, roof_mat_idx=6),
        build_colonial_building("lk_r068_c136_barberyn_landing_house", sx=18.5, sz=8.2, wall_h=3.4, roof_h=1.8, roof_mat_idx=5, has_jetty_east=True),
    ]
    guids = {m["name"]: m["guid"] for m in models}

    existing_tiles = list(CGL_TILES_DIR.glob("*.png")) if CGL_TILES_DIR.exists() else []
    if len(existing_tiles) >= 100 and not args.refresh_aerial:
        print(f"3/4 Keeping existing {len(existing_tiles)} ZL20 quadkey PNG tiles (pass --refresh-aerial to re-fetch).")
    else:
        print("3/4 Fetching public Esri Z18 aerial imagery & slicing ZL20 quadkey PNGs...")
        meta = build_feathered_zl20_cgl_tiles(
            polygons_latlon=BARBERYN_ISLAND_POLYGONS,
            output_tiles_dir=CGL_TILES_DIR,
            metadata_path=AERIAL_META_PATH,
        )
        print(f"    Generated {meta['target_tile_count']} ZL20 quadkey PNG tiles.")

    print("4/4 Writing MSFS scenery XML...")
    xml_path = write_scenery_xml(guids)
    print(f"    Wrote {xml_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
