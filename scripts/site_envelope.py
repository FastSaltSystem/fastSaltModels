"""Site building shells shared by the site and independent turbine builds."""
import wistr_site as site


def wall(b, root, label, axis, constant, lo, hi, height, material, opening=None):
    """Partition a wall around one rectangular opening, without Boolean solids."""
    spans = [(lo, hi, 0, height)]
    if opening:
        a, c, bottom, top = opening
        assert lo <= a < c <= hi and 0 <= bottom < top <= height
        spans = [(lo, a, 0, height), (c, hi, 0, height),
                 (a, c, 0, bottom), (a, c, top, height)]
    for i, (a, c, bottom, top) in enumerate(spans):
        if top - bottom < .001 or c-a < .001:
            continue
        size = (site.WALL, c-a, top-bottom) if axis == 'x' else (c-a, site.WALL, top-bottom)
        loc = (constant, (a+c)/2, (bottom+top)/2) if axis == 'x' else ((a+c)/2, constant, (bottom+top)/2)
        b.box(f'{label}.{i}', root, size, loc, material, .025)


def envelope(b, key, p, material):
    x, y = p['centre']; length, width, height = p['size']
    root = b.assembly('site.'+key, 'Site buildings', (x, y, site.PAD_Z))
    root['scope'] = 'Provisional envelope; no process, structural, shielding or capacity sizing'
    root['dimensions_m'] = p['size']
    b.box('slab', root, (length, width, .35), (0, 0, -.175), 'floor')
    # Opposing service openings: turbine pipe bay on east, fuel receiving door on west.
    east = site.TURBINE_PIPE_BAY if key == 'turbine' else None
    west = (-5.0, 3.0, 0, 9.0) if key == 'turbine' else None
    north = (.5,6.5,0,4.2) if key=='fuel_preparation' else ((-2,2,0,4.0) if key=='off_gas' else None)
    south = None
    if key in ('fuel_preparation','off_gas'):
        cfg=site.PROCESS_ANNEX;link_x=cfg['shared_link_x']-x
        low=cfg['link_floor_z']-site.PAD_Z
        south=(max(-length/2,link_x-cfg['link_width']/2+.16),min(length/2,link_x+cfg['link_width']/2-.16),low,low+cfg['link_height'])
    wall(b, root, 'east', 'x', length/2-site.WALL/2, -width/2, width/2, height, material, east)
    wall(b, root, 'west', 'x', -length/2+site.WALL/2, -width/2, width/2, height, material, west)
    wall(b, root, 'north', 'y', width/2-site.WALL/2, -length/2, length/2, height, material, north)
    wall(b, root, 'south', 'y', -width/2+site.WALL/2, -length/2, length/2, height, material, south)
    roof = b.box('roof', root, (length+.5, width+.5, site.ROOF), (0, 0, height+site.ROOF/2), material, .04)
    roof['site_roof'] = True
    # Architectural panel seams only; the structural system is not selected.
    for i in range(1, int(length/5)):
        b.box(f'panel_joint{i}', root, (.055, .025, height-.2),
              (-length/2+i*5, -width/2-.014, height/2), 'rail')
    return root
