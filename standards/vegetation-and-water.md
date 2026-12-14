# Standard: Biomes, Vegetation, Tanks/Wewas & Water Masks

- **ID:** `vegetation-and-water`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `vegetation`, `water`, `lake`, `river`, `lagoon`

## 1. Scope & Fidelity Tier
Clear stray autogen trees and procedural buildings over custom compounds while shaping authentic Sri Lanka coastal coconut/tropical perimeter foliage and preserving natural shoreline water alignment.

## 2. Authoritative Data Sources
- OpenStreetMap landuse/coastline/waterways and public aerial imagery for tree canopy boundaries.

## 3. Geometry, LOD & Texture Budget
- Clearing polygons over built compounds:
  - `ExcludeDetectedBuildings` (`{5C1A2387-1F07-47DF-A569-962CF6258E55}`, `UINT8`, `1`)
  - `VegetationDensity` (`{41EFF715-C392-4B31-A457-50A504353A90}`, `UINT32`, `0`)
  - `VegetationScale` (`{6A043F59-E6F2-4117-A2E4-D510E7317C29}`, `UINT32`, `0`)
- Perimeter coastal foliage polygons:
  - Tuned `VegetationDensity` (e.g. `30–40`) and `VegetationScale` (`90–120`) keeping trees off beaches, jetties, and lighthouse sightlines.

## 4. MSFS 2020 & MSFS 2024 Compatibility Rules
- Standard BGL `<Polygon>` attributes supported natively by MSFS 2020 and MSFS 2024 compilers.

## 5. Naming & Source Directory Convention
- Defined inside cell scenery XML files under `msfs-project/PackageSources/data/`.

## 6. Verification Checklist
- [ ] No trees poking through custom buildings, paths, or jetty
- [ ] Coastal vegetation frames the island naturally without blocking the lighthouse lantern
