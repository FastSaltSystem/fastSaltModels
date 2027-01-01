"""Named, seated sector groups. Only the tubing frames are installed in D-096."""
import re

from sector_interface import SUPPORTS, support_sector

INPUT = 'reactor-core/WISTR-reactor-core-full.blend'
BASE = 'Core | stationary supports'
PARTS = {'tank': 'fuel tank', 'reflectors': 'reflectors and separator',
         'services': 'service tubes', 'pickups': 'lifting attachments',
         'top_pickups': 'reflector lifting attachments', 'frame': 'tubing support'}
GROUPS = {(i, part): SUPPORTS[i] if part == 'frame' else f'Fuel tank sector | {i:02d} {label}'
          for i in SUPPORTS for part, label in PARTS.items()}
GROUPS[0, 'base'] = BASE
_SECTOR = re.compile(r'reactor\.(sector|core_tubes|core_lifting|top_reflector_lifting)_([1-6])\.(.+)')
_BASE = re.compile(r'reactor\.core_(?:absorber_)?support_\d+\..+')


def classify(name):
    """Select the sector solids and attached parts, excluding tooling and linkages."""
    frame = support_sector(name)
    if frame:
        return frame, 'frame'
    if _BASE.fullmatch(name):
        return 0, 'base'
    match = _SECTOR.fullmatch(name)
    if not match:
        return None
    family, sector, part = match.groups()
    i = int(sector)
    if family == 'sector':
        if part == 'core':
            return i, 'tank'
        if part in ('top_reflector', 'bottom_reflector', 'radial_reflector', 'separator'):
            return i, 'reflectors'
        return None
    if family == 'top_reflector_lifting':
        return i, 'top_pickups'
    return i, 'services' if family == 'core_tubes' else 'pickups'
