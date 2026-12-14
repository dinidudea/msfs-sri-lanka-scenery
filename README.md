# Sri Lanka Detailed Scenery for MSFS 2020 & MSFS 2024

Free, open, community-driven Sri Lanka scenery project (`dinidu-scenery-srilanka`) built around a deterministic **435 km × 450 km (195,750 × 1 km² cells)** spatial reference grid and a **living Standards Registry** for step-by-step AI-assisted and human authoring.

> **For Pilots (1-Click Windows Installer & Auto-Updater):**
> Download **[SriLankaSceneryInstaller.exe](https://github.com/dinidudea/msfs-sri-lanka-updater/releases/latest/download/SriLankaSceneryInstaller.exe)** from **[dinidudea/msfs-sri-lanka-updater](https://github.com/dinidudea/msfs-sri-lanka-updater)** — tick the Sri Lanka scenery packs you want, click Install, and optionally enable **Start on Boot** for update notifications.

---

## Key Features

- **435 × 450 km UTM Zone 44N Grid (`EPSG:32644`)**: Every square kilometer across Sri Lanka and surrounding coastal waters has a unique, deterministic cell ID (`LK_R000_C000` through `LK_R449_C434`) grouped into `9 × 9` macro-sectors (`50 × 50 km`, `S_00_00`..`S_08_08`).
- **On-Demand Materialization**: Instead of cluttering Git with 195,750 empty folders, cells exist mathematically in `grid/grid_spec.json` and a local SQLite index (`grid/.cache/cells_195750.sqlite`) and are materialized into `msfs-project/PackageSources/` only when built.
- **Living Standards Workflow**: Every scenery feature type (airports, roads/rail, landmarks, chaityas, tanks/wewas, aerials, DEM) follows an explicit standard in `standards/registry.json`. Any agent working in this repo stops to confirm/define missing or draft standards with the maintainer before generating scenery assets.
- **MSFS 2020 & MSFS 2024 Compatibility**: Designed from day one for dual-sim operation (`snapToGround="TRUE"` AGL placement, multi-tier LODs, ZL19–20 aerial priority, and clean `PackageSources` ready for native MSFS 2024 SDK compilation).
- **Single Unified Community Package**: Ships as `dinidu-scenery-srilanka` so users drop one package into `Community` (or use the auto-updater).

---

## Repository Layout

```text
├── AGENTS.md                   # Harness-agnostic workflow & Standards Gate protocol
├── CLAUDE.md                   # Pointer to AGENTS.md
├── grid/
│   ├── grid_spec.json          # 435x450 UTM 44N grid definition
│   ├── sectors.geojson         # 81 macro-sectors (50x50 km) in WGS84 GeoJSON
│   ├── places_index.json       # Sri Lanka airports & reference places -> cell IDs
│   └── active_cells.json       # Registry of cells with authored scenery
├── standards/
│   ├── registry.json           # Machine-readable standards status registry
│   ├── msfs-compatibility.md   # Approved dual-sim (2020 + 2024) technical rules
│   └── *.md                    # Draft/approved domain standards & _TEMPLATE.md
├── msfs-project/
│   ├── dinidu-scenery-srilanka.xml
│   ├── PackageDefinitions/dinidu-scenery-srilanka.xml
│   └── PackageSources/         # Scenery sources (empty scaffold until cells built)
├── tools/
│   ├── grid/                   # Projection, grid math, DB generator & lookup CLI
│   ├── build/                  # MSFS SDK check, package build & local deploy scripts
│   └── release/                # Release zipper & manifest generator for updater
└── tests/                      # Unit tests for grid, standards, and release tooling
```

---

## Quickstart (Contributors & Testing)

1. **Check your local MSFS & SDK environment:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File tools/build/check_env.ps1
   ```
2. **Generate the local 195,750-cell SQLite lookup cache and inspect grid stats:**
   ```powershell
   python tools/grid/generate_references.py
   python tools/grid/grid_cli.py stats
   python tools/grid/grid_cli.py lookup --place Mattala --radius-km 2
   ```
3. **Run the test suite:**
   ```powershell
   python -m unittest discover -s tests -v
   ```
4. **Build & test locally in MSFS 2020 / 2024 (once SDK is installed and assets exist):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File tools/build/build_package.ps1
   powershell -ExecutionPolicy Bypass -File tools/build/deploy_local.ps1 -Sim 2020 -Mode Link
   ```

---

## Licensing

- **Code & Tooling:** MIT License ([LICENSE-CODE](LICENSE-CODE))
- **Scenery Assets, Grid References & Standards:** CC-BY-SA 4.0 ([LICENSE-ASSETS](LICENSE-ASSETS))
