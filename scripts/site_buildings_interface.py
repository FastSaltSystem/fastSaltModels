"""The north service buildings are separate from the reactor shell and gas equipment."""

INPUT = 'site-buildings/WISTR-site-buildings-full.blend'
ROOMS = 'Site | Service rooms and apron'
ROOF = 'Site | Removable roof'
AIR = 'Site | Air exhaust stack'
RELEASE = 'Site | Off-gas stack'
GROUPS = (AIR, RELEASE, ROOMS, ROOF)


def category(name):
    if name.startswith('building.stack_1.'):
        return AIR
    if name.startswith('site.offgas_release_stack.'):
        return RELEASE
    if name.startswith('site.combined_process.'):
        return ROOF if name.startswith('site.combined_process.roof.') else ROOMS
    raise ValueError(f'Unexpected site building object {name}')
