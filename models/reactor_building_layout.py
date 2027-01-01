"""Building dimensions shared by the original installation and standalone structure."""
from wistr_air_insulation import AIR_INSULATION

FLOOR_Z = -9.1  # Top of the existing sub-floor slab; old deck datum remains Z=0.

BUILDING = {
    "diameter": 42.0,             # Provisional insulated-pipe layout, 11 October 2026.
    "total_height": 32.505,       # D-096 drum top at 15.305 m plus dome and lower level.
    "lower_level_depth": 9.7,     # SVG label; deck-to-base interpretation.
    "wall_thickness": .65,       # Presentation assumption.
    "dome_rise": 7.5,            # Presentation assumption.
    "intermediate_floor": False,
    "cutaway_angles": (0, 180),  # Retain the rear half; open toward -Y.
}


ACCESS = {"angle": 18.0, "width": 4.5, "height": 6.5,
          "ring_gap_width": 5.5, "inner_radius": 16.5, "outer_radius": 27.0}

MAINTENANCE = {
    "platform_bounds": (8.3, 17.0, -3.7, 2.4), "entry_angle": 15.0,
    "cover_bay": (8.65, 13.0, -3.45, .85),
    "cap_bay": (13.4, 16.65, -2.65, .35),
    "cart_radius": 25.0, "loading_radius": 15.5,
    "cart_length": 3.6, "cart_width": 3.25, "cart_deck": .20,
    "canister_inside_diameter": 2.95, "canister_outside_diameter": 3.05,
    "canister_clear_height": 6.0, "canister_base": .05, "canister_lid": .08,
    "scope": "Provisional handling envelopes; platform loads, canister shielding/cooling, cart capacity and lifting procedure unresolved",
}

STACKS = {"radius": 27.0, "angles": (135,), "height": 35, "tube_diameter": 3.6,
          "base_z": FLOOR_Z, "base_height": 1.0}
CRANE = {"bridge_y": 4.4, "trolley_x": -2.8, "generator_clearance": 5.0,
         "trolley_centre_offset": 1.3, "trolley_height": .55,
         "wall_top_above_runway": 2.7, "displayed_hook_raise": 3.0}

CATWALK = {"inner_radius": 4.95, "outer_radius": 7.35, "deck_z": -.60,
           "module_radius": 6.60, "drop_radius": 4.50,
           "column_angles": tuple(range(0,360,30))}

# Preliminary standard-stair geometry; structural and egress design remain open.
CATWALK_STAIRS = {"angle": 210.0, "mirror": 1, "radial_offset": 4.90, "tangent_offset": 2.70, "entry_angle": 195.0, "clear_width": 1.20, "tread_width": 1.30,
                  "risers_per_flight": 16, "flights": 3, "going": .28,
                  "landing_depth": 1.20, "handrail_height": .90, "guard_height": 1.10}


# Runway shown only in the historical crane view.
CRANE["runway_height"] = 12.605
AIR = {"insulation": AIR_INSULATION}

# Tray interfaces from the D-096 tank-bay study. Mean and three extreme
# footprint points define the six support pads without loading the equipment.
LAYDOWN_CONTACTS = {
    "cap": ((16.086405953488374, -1.2055648837209303),
            ((13.85, -2.390263), (16.713179, -2.55), (15.235478, .009454))),
    "reflector": ((13.982716, -.4093965217391304),
                  ((13.5, .360923), (15.28936, .381028), (15.265172, .422923))),
}
