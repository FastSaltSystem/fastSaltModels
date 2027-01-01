"""Shared in-vessel equipment, penetrations and module connections."""
import bpy, math
from types import SimpleNamespace
from mathutils import Vector
from textual_graphics.installation_piping import fillet_path, shell_mesh
from textual_graphics.installation_bundles import jacket, fixed_frames
from textual_graphics.reactor_checks import closed_mesh


def build_equipment(b,site,mods,*,bottom,maintenance_ports,pid=None):
    O=bpy.data.objects
    if bottom:import absorber_bottom_feed as feed
    if maintenance_ports:import absorber_maintenance as service
    for name, color in [('reservoir','#139B92'),('edge','#0A5E63'),('rim','#92B7BB'),
                        ('gas','#2086DD'),('salt','#EF862C'),('jacket','#7999B2'),
                        ('light','#E0E8EB'),('plug','#EAB354')]:
        b.material(name,color,metallic=.23,roughness=.34)
    b.materials['absorber_jacket']=b.materials['jacket']
    def ring(name,parent,x,y,z0,z1,ri,ro,mat):
        obj=b.annulus(name,parent,ri,ro,z0,z1,mat,steps=64)
        obj.location=(x,y,0)
        return obj

    def lathe(parent):
        # Rounded shoulder and shallow ends inside the 680 x 890 mm visual envelope.
        profile=[(.065,0),(.257,.008),(.301,.016),(.322,.025),(.334,.04),(.34,.060),
                 (.34,.830),(.334,.85),(.322,.865),(.301,.874),(.257,.882),(.065,.89)]
        if maintenance_ports:
            # Central socket recess for the separate maintenance line.
            bore=service.RADIUS-.002
            profile=[(bore,.032),(bore,0)]+profile
        n=80
        pts=[(r*math.cos(math.tau*i/n),r*math.sin(math.tau*i/n),z) for r,z in profile for i in range(n)]
        faces=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)
               for k in range(len(profile)-1) for i in range(n)]
        faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
        body=b.mesh('body',parent,pts,faces,'reservoir')
        for p in body.data.polygons:p.use_smooth=len(p.vertices)==4
        closed_mesh(body)
        for j,z in enumerate((.072,.801)):
            ring('band_'+str(j),parent,0,0,z,z+.017,.337,.341,'rim')
        for side in (-1,1):
            b.box('hanger_'+str(side),parent,(.06,.072,.098),(side*.18,0,.919),'rim',.005)
            b.box('shoe_'+str(side),parent,(.10,.103,.012),(side*.18,0,.974),'edge',.003)
        return body

    def resize(obj,x,y,rad,scale):
        # Preserve the original six-bolt stepped plug and shrink only the two oversize bores.
        if obj.data.users>1:obj.data=obj.data.copy()
        count=0
        for v in obj.data.vertices:
            if abs(math.hypot(v.co.x-x,v.co.y-y)-rad)<.00002:
                v.co.x=x+scale*(v.co.x-x)
                v.co.y=y+scale*(v.co.y-y)
                count+=1
        assert count>=32,(obj.name,count)
        obj.data.update()
        closed_mesh(obj)

    def pipe(parent,name,controls,service,bend=.05):
        path=fillet_path(controls,bend)[0]
        rad=.025 if service=='salt' else .0125
        ob=shell_mesh(b,name,parent,path,rad,rad-.002,service)
        ob['service']=service
        ob['centreline']=[list(p) for p in path]
        ob['outside_diameter']=2*rad
        ob['termination']=list(path[-1])
        ob['connection_point']=list(path[0])
        closed_mesh(ob)
        return ob,path

    def assembly(name,category,tr):
        root=b.assembly(name,category)
        root.matrix_world=tr
        return root

    def color(obj,name):
        for m in obj.material_slots:
            m.link='OBJECT'
            m.material=b.materials[name]

    lines=[];strips=[];inlets=[]
    equipment=[];new_parts=[]
    if maintenance_ports:
        site['draft_scope']='Rev D reservoir maintenance connections. Illustrative hardware and provisional A/B positions.'
        service.setup(b)
    bodies=[];inside=[];outside=[];pair_detail=[];junctions=[]
    for i in range(1,7):
        root=O[f'reactor.absorber_tubes_{i}']
        tr=root.matrix_world.copy()
        inv=tr.inverted()
        assert abs(tr.translation.z+8.32)<1e-5
        if bottom:
            receiver,strip=feed.prepare(b,O,root,i)
            strips.append(strip)
        plug=O[f'reactor.absorber_plug_{i}']
        body=O[plug.name+'.stepped_body']
        color(body,'plug')
        plug['maintenance_sequence']='Study only. Connections and reservoir supports require review before removing the spider.'
        plug['service']='Four gas passages only'
        if i==1:pair_detail.extend(plug.children)
        ext=assembly(f'gas.station_{i}','Absorber service piping',tr)
        wraps=assembly(f'gas.sleeves_{i}','Gas jackets',tr)
        for j in (1,3):
            y=(j-1.5)*.06
            resize(body,3.53,y,.0255,.013/.0255)
            weld=O[plug.name+f'.tube_{j+1}_seal_weld']
            weld.scale.x=weld.scale.y=.5
        for pair,sign in [('centre',-1),('outer',1)]:
            idx=(i-1)*2+(1 if sign<0 else 2)
            mod=mods[idx-1]
            tank=b.assembly(f'equipment.absorber_reservoir_{idx}','Absorber reservoirs',(3.325,sign*.535,5.32))
            tank.parent=root
            tank['absorber_number']=i
            tank['pair']=pair
            tank['scope']='Internal reservoir envelope, nominal 680 mm OD x 890 mm high'
            bodies.append(lathe(tank))
            if i==1:pair_detail.extend(tank.children)
            # Local chamber positions come from the original visual model.
            for suffix in ('a','b'):
                old=O[root.name+'.'+pair+'_'+suffix]
                x=old['connection_point'][0]
                level=old['floor_run_height']
                bpy.data.objects.remove(old,do_unlink=True)
                prefix=[(x,0,4.70),(x,0,level)]
                if suffix=='b':
                    if bottom:
                        prefix,level=feed.route(pair,x)
                    parts=[(3.37,0,level),(3.45,sign*.068,level),(3.45,sign*.068,5.270),
                           (3.45,sign*.535,5.270),(3.45,sign*.535,5.337)]
                    salt,path=pipe(root,pair+'_salt',prefix+parts,'salt',.048 if bottom else .065)
                    salt['pair']=pair
                    if bottom:
                        salt['scope']='External bottom feed with short return bend under the tank'
                        salt['reservoir']=tank.name
                        salt['receiver']=receiver.name
                        lines.append((salt,tank,receiver))
                        inlet=ring(pair+'_inlet',root,x,0,feed.BASE-.012,feed.BASE,.025,.031,'edge')
                        inlets.append(inlet)
                        if i==1:pair_detail.append(inlet)
                    else:
                        salt['scope']='Ends at existing chamber-top placeholder'
                    inside.append(salt)
                    ring('salt_collar',tank,.125,0,-.023,.023,.025,.041,'edge')
                else:
                    parts=[(3.35,0,level),(3.445,sign*.03,level),(3.53,sign*.03,level),(3.53,sign*.03,6.67)]
                    vent,path=pipe(root,pair+'_chamber_gas',prefix+parts,'gas')
                    vent['pair']=pair
                    inside.append(vent)
            head,path=pipe(root,pair+'_reservoir_gas',[(3.53,sign*.267,6.09),(3.53,sign*.09,6.09),
                                                      (3.53,sign*.09,6.67)],'gas',.041)
            inside.append(head)
            # Both gas services continue through the existing removable plug into the under-cover channel.
            for ob,offset,tag in [(vent,.03,'chamber'),(head,.09,'reservoir')]:
                y=sign*offset
                side=sign*(.15+offset)
                foot=inv @ (mod.matrix_world @ Vector((0,sign*(offset-.06),.12)))
                start=Vector(ob['termination'])
                points=[start,(3.53,y,6.81),(3.92,side,6.85),(5.4,side,7.01),
                        (5.58,side,6.80),(foot.x,foot.y,6.80),foot]
                dest,path=pipe(ext,pair+'_'+tag,points,'gas',.09)
                dest['module']=mod.name
                dest['source']=ob.name
                dest['electrical_resistance_tape']=False
                outside.append(dest)
                junctions.append((ob,dest,mod))
                ring(pair+'_'+tag+'_union',ext,3.53,y,6.68,6.71,.0125,.0205,'rim')
                if i==1:pair_detail.append(dest)
                if tag=='reservoir':
                    # Jacket the gas pair together, leaving the actual disconnects visible.
                    mid=inv @ (mod.matrix_world @ Vector((0,0,.12)))
                    pts=fillet_path([(3.92,.21*sign,6.85),(5.4,.21*sign,7.01),(5.58,.21*sign,6.8),
                                     (mid.x,mid.y,6.8),mid],.09)[0]
                    sleeve,_=jacket(b,pair+'_gas_jacket',wraps,pts,.052,.048,.034)
                    sleeve['scope']='Shared unheated gas insulation, illustrative'
            if i==1:pair_detail.extend([salt,vent,head])
        if maintenance_ports:
            added=service.add(b,root,i,pid,bodies[-2:],plug,body,ring)
            equipment.extend(added)
            for _,_,_,group in added:
                new_parts.extend(group)
                if i==1:pair_detail.extend(group)
        boot=fillet_path([(3.53,0,6.72),(3.53,0,6.81),(3.92,0,6.85)],.065)[0]
        sleeve,_=jacket(b,'plug_cover',wraps,boot,.274,.028,.045,fixed_frames(boot,Vector((0,1,0))))
        sleeve['scope']='Removable gas service cover'
        if i==1:pair_detail.extend([o for o in ext.children if o.name.endswith('_union')])
    bpy.context.view_layer.update()
    assert len(bodies)==12 and len(inside)==36 and len(outside)==24
    assert len([o for o in inside if o['service']=='salt'])==12
    for o in inside:
        if o['service']=='salt':assert max(p[2] for p in o['centreline'])<6.3
    for a,d,m in junctions:
        assert a['service']==d['service']=='gas'
        assert abs(a['outside_diameter']-.025)<1e-6
        assert (a.matrix_world@Vector(a['termination'])-d.matrix_world@Vector(d['connection_point'])).length<1e-5
        end=m.matrix_world.inverted()@(d.matrix_world@Vector(d['termination']))
        assert abs(end.z-.12)<1e-5 and abs(end.y)<.031 and abs(end.x)<1e-5
        plugbody=O['reactor.absorber_plug_'+str(a.parent['absorber_number'])+'.stepped_body']
        origin=Vector(a['termination'])
        assert not plugbody.ray_cast(origin,Vector((0,0,-1)),distance=.5)[0]
    if bottom:feed.verify(lines)
    if maintenance_ports:records=service.validate(equipment)
    return SimpleNamespace(
        lines=lines,
        strips=strips,
        inlets=inlets,
        equipment=equipment,
        new_parts=new_parts,
        bodies=bodies,
        inside=inside,
        outside=outside,
        pair_detail=pair_detail,
        junctions=junctions,
        color=color,
        records=records if maintenance_ports else None)
