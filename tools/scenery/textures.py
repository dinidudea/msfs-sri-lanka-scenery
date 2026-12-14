"""Procedural PBR texture generator (Albedo, COMP, DirectX Normal, Emissive) for MSFS."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


def _height_to_directx_normal(height: np.ndarray, strength: float = 2.0) -> Image.Image:
    """Convert a 2D normalized heightmap [0..1] into a DirectX tangent-space normal map."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength

    nx = -dx
    ny = dy  # DirectX flips Y relative to OpenGL
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= length
    ny /= length
    nz /= length

    rgb = np.stack(
        [
            np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255),
            np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255),
            np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255),
        ],
        axis=-1,
    ).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")


def _save_pbr_set(
    out_dir: Path,
    slug: str,
    albedo: np.ndarray,
    ao: np.ndarray,
    roughness: np.ndarray,
    metallic: np.ndarray,
    height: np.ndarray,
    normal_strength: float = 2.0,
    emissive: np.ndarray | None = None,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), mode="RGB").save(
        out_dir / f"{slug}_ALB.png"
    )
    comp = np.stack(
        [
            np.clip(ao * 255.0, 0, 255),
            np.clip(roughness * 255.0, 0, 255),
            np.clip(metallic * 255.0, 0, 255),
        ],
        axis=-1,
    ).astype(np.uint8)
    Image.fromarray(comp, mode="RGB").save(out_dir / f"{slug}_COMP.png")
    _height_to_directx_normal(height, strength=normal_strength).save(
        out_dir / f"{slug}_NORM.png"
    )
    if emissive is not None:
        Image.fromarray(np.clip(emissive, 0, 255).astype(np.uint8), mode="RGB").save(
            out_dir / f"{slug}_EMISS.png"
        )


def _fbm_noise(size: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    weight_sum = 0.0
    for grid_sz, weight in octaves:
        base = rng.random((grid_sz, grid_sz), dtype=np.float32)
        up = np.array(
            Image.fromarray((base * 255.0).astype(np.uint8), mode="L").resize(
                (size, size), Image.Resampling.BILINEAR
            ),
            dtype=np.float32,
        ) / 255.0
        acc += up * weight
        weight_sum += weight
    return acc / max(weight_sum, 1e-6)


def generate_srilanka_pbr_textures(texture_dir: Path) -> None:
    """Generate shared Sri Lanka architectural PBR texture sets in texture_dir."""
    # 1. Rusticated whitewashed granite ashlar masonry (2048x2048) for Barberyn Lighthouse
    sz = 2048
    noise = _fbm_noise(sz, seed=101, octaves=[(16, 0.35), (64, 0.35), (256, 0.30)])
    y_idx, x_idx = np.mgrid[0:sz, 0:sz]
    course_h = 64
    block_w = 128
    row_id = y_idx // course_h
    x_shifted = (x_idx + (row_id % 2) * (block_w // 2)) % sz
    dy_block = np.minimum(y_idx % course_h, course_h - (y_idx % course_h)).astype(np.float32)
    dx_block = np.minimum(x_shifted % block_w, block_w - (x_shifted % block_w)).astype(np.float32)
    bevel = np.clip(np.minimum(dy_block / 7.0, dx_block / 7.0), 0.0, 1.0)
    mortar = (np.minimum(dy_block, dx_block) < 3.0).astype(np.float32)

    weathering = 0.91 + 0.08 * noise - 0.14 * mortar
    alb = np.stack(
        [
            245.0 * weathering,
            243.0 * weathering,
            238.0 * weathering,
        ],
        axis=-1,
    )
    ao = np.clip(0.55 + 0.45 * bevel - 0.12 * (1.0 - noise), 0.25, 1.0)
    rough = np.clip(0.76 + 0.14 * noise + 0.10 * mortar, 0.5, 0.96)
    metal = np.zeros((sz, sz), dtype=np.float32)
    height = np.clip(0.75 * bevel + 0.25 * noise - 0.35 * mortar, 0.0, 1.0)
    _save_pbr_set(texture_dir, "lk_granite_whitewash", alb, ao, rough, metal, height, normal_strength=4.2)

    # 2. Dark painted cast iron (1024x1024) for lantern mullions, gallery railings & mast
    sz = 1024
    noise = _fbm_noise(sz, seed=202, octaves=[(16, 0.5), (128, 0.5)])
    alb = np.stack([42.0 + 14.0 * noise, 46.0 + 14.0 * noise, 52.0 + 14.0 * noise], axis=-1)
    ao = 0.85 + 0.15 * noise
    rough = np.clip(0.38 + 0.18 * noise, 0.2, 0.7)
    metal = np.full((sz, sz), 0.78, dtype=np.float32)
    height = 0.5 + 0.15 * noise
    _save_pbr_set(texture_dir, "lk_dark_iron", alb, ao, rough, metal, height, normal_strength=1.0)

    # 3. Sri Lankan colonial whitewashed stucco wall + louvered windows + night emissive (1024x1024)
    sz = 1024
    noise = _fbm_noise(sz, seed=303, octaves=[(8, 0.45), (32, 0.35), (128, 0.2)])
    alb = np.stack(
        [
            232.0 * (0.90 + 0.10 * noise),
            224.0 * (0.89 + 0.11 * noise),
            208.0 * (0.88 + 0.12 * noise),
        ],
        axis=-1,
    )
    ao = 0.86 + 0.14 * noise
    rough = np.clip(0.78 + 0.15 * noise, 0.5, 0.96)
    metal = np.zeros((sz, sz), dtype=np.float32)
    height = 0.55 + 0.25 * noise
    emiss = np.zeros((sz, sz, 3), dtype=np.float32)

    # Add two colonial louvered/glass windows in the middle band
    for wx0, wx1 in [(180, 360), (664, 844)]:
        wy0, wy1 = 300, 700
        # Dark teak wooden frame
        alb[wy0:wy1, wx0:wx1] = [68.0, 48.0, 34.0]
        height[wy0:wy1, wx0:wx1] = 0.25
        rough[wy0:wy1, wx0:wx1] = 0.55
        # Inner warm-lit panes
        px0, px1 = wx0 + 20, wx1 - 20
        py0, py1 = wy0 + 20, wy1 - 20
        alb[py0:py1, px0:px1] = [44.0, 52.0, 58.0]
        rough[py0:py1, px0:px1] = 0.18
        emiss[py0:py1, px0:px1] = [255.0, 198.0, 118.0]
        # Mullion crossbars
        mid_x = (px0 + px1) // 2
        mid_y = (py0 + py1) // 2
        alb[py0:py1, mid_x - 5 : mid_x + 5] = [68.0, 48.0, 34.0]
        emiss[py0:py1, mid_x - 5 : mid_x + 5] = [0.0, 0.0, 0.0]
        alb[mid_y - 5 : mid_y + 5, px0:px1] = [68.0, 48.0, 34.0]
        emiss[mid_y - 5 : mid_y + 5, px0:px1] = [0.0, 0.0, 0.0]

    _save_pbr_set(
        texture_dir,
        "lk_colonial_wall",
        alb,
        ao,
        rough,
        metal,
        height,
        normal_strength=1.8,
        emissive=emiss,
    )

    # 4. Terracotta clay roof tiles (1024x1024)
    sz = 1024
    noise = _fbm_noise(sz, seed=404, octaves=[(16, 0.4), (64, 0.4), (256, 0.2)])
    y_idx, x_idx = np.mgrid[0:sz, 0:sz]
    ridge_wave = np.sin(x_idx * (2.0 * np.pi / 32.0)) * 0.5 + 0.5
    row_step = ((y_idx % 48) < 5).astype(np.float32)
    tile_var = 0.82 + 0.24 * noise - 0.12 * row_step
    alb = np.stack(
        [
            156.0 * tile_var,
            78.0 * tile_var,
            48.0 * tile_var,
        ],
        axis=-1,
    )
    ao = np.clip(0.85 + 0.15 * ridge_wave - 0.28 * row_step, 0.3, 1.0)
    rough = np.clip(0.70 + 0.20 * noise, 0.45, 0.95)
    metal = np.zeros((sz, sz), dtype=np.float32)
    height = np.clip(0.5 * ridge_wave + 0.35 * (1.0 - row_step) + 0.15 * noise, 0.0, 1.0)
    _save_pbr_set(texture_dir, "lk_clay_tile_roof", alb, ao, rough, metal, height, normal_strength=2.6)

    # 5. Weathered colonial corrugated metal / asbestos sheet roof (1024x1024, sage-grey)
    sz = 1024
    noise = _fbm_noise(sz, seed=505, octaves=[(8, 0.45), (32, 0.35), (128, 0.2)])
    y_idx, x_idx = np.mgrid[0:sz, 0:sz]
    corrug = np.sin(x_idx * (2.0 * np.pi / 16.0)) * 0.5 + 0.5
    seam_y = ((y_idx % 128) < 3).astype(np.float32)
    tone = 0.84 + 0.22 * noise - 0.10 * seam_y
    alb = np.stack([128.0 * tone, 134.0 * tone, 114.0 * tone], axis=-1)
    ao = np.clip(0.86 + 0.14 * corrug - 0.25 * seam_y, 0.35, 1.0)
    rough = np.clip(0.55 + 0.25 * noise, 0.3, 0.9)
    metal = np.full((sz, sz), 0.35, dtype=np.float32)
    height = np.clip(0.65 * corrug + 0.25 * (1.0 - seam_y) + 0.10 * noise, 0.0, 1.0)
    _save_pbr_set(texture_dir, "lk_colonial_metal_roof", alb, ao, rough, metal, height, normal_strength=2.2)

    # 6. Weathered granite stone / concrete plinth & landing jetty (1024x1024)
    sz = 1024
    noise = _fbm_noise(sz, seed=606, octaves=[(12, 0.4), (48, 0.35), (192, 0.25)])
    alb = np.stack(
        [
            142.0 * (0.82 + 0.24 * noise),
            138.0 * (0.82 + 0.24 * noise),
            128.0 * (0.82 + 0.24 * noise),
        ],
        axis=-1,
    )
    ao = 0.78 + 0.22 * noise
    rough = np.clip(0.82 + 0.14 * noise, 0.55, 0.98)
    metal = np.zeros((sz, sz), dtype=np.float32)
    height = noise
    _save_pbr_set(texture_dir, "lk_weathered_stone", alb, ao, rough, metal, height, normal_strength=2.4)

    # 7. Golden-ochre louvered wooden shutters (512x512) for Barberyn Lighthouse staircase windows
    sz = 512
    noise = _fbm_noise(sz, seed=707, octaves=[(8, 0.5), (32, 0.3), (128, 0.2)])
    y_idx, x_idx = np.mgrid[0:sz, 0:sz]
    slat = ((y_idx % 24) / 24.0).astype(np.float32)
    border = ((x_idx < 36) | (x_idx >= sz - 36) | (y_idx < 36) | (y_idx >= sz - 36)).astype(np.float32)
    slat_shade = np.where(border > 0.5, 0.95, 0.65 + 0.35 * slat)
    alb = np.stack(
        [
            208.0 * slat_shade * (0.92 + 0.10 * noise),
            162.0 * slat_shade * (0.92 + 0.10 * noise),
            52.0 * slat_shade * (0.92 + 0.10 * noise),
        ],
        axis=-1,
    )
    ao = np.clip(np.where(border > 0.5, 0.92, 0.55 + 0.45 * slat), 0.3, 1.0)
    rough = np.clip(0.62 + 0.15 * noise, 0.4, 0.9)
    metal = np.zeros((sz, sz), dtype=np.float32)
    height = np.where(border > 0.5, 0.9, 0.2 + 0.6 * slat)
    emiss = np.zeros((sz, sz, 3), dtype=np.float32)
    # Subtle warm stairway glow between louvers at night
    slit = (border < 0.5) & ((y_idx % 24) < 5)
    emiss[slit] = [140.0, 95.0, 42.0]
    _save_pbr_set(
        texture_dir,
        "lk_ochre_shutter",
        alb,
        ao,
        rough,
        metal,
        height,
        normal_strength=2.2,
        emissive=emiss,
    )

    # 8. Stark white painted metal (1024x1024) for Barberyn cupola dome, ventilator ball & weathervane
    sz = 1024
    noise = _fbm_noise(sz, seed=808, octaves=[(16, 0.5), (128, 0.5)])
    alb = np.stack([238.0 + 10.0 * noise, 240.0 + 10.0 * noise, 242.0 + 10.0 * noise], axis=-1)
    ao = 0.88 + 0.12 * noise
    rough = np.clip(0.32 + 0.14 * noise, 0.2, 0.6)
    metal = np.full((sz, sz), 0.45, dtype=np.float32)
    height = 0.5 + 0.12 * noise
    _save_pbr_set(texture_dir, "lk_white_painted_metal", alb, ao, rough, metal, height, normal_strength=0.9)
