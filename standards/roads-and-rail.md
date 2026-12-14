# Standard: Roads, Expressways, Bridges & Railways

- **ID:** `roads-and-rail`
- **Status:** `draft` *(Confirm with maintainer before authoring road/rail scenery)*
- **Version:** `0.1.0`
- **Applies To:** `road`, `expressway`, `rail`, `bridge`

## Questions to Confirm Before Approving
1. **Data Source:** Use OpenStreetMap (`highway=*`, `railway=*`) vectors clipped per `LK_Rxxx_Cyyy` cell?
2. **Road Tiers:** How should Expressways (E01/E02/E03/E04/E06), A-grade highways, B-grade roads, and local streets be represented (painted aprons/textured polygons vs exclusion + custom road decals vs bridge 3D models)?
3. **Railway Representation:** Custom 3D track sleepers/rails or vector ballast aprons + stations + level crossings?
4. **Lighting & Traffic:** Streetlight placement spacing on expressways/main roads, and vector road traffic paths?
5. **Bridges:** When does a bridge require a custom 3D model vs terrain/vector flattening?
