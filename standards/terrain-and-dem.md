# Standard: Elevation Mesh (DEM), Coastlines & Terraforming

- **ID:** `terrain-and-dem`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `dem`, `terrain`, `terraforming`, `coastline`

## 1. Scope & Fidelity Tier
Preserve default MSFS terrain mesh unless visibly inaccurate; apply **softly feathered SDK terraforming polygons** only where level pads or shoreline refinements are required.

## 2. Authoritative Data Sources
- OpenStreetMap coastlines & elevation references, Copernicus GLO-30 (where custom DEM is needed).

## 3. Geometry, LOD & Texture Budget
- Terraforming `<Polygon>` attributes:
  - `FlattenFalloff` (`{5548FDB5-2267-4328-8E6F-FD0A45ADEC8F}`, `FLOAT32`) **>= 25.0 m** to prevent harsh cliffs or mesh seams.
  - `FlattenMode` (`{065E9D4D-6984-4D2A-91FD-3C33C4F53B22}`, `UINT8`, value `1`).

## 4. MSFS 2020 & MSFS 2024 Compatibility Rules
- Feathered falloff >= 25 m ensures clean blending with both MSFS 2020's base mesh and MSFS 2024's higher-resolution terrain mesh.
- Combined with `snapToGround="TRUE"` on all placed objects.

## 5. Naming & Source Directory Convention
- Stored as `<Polygon>` elements in cell scenery XML files under `msfs-project/PackageSources/data/`.

## 6. Verification Checklist
- [ ] No terrain spikes, trenches, or abrupt cliffs at polygon boundaries
- [ ] Buildings sit flush on leveled compound pads
