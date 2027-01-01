"""Identify the D-096 building parts independently of Blender creation order."""
import re

# Wall interfaces shared by the structure and site ducts (azimuth, elevation, clear radius).
INLET = (255, -7.60, 1.08)
EXHAUST = (135, 1.35, 1.19)

STRUCTURE = ('Structure | Access and floor', 'Structure | Cut wall',
             'Structure | North services', 'Structure | Wall openings',
             'Structure | Stair', 'Structure | Shell')
ACCESS = ('equipment.catwalk_stair.', 'equipment.maintenance_laydown.',
          'equipment.reactor_catwalk.', 'building.equipment_access.')


def assign_access_ids(parts):
    """Reproduce the D-096 datablock IDs after separating the legacy scene."""
    stairs = iter(range(1165,1266))
    posts = iter(range(1664,1700))
    knees = (5,7,8,*range(13,22))
    outer = [i for i in range(24) if i not in (1,13)]
    for i,o in enumerate(parts):
        o.name = f'Access object {i}'
        o['beam'] = o.data.name.startswith('Cylinder')
        o.data.name = f'Access mesh {i}'
    for o in parts:
        n = o['source_id']
        base = re.sub(r'\.\d{1,9}$','',n)
        stair = n.startswith('equipment.catwalk_stair.')
        lay = n.startswith('equipment.maintenance_laydown.')
        suffix = 2
        if n.endswith(('rail1.1','inner_rail_1.1','cross_beam_17.2')):
            suffix = 3
        if stair and '.brace_' in n and n.endswith('-9.1'):
            suffix = 3
        if '.laydown_entry_jamb_' in n:
            suffix = 5 if n.endswith('.001') else 4
        if stair and n.endswith(('0.55','1.1','0.9')):
            suffix = 4 if n.endswith('0.9') else 3
        o.name = f'{base}.{suffix:03}'
        mesh = base+'.001'
        if o['beam']:
            if stair:
                idx = next(stairs)
            elif lay:
                idx = next(posts)
            elif '.knee_' in n:
                idx = knees[int(n.split('_')[-1])-1]
            elif '.inner_post_' in n:
                idx = 1119 + int(n.split('_')[-1])
            elif '.outer_post_' in n:
                idx = 1143 + outer.index(int(n.split('_')[-1]))
            elif '.stair_entry_jamb_' in n:
                idx = 1266 if '_200.' in n else 1267
            else:
                idx = 1268 + int('_20.' in n) + 2*int(n.endswith('.001'))
            mesh = f'Cylinder.{idx:03}'
        elif '.expanded_panel_' in n:
            mesh = o.name
        elif n.endswith('-0.12') or '.inner_rail_' in n or (stair and n.endswith(('0.55','1.1','0.9'))):
            mesh = n
        elif lay:
            if n.endswith('rail1.1'):
                mesh = base+'.002'
            if any(k in n for k in ('.grating','.column_8.', '.foot_8.', '.main_girder_',
                                    '.cross_beam_', '_receiving_tray', '.cover_bearing_', '.entry_bridge')):
                mesh = base+'.002'
            if 'cross_beam_17.2' in n:
                mesh = base+'.001'
        del o['beam']
        o.data.name = mesh
