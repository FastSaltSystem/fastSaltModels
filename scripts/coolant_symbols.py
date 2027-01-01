"""Shared coolant transfer route and spatial P&ID reservations."""
import bpy
from mathutils import Vector
from textual_graphics.installation_utilities import polar
from textual_graphics.installation_piping import fillet_path


def transfer_path(tap, inlet, floor):
    z = floor + .40
    return [tap, (tap.x,tap.y,z), polar(16.4,45,z), polar(21.4,45,z),
            (17.6,13.1,z), (20.5,13.1,z), inlet]


def bind(data,group,tag,objects,representation='modeled',note=''):
    record=data['model'][group][tag]
    for name in objects:
        ob=bpy.data.objects[name];ob['pid_tag']=tag;ob['pid_group']=group;ob['pid_status']=record.get('status','concept interface')
        ob['pid_representation']=representation
        if 'from' in record:ob['pid_from']=record['from'];ob['pid_to']=record['to']
        if 'line' in record:ob['pid_line']=record['line']
        if 'on' in record:ob['pid_on']=record['on']
    data['coverage'].append(dict(group=group,tag=tag,objects=objects,status=record.get('status','concept interface'),representation=representation,note=note))

def route(b,data,tag,controls,od,insulation=.025,group='lines',rounded=True):
    root=bpy.data.objects['coolant.pid.routes'];pts,radii=fillet_path(controls,.16) if rounded else ([Vector(q) for q in controls],[])
    ob=b.tube(tag,root,pts,od/2+insulation,'pid_gas');ob['coolant_only_gas']=tag.startswith('G-') or tag=='H-401';ob['nominal_visual_od_m']=od;ob['visual_insulation_m']=insulation
    ob['engineering_dimensions']='Unresolved; displayed dimensions are spatial reservations'
    bind(data,group,tag,[ob.name],'spatial_reservation','Unresolved dimensions retained in P&ID')
    data['routes'][tag]=dict(name=ob.name,points=[list(q) for q in pts],radius=od/2+insulation,controls=[list(q) for q in controls])
    return ob

def locate(route,fraction):
    pts=[Vector(q) for q in route['points']];lengths=[(c-a).length for a,c in zip(pts,pts[1:])];at=sum(lengths)*fraction
    for a,c,length in zip(pts,pts[1:],lengths):
        if at<=length:return a.lerp(c,at/length),(c-a).normalized()
        at-=length
    return pts[-1],(pts[-1]-pts[-2]).normalized()

def collar(b,name,root,position,tangent,inner,outer,width,mat):
    ob=b.annulus(name,root,inner,outer,-width/2,width/2,mat,steps=32)
    ob.location=position;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=Vector((0,0,1)).rotation_difference(tangent)
    return ob

def symbols(b,data,F,relief_scope):
    root=b.assembly('coolant.pid.symbols','Coolant PID reservations');allmodel=data['model']
    for tag,record in allmodel['valves'].items():
        line=record['line'];q,t=locate(data['routes'][line],.28 if line.startswith('G-10') else .70 if line=='G-402' else .50)
        if tag in data.get('nitrogen_valve_positions',{}):q=Vector(data['nitrogen_valve_positions'][tag]);t=Vector((0,0,-1))
        radius=data['routes'][line]['radius'];normal=Vector((0,0,1)) if abs(t.z)<.8 else Vector((1,0,0))
        mat='pid_proposed' if record['status']=='proposed' else 'pid_gas';base=collar(b,tag,root,q,t,radius+.003,radius+.055,.12,mat)
        b.beam(tag+'.stem',root,q+normal*(radius+.03),q+normal*(radius+.25),.025,mat)
        b.box(tag+'.actuator_reservation',root,(.25,.20,.16),q+normal*(radius+.30),mat,.02)
        bind(data,'valves',tag,[base.name],'spatial_reservation','Generic valve location; type, actuator, bore and fail position unresolved')
    for tag,record in allmodel['relief_devices'].items():
        q,t=locate(data['routes'][record['line']],.65);r=data['routes'][record['line']]['radius'];ob=collar(b,tag,root,q,t,r,r+.055,.10,'pid_unresolved')
        bind(data,'relief_devices',tag,[ob.name],'spatial_reservation',relief_scope)
    for tag,record in allmodel['instruments'].items():
        on=record['on'];normal=Vector((0,0,1));rad=0
        if on in data['routes']:
            route=data['routes'][on]
            if tag.endswith('S') and on.startswith('L-20'):route=data['cold_suction'][on]
            fraction=.26 if tag.startswith('TT') else .40 if tag.startswith('FT') else .74
            q,t=locate(route,fraction);rad=route['radius'];normal=Vector((0,0,1)) if abs(t.z)<.8 else Vector((1,0,0))
        elif on.startswith('AC-'):
            q=Vector(data['gas_ports'][on]['top']);q.z-=.25 if tag.startswith('PT') else .75;normal=Vector((1,0,0));rad=.30
        elif on=='TK-401':
            q=Vector((18.5,18.5,F+(.9+16 if tag.startswith('PT') else 13 if tag.startswith('LT') else 7)));normal=Vector((1,0,0));rad=4.451
        else:raise ValueError((tag,'unknown physical association',on))
        mat='pid_proposed' if record['status']=='proposed' else 'pid_gas';base=q+normal*(rad+.04);head=base+normal*.23
        b.beam(tag+'.mount_reservation',root,base,head,.018,mat)
        ob=b.box(tag,root,(.19,.16,.19),head,mat,.025)
        bind(data,'instruments',tag,[ob.name],'measurement_location','Technology unresolved; no specific sensor, impulse piping or wiring implied')
