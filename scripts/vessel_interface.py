"""D-096 fixed vessel, well and cooling surfaces. Coordinates in plant metres."""
import json
import math
from pathlib import Path
from mathutils import Vector
from contoured_baffle import opening_profiles, GAP
from well_geometry import slot_profiles

INPUT = Path(__file__).resolve().parents[1]/'models/vessel-crossings.json'
GROUPS = {
    'Vessel | Shell': ('reactor.vessel.wall', 'reactor.vessel.top_flange', 'reactor.vessel.bottom_plate'),
    'Vessel | Spider': ('reactor.spider.',),
    'Vessel | Nozzles': ('reactor.cold_inlet_', 'reactor.hot_outlet_'),
    'Vessel | Supports': ('reactor.vessel_support_', 'reactor.vessel_absorber_support_'),
    'Vessel | Fins': ('reactor.vessel.fins.',),
    'Well | Concrete': ('reactor.well.',),
    'Well | Inner baffle': ('reactor.baffle.vertical_sheet',),
    'Well | Bottom divider': ('reactor.baffle.floor_sheet',),
    'Well | Outer baffle': ('reactor.baffle.outer_sheet',),
    'Well | Closure': ('reactor.air_annulus_lid.',),
}


def category(name):
    return next((k for k, prefixes in GROUPS.items() if name.startswith(prefixes)), None)


def crossings(objects):
    """Measure only opening envelopes, plus the bracket footprints used for the fins."""
    pairs = [(o.name.rsplit('.',1)[0], o) for o in objects if o.type=='MESH']
    by_name = dict(pairs)
    tank = max(v.co.xy.length for v in by_name['TK-FM-01.outer'].data.vertices)
    top = max(v.co.xy.length for v in by_name['reactor.vessel.wall'].data.vertices)+GAP
    pads = {}
    for name, ob in pairs:
        if name.startswith('TK-FM-') and name.endswith('.vessel_pad'):
            vs = [ob.matrix_world@v.co for v in ob.data.vertices]
            c = sum(vs,Vector())
            a = math.atan2(c.y,c.x)
            half = max(abs((a-math.atan2(p.y,p.x)+math.pi)%(2*math.pi)-math.pi) for p in vs)
            pads[name] = [a, half, min(v.z for v in vs), max(v.z for v in vs)]
    assert len(pads)==24
    data = dict(tank_radius_m=tank, fin_pad_limits=pads, inner=list(opening_profiles(pairs,tank,top)),
                outer=list(slot_profiles(pairs)))
    return json.loads(json.dumps(data))  # Normalize tuple values in the cutter groups.


def check_crossings(profiles):
    expected = json.loads(INPUT.read_text())
    # Assembly collection order is independent of the cutter order stored in
    # the reference. Compare every occurrence and all coordinates exactly.
    def ordered(data, key):
        if key in ('inner', 'outer'):
            return sorted(data[key], key=lambda profile: profile['tag'])
        return data[key]
    mismatch = [k for k in expected if ordered(expected,k)!=ordered(profiles,k)]
    if mismatch:
        raise ValueError(f'Changed vessel interfaces: {mismatch}. Review models/vessel-crossings.json.')


def write_crossings(path, data):
    """Preserve full precision and one record per line for reviewable changes."""
    rows = ['{', '  "tank_radius_m": '+str(data['tank_radius_m'])+',', '  "fin_pad_limits": {']
    rows.append(',\n'.join('    '+json.dumps(k)+': '+json.dumps(v) for k,v in
                           sorted(data['fin_pad_limits'].items())))
    rows.append('  },')
    for key in ('inner', 'outer'):
        rows.append(f'  "{key}": [')
        rows.append(',\n'.join('    '+json.dumps(v) for v in data[key]))
        rows.append('  ]'+(',' if key=='inner' else ''))
    path.write_text('\n'.join(rows+['}', '']))
