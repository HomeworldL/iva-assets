"""Exercise assembly with the real standalone XMLs and no external assets."""

import shutil
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assemble import LAYOUT, placements, regenerate, save_layout
from station import GROUPS, ISS, model_path


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.station = model_path(None, self.root)
        shutil.copyfile(ISS / LAYOUT, self.root / LAYOUT)
        for key in GROUPS:
            dest = model_path(key, self.root)
            dest.parent.mkdir(parents=True)
            shutil.copyfile(model_path(key), dest)

    def test_round_trip(self):
        with self.assertRaisesRegex(ValueError, "missing or stale"):
            regenerate(self.root, check=True)
        self.assertFalse(self.station.exists())
        regenerate(self.root)
        self.assertEqual(self.station.read_bytes(), model_path().read_bytes())
        regenerate(self.root, check=True)

    def test_module_edit(self):
        regenerate(self.root)
        old = self.station.read_bytes()
        path = model_path("unity", self.root)
        tree = ET.parse(path)
        ET.SubElement(tree.find("worldbody/body"), "body", name="unity_test")
        tree.write(path)
        with self.assertRaisesRegex(ValueError, "missing or stale"):
            regenerate(self.root, check=True)
        self.assertEqual(old, self.station.read_bytes())
        regenerate(self.root)
        self.assertIsNotNone(ET.parse(self.station).find(".//body[@name='unity_test']"))

    def test_placement_is_applied_only_to_assembled_root(self):
        rows = placements(self.root)
        rows[0].update(pos="1 2 3", quat="0 1 0 0")
        save_layout(self.root, rows)
        regenerate(self.root)
        body = ET.parse(self.station).find("worldbody/body/body")
        self.assertEqual(body.attrib, rows[0])
        key = rows[0]["name"]
        self.assertEqual(
            model_path(key, self.root).read_bytes(), model_path(key).read_bytes()
        )

    def test_invalid_layout(self):
        rows = placements(self.root)
        for change in (
            {"name": rows[1]["name"]},
            {"pos": "nan 0 0"},
            {"quat": "0 0 0 0"},
        ):
            with self.subTest(change=change):
                save_layout(self.root, [rows[0] | change, *rows[1:]])
                with self.assertRaises(ValueError):
                    regenerate(self.root)
                self.assertFalse(self.station.exists())

    def test_invalid_module_preserves_previous_output(self):
        regenerate(self.root)
        old = self.station.read_bytes()
        for xpath, field, value in (
            ("option", "gravity", "0 0 -9.81"),
            ("compiler", "angle", "degree"),
            ("default/default/geom", "contype", "2"),
            ("asset/texture[@name='Generic_HubAndMetals_Diffuse']", "nchannel", "1"),
            ("asset/mesh", "file", "../external.obj"),
            ("worldbody/body", "pos", "1 0 0"),
        ):
            with self.subTest(xpath=xpath):
                doc = ET.parse(model_path("harmony"))
                doc.find(xpath).set(field, value)
                doc.write(model_path("harmony", self.root))
                with self.assertRaises(ValueError):
                    regenerate(self.root)
                self.assertEqual(self.station.read_bytes(), old)
