# AGENTS.md — Sri Lanka MSFS Scenery Authoring Protocol

This file defines the mandatory workflow for **any AI agent or coding harness** working in this repository (`dinidudea/msfs-sri-lanka-scenery`).

## 1. Repository Architecture

- **Package:** Single unified MSFS Community package `dinidu-scenery-srilanka` (`msfs-project/`).
- **Spatial Grid:** `435 km × 450 km` (`195,750` × `1 km²` cells) in **UTM Zone 44N (`EPSG:32644`)** covering all of Sri Lanka.
  - Cell IDs: `LK_R{row:03d}_C{col:03d}` (`row` 0..449 S→N, `col` 0..434 W→E).
  - Macro-sectors: `S_{srow:02d}_{scol:02d}` (`50 × 50 km`).
  - Lookup CLI: `python tools/grid/grid_cli.py lookup ...`
- **Target Simulators:** **MSFS 2020** (primary testbed) AND **MSFS 2024** (backward-compatible & ready for native 2024 SDK recompilation). Every asset MUST follow `standards/msfs-compatibility.md`.
- **On-Demand Cells:** Never pre-create empty folders for unauthored cells. Only materialize cell source assets under `msfs-project/PackageSources/` when building content for specific cells.

---

## 2. Mandatory Step-by-Step Content Workflow (The Standards Gate)

Whenever the user asks to create or update scenery for a place (e.g., *"Create Mattala"*, *"Build Kandy Temple & Lake"*, *"Add Sigiriya"*):

### Step 1: Resolve Grid Cells
Run the grid lookup CLI to get the exact cell ID(s), bounds, and sector:
```powershell
python tools/grid/grid_cli.py lookup --place "Mattala"
```
(Or use `--lat <lat> --lon <lon>` or `--bbox` for custom areas.)

### Step 2: Decompose into Feature Types
List every scenery feature type needed for that location, including:
- **Core types:** `airports`, `roads-and-rail`, `landmarks-and-pois`, `aerial-imagery`, `terrain-and-dem`, `vegetation-and-water`
- **Specialized / regional / cultural types** (examples): `chaityas`, `kovils`, `tanks-wewas`, `tea-estates`, `bridges`, `harbors`, `lighthouses`, `railway-stations`

### Step 3: Check `standards/registry.json`
Read `standards/registry.json` and check the `status` of `msfs-compatibility` and **every** feature type identified in Step 2.

### Step 4: STOP at the Standards Gate (CRITICAL)
For **every** required feature type that is:
- **Missing** from `standards/registry.json`, OR
- Marked `"status": "draft"` (not yet `"approved"`):

**STOP BEFORE creating any scenery assets (XML, glTF, BGL, CGL, textures).**
Ask the user to define or confirm the standard for each unapproved/missing type, covering:
1. Detail & fidelity tier (e.g., bespoke 3D model vs enhanced default/SDK assets vs procedural)
2. Authoritative data/reference sources (OSM, AIP Sri Lanka, DEM source, imagery zoom level)
3. Geometry, LOD tiers, PBR texture/material budget, and night lighting rules
4. MSFS 2020 + 2024 placement/terrain rules (e.g., `snapToGround="TRUE"`, terraforming apron/blend radius)
5. Naming & source directory convention inside `msfs-project/PackageSources/`

### Step 5: Save Approved Standards
Once the user answers:
1. Create or update `standards/<slug>.md` using `standards/_TEMPLATE.md`.
2. Update `standards/registry.json` setting `"status": "approved"`, `"version"`, and `"approved_at"` (UTC ISO-8601).
3. Future tasks referencing that feature type must follow the approved standard automatically without re-asking unless a new edge case arises.

### Step 6: Author Cell Content & Register Cells
1. Materialize only the needed assets in `msfs-project/PackageSources/` (referencing cell IDs `LK_Rxxx_Cyyy` in filenames/metadata).
2. Ensure `msfs-project/PackageDefinitions/dinidu-scenery-srilanka.xml` includes the active `AssetGroup` entries.
3. Update `grid/active_cells.json` via:
   ```powershell
   python tools/grid/grid_cli.py register-cell LK_Rxxx_Cyyy --status wip --categories airports,roads-and-rail --notes "Brief note"
   ```

### Step 7: Build & Deploy Locally for Testing
```powershell
powershell -ExecutionPolicy Bypass -File tools/build/build_package.ps1
powershell -ExecutionPolicy Bypass -File tools/build/deploy_local.ps1 -Sim 2020 -Mode Link
```
Report exact test coordinates / ICAO code and cell IDs so the user can verify in MSFS 2020 (and MSFS 2024 if installed).

---

## 3. Active Development: Live Blender Workflow
- During active 3D scenery development, keep Blender (`C:\X\blender\blender.exe`) open with the active area's assembled `.blend` preview (e.g., `grid/.cache/barberyn_island_preview.blend`) so the maintainer can visually inspect and manually edit models.
- Launch Blender as a persistent daemon (`IsDaemon: true`) so non-daemon command cleanup never closes the user's window, and never kill an already-running Blender session while the user may have unsaved manual edits.

---

## 4. Windows / PowerShell Rules
- Never run inline `python -c "..."` or piped Python in PowerShell; execute `.py` files directly.
- Never assume POSIX shell chaining (`&&` / `||`); use `;` and check `$LASTEXITCODE`.
