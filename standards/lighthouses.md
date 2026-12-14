# Standard: Lighthouses & Maritime Navigation Aids

- **ID:** `lighthouses`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `lighthouse`, `beacon`, `maritime-aid`

## 1. Scope & Fidelity Tier
Applies to all coastal and offshore lighthouses across Sri Lanka (e.g., Barberyn, Dondra Head, Galle, Foul Point, Point Pedro, Kovilam, Sangaman Kanda).
- **Fidelity Tier:** Bespoke 3D glTF hero tower accurately matched to real-world height, taper/geometry, gallery balcony, glass lantern room, cupola, and paint scheme.

## 2. Authoritative Data Sources
- **Position & Dimensions:** OpenStreetMap (`man_made=lighthouse`), US NGA Pub 112 / Admiralty List of Lights (`seamark:light:*`), Sri Lanka Ports Authority.
- **Ground Footprint & Compound:** OSM building footprints and high-resolution public aerial imagery.

## 3. Geometry, LOD & Texture Budget
- **LODs:** 3 tiers in `<ModelInfo>` (`LOD0` `minSize="35"`, `LOD1` `minSize="8"`, `LOD2` `minSize="0"` so distant approaches from 5+ nm never drop the tower or beacon).
- **Textures:** Up to `2048×2048` PBR (`_ALB.png`, `_COMP.png`, `_NORM.png`, plus `_EMISS.png` where windows/optics glow).
- **Foundation Skirt:** Extend tower plinth `-2.5 m` below `y=0` to prevent floating on sloped cliff terrain.
- **Working Beacon (`ASOBO_macro_light`):**
  - Emit beacon `ASOBO_macro_light` nodes across **all 3 LODs (`LOD0..LOD2`)** so the light never pops off at distance transitions.
  - `day_night_cycle: true`
  - Match real-world light character, color, and period (e.g., `Fl W 20s` via rotating beam at `3.0` RPM + synchronized white lantern flash).
- **World Map / In-Sim POI:** Include `<LandmarkLocation type="POI" ...>` in the cell scenery XML.

## 4. MSFS 2020 & MSFS 2024 Compatibility Rules
- Placement: `snapToGround="TRUE"`, `altitudeIsAgl="TRUE"`.
- Validated against `C:\MSFS SDK\Tools\bin\bglcomp.xsd` and `ASOBO_macro_light` schema (`has_simmetry`).

## 5. Naming & Source Directory Convention
- Model prefix: `lk_r{row:03d}_c{col:03d}_<slug>_LOD{0|1|2}.gltf` under `msfs-project/PackageSources/modelLib/`
- Textures under `msfs-project/PackageSources/modelLib/texture/`
- Scenery XML under `msfs-project/PackageSources/data/`

## 6. Verification Checklist
- [ ] Tower height, focal elevation, and light signature match authoritative data
- [ ] Flashing/rotating beacon visible at dusk/night in MSFS
- [ ] All 3 LODs load cleanly with zero DevMode console errors
- [ ] Cell registered in `grid/active_cells.json`
