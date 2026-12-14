"""Pure-Python + NumPy glTF 2.0 / MSFS ModelLib builder (PBR, Glass, Macro Lights, LODs)."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


@dataclass
class MaterialDef:
    name: str
    albedo_uri: str | None = None
    comp_uri: str | None = None
    normal_uri: str | None = None
    emissive_uri: str | None = None
    base_color: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0, 1.0])
    metallic: float = 0.0
    roughness: float = 1.0
    emissive_factor: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    alpha_mode: str = "OPAQUE"
    double_sided: bool = False
    is_glass: bool = False
    glass_reflection_mask: float = 0.65
    glass_deformation: float = 0.0


@dataclass
class MacroLightDef:
    name: str
    translation: tuple[float, float, float]
    color: tuple[float, float, float]
    intensity: float
    cone_angle: float = 360.0
    has_simmetry: bool = True
    flash_frequency: float = 0.0
    flash_duration: float = 0.0
    flash_phase: float = 0.0
    rotation_speed: float = 0.0
    day_night_cycle: bool = True
    rotation_quat: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0)


class MeshBucket:
    """Collects geometry for a single material before packing into glTF buffers."""

    def __init__(self, material_index: int) -> None:
        self.material_index = material_index
        self.positions: list[np.ndarray] = []
        self.normals: list[np.ndarray] = []
        self.uvs: list[np.ndarray] = []
        self.tangents: list[np.ndarray] = []
        self.indices: list[np.ndarray] = []
        self.vertex_count = 0

    def add_mesh(
        self,
        pos: np.ndarray,
        norm: np.ndarray,
        uv: np.ndarray,
        idx: np.ndarray,
    ) -> None:
        pos = np.asarray(pos, dtype=np.float32)
        norm = np.asarray(norm, dtype=np.float32)
        uv = np.asarray(uv, dtype=np.float32)
        idx = np.asarray(idx, dtype=np.uint32)

        tan = _compute_tangents(pos, norm, uv, idx)
        self.positions.append(pos)
        self.normals.append(norm)
        self.uvs.append(uv)
        self.tangents.append(tan)
        self.indices.append(idx + self.vertex_count)
        self.vertex_count += len(pos)

    def packed(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        return (
            np.vstack(self.positions).astype(np.float32),
            np.vstack(self.normals).astype(np.float32),
            np.vstack(self.uvs).astype(np.float32),
            np.vstack(self.tangents).astype(np.float32),
            np.concatenate(self.indices).astype(np.uint32),
        )


def _compute_tangents(
    pos: np.ndarray,
    norm: np.ndarray,
    uv: np.ndarray,
    idx: np.ndarray,
) -> np.ndarray:
    """Compute per-vertex vec4 tangents (tx, ty, tz, handedness) for DirectX normal mapping."""
    n_verts = len(pos)
    tan1 = np.zeros((n_verts, 3), dtype=np.float64)
    tan2 = np.zeros((n_verts, 3), dtype=np.float64)

    tris = idx.reshape(-1, 3)
    for i0, i1, i2 in tris:
        p0, p1, p2 = pos[i0], pos[i1], pos[i2]
        w0, w1, w2 = uv[i0], uv[i1], uv[i2]

        e1 = p1 - p0
        e2 = p2 - p0
        du1, dv1 = float(w1[0] - w0[0]), float(w1[1] - w0[1])
        du2, dv2 = float(w2[0] - w0[0]), float(w2[1] - w0[1])

        det = du1 * dv2 - du2 * dv1
        if abs(det) < 1e-12:
            continue
        r = 1.0 / det
        sdir = (e1 * dv2 - e2 * dv1) * r
        tdir = (e2 * du1 - e1 * du2) * r

        tan1[i0] += sdir
        tan1[i1] += sdir
        tan1[i2] += sdir
        tan2[i0] += tdir
        tan2[i1] += tdir
        tan2[i2] += tdir

    out = np.zeros((n_verts, 4), dtype=np.float32)
    for i in range(n_verts):
        n = norm[i].astype(np.float64)
        n_len = np.linalg.norm(n)
        if n_len < 1e-8:
            n = np.array([0.0, 1.0, 0.0])
        else:
            n = n / n_len
        t = tan1[i]
        # Gram-Schmidt orthogonalize
        t_ortho = t - n * np.dot(n, t)
        t_len = np.linalg.norm(t_ortho)
        if t_len < 1e-8:
            # Fallback arbitrary orthogonal tangent
            up = np.array([0.0, 0.0, 1.0]) if abs(n[1]) > 0.9 else np.array([0.0, 1.0, 0.0])
            t_ortho = np.cross(up, n)
            t_ortho /= max(np.linalg.norm(t_ortho), 1e-8)
        else:
            t_ortho /= t_len
        w = -1.0 if np.dot(np.cross(n, t_ortho), tan2[i]) < 0.0 else 1.0
        out[i] = [t_ortho[0], t_ortho[1], t_ortho[2], w]
    return out


class GltfModelBuilder:
    """Assembles multi-material geometry and MSFS macro lights into .gltf + .bin."""

    def __init__(self, materials: list[MaterialDef]) -> None:
        self.materials = materials
        self.buckets: dict[int, MeshBucket] = {}
        self.lights: list[MacroLightDef] = []

    def bucket(self, mat_idx: int) -> MeshBucket:
        if mat_idx not in self.buckets:
            self.buckets[mat_idx] = MeshBucket(mat_idx)
        return self.buckets[mat_idx]

    def add_light(self, light: MacroLightDef) -> None:
        self.lights.append(light)

    def add_frustum(
        self,
        mat_idx: int,
        r_bottom: float,
        r_top: float,
        y_bottom: float,
        y_top: float,
        segments: int = 24,
        center_x: float = 0.0,
        center_z: float = 0.0,
        uv_scale_u: float = 1.0,
        uv_scale_v: float = 1.0,
        cap_bottom: bool = False,
        cap_top: bool = False,
    ) -> None:
        """Add a vertical cylinder or tapered frustum centered at (center_x, _, center_z)."""
        height = y_top - y_bottom
        dr = r_bottom - r_top
        slope_len = math.hypot(height, dr)
        ny = dr / slope_len if slope_len > 1e-8 else 0.0
        nr = height / slope_len if slope_len > 1e-8 else 1.0

        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []

        for j in range(segments + 1):
            frac = j / segments
            ang = frac * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            u = frac * uv_scale_u

            # Bottom ring
            pos.append([center_x + r_bottom * ca, y_bottom, center_z + r_bottom * sa])
            norm.append([nr * ca, ny, nr * sa])
            uv.append([u, 0.0])

            # Top ring
            pos.append([center_x + r_top * ca, y_top, center_z + r_top * sa])
            norm.append([nr * ca, ny, nr * sa])
            uv.append([u, uv_scale_v])

        for j in range(segments):
            b0 = 2 * j
            t0 = b0 + 1
            b1 = 2 * (j + 1)
            t1 = b1 + 1
            # Outward CCW winding when viewed from outside (+Y up)
            idx.extend([b0, t0, b1, b1, t0, t1])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

        if cap_top and r_top > 1e-4:
            self.add_disc(mat_idx, r_top, y_top, segments, center_x, center_z, up=True)
        if cap_bottom and r_bottom > 1e-4:
            self.add_disc(mat_idx, r_bottom, y_bottom, segments, center_x, center_z, up=False)

    def add_disc(
        self,
        mat_idx: int,
        radius: float,
        y: float,
        segments: int = 24,
        center_x: float = 0.0,
        center_z: float = 0.0,
        up: bool = True,
    ) -> None:
        ny = 1.0 if up else -1.0
        pos = [[center_x, y, center_z]]
        norm = [[0.0, ny, 0.0]]
        uv = [[0.5, 0.5]]
        idx: list[int] = []

        for j in range(segments + 1):
            ang = (j / segments) * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            pos.append([center_x + radius * ca, y, center_z + radius * sa])
            norm.append([0.0, ny, 0.0])
            uv.append([0.5 + 0.5 * ca, 0.5 + 0.5 * sa])

        for j in range(1, segments + 1):
            if up:
                idx.extend([0, j + 1, j])
            else:
                idx.extend([0, j, j + 1])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def add_dome(
        self,
        mat_idx: int,
        radius: float,
        y_base: float,
        height: float,
        rings: int = 8,
        segments: int = 24,
        center_x: float = 0.0,
        center_z: float = 0.0,
    ) -> None:
        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []

        for i in range(rings + 1):
            v_frac = i / rings
            phi = v_frac * (math.pi * 0.5)
            r_ring = radius * math.cos(phi)
            y_ring = y_base + height * math.sin(phi)
            for j in range(segments + 1):
                u_frac = j / segments
                theta = u_frac * 2.0 * math.pi
                ca, sa = math.cos(theta), math.sin(theta)
                nx = math.cos(phi) * ca
                ny = math.sin(phi)
                nz = math.cos(phi) * sa
                pos.append([center_x + r_ring * ca, y_ring, center_z + r_ring * sa])
                norm.append([nx, ny, nz])
                uv.append([u_frac, v_frac])

        stride = segments + 1
        for i in range(rings):
            for j in range(segments):
                a = i * stride + j
                b = a + stride
                c = a + 1
                d = b + 1
                idx.extend([a, b, c, c, b, d])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def add_canonical_stupa_dome(
        self,
        mat_idx: int,
        shape: str,
        radius: float,
        y_base: float,
        height: float | None = None,
        rings: int = 28,
        segments: int = 64,
        center_x: float = 0.0,
        center_z: float = 0.0,
    ) -> None:
        """
        Add a Sri Lankan stupa Garbha dome conforming to one of the six canonical
        shapes of the Vijayantha Potha:
          - bubbulakara: true water-bubble hemisphere (H = R)
          - dhanyakara:  paddy-heap conic-parabolic mound (H ≈ 0.92 R)
          - ghantakara:  bell-shaped profile with gentle basal flare & waist (H ≈ 1.05 R)
          - ghatakara:   pot-shaped convex belly tucked at base (H ≈ 0.95 R)
          - padmakara:   lotus-bud dome with subtle basal lotus flutes (H ≈ 0.95 R)
          - amalakara:   oblate ribbed nelli-fruit contour (H ≈ 0.78 R)
        """
        canon = shape.strip().lower()
        default_heights = {
            "bubbulakara": radius * 1.00,
            "dhanyakara": radius * 0.92,
            "ghantakara": radius * 1.05,
            "ghatakara": radius * 0.95,
            "padmakara": radius * 0.95,
            "amalakara": radius * 0.78,
        }
        if canon not in default_heights:
            raise ValueError(f"Unknown canonical stupa shape '{shape}'. Expected one of {sorted(default_heights)}")
        dome_h = default_heights[canon] if height is None else height

        def profile_ry(t: float, theta: float) -> tuple[float, float]:
            t = max(0.0, min(1.0, t))
            phi = t * (math.pi * 0.5)
            if canon == "bubbulakara":
                return radius * math.cos(phi), y_base + dome_h * math.sin(phi)
            if canon == "dhanyakara":
                r = radius * math.pow(max(0.0, 1.0 - math.pow(t, 1.65)), 0.58)
                return r, y_base + dome_h * t
            if canon == "ghantakara":
                flare = 1.06 * math.exp(-5.0 * t) - 0.10 * math.exp(-16.0 * (t - 0.24) ** 2)
                r = radius * math.cos(phi) * (0.94 + 0.08 * flare)
                return max(0.0, r), y_base + dome_h * math.sin(phi)
            if canon == "ghatakara":
                belly = 1.0 + 0.14 * math.sin(math.pi * t) - 0.12 * (1.0 - t) ** 3
                r = radius * math.cos(phi) * belly
                return max(0.0, r), y_base + dome_h * math.sin(phi)
            if canon == "padmakara":
                petal = 1.0 + 0.035 * (1.0 - t) * math.cos(16.0 * theta)
                r = radius * math.cos(phi) * petal
                return max(0.0, r), y_base + dome_h * math.sin(phi)
            # amalakara
            ribs = 1.0 + 0.04 * math.sin(math.pi * t) * math.cos(12.0 * theta)
            r = radius * math.cos(phi) * ribs
            return max(0.0, r), y_base + dome_h * math.sin(phi)

        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []
        eps_t = 1e-3
        eps_th = 1e-3

        for i in range(rings + 1):
            t = i / rings
            for j in range(segments + 1):
                u_frac = j / segments
                theta = u_frac * 2.0 * math.pi
                ca, sa = math.cos(theta), math.sin(theta)
                r, y = profile_ry(t, theta)
                x = center_x + r * ca
                z = center_z + r * sa

                # Numerical partial derivatives for smooth outward normals
                t0, t1 = max(0.0, t - eps_t), min(1.0, t + eps_t)
                r0, y0 = profile_ry(t0, theta)
                r1, y1 = profile_ry(t1, theta)
                dt_vec = np.array([(r1 - r0) * ca, y1 - y0, (r1 - r0) * sa], dtype=np.float64)

                ra, ya = profile_ry(t, theta - eps_th)
                rb, yb = profile_ry(t, theta + eps_th)
                dth_vec = np.array(
                    [
                        rb * math.cos(theta + eps_th) - ra * math.cos(theta - eps_th),
                        yb - ya,
                        rb * math.sin(theta + eps_th) - ra * math.sin(theta - eps_th),
                    ],
                    dtype=np.float64,
                )
                n = np.cross(dth_vec, dt_vec)
                n_len = float(np.linalg.norm(n))
                if n_len < 1e-8 or t >= 1.0 - 1e-4:
                    n = np.array([0.0, 1.0, 0.0], dtype=np.float64)
                else:
                    n = n / n_len
                    if t < 0.999 and (n[0] * ca + n[2] * sa) < 0.0:
                        n = -n

                pos.append([x, y, z])
                norm.append([float(n[0]), float(n[1]), float(n[2])])
                uv.append([u_frac * 4.0, t * 2.0])

        stride = segments + 1
        for i in range(rings):
            for j in range(segments):
                a = i * stride + j
                b = a + stride
                c = a + 1
                d = b + 1
                idx.extend([a, b, c, c, b, d])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def add_box(
        self,
        mat_idx: int,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        uv_tile_m: float = 4.0,
    ) -> None:
        """Add an axis-aligned box with clean per-face normals and world-scaled UVs."""
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        faces = [
            # (normal, 4 CCW corners, u_span, v_span)
            ([0.0, 0.0, 1.0], [[-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz]], sx, sy),
            ([0.0, 0.0, -1.0], [[hx, -hy, -hz], [-hx, -hy, -hz], [-hx, hy, -hz], [hx, hy, -hz]], sx, sy),
            ([1.0, 0.0, 0.0], [[hx, -hy, hz], [hx, -hy, -hz], [hx, hy, -hz], [hx, hy, hz]], sz, sy),
            ([-1.0, 0.0, 0.0], [[-hx, -hy, -hz], [-hx, -hy, hz], [-hx, hy, hz], [-hx, hy, -hz]], sz, sy),
            ([0.0, 1.0, 0.0], [[-hx, hy, hz], [hx, hy, hz], [hx, hy, -hz], [-hx, hy, -hz]], sx, sz),
            ([0.0, -1.0, 0.0], [[-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz]], sx, sz),
        ]
        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []
        for f_idx, (n, corners, us, vs) in enumerate(faces):
            u_max = max(us / uv_tile_m, 0.25)
            v_max = max(vs / uv_tile_m, 0.25)
            uvs = [[0.0, 0.0], [u_max, 0.0], [u_max, v_max], [0.0, v_max]]
            base = f_idx * 4
            for c, t in zip(corners, uvs):
                pos.append([cx + c[0], cy + c[1], cz + c[2]])
                norm.append(n)
                uv.append(t)
            idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def add_rotated_box(
        self,
        mat_idx: int,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        yaw_rad: float,
        uv_tile_m: float = 2.0,
    ) -> None:
        """Add a box rotated around the vertical Y axis at (cx, cy, cz)."""
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        c_y, s_y = math.cos(yaw_rad), math.sin(yaw_rad)

        def rot_pt(pt: list[float]) -> list[float]:
            rx = pt[0] * c_y + pt[2] * s_y
            rz = -pt[0] * s_y + pt[2] * c_y
            return [cx + rx, cy + pt[1], cz + rz]

        def rot_n(n: list[float]) -> list[float]:
            rx = n[0] * c_y + n[2] * s_y
            rz = -n[0] * s_y + n[2] * c_y
            return [rx, n[1], rz]

        faces = [
            ([0.0, 0.0, 1.0], [[-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz]], sx, sy),
            ([0.0, 0.0, -1.0], [[hx, -hy, -hz], [-hx, -hy, -hz], [-hx, hy, -hz], [hx, hy, -hz]], sx, sy),
            ([1.0, 0.0, 0.0], [[hx, -hy, hz], [hx, -hy, -hz], [hx, hy, -hz], [hx, hy, hz]], sz, sy),
            ([-1.0, 0.0, 0.0], [[-hx, -hy, -hz], [-hx, -hy, hz], [-hx, hy, hz], [-hx, hy, -hz]], sz, sy),
            ([0.0, 1.0, 0.0], [[-hx, hy, hz], [hx, hy, hz], [hx, hy, -hz], [-hx, hy, -hz]], sx, sz),
            ([0.0, -1.0, 0.0], [[-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz]], sx, sz),
        ]
        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []
        for f_idx, (n, corners, us, vs) in enumerate(faces):
            u_max = max(us / uv_tile_m, 1.0) if uv_tile_m > 0 else 1.0
            v_max = max(vs / uv_tile_m, 1.0) if uv_tile_m > 0 else 1.0
            if uv_tile_m <= 0:
                u_max, v_max = 1.0, 1.0
            uvs = [[0.0, 0.0], [u_max, 0.0], [u_max, v_max], [0.0, v_max]]
            rn = rot_n(n)
            base = f_idx * 4
            for c, t in zip(corners, uvs):
                pos.append(rot_pt(c))
                norm.append(rn)
                uv.append(t)
            idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def add_strut(
        self,
        mat_idx: int,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        segments: int = 6,
    ) -> None:
        """Add a cylindrical bar/strut connecting arbitrary 3D points p0 -> p1."""
        v0 = np.array(p0, dtype=np.float64)
        v1 = np.array(p1, dtype=np.float64)
        axis = v1 - v0
        length = float(np.linalg.norm(axis))
        if length < 1e-6:
            return
        d = axis / length
        ref = np.array([1.0, 0.0, 0.0]) if abs(d[0]) < 0.85 else np.array([0.0, 0.0, 1.0])
        u_vec = np.cross(d, ref)
        u_vec /= max(float(np.linalg.norm(u_vec)), 1e-8)
        v_vec = np.cross(d, u_vec)

        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []

        for j in range(segments + 1):
            frac = j / segments
            ang = frac * 2.0 * math.pi
            radial = math.cos(ang) * u_vec + math.sin(ang) * v_vec
            pt0 = v0 + radial * radius
            pt1 = v1 + radial * radius
            n = radial.tolist()
            pos.append(pt0.tolist())
            norm.append(n)
            uv.append([frac, 0.0])
            pos.append(pt1.tolist())
            norm.append(n)
            uv.append([frac, length])

        for j in range(segments):
            b0 = 2 * j
            t0 = b0 + 1
            b1 = 2 * (j + 1)
            t1 = b1 + 1
            idx.extend([b0, t0, b1, b1, t0, t1])

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def add_hip_roof(
        self,
        mat_idx: int,
        cx: float,
        y_eave: float,
        cz: float,
        sx: float,
        sz: float,
        roof_height: float,
        overhang: float = 0.45,
        uv_tile_m: float = 3.0,
    ) -> None:
        """Add a pitched Sri Lankan hip roof with overhanging eaves."""
        hx = sx * 0.5 + overhang
        hz = sz * 0.5 + overhang
        # Ridge runs along the longer axis
        if sx >= sz:
            ridge_hx = max(hx - hz * 0.85, 0.25)
            ridge_hz = 0.0
        else:
            ridge_hx = 0.0
            ridge_hz = max(hz - hx * 0.85, 0.25)

        y_top = y_eave + roof_height
        sw = [cx - hx, y_eave, cz + hz]
        se = [cx + hx, y_eave, cz + hz]
        ne = [cx + hx, y_eave, cz - hz]
        nw = [cx - hx, y_eave, cz - hz]
        rw = [cx - ridge_hx, y_top, cz - ridge_hz]
        re = [cx + ridge_hx, y_top, cz + ridge_hz]

        if sx >= sz:
            # Ridge runs E-W
            rw = [cx - ridge_hx, y_top, cz]
            re = [cx + ridge_hx, y_top, cz]
            polys = [
                [sw, se, re, rw],  # South slope
                [ne, nw, rw, re],  # North slope
                [se, ne, re],      # East hip
                [nw, sw, rw],      # West hip
            ]
        else:
            # Ridge runs N-S
            rn = [cx, y_top, cz - ridge_hz]
            rs = [cx, y_top, cz + ridge_hz]
            polys = [
                [se, ne, rn, rs],  # East slope
                [nw, sw, rs, rn],  # West slope
                [sw, se, rs],      # South hip
                [ne, nw, rn],      # North hip
            ]

        pos: list[list[float]] = []
        norm: list[list[float]] = []
        uv: list[list[float]] = []
        idx: list[int] = []
        base = 0
        for p in polys:
            p0, p1, p2 = np.array(p[0]), np.array(p[1]), np.array(p[2])
            n = np.cross(p1 - p0, p2 - p0)
            n_len = float(np.linalg.norm(n))
            n = (n / n_len) if n_len > 1e-8 else np.array([0.0, 1.0, 0.0])
            edge_u = float(np.linalg.norm(p1 - p0)) / uv_tile_m
            edge_v = float(np.linalg.norm(p2 - p1)) / uv_tile_m
            if len(p) == 4:
                uvs = [[0.0, 0.0], [edge_u, 0.0], [edge_u * 0.85, edge_v], [edge_u * 0.15, edge_v]]
                for pt, t in zip(p, uvs):
                    pos.append(pt)
                    norm.append(n.tolist())
                    uv.append(t)
                idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])
                base += 4
            else:
                uvs = [[0.0, 0.0], [edge_u, 0.0], [edge_u * 0.5, edge_v]]
                for pt, t in zip(p, uvs):
                    pos.append(pt)
                    norm.append(n.tolist())
                    uv.append(t)
                idx.extend([base, base + 1, base + 2])
                base += 3

        self.bucket(mat_idx).add_mesh(
            np.array(pos, dtype=np.float32),
            np.array(norm, dtype=np.float32),
            np.array(uv, dtype=np.float32),
            np.array(idx, dtype=np.uint32),
        )

    def write(self, gltf_path: Path) -> None:
        """Serialize geometry, materials, and macro lights to .gltf + .bin."""
        gltf_path.parent.mkdir(parents=True, exist_ok=True)
        bin_path = gltf_path.with_suffix(".bin")

        bin_chunks: list[bytes] = []
        buffer_views: list[dict[str, Any]] = []
        accessors: list[dict[str, Any]] = []
        primitives: list[dict[str, Any]] = []
        byte_offset = 0

        def append_buffer(data: bytes, target: int) -> int:
            nonlocal byte_offset
            pad = (4 - (len(data) % 4)) % 4
            chunk = data + (b"\x00" * pad)
            bv_idx = len(buffer_views)
            buffer_views.append(
                {
                    "buffer": 0,
                    "byteOffset": byte_offset,
                    "byteLength": len(data),
                    "target": target,
                }
            )
            bin_chunks.append(chunk)
            byte_offset += len(chunk)
            return bv_idx

        for mat_idx in sorted(self.buckets):
            pos, norm, uv, tan, idx = self.buckets[mat_idx].packed()
            if len(pos) == 0 or len(idx) == 0:
                continue

            bv_pos = append_buffer(pos.tobytes(), 34962)
            acc_pos = len(accessors)
            accessors.append(
                {
                    "bufferView": bv_pos,
                    "componentType": 5126,
                    "count": int(len(pos)),
                    "type": "VEC3",
                    "min": [float(x) for x in pos.min(axis=0)],
                    "max": [float(x) for x in pos.max(axis=0)],
                }
            )

            bv_norm = append_buffer(norm.tobytes(), 34962)
            acc_norm = len(accessors)
            accessors.append(
                {
                    "bufferView": bv_norm,
                    "componentType": 5126,
                    "count": int(len(norm)),
                    "type": "VEC3",
                }
            )

            bv_uv = append_buffer(uv.tobytes(), 34962)
            acc_uv = len(accessors)
            accessors.append(
                {
                    "bufferView": bv_uv,
                    "componentType": 5126,
                    "count": int(len(uv)),
                    "type": "VEC2",
                }
            )

            bv_tan = append_buffer(tan.tobytes(), 34962)
            acc_tan = len(accessors)
            accessors.append(
                {
                    "bufferView": bv_tan,
                    "componentType": 5126,
                    "count": int(len(tan)),
                    "type": "VEC4",
                }
            )

            bv_idx = append_buffer(idx.tobytes(), 34963)
            acc_idx = len(accessors)
            accessors.append(
                {
                    "bufferView": bv_idx,
                    "componentType": 5125,
                    "count": int(len(idx)),
                    "type": "SCALAR",
                }
            )

            primitives.append(
                {
                    "attributes": {
                        "POSITION": acc_pos,
                        "NORMAL": acc_norm,
                        "TEXCOORD_0": acc_uv,
                        "TANGENT": acc_tan,
                    },
                    "indices": acc_idx,
                    "material": mat_idx,
                }
            )

        images: list[dict[str, Any]] = []
        textures: list[dict[str, Any]] = []
        image_map: dict[str, int] = {}

        def get_tex(uri: str) -> int:
            if uri not in image_map:
                img_idx = len(images)
                images.append({"uri": uri})
                tex_idx = len(textures)
                textures.append({"sampler": 0, "source": img_idx})
                image_map[uri] = tex_idx
            return image_map[uri]

        gltf_materials: list[dict[str, Any]] = []
        extensions_used: set[str] = {"ASOBO_normal_map_convention"}

        for mat in self.materials:
            pbr: dict[str, Any] = {
                "baseColorFactor": mat.base_color,
                "metallicFactor": mat.metallic,
                "roughnessFactor": mat.roughness,
            }
            if mat.albedo_uri:
                pbr["baseColorTexture"] = {"index": get_tex(mat.albedo_uri)}
            if mat.comp_uri:
                comp_tex_idx = get_tex(mat.comp_uri)
                pbr["metallicRoughnessTexture"] = {"index": comp_tex_idx}

            m_dict: dict[str, Any] = {
                "name": mat.name,
                "pbrMetallicRoughness": pbr,
                "alphaMode": mat.alpha_mode,
                "doubleSided": mat.double_sided,
            }
            if mat.comp_uri:
                m_dict["occlusionTexture"] = {"index": comp_tex_idx}
            if mat.normal_uri:
                m_dict["normalTexture"] = {"index": get_tex(mat.normal_uri)}
            if mat.emissive_uri:
                m_dict["emissiveTexture"] = {"index": get_tex(mat.emissive_uri)}
                m_dict["emissiveFactor"] = mat.emissive_factor
            elif any(v > 0.0 for v in mat.emissive_factor):
                m_dict["emissiveFactor"] = mat.emissive_factor

            if mat.is_glass:
                extensions_used.add("ASOBO_material_glass")
                m_dict["extensions"] = {
                    "ASOBO_material_glass": {
                        "glassReflectionMaskFactor": mat.glass_reflection_mask,
                        "glassDeformationFactor": mat.glass_deformation,
                    }
                }
            gltf_materials.append(m_dict)

        nodes: list[dict[str, Any]] = [{"name": gltf_path.stem, "mesh": 0}]
        scene_nodes: list[int] = [0]

        if self.lights:
            extensions_used.add("ASOBO_macro_light")
            for light in self.lights:
                node_idx = len(nodes)
                nodes.append(
                    {
                        "name": light.name,
                        "translation": list(light.translation),
                        "rotation": list(light.rotation_quat),
                        "extensions": {
                            "ASOBO_macro_light": {
                                "color": list(light.color),
                                "intensity": light.intensity,
                                "cone_angle": light.cone_angle,
                                "has_simmetry": light.has_simmetry,
                                "flash_frequency": light.flash_frequency,
                                "flash_duration": light.flash_duration,
                                "flash_phase": light.flash_phase,
                                "rotation_speed": light.rotation_speed,
                                "day_night_cycle": light.day_night_cycle,
                            }
                        },
                    }
                )
                scene_nodes.append(node_idx)

        bin_bytes = b"".join(bin_chunks)
        bin_path.write_bytes(bin_bytes)

        doc: dict[str, Any] = {
            "asset": {
                "version": "2.0",
                "generator": "dinidu-msfs-srilanka-gltf-builder",
                "extensions": {
                    "ASOBO_normal_map_convention": {
                        "tangent_space_convention": "DirectX",
                    }
                },
            },
            "extensionsUsed": sorted(extensions_used),
            "scene": 0,
            "scenes": [{"nodes": scene_nodes}],
            "nodes": nodes,
            "meshes": [{"name": gltf_path.stem, "primitives": primitives}],
            "materials": gltf_materials,
            "buffers": [{"uri": bin_path.name, "byteLength": len(bin_bytes)}],
            "bufferViews": buffer_views,
            "accessors": accessors,
        }
        if textures:
            doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
            doc["textures"] = textures
            doc["images"] = images

        gltf_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def write_model_xml(xml_path: Path, guid: str, lods: list[tuple[int, str]]) -> None:
    """Write MSFS ModelInfo XML linking LOD0..LODN glTF files."""
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<ModelInfo guid="{guid}" version="1.1">',
        "  <LODS>",
    ]
    for min_size, model_file in lods:
        lines.append(f'    <LOD minSize="{min_size}" ModelFile="{model_file}"/>')
    lines.extend(["  </LODS>", "</ModelInfo>", ""])
    xml_path.write_text("\n".join(lines), encoding="utf-8")
