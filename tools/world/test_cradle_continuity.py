#!/usr/bin/env python3
"""Pure-Python tests for the Cradle/E09 heightfield transition."""
import ast
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "world"))
import cradle_sketch as cradle  # noqa: E402


class E09BlendTests(unittest.TestCase):
    def test_transition_endpoints_and_center(self):
        radius = 250000.0
        self.assertEqual(cradle.e09_blend_weight(-radius, radius), 0.0)
        self.assertEqual(cradle.e09_blend_weight(radius, radius), 1.0)
        self.assertAlmostEqual(cradle.e09_blend_weight(0.0, radius), 0.5)

    def test_transition_is_monotonic_and_continuous(self):
        radius = 250000.0
        samples = [-radius + 10000.0 * i for i in range(51)]
        weights = [cradle.e09_blend_weight(distance, radius) for distance in samples]
        self.assertEqual(weights, sorted(weights))
        delta = 100000.0  # 1 km difference between specialized and neighboring profiles.
        heights = [cradle.blend_e09_height(0.0, delta, weight) for weight in weights]
        self.assertLess(max(b - a for a, b in zip(heights, heights[1:])), delta / 10.0)

    def test_rail_geometry_helpers_remain_available(self):
        self.assertTrue(callable(cradle.Sketch.carves))
        self.assertTrue(callable(cradle.Sketch.bridges))
        self.assertTrue(callable(cradle.Sketch.tunnels))

    def test_core_preserves_specialized_e09_and_far_neighbor(self):
        radius = 250000.0
        self.assertEqual(
            cradle.blend_e09_height(12000.0, -400.0, cradle.e09_blend_weight(radius, radius)),
            -400.0,
        )
        self.assertEqual(
            cradle.blend_e09_height(12000.0, -400.0, cradle.e09_blend_weight(-radius, radius)),
            12000.0,
        )

    def test_isolated_builder_creates_one_landscape_and_never_bulk_saves(self):
        path = ROOT / "tools" / "ue-editor" / "build_cradle_continuity_test.py"
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        landscape_calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("create_landscape")]
        bulk_saves = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and "save_dirty_packages" in ast.unparse(node.func)]
        self.assertEqual(len(landscape_calls), 1)
        self.assertFalse(bulk_saves)
        source = path.read_text(encoding="utf-8-sig")
        self.assertIn("Cradle_Continuity_Test_v6", source)
        self.assertNotIn("open_map(", source)
        self.assertNotIn("clean(", source)


class IntegrationRegressionTests(unittest.TestCase):
    def test_tile_edges_use_floor_and_do_not_extend_into_water(self):
        s = cradle.Sketch.__new__(cradle.Sketch)
        s.tiles = {"E01": (10, 20, 1, 1, [bytes((50, 60, 70, 255))])}
        self.assertEqual(s.province_at(10, 20), "E01")
        self.assertIsNone(s.province_at(9.9, 20))
        self.assertIsNone(s.province_at(10, 19.9))
        self.assertIsNone(s.province_at(11, 20))

    def test_terrain_grid_coordinates_roundtrip_without_province_offset(self):
        for x, y in ((4180, 596), (3320, 1196), (5060, 1880), (1308, 1788)):
            cx, cy = cradle.Sketch.to_canvas(*cradle.Sketch.to_ue(x, y))
            self.assertAlmostEqual(cx, x)
            self.assertAlmostEqual(cy, y)

    def test_terrace_is_continuous_at_contour_transition(self):
        values = []
        for n in (0.5 - 1e-5, 0.5, 0.5 + 1e-5):
            with patch.object(cradle, "fbm", return_value=n):
                values.append(cradle.profile_height(0, 0, 110, 150, 5, "terraces"))
        self.assertLess(max(values) - min(values), 0.1)

    def test_migration_checks_backup_and_new_mesh_before_retiring_old_actors(self):
        source = (ROOT / "tools" / "ue-editor" / "build_cradle_sketch.py").read_text(encoding="utf-8-sig")
        tree = ast.parse(source)
        build = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build")
        calls = {ast.unparse(n.func): n.lineno for n in ast.walk(build) if isinstance(n, ast.Call)}
        self.assertLess(calls["verified_backup"], calls["lib.create_landscape_with_detail"])
        mesh_check = max(n.lineno for n in ast.walk(build) if isinstance(n, ast.Call) and ast.unparse(n.func) == "inspect_landscape")
        self.assertLess(calls["lib.create_landscape_with_detail"], mesh_check)
        self.assertLess(mesh_check, calls["base.actors.destroy_actor"])
        self.assertLess(calls["base.actors.destroy_actor"], calls["levels.save_current_level"])
        self.assertFalse(any(name.endswith(".new_level") or name.endswith(".save_dirty_packages") for name in calls))


if __name__ == "__main__":
    unittest.main()
