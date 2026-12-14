"""Public aerial imagery fetcher and Bing-Quadkey ZL20 PNG tile slicer for MSFS CGL."""

from __future__ import annotations

import io
import json
import math
import struct
import urllib.request
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TILE_SIZE = 256
ESRI_URL_TEMPLATE = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
)


def latlon_to_tile_xy(lat_deg: float, lon_deg: float, zoom: int) -> tuple[int, int]:
    """Convert WGS84 lat/lon to WebMercator tile (x, y) at zoom."""
    n = 1 << zoom
    lat_rad = math.radians(lat_deg)
    x = int(math.floor((lon_deg + 180.0) / 360.0 * n))
    y = int(
        math.floor(
            (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi)
            / 2.0
            * n
        )
    )
    return (max(0, min(n - 1, x)), max(0, min(n - 1, y)))


def latlon_to_global_pixel(lat_deg: float, lon_deg: float, zoom: int) -> tuple[float, float]:
    """Convert WGS84 lat/lon to global WebMercator pixel coordinates at zoom."""
    n = (1 << zoom) * TILE_SIZE
    lat_rad = math.radians(lat_deg)
    px = ((lon_deg + 180.0) / 360.0) * n
    py = (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n
    return (px, py)


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _write_png_rgba16(path: Path, rgba_u8: np.ndarray) -> None:
    """Write a (H, W, 4) uint8 array as a true 16-bit per channel RGBA PNG (MSFS CGL spec)."""
    height, width, channels = rgba_u8.shape
    if channels != 4:
        raise ValueError(f"Expected 4 channels (RGBA), got {channels}")
    rgba_u16_be = (rgba_u8.astype(np.uint16) * 257).astype(">u2")
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # PNG filter type 0 (None)
        raw_rows.extend(rgba_u16_be[y].tobytes())
    ihdr = struct.pack(">IIBBBBB", width, height, 16, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )
    path.write_bytes(png_bytes)


def tile_xy_to_quadkey(x: int, y: int, zoom: int) -> str:
    """Convert WebMercator tile (x, y, zoom) to Bing Maps Quadkey string."""
    chars: list[str] = []
    for i in range(zoom, 0, -1):
        digit = 0
        mask = 1 << (i - 1)
        if (x & mask) != 0:
            digit += 1
        if (y & mask) != 0:
            digit += 2
        chars.append(str(digit))
    return "".join(chars)


def _download_esri_tile(x: int, y: int, zoom: int) -> Image.Image:
    url = ESRI_URL_TEMPLATE.format(z=zoom, y=y, x=x)
    req = urllib.request.Request(url, headers={"User-Agent": "msfs-sri-lanka-scenery/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    img = Image.open(io.BytesIO(data)).convert("RGB")
    # Reject known grey placeholder tiles ("Map data not yet available") while allowing real ocean tiles
    arr = np.asarray(img, dtype=np.float32)
    ch_mean = arr.mean(axis=(0, 1))
    is_grey_placeholder = (
        float(ch_mean.min()) > 180.0
        and float(ch_mean.max() - ch_mean.min()) < 8.0
        and float(arr.std()) < 25.0
    )
    if is_grey_placeholder:
        raise RuntimeError(f"Placeholder tile returned at z={zoom} x={x} y={y}")
    return img


def build_feathered_zl20_cgl_tiles(
    polygons_latlon: list[list[tuple[float, float]]],
    output_tiles_dir: Path,
    metadata_path: Path,
    source_zoom: int = 18,
    target_zoom: int = 20,
    expand_px_at_target: int = 160,
    feather_radius_px: int = 64,
    clear_existing: bool = False,
) -> dict[str, Any]:
    """
    Fetch public Esri World Imagery at source_zoom covering polygons_latlon,
    apply smooth coastal alpha feathering, and slice 256x256 RGBA ZL20 quadkey PNGs.
    """
    all_pts = [pt for poly in polygons_latlon for pt in poly]
    south = min(p[0] for p in all_pts) - 0.0005
    north = max(p[0] for p in all_pts) + 0.0005
    west = min(p[1] for p in all_pts) - 0.0005
    east = max(p[1] for p in all_pts) + 0.0005

    tx0, ty0 = latlon_to_tile_xy(north, west, source_zoom)
    tx1, ty1 = latlon_to_tile_xy(south, east, source_zoom)

    src_cols = tx1 - tx0 + 1
    src_rows = ty1 - ty0 + 1
    mosaic_src = Image.new("RGB", (src_cols * TILE_SIZE, src_rows * TILE_SIZE))

    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            tile_img = _download_esri_tile(tx, ty, source_zoom)
            mosaic_src.paste(tile_img, ((tx - tx0) * TILE_SIZE, (ty - ty0) * TILE_SIZE))

    scale = 1 << (target_zoom - source_zoom)
    target_w = mosaic_src.width * scale
    target_h = mosaic_src.height * scale
    mosaic_hi = mosaic_src.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Build coastline mask at source_zoom resolution first (fast O(1) morphological expansion)
    mask_src = Image.new("L", (mosaic_src.width, mosaic_src.height), 0)
    draw_src = ImageDraw.Draw(mask_src)
    origin_src_x = tx0 * TILE_SIZE
    origin_src_y = ty0 * TILE_SIZE
    for poly in polygons_latlon:
        pts_src = []
        for lat, lon in poly:
            gx, gy = latlon_to_global_pixel(lat, lon, source_zoom)
            pts_src.append((gx - origin_src_x, gy - origin_src_y))
        draw_src.polygon(pts_src, fill=255)

    # Expand by ~expand_px_at_target / scale at source_zoom using separable GaussianBlur + threshold
    expand_src = max(1.0, expand_px_at_target / float(scale))
    blurred_expand = mask_src.filter(ImageFilter.GaussianBlur(radius=expand_src * 0.65))
    mask_arr = np.asarray(blurred_expand, dtype=np.uint8)
    mask_expanded = Image.fromarray(np.where(mask_arr > 28, 255, 0).astype(np.uint8), mode="L")

    mask = mask_expanded.resize((target_w, target_h), Image.Resampling.BILINEAR)
    if feather_radius_px > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(radius=feather_radius_px))

    mosaic_rgba = mosaic_hi.convert("RGBA")
    mosaic_rgba.putalpha(mask)

    # Align and slice into exact ZL20 256x256 quadkey tiles
    output_tiles_dir.mkdir(parents=True, exist_ok=True)
    if clear_existing:
        for old_png in output_tiles_dir.glob("*.png"):
            old_png.unlink()

    zl20_x0 = tx0 * scale
    zl20_y0 = ty0 * scale
    zl20_x1 = (tx1 + 1) * scale - 1
    zl20_y1 = (ty1 + 1) * scale - 1

    written_tiles: list[str] = []
    for gy in range(zl20_y0, zl20_y1 + 1):
        for gx in range(zl20_x0, zl20_x1 + 1):
            lx0 = (gx - zl20_x0) * TILE_SIZE
            ly0 = (gy - zl20_y0) * TILE_SIZE
            sub = mosaic_rgba.crop((lx0, ly0, lx0 + TILE_SIZE, ly0 + TILE_SIZE))
            sub_arr = np.asarray(sub, dtype=np.uint8)
            if int(sub_arr[:, :, 3].max()) < 4:
                continue
            qk = tile_xy_to_quadkey(gx, gy, target_zoom)
            _write_png_rgba16(output_tiles_dir / f"{qk}.png", sub_arr)
            written_tiles.append(qk)

    meta = {
        "source": "Esri World Imagery (ArcGIS MapServer)",
        "source_zoom": source_zoom,
        "target_zoom": target_zoom,
        "source_tile_range": {"x": [tx0, tx1], "y": [ty0, ty1]},
        "target_tile_count": len(written_tiles),
        "quadkeys": written_tiles,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta
