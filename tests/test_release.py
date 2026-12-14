"""Unit tests for release packaging and manifest generation."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.release.package_release import compute_sha256, package_release, update_catalog


class TestReleasePackaging(unittest.TestCase):
    def test_catalog_json_valid(self) -> None:
        catalog_path = REPO_ROOT / "catalog.json"
        self.assertTrue(catalog_path.is_file())
        data = json.loads(catalog_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data["assets"]), 1)
        required = {"id", "name", "version", "download_url", "sha256", "size_bytes", "sim_compatibility"}
        for asset in data["assets"]:
            self.assertTrue(required.issubset(asset.keys()))

    def test_package_release_creates_zip_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pkg_src = tmp_path / "dinidu-scenery-srilanka"
            pkg_src.mkdir()
            (pkg_src / "manifest.json").write_text('{"title": "Sri Lanka"}\n', encoding="utf-8")
            (pkg_src / "layout.json").write_text('{"content": []}\n', encoding="utf-8")
            (pkg_src / "ContentInfo").mkdir()
            (pkg_src / "ContentInfo" / "info.txt").write_text("ref\n", encoding="utf-8")

            dist_dir = tmp_path / "dist"
            manifest = package_release(
                version="0.1.0",
                source_dir=pkg_src,
                dist_dir=dist_dir,
                changelog="Test build",
            )

            zip_path = dist_dir / manifest["asset_name"]
            self.assertTrue(zip_path.is_file())
            self.assertEqual(manifest["sha256"], compute_sha256(zip_path))
            self.assertEqual(manifest["version"], "0.1.0")
            self.assertEqual(manifest["sim_compatibility"], ["msfs2020", "msfs2024"])

            manifest_file = json.loads((dist_dir / "release-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest_file["sha256"], manifest["sha256"])

            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("dinidu-scenery-srilanka/manifest.json", names)
                self.assertIn("dinidu-scenery-srilanka/layout.json", names)
                self.assertIn("dinidu-scenery-srilanka/ContentInfo/info.txt", names)

            cat_path = tmp_path / "catalog.json"
            cat = update_catalog(cat_path, manifest, name="Test Pack", description="Desc")
            self.assertEqual(cat["assets"][0]["version"], "0.1.0")
            self.assertEqual(cat["assets"][0]["sha256"], manifest["sha256"])


if __name__ == "__main__":
    unittest.main()
