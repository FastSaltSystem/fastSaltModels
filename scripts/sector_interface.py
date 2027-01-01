"""Ownership and historical D-096 identifiers for seated sector caps and plugs."""
import re

INPUT = 'sector-caps/WISTR-sector-caps-full.blend'
GROUPS = {i: f'Sector | {i:02d} cap and plug' for i in range(1,7)}
SUPPORTS = {i: f'Fuel tank sector | {i:02d} tubing support' for i in range(1,7)}
# The historic D-096 object IDs predate the separation of the support frames.
_SUPPORT = re.compile(r'reactor\.sector_plug_([1-6])\.(?:core_side_attachment|support_frame_[1-5])(?:\.\d+)?$')
_SECTOR = re.compile(r'reactor\.(?:cap|sector_plug)_([1-6])\.')
_BOLT = re.compile(r'reactor\.cap_([1-6])\.plug_bolt_([1-6])_(shaft|socket_head|cage_post_[123])')
_PARTS = ('shaft','socket_head','cage_post_1','cage_post_2','cage_post_3')


def support_sector(name):
    match = _SUPPORT.fullmatch(name)
    return int(match[1]) if match else None


def category(name):
    if support_sector(name):
        return None
    match = _SECTOR.match(name)
    return int(match[1]) if match else None


def labels(name):
    """Retain the legacy site mesh IDs independently of Blender creation order."""
    sector = category(name) or support_sector(name)
    if not sector:
        raise ValueError(name)
    obj = name + '.002'
    mesh = obj if sector == 1 and name.startswith('reactor.cap_') else name+'.001'
    bolt = _BOLT.fullmatch(name)
    if bolt:
        index = 1478 + 30*(sector-1) + 5*(int(bolt[2])-1) + _PARTS.index(bolt[3])
        mesh = f'Cylinder.{index}'
    elif name.endswith('.support_frame_5'):
        mesh = f'Cylinder.{1657+sector}'
    return obj, mesh
