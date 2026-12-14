# Standard: Custom 3D Landmarks, POIs & Buildings

- **ID:** `landmarks-and-pois`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `landmark`, `building`, `poi`

## 1. Scope & Fidelity Tier
Tiered 3D glTF authoring across Sri Lanka:
- **Hero Landmarks:** Bespoke 3D glTF (`LOD0` `minSize="50"`, `LOD1` `minSize="15"`, `LOD2` `minSize="1"`), up to `2048×2048` PBR textures, night emissive lighting, and `<LandmarkLocation type="POI">` marker.
- **Regional Ancillary Buildings:** Bespoke or modular 3D glTF matched to OSM footprints (`LOD0` `minSize="40"`, `LOD1` `minSize="12"`, `LOD2` `minSize="1"`), up to `1024×1024` PBR textures featuring Sri Lankan colonial whitewashed masonry, terracotta clay-tile or weathered colonial metal hip roofs, and warm night window emissives.

## 2. Authoritative Data Sources
- OpenStreetMap building polygons/tags, Sri Lanka archaeological/heritage records, and public aerial orthophotos for roof color & orientation.

## 3. Geometry, LOD & Texture Budget
- Foundation skirts (`-1.5 m` below `y=0` for buildings) so sloped terrain never exposes gaps.
- DirectX normal map tangent-space convention (`ASOBO_normal_map_convention`).
- All texture URIs relative to `modelLib/texture/`.

## 4. MSFS 2020 & MSFS 2024 Compatibility Rules
- Placement: `snapToGround="TRUE"`, `altitudeIsAgl="TRUE"`.
- Exclude overlapping autogen (`<ExclusionRectangle>` + polygon `ExcludeDetectedBuildings=1`).

## 5. Naming & Source Directory Convention
- `msfs-project/PackageSources/modelLib/lk_r{row:03d}_c{col:03d}_<slug>_LOD*.gltf`
- `msfs-project/PackageSources/data/lk_r{row:03d}_c{col:03d}_<area>.xml`

## 6. Verification Checklist
- [ ] Exact footprint & orientation match aerial imagery/OSM
- [ ] Night window emissives & PBR materials render cleanly in MSFS 2020 & 2024
- [ ] Cell registered in `grid/active_cells.json`
