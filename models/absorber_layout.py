"""Shared installation datum and absorber module envelopes."""
from reactor_building_layout import CATWALK

ORIGIN_Z = -8.32
ROTATION = 45.0

# Double tank volume with uniform linear scaling; retain the control-box size.
ABSORBER_TANK_SCALE = 2.0 ** (1.0/3.0)
ABSORBER_MODULES = {
    "size": (.85,.9,1.0*ABSORBER_TANK_SCALE+1.5),
    "tank_reference_diameter": .64, "tank_reference_height": 1.0,
    "tank_volume_multiplier": 2.0, "tank_linear_scale": ABSORBER_TANK_SCALE,
    "tank_diameter": .64*ABSORBER_TANK_SCALE, "tank_height": 1.0*ABSORBER_TANK_SCALE,
    "tank_base_z": .12, "control_height": 1.5,
}

# D-038: lower deck and compact under-cover bundles; two stations per absorber.
# New reservoirs are distinct from the module's existing tank; all sizes are draft allowances.
ABSORBER_RESERVOIRS = {
    "diameter": .64*ABSORBER_TANK_SCALE, "height": ABSORBER_TANK_SCALE,
    "insulation": .10, "cladding": .001, "bottom_above_deck": .55,
    "tank_angle_offset": 5.0, "module_angle_offset": 15.0,
    "pipe_insulation": .05,
}
