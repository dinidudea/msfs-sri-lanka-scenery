# Standard: <Title>

- **ID:** `<slug>`
- **Status:** `draft` | `approved`
- **Version:** `0.1.0`
- **Applies To:** `<feature-types>`

## 1. Scope & Fidelity Tier
Describe when this standard applies and what level of detail is expected (e.g., bespoke Blender glTF, procedural SDK polygons, hybrid).

## 2. Authoritative Data Sources
List approved data/reference sources (e.g., AIP Sri Lanka, OpenStreetMap, open DEM, surveyed photos).

## 3. Geometry, LOD & Texture Budget
- **LOD0..LOD3** triangle/vertex targets and screen-size thresholds
- Texture resolution caps (e.g., 1024/2048 PBR Albedo/Comp/Normal)
- Night emissive / lighting rules

## 4. MSFS 2020 & MSFS 2024 Compatibility Rules
- Placement (`snapToGround="TRUE"`, AGL vs MSL)
- Terraforming / exclusion rectangles / priority rules
- Any MSFS 2024 specific considerations

## 5. Naming & Source Directory Convention
- File naming pattern incorporating `LK_Rxxx_Cyyy` cell IDs
- Target subfolder under `msfs-project/PackageSources/`

## 6. Verification Checklist
- [ ] Loads cleanly in MSFS 2020 without DevMode console errors
- [ ] Compatible with MSFS 2024 placement/LOD rules
- [ ] Cell registered in `grid/active_cells.json`
