# Standard: MSFS 2020 & MSFS 2024 Dual-Compatibility

- **ID:** `msfs-compatibility`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `all`

## 1. Core Principle
Build cleanly in **MSFS 2020 SDK** while keeping every source asset (`msfs-project/PackageSources/`) structured so the package loads drop-in via `Community` in **MSFS 2024** and can be recompiled natively with the **MSFS 2024 SDK** without rewriting source assets.

## 2. Placement & Terrain Rules
- **Always prefer AGL (`altitudeIsAgl="TRUE"`, `snapToGround="TRUE"`)** for ground-resting structures, buildings, chaityas, poles, and props so differing MSFS 2020 vs MSFS 2024 terrain meshes never cause floating or sunken objects.
- Keep terraforming polygons gently feathered (`falloff` distance >= 25 m around pads/airports) to prevent sharp terrain cliffs in MSFS 2024's higher-resolution base mesh.

## 3. 3D Models & LODs (glTF / MSFS Blender Exporter)
- Use clean PBR materials (`Albedo`, `COMP` [Occlusion/Roughness/Metallic], `Normal`).
- Provide **multi-tier LODs** (at minimum `LOD0`, `LOD1`, `LOD2`) for custom landmarks and airport terminals; MSFS 2024 enforces stricter LOD culling and `minSize` thresholds.
- Never embed absolute local machine paths in XML or `.gltf` references.

## 4. Aerial Imagery (`.cgl`) & Elevation (DEM)
- Preserve raw georeferenced GeoTIFFs (`EPSG:4326` or `EPSG:32644` reprojected cleanly) in `PackageSources/CGL/` or referenced source manifests.
- Target **Zoom Level 19–20** (`LOD19–20`) for airport/POI orthophotos so custom `.cgl` layers out-prioritize MSFS 2024 default streamed imagery.

## 5. BGL & Package Hygiene
- Use unique GUIDs for every custom model and material; never collide with or override core Asobo VFS file paths (`fs-base-*`).
- Keep all scenery inside the single unified package `dinidu-scenery-srilanka` with cell-tagged source filenames (`LK_Rxxx_Cyyy_*`) so selective sector splitting remains trivial later.
