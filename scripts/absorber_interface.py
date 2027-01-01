"""Absorber ownership and stable object names in the D-096 site."""
import re

INPUT = 'absorber-system/WISTR-absorber-system-full.blend'
PREFIXES = {
    'Tanks': ('reactor.absorber_',),
    'Reservoirs': ('equipment.absorber_reservoir_',),
    'Internal tubing': ('reactor.absorber_tubes_',),
    'Braces': ('reactor.separator_supports.absorber_',),
    'Plugs': ('reactor.absorber_plug_',),
    'Modules': ('equipment.absorber_module_',),
    'Connections': ('gas.station_', 'gas.sleeves_'),
    'Maintenance': ('maintenance.station_',),
    'Distribution': ('N-70', 'G-70', 'B-700', 'H-700'),
}
GROUPS = {k:'Absorber | '+k for k in PREFIXES}
INTERNAL = ('Tanks', 'Reservoirs', 'Internal tubing', 'Braces')


def category(name):
    if re.fullmatch(r'reactor\.absorber_[1-6]\.rectangular_tank',name):
        return 'Tanks'
    for k,prefix in PREFIXES.items():
        if k!='Tanks' and name.startswith(prefix):
            return k


def labels(name):
    """Preserve the historical Blender datablock identifiers used in plant checks."""
    key = category(name)
    if key in INTERNAL:
        return name,name
    if key == 'Distribution':
        return name+'.001',name
    mesh = name+'.001'
    match = re.fullmatch(r'equipment.absorber_module_(\d+)\.salt_vessel_envelope',name)
    if match:
        mesh = f'Cylinder.{1271+int(match[1])}'
    match = re.fullmatch(r'reactor.absorber_plug_fasteners_(\d+)\.plug_bolt_(\d+)_(shaft|socket_head|cage_post_[123])',name)
    if match:
        offset = ('shaft','socket_head','cage_post_1','cage_post_2','cage_post_3').index(match[3])
        mesh = f'Cylinder.{1298+30*(int(match[1])-1)+5*(int(match[2])-1)+offset}'
    return name+('.002' if key in ('Plugs','Modules') else '.001'),mesh
