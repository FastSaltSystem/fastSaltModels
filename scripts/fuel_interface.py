"""Installed fuel maintenance ownership and inherited D-096 identifiers."""
INPUT = 'fuel-maintenance/WISTR-fuel-maintenance-full.blend'
GROUPS = {k:'Fuel maintenance | '+k for k in (
    'Storage','Air','Transfer','Pressure','Gas','Distribution','Pairs')}


def circuits(spec):
    """Resolve the P&ID schedule once for both the site study and the standalone build."""
    if spec["revision"] not in {"C-working","D-working"}:
        raise ValueError("Review changed fuel maintenance P&ID revision")
    assert len(spec["pairs"]) == 3 and spec["sector_count"] == 6
    assert sorted(spec["sharing"]["sector_to_3d_tank"]) == list(range(1,7))
    assert sorted(s for u in spec["pressure_units"] for s in u["sectors"]) == list(range(1,7))
    rows = []
    ident = spec['identification']
    for sector,f in enumerate(spec['sharing']['sector_to_3d_tank'],1):
        unit = next(q for q in spec['pressure_units'] if sector in q['sectors'])
        tk = ident['storage_tank'].format(sector=sector)
        for j,pair in enumerate(spec['pairs']):
            idx = (sector-1)*3+j+1
            row = dict(sector=sector,pressure_unit=unit['unit'],tank_3d=f"F{f}",pair=pair["label"],
                       storage=tk+pair["compartment"])
            row.update({key:template.format(index=idx) for key,template in ident.items() if key!="storage_tank"})
            rows.append(row)
    return rows


def category(name):
    if name.startswith('TK-FM-'):
        part = name.partition('.')[2].partition('.')[0]
        if part == 'air':
            return 'Air'
        if part in ('pressure','surge','offgas','gas_rack'):
            return 'Gas'
        if part in ('FA','FR','pair'):
            return 'Pairs'
        return 'Storage'
    if name.startswith(('F-FM-', 'G-FM-C', 'US-FM-')):
        return 'Transfer'
    if name.startswith(('P1.', 'P2.', 'P3.', 'FM.supply.', 'FM.offgas.', 'site.fuel_pressure.')):
        return 'Gas'
    if name.startswith(('FM.P-FM-', 'FM.distributor.', 'site.salt_distribution.')):
        return 'Distribution'
    if name.startswith(('FM.', 'equipment.fuel_pressure_server_')):
        return 'Pressure'
