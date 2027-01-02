"""Plan or run a subsystem build. Run with system Python 3.11+, not Blender."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
from plant_build import STEPS


def plan(target, start=None):
    """Order all prerequisites once. With --from, rebuild only affected descendants."""
    result, visiting = [], set()

    def visit(name):
        if name in visiting:
            raise ValueError(f"Dependency cycle at {name}")
        if name in result:
            return
        visiting.add(name)
        for dep in STEPS[name].needs:
            visit(dep)
        visiting.remove(name)
        result.append(name)

    visit(target)
    if start is None:
        return result
    if start not in result:
        raise ValueError(f"{target} does not depend on {start}")
    affected = {start}
    for name in result:
        if affected.intersection(STEPS[name].needs):
            affected.add(name)
    return [n for n in result if n in affected]


def external_inputs(names):
    """The exact boundary when reusing local upstream builds."""
    return sorted({f for name in names for dep in STEPS[name].needs if dep not in names
                   for f in STEPS[dep].products})


def check_sources(names, root):
    hub = Path(os.environ.get("FAST_SALT_HUB", root.parent / "fastSalt")).resolve()
    files = []
    scripts = {STEPS[name].script for name in names}
    for stages, helpers in (
        ({"turbine", "turbine-d096"}, {"site_envelope.py", "turbine_equipment.py", "turbine_pipe_geometry.py"}),
        ({"turbine-d096", "gallery-d096", "install-gallery"}, {"turbine_interface.py", "plant_geometry.py"}),
        ({"gallery-d096", "circulation", "install-gallery"}, {"coolant_headers.py", "plant_geometry.py"}),
        ({"circulation", "pumps", "install-gallery"}, {"coolant_pump_fit.py", "plant_geometry.py"}),
        ({"circulation", "install-gallery"}, {"coolant_interface.py", "coolant_routes.py"}),
        ({"reactor-site"}, {"site_services.py", "fuel_gas.py"}),
        ({"gas-services", "pumps"}, {"gas_interface.py", "plant_geometry.py"}),
        ({"gas-services", "coolant-layout"}, {"nitrogen_draft.py"}),
        ({"gas-services", "pumps", "circulation", "install-gallery"}, {"pump_row.py"}),
        ({"reactor-site", "coolant-layout", "gas-services"}, {"coolant_symbols.py"}),
        ({"install-gallery", "banks", "reactor-site", "pumps"}, {"storage_installation.py"}),
        ({"reactor-site", "site-buildings"}, {"plant_geometry.py", "site_buildings_interface.py"}),
        ({"reactor-site", "reactor-building"}, {"plant_geometry.py", "building_interface.py"}),
        ({"vessel-well", "reactor-site"}, {"plant_geometry.py", "vessel_interface.py", "well_geometry.py", "contoured_baffle.py"}),
        ({"vessel-cooling", "fins"}, {"fin_geometry.py"}),
        ({"vessel-cooling", "reactor-site"}, {"cooling_interface.py"}),
        ({"vessel-cooling"}, {"cover_envelopes.py", "storage_installation.py", "building_interface.py",
                              "plant_geometry.py", "vessel_interface.py", "well_geometry.py", "well_passages.py",
                              "contoured_baffle.py"}),
        ({"vessel-well", "passages"}, {"well_geometry.py", "well_passages.py", "contoured_baffle.py"}),
        ({"sector-caps", "insulated-covers", "covers", "collector", "reactor-site"}, {"cover_envelopes.py", "contoured_baffle.py"}),
        ({"absorber-system", "reactor-site"}, {"absorber_interface.py", "plant_geometry.py"}),
        ({"absorber-system", "absorbers"}, {"absorber_equipment.py", "absorber_bottom_feed.py", "absorber_maintenance.py"}),
        ({"absorber-system", "absorber-gas"}, {"absorber_network.py"}),
        ({"reactor-core", "reactor-site"}, {"core_interface.py"}),
        ({"reactor-core", "sector-caps", "reactor-site"}, {"sector_interface.py", "plant_geometry.py"}),
        ({"fuel-maintenance", "reactor-site"}, {"fuel_interface.py", "plant_geometry.py"}),
        ({"fuel-maintenance", "fuel"}, {"fuel_equipment.py", "fuel_interface.py"}),
        ({"fuel-maintenance", "storage"}, {"fuel_tanks.py"}),
        ({"fuel-maintenance", "pressure"}, {"fuel_mounts.py"}),
        ({"fuel-maintenance", "catwalk", "pressure", "fuel-pairs", "tanks"}, {"fuel_gas.py"}),
        ({"fuel-maintenance", "fuel-pairs"}, {"fuel_pairs.py"}),
        ({"fuel-maintenance", "tanks"}, {"fuel_tank_air.py", "compact_tanks.py", "tall_tanks.py"}),
        ({"baffle"}, {"contoured_baffle.py"}),
        ({"reactor-building", "clearances"}, {"support_geometry.py"}),
        ({"plant", "gallery-d096"}, {"sg_bank_geometry.py", "sg_gallery_checks.py"}),
        ({"gallery-d096"}, {"sg_gallery_frame.py", "sg_gallery_air.py", "sg_gallery_services.py",
                            "sg_gallery_views.py", "sg_row.py", "sg_components.py", "sg_dimensions.py"}),
        ({"routes", "air"}, {"gallery_annex.py", "sg_dimensions.py"}),
        ({"tube-layout"}, {"sg_detail_review.py", "sg_dimensions.py"}),
        ({"five", "counterflow", "base", "seats", "lower", "tees"},
         {"sg_components.py", "sg_dimensions.py"}),
        ({"lower", "tees", "bank"}, {"sg_headers.py"}),
        ({"ten", "bank", "banks"}, {"sg_row.py", "sg_components.py", "sg_dimensions.py"}),
    ):
        if stages.intersection(names):
            scripts.update(helpers)
    if {"installation", "services", "reactor-building", "site-buildings"}.intersection(names):
        files.extend(root / "models" / f for f in ("reactor_building_layout.py", "wistr_air_insulation.py"))
        files.extend(root / "src/textual_graphics" / f for f in (
            "static_scene.py", "building_hardware.py", "blender_adapter.py", "blender_detail.py", "air_insulation.py",
            "installation_piping.py"))
    if {"installation", "services", "site-buildings"}.intersection(names):
        files.extend(root / "models" / f for f in ("wistr_attached_services_draft.py", "wistr_site.py"))
        files.append(root / "src/textual_graphics/building_annex.py")
    if {"installation", "reactor-building", "services"}.intersection(names):
        files.append(root / "models/wistr_tank_bay_draft.py")
        files.extend(root / "src/textual_graphics" / f for f in (
            "installation_access.py", "perforated.py",
            "installation_clearance.py", "installation_catwalk.py", "installation_maintenance.py", "installation_stairs.py"))
    if "gas-services" in names:
        files.extend(root / "models" / f for f in (
            "wistr_attached_services_draft.py", "wistr_coolant_pid_draft.py", "wistr_air_insulation.py"))
        files.extend(root / "src/textual_graphics" / f for f in (
            "building_hardware.py", "air_insulation.py", "blender_detail.py"))
    if {"reactor-site", "gas-services"}.intersection(names):
        files.append(root / "models/reactor_building_layout.py")
        files.extend(root / "src/textual_graphics" / f for f in (
            "static_scene.py", "blender_adapter.py", "installation_utilities.py",
            "installation_piping.py", "installation_clearance.py"))
    if {"vessel-cooling", "reactor-site"}.intersection(names):
        files.append(root / "models/vessel-crossings.json")
    if {"installation", "absorber-system", "sector-caps", "reactor-core"}.intersection(names):
        files.append(root / "models/absorber_layout.py")
    if "fuel-maintenance" in names:
        files.extend(root / "models" / f for f in (
            "reactor_building_layout.py", "absorber_layout.py", "wistr_site.py", "wistr_reactor.py", "wistr_air_insulation.py"))
        files.extend(root / "src/textual_graphics" / f for f in (
            "static_scene.py", "blender_adapter.py", "blender_detail.py", "site_salt_distribution.py",
            "perforated.py", "installation_bundles.py", "installation_clearance.py", "installation_piping.py"))
    if {"absorber-system", "sector-caps", "reactor-core"}.intersection(names):
        files.extend(root / "models" / f for f in ("reactor_building_layout.py", "wistr_reactor.py", "wistr_air_insulation.py"))
        files.extend(root / "src/textual_graphics" / f for f in (
            "static_scene.py", "reactor_geometry.py", "reactor_plugs.py", "reactor_tubing.py",
            "reactor_checks.py", "reactor_handling.py", "blender_adapter.py", "blender_detail.py",
            "perforated.py"))
    if "reactor-core" in names:
        files.append(root / "src/textual_graphics/reactor_extraction.py")
    if {"reactor-core", "sector-caps"}.intersection(names):
        files.append(root / "src/textual_graphics/reactor_lifting.py")
    if "absorber-system" in names:
        files.extend(root / "src/textual_graphics" / f for f in (
            "installation_bundles.py", "installation_catwalk.py", "building_hardware.py",
            "installation_clearance.py", "installation_piping.py"))
    if "insulated-covers" in names:
        files.extend(root / "models" / f for f in (
            "wistr_tgrid_cover.py", "wistr_rigid_cover.py", "wistr_insulation_cover.py",
            "wistr_reactor.py", "wistr_air_insulation.py"))
        files.extend(root / "src/textual_graphics" / f for f in (
            "static_scene.py", "reactor_lifting.py", "reactor_insulation_cover.py",
            "reactor_checks.py", "reactor_handling.py", "blender_adapter.py", "blender_detail.py",
            "perforated.py"))
    if "vessel-cooling" in names:
        files.extend(root / "models" / f for f in ("absorber_layout.py", "reactor_building_layout.py"))
        files.extend(root / "src/textual_graphics" / f for f in ("reactor_air.py", "air_insulation.py"))
    if {"vessel-well", "vessel-cooling"}.intersection(names):
        files.extend(root / "models" / f for f in (
            "wistr_reactor.py", "wistr_air_insulation.py"))
        files.extend(root / "src/textual_graphics" / f for f in (
            "static_scene.py", "reactor_geometry.py", "reactor_plugs.py", "reactor_tubing.py",
            "reactor_checks.py", "reactor_handling.py", "blender_adapter.py", "blender_detail.py",
            "perforated.py", "installation_reactor.py", "installation_utilities.py",
            "installation_clearance.py", "installation_piping.py"))
    if "sg_components.py" in scripts:
        scripts.add("plant_geometry.py")
    for filename in sorted(scripts):
        script = root / "scripts" / filename
        if not script.is_file():
            raise FileNotFoundError(script)
        compile(script.read_bytes(), str(script), "exec")
    if {"turbine", "turbine-d096"}.intersection(names):
        files.extend(root / "models" / f for f in ("turbine-layout.json", "wistr_site.py", "turbine_piping.py"))
        files.append(hub / "calculations/power-cycle/motor-equipment-sizing.json")
    if "reactor" in names:
        files.extend(root / "references" / f for f in (
            "wistr-reactor-1.svg", "fourbar-retract.svg", "sectors-with-regions.jpg"))
    if {"installation", "turbine", "tank-bay", "services", "compact-services",
        "coolant-layout", "site"}.intersection(names):
        files.extend([root / "references/reactor-building-v1.svg", root / "models/turbine-layout.json"])
    if {"pump", "pumps", "gallery-d096", "install-gallery", "circulation"}.intersection(names):
        files.append(root/"scripts/pump_row.py")
        files.append(hub/"design/engineering/coolant-system.toml")
        files.append(hub/"design/engineering/fast_salt_engineering/circulation.py")
    if "circulation" in names:
        files.extend([root / "models/wistr_site.py", root / "src/textual_graphics/shared_coolant.py"])
    if {"installation", "turbine", "tank-bay", "services", "compact-services",
        "coolant-layout", "site", "circulation"}.intersection(names):
        files.append(hub / "design/engineering/fast_salt_engineering/coolant.py")
        files.append(hub / "design/engineering/fast_salt_engineering/circulation.py")
        basis = hub / "design/engineering/coolant-system.toml"
        for item in tomllib.loads(basis.read_text())["sources"].values():
            source = hub / item["path"]
            if hashlib.sha256(source.read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError(f"Shared coolant source hash mismatch for {source}")
    for stages, sources in (
        ({"coolant-layout", "reactor-site", "gas-services"}, ["design/pids/coolant-system/coolant-gallery.toml"]),
        ({"absorbers", "absorber-gas", "absorber-system"}, ["design/pids/absorber-system/absorber-system.toml"]),
        ({"fuel", "fuel-maintenance"}, ["design/pids/fuel-maintenance/pid.toml"]),
        ({"insulation", "insulated-covers"}, ["design/engineering/insulation.toml"]),
        ({"coolant-storage"}, ["design/engineering/coolant-storage.toml",
                               "calculations/reactor/coolant-inventory-results.json"]),
    ):
        if stages.intersection(names):
            files.extend(hub / path for path in sources)
    files.extend(root / "outputs" / f for f in external_inputs(names))
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        raise ValueError("Missing inputs\n" + "\n".join(missing))


VIEWING_MODELS = {"gas-services", "bank", "gallery-d096", "coolant-storage", "turbine-d096", "circulation",
                  "reactor-site", "reactor-building", "site-buildings", "vessel-well", "vessel-cooling", "insulated-covers", "absorber-system", "fuel-maintenance", "sector-caps", "reactor-core"}


def products(name, detail):
    if name in VIEWING_MODELS and detail == "compact":
        yield ROOT / "outputs" / STEPS[name].products[0].replace("-full.blend", ".blend")
    for f in STEPS[name].products:
        if name == "plant" and detail == "full" and f.endswith(".blend"):
            f = f.removesuffix(".blend") + "-full.blend"
        yield ROOT / "outputs" / f


def arguments(name, detail):
    args = list(STEPS[name].args)
    if name in VIEWING_MODELS or name == "plant":
        args.extend(["--detail", detail])
    return args


def run(names, blender, detail):
    (ROOT / "outputs").mkdir(exist_ok=True)
    for i, name in enumerate(names, 1):
        step = STEPS[name]
        started = time.perf_counter()
        print(f"[{i}/{len(names)}] {step.subsystem} / {name}", flush=True)
        args = arguments(name, detail)
        files = list(products(name, detail))
        before = {p: p.stat().st_mtime_ns if p.exists() else None for p in files}
        subprocess.run([blender, "--background", "--factory-startup", "--disable-autoexec",
                        "--python-exit-code", "1", "-P", str(ROOT / "scripts" / step.script),
                        "--", *args], cwd=ROOT, check=True,
                       env={**os.environ, "FAST_SALT_HUB": str(ROOT.parent / "fastSalt")})
        for p in files:
            if not p.is_file() or not p.stat().st_size or p.stat().st_mtime_ns == before[p]:
                raise ValueError(f"Stage {name} did not regenerate {p}")
        print(f"Completed {name} in {time.perf_counter() - started:.1f} s", flush=True)
    print("Built", next(products(names[-1], detail)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default="plant", help="Stage name, default plant")
    parser.add_argument("--from", dest="start", help="Reuse prerequisites and rebuild from this stage")
    parser.add_argument("--detail", choices=["full", "compact"], default="compact", help="Standalone and plant views")
    parser.add_argument("--blender", default=shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true", help="Regenerate outputs in the current checkout")
    mode.add_argument("--check", action="store_true", help="Check scripts and declared inputs without building")
    mode.add_argument("--list", action="store_true", help="List stages by subsystem")
    args = parser.parse_args()
    if args.list:
        group = None
        for name, step in STEPS.items():
            if group != step.subsystem:
                group = step.subsystem
                print(group)
            print(f"  {name:20} {step.script}")
        return
    if args.target not in STEPS:
        parser.error("Unknown stage. Use --list to see subsystem targets.")
    try:
        names = plan(args.target, args.start)
        if not args.run:
            for i, name in enumerate(names, 1):
                step = STEPS[name]
                print(f"{i:2}  {name:20} {step.script} {' '.join(arguments(name, args.detail))}")
            for path in external_inputs(names):
                print("Reuse", path)
            print(f"{len(names)} stages. Target", next(products(args.target, args.detail)))
        if args.run or args.check:
            check_sources(names, ROOT)
            if args.check:
                print("Declared inputs present. No Blender builds run.")
            else:
                run(names, args.blender, args.detail)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
