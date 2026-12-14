# Standard: Custom Aerial & Satellite Orthophotos (.cgl)

- **ID:** `aerial-imagery`
- **Status:** `approved`
- **Version:** `1.0.0`
- **Applies To:** `aerial`, `orthophoto`, `cgl`

## 1. Scope & Fidelity Tier
High-resolution custom aerial orthophotos compiled to `.cgl` for authored Sri Lanka cells, feathered smoothly into surrounding ocean/default terrain.

## 2. Authoritative Data Sources (Free & Public Only)
1. **Primary:** OpenAerialMap (`CC-BY 4.0` / open drone/satellite orthos) where high-res cloud-free coverage exists.
2. **Fallback:** Public Esri World Imagery tiles at the highest non-placeholder zoom level (typically Z18–Z19; automatically reject placeholder tiles).
- Never use watermarked or proprietary scraped tiles incompatible with public distribution.

## 3. Geometry, LOD & Texture Budget
- Slice/upsample into **256 × 256 16-bit per channel RGBA PNG tiles (`bit_depth=16, color_type=6`) at Zoom Level 20 (`LOD20`)** named strictly by **Bing Maps Quadkey** (20 digits) under `msfs-project/PackageSources/CGL/aerial_images/`.
- Include `msfs-project/PackageSources/CGL/CGLBuilderConfig.xml` (`<CGLBuilder><CGL type="SecondaryAerialImage" input="Tiles" directory="aerial_images"/></CGLBuilder>`) — required by `CGLCompiler`.
- Alpha channel feathered smoothly from `255` over land + ~25 m reef/surf buffer down to `0` into open water/surrounding terrain; omit fully transparent tiles (`alpha == 0`).

## 4. MSFS 2020 & MSFS 2024 Compatibility Rules
- Delivering at **ZL20** ensures custom `.cgl` tiles take priority over default Bing/Azure streamed imagery in both MSFS 2020 and MSFS 2024.

## 5. Naming & Source Directory Convention
- `msfs-project/PackageSources/CGL/aerial_images/<20-digit-quadkey>.png`
- Build metadata logged in `grid/` (never place non-tile files inside `PackageSources/CGL/aerial_images/`).

## 6. Verification Checklist
- [ ] Zero placeholder/missing tiles or cloud cover
- [ ] Smooth coastal/water alpha transition with no hard rectangular tile seams
- [ ] Compiles into `CGL/*.cgl` via `fspackagetool.exe`
