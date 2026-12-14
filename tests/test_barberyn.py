"""Validation tests for Barberyn Island models, textures, ZL20 CGL tiles, and BGL XML."""

from __future__ import annotations

import json
import re
import struct
import unittest
from pathlib import Path

from lxml import etree

REPO_ROOT = Path(__file__).resolve().parents[1]
PKG_SOURCES = REPO_ROOT / "msfs-project" / "PackageSources"
MODELLIB = PKG_SOURCES / "modelLib"
SCENERY_XML = PKG_SOURCES / "data" / "lk_r068_c135_barberyn_island.xml"
CGL_TILES = PKG_SOURCES / "CGL" / "aerial_images"
BGLCOMP_XSD = Path(r"C:\MSFS SDK\Tools\bin\bglcomp.xsd")

EXPECTED_MODELS = [
    "lk_r068_c135_barberyn_lighthouse",
    "lk_r068_c135_barberyn_quarters_main",
    "lk_r068_c135_barberyn_quarters_east",
    "lk_r068_c135_barberyn_quarters_north",
    "lk_r068_c135_barberyn_entry_house",
    "lk_r068_c135_barberyn_store_annex",
    "lk_r068_c135_barberyn_pavilion",
    "lk_r068_c136_barberyn_landing_house",
]


class TestBarberynIsland(unittest.TestCase):
    def test_all_models_lods_bins_and_textures_exist(self) -> None:
        for model in EXPECTED_MODELS:
            xml_path = MODELLIB / f"{model}.xml"
            self.assertTrue(xml_path.is_file(), f"Missing model XML: {xml_path}")
            root = etree.parse(str(xml_path)).getroot()
            lod_files = [el.attrib["ModelFile"] for el in root.findall(".//LOD")]
            self.assertEqual(len(lod_files), 3)
            for gltf_name in lod_files:
                gltf_path = MODELLIB / gltf_name
                self.assertTrue(gltf_path.is_file(), f"Missing glTF: {gltf_path}")
                doc = json.loads(gltf_path.read_text(encoding="utf-8"))
                bin_path = MODELLIB / doc["buffers"][0]["uri"]
                self.assertTrue(bin_path.is_file())
                self.assertEqual(bin_path.stat().st_size, doc["buffers"][0]["byteLength"])
                for img in doc.get("images", []):
                    tex_path = MODELLIB / img["uri"]
                    self.assertTrue(tex_path.is_file(), f"Missing texture: {tex_path}")

    def test_lighthouse_has_working_flashing_macro_light(self) -> None:
        model_xml = etree.parse(str(MODELLIB / "lk_r068_c135_barberyn_lighthouse.xml")).getroot()
        min_sizes = [el.attrib["minSize"] for el in model_xml.findall(".//LOD")]
        self.assertEqual(min_sizes[-1], "0")

        for lod_idx in range(3):
            lod = json.loads((MODELLIB / f"lk_r068_c135_barberyn_lighthouse_LOD{lod_idx}.gltf").read_text(encoding="utf-8"))
            self.assertIn("ASOBO_macro_light", lod["extensionsUsed"])
            lights = [
                n["extensions"]["ASOBO_macro_light"]
                for n in lod["nodes"]
                if "extensions" in n and "ASOBO_macro_light" in n["extensions"]
            ]
            self.assertEqual(len(lights), 2)
            self.assertTrue(any(abs(lt.get("rotation_speed", 0.0) - 3.0) < 1e-6 for lt in lights))
            for lt in lights:
                self.assertTrue(lt["day_night_cycle"])
                self.assertIn("has_simmetry", lt)

    def test_zl20_quadkey_png_tiles_valid(self) -> None:
        pngs = list(CGL_TILES.glob("*.png"))
        self.assertGreater(len(pngs), 10)
        for p in pngs:
            self.assertRegex(p.stem, r"^[0-3]{20}$")
            data = p.read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", data[16:29])
            self.assertEqual((width, height), (256, 256))
            self.assertEqual(bit_depth, 16)
            self.assertEqual(color_type, 6)

    def test_scenery_xml_matches_bglcomp_xsd(self) -> None:
        self.assertTrue(SCENERY_XML.is_file())
        doc = etree.parse(str(SCENERY_XML))
        if BGLCOMP_XSD.is_file():
            schema = etree.XMLSchema(etree.parse(str(BGLCOMP_XSD)))
            schema.assertValid(doc)
        biome_attrs = [
            el.attrib.get("value")
            for el in doc.findall(".//Attribute[@name='BiomeName']")
        ]
        self.assertIn("Palm_Tree", biome_attrs)


if __name__ == "__main__":
    unittest.main()
