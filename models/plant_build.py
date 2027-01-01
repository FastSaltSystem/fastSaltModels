"""Build dependencies for the D-096 plant. Paths are relative to outputs/.
Each step owns its products. The core, gas services, the vessel cooling system, sector caps, fuel maintenance system, absorber system, covers, vessel and well, building, site buildings, reactor site, circulation, turbine, storage, module, bank, gallery and plant targets each have a viewing model.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    subsystem: str
    script: str
    needs: tuple[str, ...]
    products: tuple[str, ...]
    args: tuple[str, ...]


STEPS = {}


def step(name, script, model, needs="", args="", reports=""):
    if name in STEPS:
        raise ValueError(f"Duplicate build step {name}")
    directory = model.rsplit("/", 1)[0]
    products = (model, *(directory + "/" + f for f in reports.split()))
    STEPS[name] = Step(group, script + ".py", tuple(needs.split()), products, tuple(args.split()))


group = "Reactor"
step("cover", "build_tgrid_cover", "reactor-tgrid-cover/wistr-tgrid-cover.blend",
     args="--build-only", reports="tgrid-cover-report.json")
step("cassette", "prepare_reactor_cover", "reactor-tgrid-cover/cassette-asset.blend",
     "cover", reports="cassette-asset.json")
step("reactor", "build_reactor", "reactor-study/wistr-reactor-study.blend",
     "cassette", "--build-only", "manifest.json reactor-study-report.json")

group = "Buildings and turbine plant"
step("installation", "build_wistr", "installation-under-cover-bundles/wistr-installation-full.blend",
     "reactor", "--build-only --output outputs/installation-under-cover-bundles --detail full",
     "wistr-model-report.json")
step("turbine", "build_site", "site-45-bends/fast-salt-site-full.blend",
     "installation", "--build-only --with-piping --output outputs/site-45-bends --detail full",
     "site-report.json turbine-piping.json")
step("tank-bay", "build_tank_bay_draft", "site-tank-bay-draft/fast-salt-tank-bay.blend",
     "turbine", "--build-only", "tank-bay-report.json")
step("services", "build_attached_services_draft", "site-attached-services/fast-salt-attached-services.blend",
     "tank-bay", "--build-only")
step("compact-services", "build_compact_services_draft", "site-compact-services/fast-salt-compact-services.blend",
     "services", "--build-only")
step("coolant-layout", "build_coolant_pid_draft", "site-coolant-pid/fast-salt-coolant-pid.blend",
     "compact-services", "--build-only")
step("site", "build_control_annex", "site-control-annex/fast-salt-control-annex.blend",
     "coolant-layout", "--build-only")

group = "Absorbers and gas services"
step("absorber-layout", "build_absorber_review", "absorber-review/fast-salt-absorber-review.blend", "site")
step("absorbers", "build_plenum_reservoirs", "absorber-reservoir-maintenance/WISTR-reservoir-maintenance.blend",
     "absorber-layout", "--maintenance-ports")
step("coolant-gas", "build_coolant_gas_return", "site-coolant-pid/WISTR-coolant-gas-return.blend", "absorbers")

group = "Fuel maintenance and catwalk"
step("fuel", "build_fuel_maintenance", "fuel-maintenance-pid/WISTR-fuel-maintenance.blend",
     "coolant-gas", "--build-only", "review.json")
step("storage", "build_curved_storage", "vessel-storage/WISTR-vessel-storage.blend",
     "fuel", "--build-only", "study.json")
step("well", "build_storage_well", "storage-well/WISTR-storage-well.blend", "fuel storage", "--build-only")
step("pressure", "build_catwalk_pressure", "catwalk-pressure/WISTR-catwalk-pressure.blend",
     "well fuel storage", "--build-only")
step("catwalk", "build_catwalk_gas", "catwalk-gas-channel/WISTR-catwalk-gas-channel.blend",
     "pressure fuel storage", "--build-only")
step("absorber-gas", "build_absorber_gas", "absorber-gas/WISTR-absorber-gas.blend", "catwalk", "--build-only")
step("fuel-pairs", "build_fuel_pairs", "fuel-pairs/WISTR-fuel-pairs.blend",
     "absorber-gas storage", "--build-only", "routes.json")
step("tanks", "build_tank_air", "tall-tanks/WISTR-tall-tanks.blend",
     "fuel-pairs storage", "--tall --build-only")

group = "Vessel cooling and insulation"
step("baffle", "render_tall_well", "plenum-baffle/WISTR-plenum-baffle.blend", "tanks fuel-pairs", "--plenum")
step("air-path", "render_vessel_air_path", "vessel-air-path/WISTR-vessel-air-path.blend", "baffle")
step("collector", "build_rim_collector", "covered-rim/WISTR-covered-rim.blend", "air-path installation")
step("compact-well", "build_compact_well", "compact-well/WISTR-compact-well.blend", "collector fuel-pairs")
step("passages", "build_second_baffle", "wide-turn/WISTR-wide-turn.blend", "compact-well fuel-pairs", "--wide")
step("fins", "build_vessel_fins", "double-fins/WISTR-double-fins.blend", "passages", "--double")
step("covers", "build_removable_covers", "removable-covers/WISTR-removable-covers.blend", "fins")
step("clearances", "build_support_clearances", "support-clearances/WISTR-support-clearances.blend", "covers")
step("insulated-covers", "build_removable_covers", "insulated-covers/WISTR-removable-covers-full.blend",
     args="--insulated --build-only", reports="fit.json")

group = "Steam generator tube bundles"
step("tube-layout", "build_sg_detail", "sg-detail/sg-detail.blend", args="--build-only", reports="checks.json")
step("tube-bends", "build_sg_cs", "sg-cs/sg-cs.blend", "tube-layout", "--build-only")
step("top-headers", "build_sg_top", "sg-top/sg-top.blend", "tube-bends", "--build-only", "checks.json")
step("bundles", "build_sg_repeat", "sg-repeat/sg-repeat.blend", "top-headers", "--build-only")

group = "Reactor building and site"
step("reactor-building", "build_reactor_building", "reactor-building/WISTR-reactor-building-full.blend",
     args="--build-only", reports="checks.json")
step("site-buildings", "build_site_buildings", "site-buildings/WISTR-site-buildings-full.blend",
     args="--build-only", reports="checks.json")
step("vessel-well", "build_vessel_well", "vessel-well/WISTR-vessel-well-full.blend",
     args="--build-only", reports="checks.json")
step("vessel-cooling", "build_vessel_cooling", "vessel-cooling/WISTR-vessel-cooling-full.blend",
     "vessel-well", "--build-only", "checks.json")
step("absorber-system", "build_absorber_system", "absorber-system/WISTR-absorber-system-full.blend",
     args="--build-only", reports="checks.json")
step("fuel-maintenance", "build_fuel_system", "fuel-maintenance/WISTR-fuel-maintenance-full.blend",
     args="--build-only", reports="checks.json")
step("reactor-core", "build_reactor_core", "reactor-core/WISTR-reactor-core-full.blend",
     args="--build-only", reports="checks.json")
step("sector-caps", "build_sector_caps", "sector-caps/WISTR-sector-caps-full.blend",
     args="--build-only", reports="checks.json")
step("reactor-site", "build_reactor_site", "reactor-site/WISTR-reactor-site-full.blend",
     "reactor-building site-buildings vessel-well vessel-cooling insulated-covers absorber-system fuel-maintenance sector-caps reactor-core", "--build-only", "checks.json")

group = "Earlier gallery and connections"
step("gallery", "build_sg_gallery", "sg-gallery/WISTR-gallery.blend", "clearances site", reports="fit.json")
step("routes", "build_gallery_routes", "sg-gallery-annex-services/WISTR-gallery-annex-services.blend",
     "gallery", "--annex", "routes.json index.html")
step("air", "build_gallery_air", "sg-gallery-annex/WISTR-gallery-annex.blend",
     "routes gallery", "--annex", "index.html")
step("fans", "build_gallery_fans", "sg-gallery-fans/WISTR-gallery-fans.blend", "air", reports="index.html")
step("branches", "build_gallery_branches", "sg-gallery-branches/WISTR-gallery-branches.blend",
     "fans routes", reports="routes.json")
step("counterflow", "build_gallery_counterflow", "sg-gallery-counterflow/WISTR-gallery-counterflow.blend",
     "branches bundles tube-layout", reports="checks.json")
step("casing", "build_counterflow_casing", "sg-counterflow-casing/WISTR-counterflow-casing.blend",
     "counterflow", reports="checks.json")
step("inlet", "build_counterflow_bottom", "sg-counterflow-bottom/WISTR-counterflow-bottom.blend", "casing")
step("exhaust", "build_square_exhaust", "sg-square-exhaust/WISTR-square-exhaust.blend", "inlet counterflow")
step("base", "build_sg_bracing", "sg-braced-base/WISTR-braced-base.blend", "exhaust")
step("seats", "build_sg_salt_seats", "sg-salt-seats/WISTR-salt-seats.blend", "base")
step("panels", "build_sg_wool_panels", "sg-wool-panels/WISTR-wool-panels.blend", "seats")

group = "Steam generator modules"
step("five", "build_sg_five", "sg-five/WISTR-five-section.blend", "bundles", "--build-only", "checks.json")
step("ten", "build_sg_ten", "sg-ten/WISTR-ten-module.blend", "five", reports="checks.json")
step("tees", "build_sg_salt_tees", "sg-salt-tees/WISTR-salt-tees.blend", "ten")
step("upper-tees", "build_sg_upper_tees", "sg-upper-tees/WISTR-upper-tees.blend", "tees")
step("upper", "build_sg_removable", "sg-tapped/WISTR-tapped.blend", "five", "--build-only")
step("lower", "build_sg_lower_covers", "sg-lower-assembly/WISTR-lower-assembly.blend", "upper", "--build-only")
step("module", "build_sg_secondary_access", "sg-secondary-access/WISTR-secondary-access.blend",
     "lower", "--build-only", "checks.json")

step("bank", "build_sg_bank", "sg-bank-d096/WISTR-bank-D096-full.blend",
     "module", "--build-only", "checks.json")

group = "Independent gallery"
step("gallery-d096", "build_sg_gallery_standalone", "sg-gallery-standalone/WISTR-standalone-gallery-full.blend",
     "bank bundles", "--build-only", "checks.json frame-checks.json")
group = "Coolant preparation and storage"
step("coolant-storage", "build_coolant_storage", "coolant-storage-standalone/WISTR-coolant-storage-full.blend",
     args="--build-only", reports="layout.json")

group = "Independent turbine plant"
step("turbine-d096", "build_turbine_plant", "turbine-d096/WISTR-turbine-D096-full.blend",
     args="--build-only", reports="checks.json")

group = "Coolant circulation"
step("pump", "build_salt_pump", "salt-pump/WISTR-mixed-flow-pump.blend", args="--build-only")
step("circulation", "build_coolant_circulation", "coolant-circulation/WISTR-coolant-circulation-full.blend",
     "pump", "--build-only", "checks.json")

group = "Gallery installation"
step("install-gallery", "install_sg_gallery", "sg-installed/WISTR-installed-gallery.blend",
     "gallery-d096 coolant-storage turbine-d096 circulation reactor-site")

group = "Earlier gallery studies"
step("banks", "build_sg_modular_gallery", "sg-modular-gallery/WISTR-modular-gallery.blend",
     "coolant-storage panels counterflow ten upper-tees", reports="checks.json")
step("plenum", "build_sg_open_plenum", "sg-open-plenum/WISTR-open-plenum.blend", "banks", reports="checks.json")
step("bracing", "build_sg_braced_plenum", "sg-braced-plenum/WISTR-braced-plenum.blend",
     "plenum", reports="checks.json")
step("cross-bracing", "build_sg_cross_braced_plenum", "sg-cross-braced-plenum/WISTR-cross-braced-plenum.blend",
     "bracing", reports="checks.json")
step("frame", "build_sg_transverse_plenum", "sg-transverse-plenum/WISTR-transverse-plenum.blend",
     "cross-bracing")

group = "Gas services"
step("gas-services", "build_gas_services", "gas-services/WISTR-gas-services-full.blend",
     args="--build-only", reports="checks.json")

group = "Pump gas services"
step("pumps", "build_gallery_pumps", "gallery-pumps/WISTR-gallery-pumps.blend", "install-gallery gas-services", "--build-only", "checks.json")

group = "Plant assembly"
step("insulation", "build_insulation_fit", "insulation-fit/WISTR-insulation-fit.blend", "pumps reactor-site", "--build-only")
step("plant", "build_sg_gallery_d096", "sg-gallery-d096/WISTR-gallery-D096.blend",
     "insulation bank", "--build-only", "checks.json frame-checks.json")
