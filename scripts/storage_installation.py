"""Assemble the site side of the storage interface for both gallery layouts."""
import bpy


SITE = ('Current vessel, well, catwalk and fixed services', 'Reactor | cut wall',
        'North services and control annex', 'Air | south intake and northwest stack',
        'Access | southeast stair and bridge', 'Exterior | reactor shell and dome')
STORAGE = ('Silo | west side and base', 'Coolant preparation | shared wall',
           'TK-401 | removable outer jacket', 'TK-401 | top services',
           'TK-401 | floor connections', 'Silo | removable walls', 'Silo | roof')


def append_groups(path, names):
    with bpy.data.libraries.load(str(path), link=False) as (lib, add):
        missing = set(names) - set(lib.collections)
        if missing:
            raise ValueError(f'{path} missing collections {sorted(missing)}')
        add.collections = list(names)
    return add.collections


def site_with_storage(src, *, historical=False):
    """Return the open site and two exterior groups. Omit inventory and study views."""
    if historical:
        site = append_groups(src/'sg-gallery-counterflow/WISTR-gallery-counterflow.blend', SITE)
        north = site[2]
        for obj in list(north.objects):
            if obj.name.startswith(('site.coolant_', 'site.control_annex.')):
                north.objects.unlink(obj)
    else:
        site = append_groups(src/'reactor-site/WISTR-reactor-site-full.blend', SITE)
    unit = append_groups(src/'coolant-storage-standalone/WISTR-coolant-storage-full.blend', STORAGE)
    return site[:-1] + unit[:-1], [site[-1], unit[-1]]
