"""Package a built MSFS scenery package and generate release-manifest.json for the auto-updater."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ID = "dinidu-scenery-srilanka"
GITHUB_REPO = "dinidudea/msfs-sri-lanka-scenery"
DEFAULT_SOURCE = REPO_ROOT / "msfs-project" / "Packages" / PACKAGE_ID
DEFAULT_DIST = REPO_ROOT / "dist"
ACTIVE_CELLS_PATH = REPO_ROOT / "grid" / "active_cells.json"


def compute_sha256(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_active_cells(active_cells_path: Path = ACTIVE_CELLS_PATH) -> int:
    if not active_cells_path.exists():
        return 0
    data = json.loads(active_cells_path.read_text(encoding="utf-8"))
    return len(data.get("cells", {}))


def package_release(
    version: str,
    source_dir: Path = DEFAULT_SOURCE,
    dist_dir: Path = DEFAULT_DIST,
    changelog: str = "",
    active_cells_path: Path = ACTIVE_CELLS_PATH,
) -> dict[str, Any]:
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Built package directory not found: {source_dir}")
    if not (source_dir / "manifest.json").exists() or not (source_dir / "layout.json").exists():
        raise FileNotFoundError(
            f"Package directory {source_dir} must contain manifest.json and layout.json."
        )

    clean_version = version.lstrip("v")
    dist_dir.mkdir(parents=True, exist_ok=True)
    asset_name = f"{PACKAGE_ID}-v{clean_version}.zip"
    zip_path = dist_dir / asset_name

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in sorted(source_dir.rglob("*")):
            if item.is_file():
                arcname = f"{PACKAGE_ID}/{item.relative_to(source_dir).as_posix()}"
                zf.write(item, arcname=arcname)

    sha256 = compute_sha256(zip_path)
    size_bytes = zip_path.stat().st_size

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "package_id": PACKAGE_ID,
        "version": clean_version,
        "released_at": datetime.now(timezone.utc).isoformat(),
        "sim_compatibility": ["msfs2020", "msfs2024"],
        "min_updater_version": "0.1.0",
        "asset_name": asset_name,
        "download_url": f"https://github.com/{GITHUB_REPO}/releases/download/v{clean_version}/{asset_name}",
        "sha256": sha256,
        "size_bytes": size_bytes,
        "active_cells_count": count_active_cells(active_cells_path),
        "changelog": changelog,
    }

    manifest_path = dist_dir / "release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def update_catalog(
    catalog_path: Path,
    manifest: dict[str, Any],
    name: str = "Sri Lanka Core Scenery Pack",
    category: str = "Core Scenery",
    description: str = "",
    active_cells_path: Path = ACTIVE_CELLS_PATH,
) -> dict[str, Any]:
    """Upsert an asset entry in catalog.json while preserving existing entries."""
    if catalog_path.is_file():
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    else:
        catalog = {
            "schema_version": "1.0.0",
            "catalog_updated_at": "",
            "scenery_repo": GITHUB_REPO,
            "assets": [],
        }

    cells: list[str] = []
    if active_cells_path.is_file():
        active = json.loads(active_cells_path.read_text(encoding="utf-8"))
        cells = sorted(active.get("cells", {}).keys())

    pkg_id = manifest["package_id"]
    entry = {
        "id": pkg_id,
        "name": name,
        "category": category,
        "description": description or manifest.get("changelog", ""),
        "cells": cells,
        "sim_compatibility": manifest.get("sim_compatibility", ["msfs2020", "msfs2024"]),
        "release_tag": f"v{manifest['version']}",
        "version": manifest["version"],
        "asset_name": manifest["asset_name"],
        "download_url": manifest["download_url"],
        "sha256": manifest["sha256"],
        "size_bytes": manifest["size_bytes"],
        "default_selected": True,
    }

    assets = [a for a in catalog.get("assets", []) if a.get("id") != pkg_id]
    assets.insert(0, entry)
    catalog["assets"] = assets
    catalog["catalog_updated_at"] = datetime.now(timezone.utc).isoformat()
    catalog_path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    return catalog


def main() -> int:
    parser = argparse.ArgumentParser(description="Package built Sri Lanka MSFS scenery for release.")
    parser.add_argument("--version", required=True, help="Semantic version, e.g. 0.1.0")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--dist-dir", type=Path, default=DEFAULT_DIST)
    parser.add_argument("--changelog", default="", help="Release notes summary")
    args = parser.parse_args()

    manifest = package_release(
        version=args.version,
        source_dir=args.source_dir,
        dist_dir=args.dist_dir,
        changelog=args.changelog,
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
