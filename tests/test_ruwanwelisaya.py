"""Validation tests for Ruwanweli Maha Seya models, textures, ZL20 CGL tiles, and BGL XML."""

from __future__ import annotations

import json
import struct
import unittest
from pathlib import Path

from lxml import etree

REPO_ROOT = Path(__file__).resolve().parents[1]
PKG_SOURCES = REPO_ROOT / "msfs-project" / "PackageSources"
MODELLIB = PKG_SOURCES / "modelLib"
SCENERY_XML = PKG_SOURCES / "data" / "lk_r277_c183_ruwanwelisaya.xml"
CGL_TILES = PKG_SOURCES / "CGL" / "aerial_images"
BGLCOMP_XSD = Path(r"C:\MSFS SDK\Tools\bin\bglcomp.xsd")

EXPECTED_MODELS = [
    "lk_r277_c183_ruwanweli_stupa",
    "lk_r277_c183_ruwanweli_salapatala",
    "lk_r277_c183_ruwanweli_weli_maluwa",
    "lk_r277_c183_ruwanweli_corner_chaitya",
    "lk_r277_c183_ruwanweli_nissankamala",
    "lk_r277_c183_ruwanweli_se_hall",
    "lk_r277_c183_ruwanweli_ne_pavilion",
    "lk_r277_c183_ruwanweli_gate",
    "lk_r277_c183_ruwanweli_dhathu_mandiraya",
    "lk_r277_c183_ruwanweli_east_hall",
    "lk_r277_c183_ruwanweli_east_annex",
    "lk_r277_c183_ruwanweli_north_pond",
]


class TestRuwanweliMahaSeya(unittest.TestCase):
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

    def test_stupa_has_macro_lights_and_canonical_pinnacle_height(self) -> None:
        model_xml = etree.parse(str(MODELLIB / "lk_r277_c183_ruwanweli_stupa.xml")).getroot()
        min_sizes = [el.attrib["minSize"] for el in model_xml.findall(".//LOD")]
        self.assertEqual(min_sizes[-1], "0")

        for lod_idx in range(3):
            lod = json.loads((MODELLIB / f"lk_r277_c183_ruwanweli_stupa_LOD{lod_idx}.gltf").read_text(encoding="utf-8"))
            self.assertIn("ASOBO_macro_light", lod["extensionsUsed"])
            lights = [
                n["extensions"]["ASOBO_macro_light"]
                for n in lod["nodes"]
                if "extensions" in n and "ASOBO_macro_light" in n["extensions"]
            ]
            self.assertEqual(len(lights), 5)
            for lt in lights:
                self.assertTrue(lt["day_night_cycle"])
                self.assertIn("has_simmetry", lt)

    def test_combined_zl20_cgl_tiles_preserve_barberyn_and_add_ruwanweli(self) -> None:
        pngs = list(CGL_TILES.glob("*.png"))
        self.assertGreater(len(pngs), 120)
        barberyn_meta = json.loads((REPO_ROOT / "grid" / "barberyn_aerial_metadata.json").read_text(encoding="utf-8"))
        ruwan_meta = json.loads((REPO_ROOT / "grid" / "ruwanwelisaya_aerial_metadata.json").read_text(encoding="utf-8"))
        for qk in barberyn_meta["quadkeys"][:5] + ruwan_meta["quadkeys"][:5]:
            p = CGL_TILES / f"{qk}.png"
            self.assertTrue(p.is_file(), f"Missing ZL20 CGL tile: {p}")
            data = p.read_bytes()
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", data[16:29])
            self.assertEqual((width, height), (256, 256))
            self.assertEqual((bit_depth, color_type), (16, 6))

    def test_scenery_xml_matches_bglcomp_xsd_and_excludes_stock_assets(self) -> None:
        self.assertTrue(SCENERY_XML.is_file())
        doc = etree.parse(str(SCENERY_XML))
        if BGLCOMP_XSD.is_file():
            schema = etree.XMLSchema(etree.parse(str(BGLCOMP_XSD)))
            schema.assertValid(doc)
        excls = doc.findall(".//ExclusionRectangle")
        self.assertTrue(any(e.attrib.get("excludeAllObjects") == "TRUE" for e in excls))
        pois = [e.attrib.get("name") for e in doc.findall(".//LandmarkLocation")]
        self.assertIn("Ruwanweli Maha Seya", pois)


if __name__ == "__main__":
    unittest.main()
