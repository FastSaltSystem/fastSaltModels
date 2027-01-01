"""Run in Blender with --background --python-exit-code 1 -P tests/test_blender_detail.py."""
import argparse
from pathlib import Path
import sys
import tempfile
import unittest

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from textual_graphics import blender_detail as detail
from textual_graphics.installation_piping import shell_mesh


class Builder:
    def mesh(self, name, root, verts, faces, material):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(bpy.data.materials.new(material))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def pipe(name="test", radius=.12):
    path = [(0, 0, 0), (0, 0, .1), (0, 0, .2), (.04, 0, .4), (.08, 0, .8)]
    return shell_mesh(Builder(), name, None, list(map(Vector, path)), radius, radius-.002, "steel")


class DetailTests(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def test_default_and_full_source(self):
        parser = argparse.ArgumentParser()
        detail.add_detail_argument(parser)
        self.assertEqual(parser.parse_args([]).detail, "compact")
        self.assertEqual(parser.parse_args(["--detail", "full"]).detail, "full")
        pipe()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "study.blend"
            self.assertEqual(detail.build_input(path), path)
            report = detail.save_model(path, intermediate=True)
            self.assertEqual(report["meshes_changed"], 1)
            self.assertEqual(detail.build_input(path).name, "study-full.blend")
            for filename, width in [(path, 24), (detail.build_input(path), 96)]:
                bpy.ops.wm.open_mainfile(filepath=str(filename), load_ui=False)
                obj = bpy.data.objects["test"]
                self.assertEqual(obj.data.polygons[0].vertices[3], width)
                self.assertEqual(obj["outside_diameter_m"], .24)
                self.assertEqual(obj.data.materials[0].name, "steel")
                if width == 24:
                    with self.assertRaises(ValueError):
                        detail.save_model(path, "full")
                else:
                    self.assertEqual(len(obj.data.vertices), 5*96)

    def test_layers_and_endpoints(self):
        a = pipe("test.insulation")
        b = pipe("test.cladding", .122)
        changes = detail.simplify_pipes([a,b])
        self.assertEqual(len(changes), 2)
        self.assertEqual(len(a.data.vertices), len(b.data.vertices))
        for o in [a,b]:
            v = np.array([v.co[:] for v in o.data.vertices]).reshape(-1,2,12,3)
            np.testing.assert_allclose(v[[0,-1],0].mean(1), [[0,0,0],[.08,0,.8]], atol=1e-6)
            self.assertFalse(o.data.polygons[-1].use_smooth)
            self.assertTrue(o.data.polygons[0].use_smooth)
        self.assertEqual(detail.simplify_pipes([a,b]), {})

    def test_skip_unsupported_objects(self):
        a,b,c = pipe("shared"),pipe("uv"),pipe("other")
        bpy.context.scene.collection.objects.link(a.copy())
        b.data.uv_layers.new()
        del c["outside_diameter_m"]
        self.assertEqual(detail.simplify_pipes([a,b,c]), {})

    def test_path_tolerance_and_reversals(self):
        def path(x):
            return np.array([(a,0,z) for a,z in x])[:,None,:]
        self.assertEqual(detail._stations(path([(0,0),(.001,1),(0,2)]),.002), [0,2])
        self.assertEqual(detail._stations(path([(0,0),(.003,1),(0,2)]),.002), [0,1,2])
        self.assertGreater(len(detail._stations(path([(0,0),(0,2),(0,1),(0,3)]),.002)),2)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(DetailTests)
if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
    raise RuntimeError("Blender export tests failed")
