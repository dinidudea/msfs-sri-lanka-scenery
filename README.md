# Sri Lanka Detailed Scenery for MSFS 2020 & MSFS 2024

Free, open, community-driven Sri Lanka scenery project (`dinidu-scenery-srilanka`) built around a deterministic **435 km × 450 km (195,750 × 1 km² cells)** spatial reference grid and a **living Standards Registry** for step-by-step AI-assisted and human authoring.

---

## Installation (MSFS 2020 & MSFS 2024)

### Option 1 — 1-Click Native Windows Installer & Auto-Updater (Recommended)

Download **[SriLankaSceneryInstaller.exe](https://github.com/dinidudea/msfs-sri-lanka-updater/releases/latest/download/SriLankaSceneryInstaller.exe)** from **[dinidudea/msfs-sri-lanka-updater](https://github.com/dinidudea/msfs-sri-lanka-updater)** and double-click it:

- **Native Windows 11/10 (.NET 8 WPF) App:** Zero prerequisites (no Python or admin rights needed), matching your Windows Light/Dark theme and Mica backdrop.
- **Dynamic Tick-Box Catalog:** Automatically pulls the live asset list from [`catalog.json`](catalog.json) so you can pick which scenery packs to install or update.
- **Auto-Detects MSFS 2020 & MSFS 2024:** Finds Steam and MS Store `Community` folders automatically, plus supports custom / MSFS Addons Linker folders.
- **Optional Start-on-Boot Notifications:** Quietly checks for new scenery packs or updates on startup and alerts you via Windows tray notifications.

> **Windows SmartScreen Notice:**
> While open-source Authenticode signing ([SignPath Foundation](https://github.com/dinidudea/msfs-sri-lanka-updater/blob/main/CODE_SIGNING_POLICY.md)) and SmartScreen reputation are completing, Windows may display *"Windows protected your PC"* or *"Unknown Publisher"* when you download a new release:
> 1. Click **More info**.
> 2. Click **Run anyway**.
>
> You can verify the `.exe` checksum against `SriLankaSceneryInstaller.exe.sha256` on the [latest updater release](https://github.com/dinidudea/msfs-sri-lanka-updater/releases/latest) in PowerShell (`Get-FileHash .\SriLankaSceneryInstaller.exe -Algorithm SHA256`).

### Option 2 — Manual Zip Install

1. Download `dinidu-scenery-srilanka-v1.zip` from **[Latest Scenery Release](https://github.com/dinidudea/msfs-sri-lanka-scenery/releases/latest)**.
2. Extract the `dinidu-scenery-srilanka/` folder directly into your MSFS 2020 or MSFS 2024 `Community` folder.

---

## Locations List & Showcase

Browse the full growing gallery with coordinates and in-game screenshots in **[LOCATIONS.md](LOCATIONS.md)** (live machine-readable metadata in [`catalog.json`](catalog.json) and [`grid/active_cells.json`](grid/active_cells.json)).

| # | Region / Landmark | Version | Pack Size | Grid Cells | Sim Compatibility | Highlights |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **[Barberyn Island (Beruwala Lighthouse)](LOCATIONS.md#1-barberyn-island-beruwala-lighthouse)** | `v1` | ~50.6 MB (combined pack) | `LK_R068_C135`, `LK_R068_C136` | MSFS 2020, MSFS 2024 | 34 m Barberyn Island Lighthouse with 5+ nm rotating `Fl W 20s` beacon, 7 colonial/landing buildings, stone jetty, `Palm_Tree` tropical foliage, & ZL20 aerial |
| 2 | **[Ruwanweli Maha Seya (Anuradhapura)](LOCATIONS.md#2-ruwanweli-maha-seya-anuradhapura)** | `v1` | ~50.6 MB (combined pack) | `LK_R277_C183`, `LK_R276_C183` | MSFS 2020, MSFS 2024 | Canonical *Bubbulakara* 103 m stupa, 344-elephant *Eth Paura*, 4 corner chaityas, *Dhathu Mandiraya*, *North Pond*, stock exclusions, 5+ nm night lights, & ZL20 aerial |

![Barberyn Island (Beruwala Lighthouse) in MSFS](docs/screenshots/barberyn-island.jpg)
*Barberyn Island (`v0`) seen in Microsoft Flight Simulator — 34 m Beruwala Lighthouse, colonial compound, coastal palms/foliage, and ZL20 shallow reef aerial imagery.*

---

## Key Features

- **435 × 450 km UTM Zone 44N Grid (`EPSG:32644`)**: Every square kilometer across Sri Lanka and surrounding coastal waters has a unique, deterministic cell ID (`LK_R000_C000` through `LK_R449_C434`) grouped into `9 × 9` macro-sectors (`50 × 50 km`, `S_00_00`..`S_08_08`).
- **On-Demand Materialization**: Instead of cluttering Git with 195,750 empty folders, cells exist mathematically in `grid/grid_spec.json` and a local SQLite index (`grid/.cache/cells_195750.sqlite`) and are materialized into `msfs-project/PackageSources/` only when built.
- **Living Standards Workflow**: Every scenery feature type (`airports`, `roads-and-rail`, `landmarks-and-pois`, `lighthouses`, `aerial-imagery`, `terrain-and-dem`, `vegetation-and-water`, etc.) follows an explicit standard in `standards/registry.json`. Any agent working in this repo stops at the Standards Gate to confirm/define missing or draft standards with the maintainer before generating scenery assets.
- **MSFS 2020 & MSFS 2024 Compatibility**: Designed from day one for dual-sim operation (`snapToGround="TRUE"` AGL placement, multi-tier LODs, ZL19–20 aerial priority, and clean `PackageSources` ready for native MSFS 2024 SDK compilation).
- **Single Unified Community Package**: Ships as `dinidu-scenery-srilanka` so users drop one package into `Community` (or use the auto-updater).

---

## Standards Registry Status

| Standard ID | Feature Scope | Status | Version | Document |
| :--- | :--- | :--- | :--- | :--- |
| `msfs-compatibility` | MSFS 2020 & MSFS 2024 dual-sim rules | **approved** | `1.0.0` | [standards/msfs-compatibility.md](standards/msfs-compatibility.md) |
| `lighthouses` | Lighthouses & maritime navigation aids | **approved** | `1.0.0` | [standards/lighthouses.md](standards/lighthouses.md) |
| `chaityas` | Chaityas, stupas & Buddhist sacred compounds | **approved** | `1.0.0` | [standards/chaityas.md](standards/chaityas.md) |
| `landmarks-and-pois` | Custom 3D landmarks, POIs & buildings | **approved** | `1.0.0` | [standards/landmarks-and-pois.md](standards/landmarks-and-pois.md) |
| `aerial-imagery` | Custom aerial & satellite orthophotos (`.cgl`) | **approved** | `1.0.0` | [standards/aerial-imagery.md](standards/aerial-imagery.md) |
| `terrain-and-dem` | Elevation mesh (DEM), coastlines & terraforming | **approved** | `1.0.0` | [standards/terrain-and-dem.md](standards/terrain-and-dem.md) |
| `vegetation-and-water` | Biomes, vegetation, tanks/wewas & water masks | **approved** | `1.0.0` | [standards/vegetation-and-water.md](standards/vegetation-and-water.md) |
| `airports` | Airports, airstrips, helipads & seaplane bases | *draft* | `0.1.0` | [standards/airports.md](standards/airports.md) |
| `roads-and-rail` | Roads, expressways, bridges & railways | *draft* | `0.1.0` | [standards/roads-and-rail.md](standards/roads-and-rail.md) |

---

## Repository Layout

```text
├── AGENTS.md                   # Harness-agnostic workflow & Standards Gate protocol
├── CLAUDE.md                   # Pointer to AGENTS.md
├── LOCATIONS.md                # Authored locations index & screenshot gallery
├── catalog.json                # Live scenery pack catalog consumed by the auto-updater
├── docs/
│   └── screenshots/            # In-game MSFS showcase screenshots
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
│   └── PackageSources/         # Authored scenery cell sources (populated on demand)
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
4. **Build & test locally in MSFS 2020 / 2024:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File tools/build/build_package.ps1
   powershell -ExecutionPolicy Bypass -File tools/build/deploy_local.ps1 -Sim 2020 -Mode Link
   ```

---

## Licensing

- **Code & Tooling:** MIT License ([LICENSE-CODE](LICENSE-CODE))
- **Scenery Assets, Grid References & Standards:** CC-BY-SA 4.0 ([LICENSE-ASSETS](LICENSE-ASSETS))
