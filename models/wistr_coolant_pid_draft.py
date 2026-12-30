"""Spatial reservations only; P&ID identities/topology come from the hub TOML."""
SOURCE='outputs/site-compact-services/fast-salt-compact-services.blend'
OUTPUT='outputs/site-coolant-pid'
PID='design/pids/coolant-system/coolant-gallery.toml'
FRESH_HEADER_END_ANGLE=76.
TEE_HEIGHT=.20
GAS=dict(header_radius=16.8,header_z=12.,header_od=.050,branch_od=.025,
         insulation=.025,accumulator_diameter=.60,accumulator_height=1.,
         accumulator_bottom_local=17.7,gas_takeoff_local=(.8,-2.1,16.545),
         accumulator_xy_local=(.8,-2.6),panel=(14.4,26.,-7.7),common_tee=(13.7,21.5,-7.7))
RELIEF=dict(display_od=.15,scope='Unsized interface stub only; does not select flow area, capacity or destination')
SCOPE='Intermediate site geometry with one placeholder per pair. Gallery branches and seal services are added downstream. Unsized components are labeled reservations; proposed instruments/valves retain their source status. No hydraulic, protection or equipment qualification.'

# D-068 clean utility layout; diameters are visual reservations, not sizing.
NITROGEN=dict(header_height=4.65,header_od=.050,branch_od=.025,
    header=[(-7.4,31.65),(12.35,31.65),(12.35,37.15),(22.,37.15)],
    branches=[(-5.5,31.65),(5.,31.65),(14.4,37.15)],
    station_height=1.6,valve_height=2.7)

# Display-only coolant return elevation above grade and receiving port in world coordinates.
RETURN=dict(height=4.48,inlet=(1.8,28.,-7.2))


def site_placeholders(view):
    """Map modular pairs onto the site builder's three temporary footprints.

    Only the site geometry stage needs this view. Each pair shares a footprint
    until the gallery builder adds both banks, headers and pump seal services.
    The full six-generator P&ID is never modified.
    """
    from copy import deepcopy
    groups = ('equipment','boundaries','lines','instruments','valves','relief_devices')
    site = {group:deepcopy(view[group]) for group in groups}
    equipment, lines = site['equipment'], site['lines']
    for i in '123':
        n = '10'+i
        cold = '20'+i
        hot_header, cold_header = 'H-'+n, 'H-'+cold
        if (lines['L-'+n]['to'], lines['L-'+cold]['from']) != (hot_header+'.main',cold_header+'.main'):
            raise ValueError('Unexpected main headers for pair '+n)
        for x in 'AB':
            unit = 'SG-'+n+x
            hot = lines.pop('L-'+n+x)
            ret = lines.pop('L-'+cold+x)
            if (hot['from'],hot['to'],ret['from'],ret['to']) != (
                    hot_header+'.'+x,unit+'.salt_inlet',unit+'.salt_outlet',cold_header+'.'+x):
                raise ValueError('Unexpected branch endpoints for '+unit)
            site['instruments'].pop('TT-'+n+x+'C')
        equipment.pop(hot_header)
        equipment.pop(cold_header)
        sg = 'SG-'+n
        lines['L-'+n]['to'] = sg+'.salt_inlet'
        lines['L-'+cold]['from'] = sg+'.salt_outlet'
        # The base geometry has only one set of markers per pair.
        for group, prefix, suffix in (
            ('equipment','SG-',''), ('equipment','AC-',''), ('lines','L-','G'),
            ('lines','L-','R'), ('lines','G-',''), ('relief_devices','RD-',''),
            ('valves','V-','G'), ('instruments','PT-','G'), ('instruments','LT-','G')):
            records = site[group]
            a,b = (records.pop(prefix+n+x+suffix) for x in 'AB')
            if prefix == 'SG-':
                a.update(name='Generator pair '+n, duty_MWth=a['duty_MWth']+b['duty_MWth'],
                         mass_flow_kg_s=a['mass_flow_kg_s']+b['mass_flow_kg_s'])
                a.pop('gallery_id')
            for key in ('from','to','line','on','location','name'):
                if key in a:
                    a[key]=a[key].replace(n+'A',n).replace('sg'+i+'A','sg'+i)
            records[prefix+n+suffix]=a
    for header in (equipment['H-401'],site['boundaries']['B-501']):
        header['ports']=[port[:-1] if port.endswith('A') else port
                         for port in header['ports'] if not port.endswith('B')]
    # The base scene draws the room supply as one path. The pump builder
    # installs the service tee and the three supply and return branches.
    for tag in ('J-600','H-604','H-404'):
        equipment.pop(tag)
    lines['N-600']['to']=lines.pop('N-600A')['to']
    for prefix in ('N-604','G-404'):
        for suffix in ('','A','B','C'):
            lines.pop(prefix+suffix)
    for x in 'ABC':
        site['valves'].pop('PDCV-604'+x)
    return site
