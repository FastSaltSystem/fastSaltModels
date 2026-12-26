"""Revision D visual interface. Run via build_plenum_reservoirs.py -- --maintenance-ports."""
import hashlib
import math
from pathlib import Path
import tomllib

import bpy
from mathutils import Vector
from textual_graphics.reactor_checks import closed_mesh
from textual_graphics.reactor_tubing import cut_passage
from textual_graphics.installation_piping import fillet_path, shell_mesh

# Visual placeholders in station coordinates. The P&ID has no diameter or hardware selection.
RADIUS = .0125
X = 3.61
Y = .055
END = 6.507


def tags():
    path = Path.cwd().parent/'fastSalt/design/pids/absorber-system/absorber-system.toml'
    document = tomllib.loads(path.read_text())
    line = document['lines']['maintenance']
    assert line['from']=='RS.maintenance_bottom' and line['to']=='MP.salt'
    assert line['crosses_spider'] and line['flow']=='bidirectional'
    assert document['maintenance_valve']['normal_state']=='closed'
    assert document['assemblies']==list(range(701,707)) and document['chambers']==['A','B']
    return document,hashlib.sha256(path.read_bytes()).hexdigest()


def setup(b):
    for key,tint in [('service','#A63D88'),('body_red','#BD332D'),('trim','#C7D5DD'),
                     ('seat','#344C60'),('gold','#EDAC3D')]:
        b.material(key,tint,metallic=.32,roughness=.32)


def solid(b,name,parent,rad,height,xyz,mat,steps=48):
    # Local-axis primitive avoids changing the selection in the full installation.
    v=[(rad*math.cos(math.tau*k/steps),rad*math.sin(math.tau*k/steps),z)
       for z in (-height/2,height/2) for k in range(steps)]
    f=[(k,(k+1)%steps,(k+1)%steps+steps,k+steps) for k in range(steps)]
    f.extend([tuple(range(steps)),tuple(range(steps,steps*2))])
    ob=b.mesh(name,parent,v,f,mat,xyz)
    for face in ob.data.polygons:
        face.use_smooth=steps>12 and len(face.vertices)==4
    return ob


def add(b,root,i,doc,reservoirs,plug,body,ring):
    parent=b.assembly(f'maintenance.station_{i}','Absorber maintenance')
    parent.parent=root
    parent['absorber_number']=i
    parent['scope']='Rev D visual only. A/B positions provisional. Valve, port and tube sizes illustrative.'
    plug['service']='Four gas passages and two independent salt maintenance passages'
    result=[]
    for reservoir in reservoirs:
        pair=reservoir.parent['pair']
        sign,letter={'centre':(-1,'A'),'outer':(1,'B')}[pair]
        circuit=str(doc['assemblies'][i-1])+letter
        valve=doc['maintenance_valve']['tag'].format(circuit=circuit)
        port='MP-'+circuit
        tag=doc['maintenance_valve']['line'].format(circuit=circuit)
        y=sign*Y
        # The same stepped plug remains in place. Model actual passages through it.
        cutter=solid(b,tag+'_cut',plug,RADIUS+.0015,.27,(X,y,6.25),None,32)
        cut_passage(b,body,cutter)
        x,cy,base=reservoir.parent.location
        reservoir.parent['pid_tag']='RS-'+circuit
        # Leave the separate 50 mm transfer socket clear.
        level=base-.059
        skirt=cy+sign*.092
        controls=[(x,cy,base),(x,cy,level),(x,skirt,level),(X,skirt,level),(X,y,level),(X,y,END)]
        path=fillet_path(controls,.039)[0]
        line=shell_mesh(b,tag,parent,path,RADIUS,RADIUS-.002,'service')
        line['outside_diameter']=2*RADIUS
        line['centreline']=[list(p) for p in path]
        line['reservoir']=reservoir.parent.name
        line['reservoir_body']=reservoir.name
        line['source_tag']=reservoir.parent['pid_tag']+'.maintenance_bottom'
        line['connection_point']=list(path[0])
        line['termination']=list(path[-1])
        line['service']='Individual salt fill and drain'
        line['plug']=plug.name
        line['external_valve']=valve
        line['port']=port
        socket=ring(tag+'_socket',parent,x,cy,base-.019,base,RADIUS,.019,'seat')
        socket['reservoir_body']=reservoir.name
        gland=ring(tag+'_rim',parent,X,y,6.315,6.323,RADIUS,.018,'trim')
        # A compact valve symbol with a square drive and a capped coupling above it.
        pieces=[line,socket,gland]
        def part(name,r,a,z,material,n=48):
            item=solid(b,name,parent,r,z-a,(X,y,(a+z)/2),material,n)
            pieces.append(item)
            return item
        part(valve+'_union',.020,END,6.525,'trim',6)
        part(valve+'_neck',.015,6.525,6.536,'seat')
        housing=part(valve,.028,6.536,6.581,'body_red',8)
        housing['normal_state']='Closed (P&ID drawing assumption)'
        housing['line']=tag
        for nm,r,x0,x1,material,n in [('boss',.014,.025,.038,'body_red',32),
                                        ('stem',.009,.038,.047,'trim',32),
                                        ('drive',.013,.047,.062,'seat',4)]:
            drive=solid(b,valve+'_'+nm,parent,r,x1-x0,(X+(x0+x1)/2,y,6.5585),material,n)
            drive.rotation_euler.y=math.pi/2
            pieces.append(drive)
        part(valve+'_outlet',.016,6.581,6.591,'trim')
        coupling=part(port,.023,6.591,6.607,'seat',6)
        coupling['service']='Capped individual connection for major maintenance'
        coupling['valve']=valve
        part(port+'_rim',.022,6.607,6.613,'trim')
        part(port+'_cap',.026,6.613,6.634,'gold',12)
        part(port+'_cap_drive',.013,6.634,6.641,'gold',6)
        for o in pieces:
            o['circuit']=circuit
            o['pair']=pair
            o['pid_tag']=o.name.split('.')[-1].split('_')[0]
            o['tag_position']='Provisional A inner / B outer'
            closed_mesh(o)
        result.append((line,housing,coupling,pieces))
    return result


def validate(equipment):
    assert len(equipment)==12
    assert len({o['pid_tag'] for line,v,p,_ in equipment for o in (line,v,p)})==36
    assert len({line['reservoir'] for line,_,_,_ in equipment})==12
    records=[]
    for line,valve,port,_ in equipment:
        reservoir=bpy.data.objects[line['reservoir_body']]
        start=reservoir.matrix_world.inverted() @ (line.matrix_world @ Vector(line['connection_point']))
        assert start.length<1e-5
        assert not reservoir.ray_cast(start-Vector((0,0,.01)),Vector((0,0,1)),distance=.03)[0]
        assert reservoir.parent['pid_tag']=='RS-'+line['circuit']
        body=bpy.data.objects[line['plug']+'.stepped_body']
        tip=Vector(line['termination'])
        for delta in ((0,0,0),(RADIUS,0,0),(-RADIUS,0,0),(0,RADIUS,0),(0,-RADIUS,0)):
            assert not body.ray_cast(tip+Vector(delta),Vector((0,0,-1)),distance=.5)[0]
        assert tip.z>6.45 and valve.location.z>tip.z and port.location.z>valve.location.z
        assert line['external_valve']==port['valve']==valve['pid_tag']
        assert line['port']==port['pid_tag'] and line['pid_tag']==valve['line']
        records.append(dict(line=line['pid_tag'],valve=valve['pid_tag'],port=port['pid_tag'],
                            plug=line['plug'],reservoir=line['reservoir'],source=line['source_tag'],provisional_pair=line['pair']))
    return records
