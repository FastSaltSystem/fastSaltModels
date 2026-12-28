"""Geometry for the 364-row generator annex. All dimensions in metres."""
import bpy

ROWS = 364
LENGTH = (ROWS+1)*.0492
EXTEND = LENGTH-13.4808
WEST = -36-EXTEND
DECK = 2.10
PUMP_RISE = 1.10
LEG = 7.0
SHORTEN = 8.085-LEG
TOP_SHIFT = DECK-SHORTEN
HEIGHT = 10.3864-SHORTEN
STACK = 45.
EAST = -20.7192
PIT = DECK-.40-2.30

def widen(o):
    """Stretch a centered box only at its turbine end, preserving the east face."""
    o.location.x-=EXTEND/2
    for p in o.data.vertices:
        p.co.x+=EXTEND/2 if p.co.x>0 else -EXTEND/2
    o.data.update()

def adapt_site(scene):
    for group in bpy.data.collections:
        for o in group.objects:
            name=o.name
            if group.name.startswith('Turbine hall |') or name.startswith(('site.turbine.', 'site.control_annex.')):
                o.location.x-=EXTEND
            elif name.startswith(('Gallery wall','Gallery roof','Roof seam','Runway','Gallery slab')) or (
                    group.name.startswith('West gallery') and name.startswith('Section')):
                widen(o)
            elif name.startswith(('Gallery column','Panel reveal')):
                # Keep the last two columns out of the pump row.
                o.location.x-=EXTEND*(-18.18854-o.location.x)/(35.6-18.18854)
            elif name.startswith(('Travel bridge','Trolley','Hoist','Line')) and group.name.startswith('Gallery | roof'):
                o.location.x-=EXTEND/2
            elif name in ('CONTROL','TURBINE HALL','TURBINE SIDE'):
                o.location.x-=EXTEND
            elif name=='STEAM GENERATORS':
                o.location.x-=EXTEND/2
            elif name.startswith('Aisle marks'):
                o.location.x=EAST+(o.location.x-EAST)*LENGTH/13.4808
                o.location.z+=DECK
    for letter in 'ABC':
        group=next(c for c in scene.collection.children if c.name.startswith('Pair '+letter+' |'))
        for o in group.objects:
            name=o.name
            if name.startswith('P-'+letter):
                if 'support.foot' in name:continue
                if 'support.column' in name:
                    o.data=o.data.copy()
                    for v in o.data.vertices:
                        if v.co.z > -9.1+1.68:v.co.z+=PUMP_RISE
                    o.data.update()
                else:o.location.z+=PUMP_RISE
            elif 'floor stripe' in name:
                o.location.x=EAST-LENGTH/2
                o.scale.x=LENGTH/19.5
                o.location.z+=DECK
            elif name[:2] in (letter+'1',letter+'2'):
                if 'crown indication' in name:
                    x=o.data.splines[0].points[0].co.x
                    o.location.x=(x-EAST)*EXTEND/13.4808
                    o.location.z+=TOP_SHIFT
                    continue
                if 'paired return indication' in name:continue
                if any(s in name for s in ('Heated zone','Lower runs','Edge trim','Upper bends')):
                    widen(o)
                elif 'Face rib' in name:
                    if o.location.x < -27:o.location.x-=EXTEND
                else:
                    o.location.x=EAST+(o.location.x-EAST)*LENGTH/13.4808
                z=o.location.z+9.1
                if 'Heated zone' in name or 'Edge rail' in name:
                    o.scale.z*=LEG/8.085
                o.location.z+=DECK-SHORTEN*min(1.,max(0.,(z-1.422)/8.085))
                if 'Heated zone' in name:
                    o['salt_rows']=ROWS
                    o['groups_across']=3
                    o['open_air_passages']=ROWS*6
    bpy.context.view_layer.update()
