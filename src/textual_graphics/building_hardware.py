"""Shared palette, cooling stack and circular crane for building views."""
import math
from .air_insulation import materials as air_materials, tag as insulation_tag


def xy(radius,angle):
    angle=math.radians(angle)
    return radius*math.cos(angle),radius*math.sin(angle)


def palette(b):
    for name,color,metal,rough in [
        ('concrete','#BBB9B1',0,.8),('cut_concrete','#D4D1C6',0,.8),
        ('floor','#D6D8D4',0,.65),('dark','#354755',.35,.42),
        ('rail','#768895',.5,.28),('vessel','#436E8C',.28,.32),
        ('vessel_light','#7394AC',.35,.3),('equipment','#A5AFB8',.25,.35),
        ('panel','#BDC5C9',.2,.4),('fuel','#B47630',.15,.4),
        ('fuel_light','#D8A457',.2,.4),('coolant','#71876A',.15,.4),
        ('absorber_module','#517F85',.2,.4),('steam','#ADB4E4',.2,.4),('water','#4D8CBC',.2,.4),
        ('sector','#8E6440',.15,.5),('hot','#AA862B',.2,.4),
        ('cold','#3E7468',.25,.4),('air','#789DB3',.25,.4),('exhaust_air','#BD7954',.18,.4),('fresh_air','#56B6C4',.15,.4),
        ('crane','#D4A143',.25,.35),('black','#252B31',.15,.55),
        ('backdrop','#FAFAF7',0,.7),
    ]:
        b.material(name,color,metallic=metal,roughness=rough,concrete=name=='concrete')


def stacks(b, layout):
    air_materials(b)
    spec=layout.AIR['insulation']
    for index,angle in enumerate(layout.STACKS['angles'],1):
        p=layout.STACKS; root=b.assembly(f'building.stack_{index}','Stacks',(*xy(p['radius'],angle),p['base_z']))
        tube_radius=p['tube_diameter']/2; base=p['base_height']
        b.box('base',root,(p['tube_diameter']+.89,p['tube_diameter']+.89,base),(0,0,base/2),'concrete',.06)
        b.cylinder('tube',root,tube_radius,p['height'],(0,0,base+p['height']/2),'exhaust_air',vertices=64)
        b.annulus('open_rim',root,tube_radius-.055,tube_radius+.06,
                  base+p['height']-.12,base+p['height']+.05,'rail',steps=64)
        # A dark inset reads as an open stack mouth without an internal model.
        b.cylinder('mouth',root,tube_radius-.065,.02,(0,0,base+p['height']+.015),'dark',vertices=64,bevel=0)
        for layer,ri,ro,mat in [('insulation',tube_radius,tube_radius+spec['thickness'],'air_insulation'),
                ('cladding',tube_radius+spec['thickness'],tube_radius+spec['thickness']+spec['cladding'],'air_cladding')]:
            insulation_tag(b.annulus(layer,root,ri,ro,base,base+p['height'],mat,steps=96),spec,layer)
        for z in range(3,p['height'],4): b.ring(f'band{z}',root,tube_radius+spec['thickness']+spec['cladding']+.008,base+z,.012,'rail')


def crane(b, layout):
    p=layout.CRANE; root=b.assembly('building.circular_crane','Crane')
    radius=layout.BUILDING['diameter']/2-1.3; height=p['runway_height']; y=p['bridge_y']
    b.annulus('runway',root,radius-.16,radius+.16,height-.3,height+.1,'crane',steps=160)
    b.ring('rail',root,radius,height+.17,.06,'rail')
    span=2*math.sqrt(radius**2-y**2)
    for offset in (-.5,.5):
        b.box(f'bridge_web{offset}',root,(span,.22,.78),(0,y+offset,height+.55),'crane',.025)
        for z in (height+.16,height+.94):
            b.box(f'bridge_flange{offset}.{z}',root,(span,.56,.09),(0,y+offset,z),'crane',.02)
    for end in (-1,1): b.box(f'end_truck{end}',root,(1.3,2.1,.45),(end*span/2,y,height+.4),'crane',.06)
    x=p['trolley_x']
    b.box('trolley',root,(1.8,1.8,p['trolley_height']),(x,y,height+p['trolley_centre_offset']),'dark',.09)
    b.cylinder('hoist_motor',root,.32,1.15,(x+.2,y,height+1.8),'crane')
    lift=p['displayed_hook_raise']
    for offset in (-.17,.17): b.beam(f'cable{offset}',root,(x+offset,y,height+1),(x+offset,y,height-3.5+lift),.018,'dark')
    b.box('hook_block',root,(.65,.35,.5),(x,y,height-3.65+lift),'crane',.06)
    points=[(x+.25*math.cos(t),y,height-4.18+lift+.25*math.sin(t)) for t in [math.radians(a) for a in range(-210,41,8)]]
    b.tube('hook',root,points,.065,'dark')
