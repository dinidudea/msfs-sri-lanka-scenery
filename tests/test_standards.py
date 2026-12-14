"""Unit tests for the living Standards Registry and MSFS project scaffold."""

from __future__ import annotations

import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestStandardsAndScaffold(unittest.TestCase):
    def test_registry_and_referenced_files_exist(self) -> None:
        registry_path = REPO_ROOT / "standards" / "registry.json"
        data = json.loads(registry_path.read_text(encoding="utf-8"))
        standards = data["standards"]
        self.assertIn("msfs-compatibility", standards)
        self.assertEqual(standards["msfs-compatibility"]["status"], "approved")

        for sid, entry in standards.items():
            self.assertEqual(sid, entry["id"])
            self.assertIn(entry["status"], {"draft", "approved"})
            doc_path = REPO_ROOT / entry["file"]
            self.assertTrue(doc_path.is_file(), f"Missing standard file: {doc_path}")

    def test_active_cells_is_valid_registry(self) -> None:
        active = json.loads((REPO_ROOT / "grid" / "active_cells.json").read_text(encoding="utf-8"))
        self.assertIsInstance(active["cells"], dict)
        for cid, entry in active["cells"].items():
            self.assertRegex(cid, r"^LK_R\d{3}_C\d{3}$")
            self.assertIn(entry["status"], {"planned", "wip", "built", "published"})

    def test_msfs_xml_scaffold_valid(self) -> None:
        proj_xml = REPO_ROOT / "msfs-project" / "dinidu-scenery-srilanka.xml"
        pkg_xml = REPO_ROOT / "msfs-project" / "PackageDefinitions" / "dinidu-scenery-srilanka.xml"
        ET.parse(proj_xml)
        root = ET.parse(pkg_xml).getroot()
        self.assertEqual(root.attrib["Name"], "dinidu-scenery-srilanka")


if __name__ == "__main__":
    unittest.main()
