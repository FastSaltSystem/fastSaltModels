"""Run in Blender with the sibling fastSalt checkout and --python-exit-code 1."""
from pathlib import Path
import sys
import unittest

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_tank_bay_draft import SiteBuilder
from textual_graphics.static_scene import SceneBuilder


class SiteCylinderTests(unittest.TestCase):
    def test_site_cylinders_match_blender_primitives(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        builder = SiteBuilder()
        root = builder.assembly("test", "Parts", (1, 2, 3), 45)
        builder.material("metal", "#ABB6B4")
        for n, radius, depth in [(16, .022, .7), (48, .075, .035), (96, 4.1, 16)]:
            with self.subTest(vertices=n):
                args = (root, radius, depth, (2, 3, .5), "metal", n, .02)
                ref = SceneBuilder.cylinder(builder, f"original{n}", *args)
                obj = builder.cylinder(f"direct{n}", *args)
                self.assertEqual(bpy.context.object, ref)
                bpy.context.view_layer.update()
                self.assertEqual(obj.data.unit_test_compare(mesh=ref.data), "Same")
                self.assertEqual([v.co[:] for v in obj.data.vertices],
                                 [v.co[:] for v in ref.data.vertices])
                self.assertEqual([v.vertex_index for v in obj.data.loops],
                                 [v.vertex_index for v in ref.data.loops])
                self.assertEqual(obj.matrix_world, ref.matrix_world)
                self.assertEqual(obj.users_collection, ref.users_collection)
                self.assertEqual(obj.active_material, ref.active_material)
                self.assertEqual(obj.modifiers[0].width, ref.modifiers[0].width)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SiteCylinderTests)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise RuntimeError("Site cylinder regression")
