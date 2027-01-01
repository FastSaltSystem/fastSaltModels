"""Run with python3 -m unittest discover -s tests -p test_plant_build.py."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rebuild_plant as build


class PlantBuildTests(unittest.TestCase):
    def test_current_and_historical_build_paths(self):
        names = build.plan("plant")
        historical = {"cover", "cassette", "reactor", "installation", "turbine", "tank-bay", "services",
                      "compact-services", "coolant-layout", "site", "absorber-layout", "absorbers",
                      "coolant-gas", "absorber-gas", "air-path", "baffle", "catwalk", "collector", "compact-well",
                      "fins", "fuel", "fuel-pairs", "passages", "pressure", "storage", "tanks", "well",
                      "covers", "clearances", "gallery", "routes", "air", "fans", "branches", "counterflow",
                      "casing", "inlet", "exhaust", "base", "seats", "panels",
                      "ten", "tees", "upper-tees", "banks", "plenum", "bracing", "cross-bracing", "frame"}
        self.assertEqual(set(build.STEPS) - set(names), historical)
        self.assertEqual(set(build.plan("frame")) - set(names), historical)
        names += [n for n in build.plan("frame") if n in historical]
        self.assertFalse(build.external_inputs(names))
        outputs = set()
        for i, name in enumerate(names):
            step = build.STEPS[name]
            self.assertTrue(set(step.needs).issubset(names[:i]))
            self.assertTrue((ROOT / "scripts" / step.script).is_file())
            self.assertNotIn("baselines/", (ROOT / "scripts" / step.script).read_text())
            for product in step.products:
                self.assertNotIn(product, outputs)
                self.assertFalse(Path(product).is_absolute())
                self.assertNotIn("..", Path(product).parts)
                outputs.add(product)

    def test_separate_subsystems(self):
        self.assertEqual(build.plan("pump"), ["pump"])
        self.assertEqual(build.plan("reactor"), ["cover", "cassette", "reactor"])
        self.assertEqual(build.plan("bundles"), ["tube-layout", "tube-bends", "top-headers", "bundles"])
        self.assertEqual(build.plan("plant", "pump"), ["pump", "circulation", "install-gallery", "pumps", "insulation", "plant"])

    def test_standalone_module(self):
        names = build.plan("module")
        self.assertEqual(names, build.plan("bundles") + ["five", "upper", "lower", "module"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        for name in names:
            self.assertIn("--build-only", build.STEPS[name].args)
            source = (ROOT / "scripts" / build.STEPS[name].script).read_text()
            for path in ("sg-wool-panels/", "sg-salt-tees/", "sg-cross-braced-plenum/"):
                self.assertNotIn(path, source)

    def test_standalone_bank(self):
        names = build.plan("bank")
        self.assertEqual(names, build.plan("module") + ["bank"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        self.assertEqual(build.plan("plant", "bank"), ["bank", "gallery-d096", "install-gallery", "pumps", "insulation", "plant"])
        self.assertEqual(build.plan("bank", "module"), ["module", "bank"])
        script = (ROOT / "scripts" / build.STEPS["bank"].script).read_text()
        self.assertIn("sg-secondary-access/WISTR-secondary-access.blend", script)
        self.assertIn("--build-only", build.STEPS["bank"].args)
        for path in ("sg-five/", "sg-ten/", "sg-salt-tees/", "insulation-fit/",
                     "sg-modular-gallery/", "sg-gallery-d096/", "fastSalt/"):
            self.assertNotIn(path, script)

    def test_bank_exports_and_plant_input(self):
        full = [p.name for p in build.products("bank", "full")]
        self.assertEqual(full, ["WISTR-bank-D096-full.blend", "checks.json"])
        self.assertEqual([p.name for p in build.products("bank", "compact")],
                         ["WISTR-bank-D096.blend", *full])
        self.assertEqual(build.arguments("bank", "full")[-2:], ["--detail", "full"])
        required = build.external_inputs(["plant"])
        self.assertIn("sg-bank-d096/WISTR-bank-D096-full.blend", required)
        self.assertNotIn("sg-bank-d096/WISTR-bank-D096.blend", required)

    def test_independent_gallery(self):
        names = build.plan("gallery-d096")
        self.assertEqual(names, build.plan("bank") + ["gallery-d096"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        self.assertEqual(build.arguments("gallery-d096", "full")[-2:], ["--detail", "full"])
        self.assertEqual([p.name for p in build.products("gallery-d096", "compact")],
                         ["WISTR-standalone-gallery.blend", "WISTR-standalone-gallery-full.blend",
                          "checks.json", "frame-checks.json"])
        self.assertIn("sg-gallery-standalone/WISTR-standalone-gallery-full.blend",
                      build.external_inputs(["install-gallery"]))
        self.assertEqual(build.plan("plant", "gallery-d096"),
                         ["gallery-d096", "install-gallery", "pumps", "insulation", "plant"])

    def test_building_needs_no_equipment_or_external_geometry(self):
        names = build.plan("reactor-building")
        self.assertEqual(names, ["reactor-building"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        self.assertEqual([p.name for p in build.products("reactor-building", "compact")],
                         ["WISTR-reactor-building.blend", "WISTR-reactor-building-full.blend", "checks.json"])
        self.assertEqual(build.arguments("reactor-building", "full"), ["--build-only", "--detail", "full"])
        inputs = build.external_inputs(["reactor-site"])
        self.assertIn("reactor-building/WISTR-reactor-building-full.blend", inputs)
        self.assertFalse(any(s.startswith("site-control-annex/") for s in inputs))
        self.assertEqual(build.plan("plant", "reactor-building"),
                         ["reactor-building", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])

    def test_vessel_well_needs_no_equipment_or_external_geometry(self):
        names = build.plan("vessel-well")
        self.assertEqual(names, ["vessel-well"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        self.assertEqual([p.name for p in build.products("vessel-well", "compact")],
                         ["WISTR-vessel-well.blend", "WISTR-vessel-well-full.blend", "checks.json"])
        self.assertEqual(build.arguments("vessel-well", "full"), ["--build-only", "--detail", "full"])
        self.assertIn("vessel-well/WISTR-vessel-well-full.blend", build.external_inputs(["reactor-site"]))
        self.assertEqual(build.plan("plant", "vessel-well"),
                         ["vessel-well", "vessel-cooling", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])

    def test_vessel_cooling(self):
        names = build.plan("vessel-cooling")
        self.assertEqual(names, ["vessel-well", "vessel-cooling"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        self.assertEqual([p.name for p in build.products("vessel-cooling", "compact")],
                         ["WISTR-vessel-cooling.blend", "WISTR-vessel-cooling-full.blend", "checks.json"])
        self.assertIn("vessel-cooling/WISTR-vessel-cooling-full.blend", build.external_inputs(["reactor-site"]))
        self.assertEqual(build.plan("plant", "vessel-cooling"),
                         ["vessel-cooling", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])

    def test_independent_insulated_covers(self):
        names = build.plan("insulated-covers")
        self.assertEqual(names, ["insulated-covers"])
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual([p.name for p in build.products("insulated-covers", "compact")],
                         ["WISTR-removable-covers.blend", "WISTR-removable-covers-full.blend", "fit.json"])
        self.assertEqual(build.arguments("insulated-covers", "full"),
                         ["--insulated", "--build-only", "--detail", "full"])
        self.assertIn("insulated-covers/WISTR-removable-covers-full.blend", build.external_inputs(["reactor-site"]))
        self.assertEqual(build.plan("plant", "insulated-covers"),
                         ["insulated-covers", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])

    def test_independent_absorber_system(self):
        from absorber_interface import INPUT, category, labels, INTERNAL
        names = build.plan("absorber-system")
        self.assertEqual(names, ["absorber-system"])
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual(build.arguments("absorber-system", "full"), ["--build-only", "--detail", "full"])
        self.assertEqual([p.name for p in build.products("absorber-system", "compact")],
                         ["WISTR-absorber-system.blend", "WISTR-absorber-system-full.blend", "checks.json"])
        self.assertIn(INPUT, build.external_inputs(["reactor-site"]))
        self.assertEqual(build.plan("plant", "absorber-system"),
                         ["absorber-system", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])
        for i in range(1,7):
            self.assertEqual(category(f"reactor.absorber_{i}.rectangular_tank"), "Tanks")
            self.assertIn(category(f"reactor.absorber_tubes_{i}.centre_salt"), INTERNAL)
            self.assertIsNone(category(f"reactor.vessel_absorber_support_{i}"))
            for j in (2*i-1,2*i):
                self.assertEqual(category(f"equipment.absorber_reservoir_{j}.body"), "Reservoirs")
                name = f"equipment.absorber_module_{j}.salt_vessel_envelope"
                self.assertEqual(category(labels(name)[0]), "Modules")
        self.assertEqual(category("H-700N.001"), "Distribution")
        self.assertIsNone(category("H-401"))

    def test_independent_fuel_maintenance(self):
        from fuel_interface import category, GROUPS, INPUT
        names = build.plan("fuel-maintenance")
        self.assertEqual(names, ["fuel-maintenance"])
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual(build.STEPS[names[0]].products[0], INPUT)
        self.assertEqual([p.name for p in build.products(names[0], "compact")],
                         ["WISTR-fuel-maintenance.blend", "WISTR-fuel-maintenance-full.blend", "checks.json"])
        self.assertEqual(build.plan("plant", names[0]),
                         ["fuel-maintenance", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])
        self.assertEqual(len(GROUPS), 7)
        for i in range(1,7):
            for suffix, key in (("outer", "Storage"), ("air.bore.013", "Air"), ("FA.socket", "Pairs"),
                                ("gas_rack", "Gas")):
                self.assertEqual(category(f"TK-FM-{i:02}.{suffix}"), key)
        for name in ("reactor.sector_plug_1.body", "Tray.base", "TK-401", "equipment.absorber_module_1"):
            self.assertIsNone(category(name))

    def test_independent_core(self):
        import core_interface as core
        self.assertEqual(build.plan("reactor-core"), ["reactor-core"])
        self.assertFalse(build.external_inputs(["reactor-core"]))
        build.check_sources(["reactor-core"], ROOT)
        self.assertEqual([p.name for p in build.products("reactor-core", "compact")],
                         ["WISTR-reactor-core.blend", "WISTR-reactor-core-full.blend", "checks.json"])
        self.assertIn(core.INPUT, build.external_inputs(["reactor-site"]))
        self.assertEqual(build.plan("plant", "reactor-core"),
                         ["reactor-core", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])
        self.assertNotIn("reactor", build.plan("reactor-core"))
        self.assertEqual(len(core.SUPPORTS), 6)
        for i in core.SUPPORTS:
            self.assertEqual(core.classify(f"reactor.sector_{i}.core"), (i, "tank"))
            self.assertEqual(core.classify(f"reactor.core_tubes_{i}.pair_1_top_25mm"), (i, "services"))
            self.assertEqual(core.classify(f"reactor.sector_plug_{i}.support_frame_5"), (i, "frame"))
        for name in ("reactor.sector_1.lower_a_moving_pin", "reactor.sector_7.core",
                     "reactor.sector_plug_2.stepped_body", "reactor.absorber_1.tank"):
            self.assertIsNone(core.classify(name))

    def test_independent_sector_caps(self):
        from sector_interface import category, labels, GROUPS, INPUT, SUPPORTS, support_sector
        from absorber_interface import category as absorber
        from fuel_interface import category as fuel
        names = build.plan("sector-caps")
        self.assertEqual(names, ["sector-caps"])
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual(build.STEPS[names[0]].products[0], INPUT)
        self.assertEqual([p.name for p in build.products(names[0], "compact")],
                         ["WISTR-sector-caps.blend", "WISTR-sector-caps-full.blend", "checks.json"])
        self.assertEqual(build.plan("plant", names[0]),
                         ["sector-caps", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])
        self.assertEqual(set(GROUPS), set(range(1,7)))
        self.assertEqual(set(SUPPORTS), set(GROUPS))
        self.assertTrue(set(SUPPORTS.values()).isdisjoint(GROUPS.values()))
        for i in GROUPS:
            for part in ["core_side_attachment", *(f"support_frame_{j}" for j in range(1,6))]:
                name = f"reactor.sector_plug_{i}.{part}"
                for ident in (name, labels(name)[0]):
                    self.assertIsNone(category(ident))
                    self.assertEqual(support_sector(ident), i)
            for name in (f"reactor.cap_{i}.plate", f"reactor.sector_plug_{i}.stepped_body",
                         f"reactor.cap_{i}.lifting_hook_4", f"reactor.sector_plug_{i}.pair_1_top_seal_weld"):
                installed = labels(name)[0]
                self.assertEqual(category(name), i)
                self.assertEqual(category(installed), i)
                self.assertFalse(any(f(installed) for f in (absorber, fuel)))
        for name in ("reactor.absorber_plug_1.stepped_body", "reactor.cap_7.plate",
                     "reactor.spider.hub", "reactor.sector_1.core", "reactor.cap_1"):
            self.assertIsNone(category(name))
        self.assertEqual(labels("reactor.cap_1.plate")[1], "reactor.cap_1.plate.002")
        self.assertEqual(labels("reactor.cap_2.plate")[1], "reactor.cap_2.plate.001")
        self.assertEqual(labels("reactor.cap_6.plug_bolt_6_cage_post_3")[1], "Cylinder.1657")
        self.assertEqual(labels("reactor.sector_plug_6.support_frame_5")[1], "Cylinder.1663")

    def test_fuel_schedule(self):
        import tomllib
        from fuel_interface import circuits
        pid = ROOT.parent / "fastSalt/design/pids/fuel-maintenance/pid.toml"
        if not pid.exists():
            self.skipTest("Fuel P&ID requires the sibling fastSalt checkout")
        spec = tomllib.loads(pid.read_text())
        rows = circuits(spec)
        self.assertEqual(len(rows), 18)
        for tag in ("storage", "transfer_line", "high_point_sensor"):
            self.assertEqual(len({row[tag] for row in rows}), 18)
        self.assertEqual([row["pressure_unit"] for row in rows[::3]], [3,1,1,2,2,3])
        spec["pressure_units"][0]["sectors"] = [2,2]
        with self.assertRaises(AssertionError):
            circuits(spec)

    def test_independent_site_buildings(self):
        import site_buildings_interface as buildings
        names = build.plan("site-buildings")
        self.assertEqual(names, ["site-buildings"])
        self.assertFalse(build.external_inputs(names))
        build.check_sources(names, ROOT)
        self.assertEqual([p.name for p in build.products("site-buildings", "compact")],
                         ["WISTR-site-buildings.blend", "WISTR-site-buildings-full.blend", "checks.json"])
        self.assertEqual(build.arguments("site-buildings", "full"), ["--build-only", "--detail", "full"])
        self.assertIn(buildings.INPUT, build.external_inputs(["reactor-site"]))
        self.assertEqual(build.plan("plant", "site-buildings"),
                         ["site-buildings", "reactor-site", "install-gallery", "pumps", "insulation", "plant"])
        self.assertEqual(buildings.category("site.combined_process.roof.001"), buildings.ROOF)
        self.assertEqual(buildings.category("site.combined_process.partition.001"), buildings.ROOMS)
        with self.assertRaises(ValueError):
            buildings.category("site.control_annex.floor")

    def test_independent_reactor_site(self):
        names = build.plan("reactor-site")
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual(names, ["reactor-building", "site-buildings", "vessel-well", "vessel-cooling", "insulated-covers",
                                 "absorber-system", "fuel-maintenance", "sector-caps", "reactor-core", "reactor-site"])
        self.assertNotIn("fins", build.plan("plant"))
        self.assertIn("fins", build.plan("covers"))
        for script in (build.STEPS["reactor-site"].script, "site_services.py"):
            source = (ROOT / "scripts" / script).read_text()
            self.assertNotIn("double-fins", source)
        self.assertEqual(build.plan("plant", "reactor-site"),
                         ["reactor-site", "install-gallery", "pumps", "insulation", "plant"])
        self.assertEqual([p.name for p in build.products("reactor-site", "compact")],
                         ["WISTR-reactor-site.blend", "WISTR-reactor-site-full.blend", "checks.json"])
        inputs = build.external_inputs(["install-gallery"])
        self.assertIn("reactor-site/WISTR-reactor-site-full.blend", inputs)
        self.assertFalse(any("sg-gallery-counterflow" in s for s in inputs))
        self.assertIn("counterflow", build.plan("banks"))
        self.assertIn("reactor-site/checks.json", build.external_inputs(["insulation"]))
        self.assertEqual(build.arguments("reactor-site", "full")[-2:], ["--detail", "full"])
        build.check_sources(names, ROOT)

    def test_standalone_gas_services(self):
        names = build.plan("gas-services")
        self.assertEqual(names, ["gas-services"])
        self.assertFalse(build.external_inputs(names))
        build.check_sources(names, ROOT)
        self.assertEqual([p.name for p in build.products("gas-services", "compact")],
                         ["WISTR-gas-services.blend", "WISTR-gas-services-full.blend", "checks.json"])
        self.assertEqual(build.plan("plant", "gas-services"),
                         ["gas-services", "pumps", "insulation", "plant"])
        self.assertEqual(build.STEPS["pumps"].needs, ("install-gallery", "gas-services"))
        self.assertIn("gas-services/WISTR-gas-services-full.blend", build.external_inputs(["pumps"]))
        for name in ("gas-services", "pumps"):
            source = (ROOT / "scripts" / build.STEPS[name].script).read_text()
            self.assertNotIn("site-coolant-pid/", source)
            self.assertNotIn("WISTR-coolant-gas-return.blend", source)
        self.assertNotIn("coolant-gas", build.plan("plant"))
        self.assertIn("coolant-gas", build.plan("frame"))

    def test_standalone_circulation(self):
        names = build.plan("circulation")
        self.assertEqual(names, ["pump", "circulation"])
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual(build.arguments("circulation", "full"), ["--build-only", "--detail", "full"])
        self.assertEqual([p.name for p in build.products("circulation", "compact")],
                         ["WISTR-coolant-circulation.blend", "WISTR-coolant-circulation-full.blend", "checks.json"])
        inputs = build.external_inputs(["install-gallery"])
        self.assertIn("coolant-circulation/WISTR-coolant-circulation-full.blend", inputs)
        self.assertNotIn("coolant-circulation/WISTR-coolant-circulation.blend", inputs)
        self.assertNotIn("pump", build.STEPS["pumps"].needs)
        for file in ("build_coolant_circulation", "coolant_routes", "coolant_pump_fit", "coolant_headers", "coolant_interface"):
            script = (ROOT / "scripts" / (file+".py")).read_text()
            for old in ("sg-gallery-counterflow/", "sg-gallery-branches/", "sg-installed/", "baselines/"):
                self.assertNotIn(old, script)

    def test_standalone_turbine(self):
        names = build.plan("turbine-d096")
        self.assertEqual(names, ["turbine-d096"])
        self.assertEqual(build.external_inputs(names), [])
        self.assertEqual(build.arguments("turbine-d096", "full"), ["--build-only", "--detail", "full"])
        self.assertEqual([p.name for p in build.products("turbine-d096", "compact")],
                         ["WISTR-turbine-D096.blend", "WISTR-turbine-D096-full.blend", "checks.json"])
        self.assertEqual(build.plan("plant", "turbine-d096"),
                         ["turbine-d096", "install-gallery", "pumps", "insulation", "plant"])
        inputs = build.external_inputs(["install-gallery"])
        self.assertIn("turbine-d096/WISTR-turbine-D096-full.blend", inputs)
        self.assertNotIn("turbine-d096/WISTR-turbine-D096.blend", inputs)

    def test_standalone_storage(self):
        names = build.plan("coolant-storage")
        self.assertEqual(names, ["coolant-storage"])
        self.assertEqual(build.external_inputs(names), [])
        build.check_sources(names, ROOT)
        self.assertEqual(build.arguments("coolant-storage", "full"), ["--build-only", "--detail", "full"])
        self.assertEqual([p.name for p in build.products("coolant-storage", "compact")],
                         ["WISTR-coolant-storage.blend", "WISTR-coolant-storage-full.blend", "layout.json"])
        self.assertEqual(build.plan("plant", "coolant-storage"),
                         ["coolant-storage", "install-gallery", "pumps", "insulation", "plant"])
        self.assertIn("panels", build.plan("banks"))
        self.assertNotIn("panels", build.plan("plant"))
        for stage in ("install-gallery", "banks"):
            inputs = build.external_inputs([stage])
            self.assertIn("coolant-storage-standalone/WISTR-coolant-storage-full.blend", inputs)
            self.assertNotIn("coolant-storage-standalone/WISTR-coolant-storage.blend", inputs)

    def test_rebuild_boundary(self):
        names = build.plan("plant", "upper")
        self.assertEqual(names, ["upper", "lower", "module", "bank", "gallery-d096", "install-gallery", "pumps", "insulation", "plant"])
        self.assertEqual({Path(p).parent.name for p in build.external_inputs(names)},
                         {"sg-five", "sg-repeat", "coolant-storage-standalone", "turbine-d096", "reactor-site",
                          "coolant-circulation", "gas-services"})
        with self.assertRaises(ValueError):
            build.plan("pump", "upper")

    def test_distinct_full_and_compact(self):
        self.assertEqual(next(build.products("plant", "full")).name, "WISTR-gallery-D096-full.blend")
        self.assertEqual(next(build.products("plant", "compact")).name, "WISTR-gallery-D096.blend")
        self.assertEqual(build.arguments("plant", "full")[-2:], ["--detail", "full"])
        for name in ("installation", "turbine"):
            self.assertTrue(next(build.products(name, "compact")).name.endswith("-full.blend"))

    def test_reject_cycle(self):
        step = build.STEPS["plant"]
        with patch.dict(build.STEPS, {"insulation": step}):
            with self.assertRaisesRegex(ValueError, "cycle"):
                build.plan("plant")
