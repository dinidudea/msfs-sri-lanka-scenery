# Standard: Chaityas, Stupas & Buddhist Sacred Compounds

- **ID:** `chaityas`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `chaitya`, `stupa`, `dagoba`, `wahalkada`, `eth-paura`, `maluwa`

## 1. Scope & Fidelity Tier
Applies to ancient and modern Sri Lankan Buddhist stupas (*chaityas* / *dagobas*) and their immediate sacred precincts:
- **Hero Chaityas** (e.g., Ruwanweli Maha Seya, Jetavanaramaya, Abhayagiriya, Mirisawetiya, Thuparamaya, Kelaniya): Bespoke 3D glTF matching real-world dome silhouette, **3 *pesavalalu*** basal terraces, *hathares kotuwa* (square relic box with *vedika* railings & sun/dharmachakra medallions), *devata kotuwa* drum, ringed conical *koth karalla* spire, gilded *Ran Kotha* + crystal *chuda manikyaya*, 4 cardinal *wahalkadas* (frontispieces with *ayaka* pillars), raised *Salapatala Maluwa* terrace, perimeter walls (such as *Eth Paura* with exact historical elephant count — 344 / 86 per side on Ruwanwelisaya), and corner *parivara* miniature chaityas.
- **Secondary / Village Chaityas:** Clean modular whitewashed or brick glTF templates scaled to real OSM footprint.

### Canonical Stupa Dome Profiles (*Vijayantha Potha*)
Every Sri Lankan stupa *Garbha* (dome) MUST conform to one of the six canonical shapes defined in `GltfModelBuilder.add_canonical_stupa_dome`:

| Canonical Shape | Sinhala Name | Form Description | Reference Monuments |
| :--- | :--- | :--- | :--- |
| `bubbulakara` | Bubble shape | True hemispherical water-bubble (`H / R ≈ 1.00`) | **Ruwanweli Maha Seya**, Kiri Vehera (Kataragama) |
| `dhanyakara` | Paddy-heap shape | Rounded conical rice-mound angle of repose | Kelaniya, Jetavanaramaya, Abhayagiriya |
| `ghantakara` | Bell shape | Inverted hand bell contour with lower flare | Thuparamaya, Ambasthala (Mihintale) |
| `ghatakara` | Pot shape | Tucked base with bulbous clay-pot belly | Somawathiya, Situlpawwa |
| `padmakara` | Lotus shape | Subtle radially fluted lotus-bud dome | Vijayarama, Indikatu Seya (Mihintale) |
| `amalakara` | Nelli-fruit shape | Oblate, subtly segmented Indian gooseberry contour | Classical canon (Vijayantha Potha) |

## 2. Authoritative Data Sources
- **Position & Footprint:** OpenStreetMap (`man_made=stupa`, `building=stupa`, `historic=monument`, `barrier=wall`), Department of Archaeology / UNESCO Anuradhapura measurements (e.g., Ruwanwelisaya `103 m` height, `~91 m` base diameter, `145–150 m` *Salapatala Maluwa* square courtyard).
- **Proportions & Textures:** Public high-resolution aerial orthophotos and public reference photography of real-world finish (whitewashed lime plaster, ancient brick, granite flagstones, carved limestone).

## 3. Geometry, LOD, PBR & Night Lighting Budget
- **LODs:** 3 tiers in `<ModelInfo>` (`LOD0` `minSize="35"`, `LOD1` `minSize="8"`, `LOD2` `minSize="0"` for hero stupas so distant 5+ nm approaches keep geometry and night lighting active).
- **Textures:** Up to `2048×2048` PBR (`_ALB.png`, `_COMP.png`, `_NORM.png`, plus `_EMISS.png`):
  - Lime-plaster whitewash for restored stupas (`Garbha`, *Hathares Kotuwa*, *Devata Kotuwa*, and the ringed *Koth Karalla* spire) — or weathered terracotta brick for ancient unrestored brick stupas
  - Metallic gold alloy reserved specifically for the **gilded *Ran Kotha* pinnacle** (`~7.5–8.0 m` / `25 ft` on Ruwanwelisaya; `metallic ≈ 0.92`, low roughness) + crystal *Chuda Manikyaya* tip
  - Warm golden-buff river sand on *Weli Maluwa*, pale grey granite flagstones on *Salapatala Maluwa*, and carved Anuradhapura limestone (*wahalkadas* & *ayaka* stelae)
- **Night Lighting:** Emit `ASOBO_macro_light` nodes across **all 3 LODs (`LOD0..LOD2`)** with `day_night_cycle: true`, `cone_angle: 360.0`, and `has_simmetry: true` (warm dome uplights + glowing crystal *Chuda Manikyaya* beacon), plus `<LandmarkLocation type="POI">` marker.
- **Foundation Skirt:** `-2.5 m` below `y=0` on stupa bases, retaining walls, and terrace platforms so terrain slope never exposes floating geometry.

## 4. MSFS 2020 & MSFS 2024 Compatibility & Stock Replacement Rules
- Placement: `snapToGround="TRUE"`, `altitudeIsAgl="TRUE"`.
- Terrain: Compound flatten polygon matching *Salapatala Maluwa* elevation with smooth `15–25 m` blend radius, plus terrace vegetation exclusion (`VegetationDensity = 0`).
- **Stock Asset Replacement:** Include targeted `<ExclusionRectangle>` (`excludeAllObjects="TRUE"` or targeted library/generic exclusions) + polygon `ExcludeDetectedBuildings=1` to completely remove overlapping default MSFS 2020/2024 autogen or World Update/photogrammetry placeholders without double-stacking.

## 5. Naming & Source Directory Convention
- Models: `msfs-project/PackageSources/modelLib/lk_r{row:03d}_c{col:03d}_<slug>_LOD{0|1|2}.gltf`
- Textures: `msfs-project/PackageSources/modelLib/texture/`
- Scenery XML: `msfs-project/PackageSources/data/lk_r{row:03d}_c{col:03d}_<area>.xml`

## 6. Verification Checklist
- [ ] Proportions, azimuth rotation, and terrace layout verified in Blender preview (`grid/.cache/*.blend`)
- [ ] Overlapping MSFS 2020/2024 stock monument/buildings cleanly excluded
- [ ] All 3 LODs + `_ALB/_COMP/_NORM/_EMISS` + `bglcomp.xsd` compile cleanly
- [ ] Cells registered in `grid/active_cells.json`
