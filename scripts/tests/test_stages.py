"""Check stage isolation without Blender, MuJoCo or generated intermediate files."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from station import (
    GROUPS,
    ISS,
    REPORTS,
    ROOT,
    STAGES,
    model_path,
    source_reports,
    stage_root,
)


class StagePaths(unittest.TestCase):
    def test_collision_packages_match_station(self):
        root = ROOT / "scripts/builder/collisions"
        modules = {p.parent.name for p in root.glob("*/__init__.py")}
        self.assertEqual(modules, set(GROUPS))
        for key in GROUPS:
            with self.subTest(module=key):
                self.assertFalse((root / f"{key}.py").exists())

    def test_independent_outputs(self):
        self.assertEqual(STAGES, ("visual", "collisions", "handrails", "mechanisms"))
        for stage in STAGES[:-1]:
            with self.subTest(stage=stage):
                root = stage_root(stage)
                self.assertEqual(root, ROOT / "build" / stage)
                self.assertEqual(model_path(None, root), root / "interior.xml")
                self.assertEqual(
                    model_path("destiny", root), root / "modules/destiny/destiny.xml"
                )
                self.assertEqual(source_reports(stage), REPORTS / "source" / stage)

    def test_release_paths(self):
        self.assertEqual(stage_root("mechanisms"), ISS)
        self.assertEqual(source_reports("mechanisms"), REPORTS / "source")

    def test_unknown_stage_cannot_select_release(self):
        for stage in ("", "mechanism", "../iss"):
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                stage_root(stage)
