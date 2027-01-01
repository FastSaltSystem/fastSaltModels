"""Heated supply and return pairs between distributor and tanks."""
from types import SimpleNamespace
import bpy, bmesh, math
from mathutils import Vector as V, Matrix, Quaternion
import wistr_site as site
from textual_graphics.installation_piping import fillet_path,shell_mesh
from textual_graphics.installation_bundles import frames
from fuel_gas import pts, ctr, rvec, Z, finish


def build_pairs(building,study):
    main=building
    radial=rvec
    new=[]
    pipes=[]
    groups={}
    colors={k:finish('Fuel pairs | '+k,c) for k,c in dict(
        FA=(1,.20,.008),FR=(.012,.21,.80),trace=(.98,.57,.045),
        jacket=(.43,.57,.67),band=(.09,.19,.25),lagging=(.87,.67,.37),
        trim=(.21,.32,.36)).items()}
    def put(n,d,key,u):
        if u not in groups:
            groups[u]=bpy.data.collections.new('Fuel pair | '+u)
            building.collection.children.link(groups[u])
        d.materials.append(colors[key])
        o=bpy.data.objects.new(n,d)
        groups[u].objects.link(o)
        o['branch']=u
        o['layer']=key
        new.append(o)
        return o

    class Adapter:
        def mesh(self,n,root,verts,faces,key):
            d=bpy.data.meshes.new(n)
            d.from_pydata(verts,[],faces)
            d.update()
            return put(n,d,key,root)
    adapter=Adapter()
    def piece(n,key,at,axis,dims,u):
        bm=bmesh.new()
        if len(dims)==2:
            r,h=dims
            bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r,radius2=r,depth=h)
            bm.transform(axis.to_track_quat('Z','Y').to_matrix().to_4x4())
        else:
            bmesh.ops.create_cube(bm,size=1.)
            for v in bm.verts:
                x,y,z=v.co
                v.co=axis*(x*dims[0])+Z.cross(axis)*(y*dims[1])+Z*(z*dims[2])
        bm.transform(Matrix.Translation(at))
        d=bpy.data.meshes.new(n)
        bm.to_mesh(d)
        bm.free()
        return put(n,d,key,u)

    def line(n,key,controls,u,r,bend=0):
        # Round the corners of the display centreline, keeping terminal points exact.
        path=fillet_path(controls,bend)[0] if bend else controls
        sides=14
        vs,fs=[],[]
        normal=None
        for i,p in enumerate(path):
            axis=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
            if normal is None:
                normal=axis.orthogonal().normalized()
            normal=(normal-axis*axis.dot(normal)).normalized()
            v=axis.cross(normal)
            for k in range(sides):
                a=math.tau*k/sides
                vs.append(p+r*(math.cos(a)*normal+math.sin(a)*v))
                if i:
                    j=(i-1)*sides+k
                    h=(i-1)*sides+(k+1)%sides
                    fs.append((j,h,h+sides,j+sides))
        d=bpy.data.meshes.new(n)
        d.from_pydata(vs,[],fs)
        for p in d.polygons:
            p.use_smooth=True
        d.update()
        o=put(n,d,key,u)
        o['start_xyz']=list(path[0])
        o['end_xyz']=list(path[-1])
        o['length_m']=sum((a-b).length for a,b in zip(path,path[1:]))
        pipes.append(o)
        return o
    def at(r,angle,z):
        return r*rvec(angle)+z*Z
    def arc(r,a,b,z):
        count=math.ceil(abs(b-a)/2)
        return [at(r,a+(b-a)*i/count,z) for i in range(count+1)]

    cfg=site.SALT_DISTRIBUTION
    od=site.PROCESS_ANNEX['liquid_pipe_od']
    spacing=cfg['fuel_pair_spacing']
    lag=site.PROCESS_ANNEX['liquid_insulation']
    inner=spacing/2+od/2+.002
    outer=inner+lag+.001
    top=study['top_m']
    def length(path):
        return sum((a-b).length for a,b in zip(path,path[1:]))
    def cover(n,tk,path,core,skin):
        shell_mesh(adapter,n+'.insulation',tk,path,skin-.001,core,'lagging')
        obj=shell_mesh(adapter,n+'.cladding',tk,path,skin,skin-.001,'jacket')
        obj['heat_traced']=True
        return obj

    def swept(n,tk,key,path,up):
        ob=line(n,key,path,tk,od/2)
        ob['heat_traced']=True
        ob['bare_OD_m']=od
        trace=line(n+'.electric_trace','trace',[p+(od/2+.001)*v for p,v in zip(path,up)],tk,.001)
        trace['role']='Illustrative electric heat tracing'
        return ob

    def branch(row):
        tk=row['tank']
        i=row['sector']
        tag=next(d['tag'] for d in study['lengths'] if d['service']=='fuel' and
                 d['tank']==tk and d['pair']=='R1/R2')
        assert building.objects[tag]['pair']=='R1/R2'
        anchor=ctr(building.objects[tag+'.port'])
        a=[87,119,207,239,327,359][i-1]
        r=6.50
        tier=[2,2,1,0,0,1][i-1]
        z=site.PAD_Z+.44+.288*tier
        sign=1 if i in (1,5,6) else -1
        h=-3.63
        x,y,_=cfg['valve_box_centre']
        start=V((x+sign*.42,y-cfg['valve_box_size'][1]/2,z))
        end=at(4.98,a,h)
        if i==1:
            controls=[start,V((start.x,7.35,z)),at(r,a,z),at(r,a,h),end]
        else:
            theta=90-sign*10
            stop=(a if sign<0 else a-360)
            # Space for the bends at the start and end of the circular run.
            mid=arc(r,theta,stop+sign*5,z)
            if sign>0:
                mid=[V((p.x,p.y,p.z+.38*max(0,min(1,(p.x-1.5)/1.6)))) for p in mid]
                z+=.38
            controls=[start,V((start.x,r,start.z)),*mid,at(r,a,z),at(r,a,h),end]
        path,bends=fillet_path(controls,.30)
        key=tk+'.pair'
        assert min(bends)>outer
        cover(key,tk,path,inner,outer)
        # Place one band at each long straight and repeat along the curved runs.
        dist=0
        mark=.45
        for p,q in zip(path,path[1:]):
            delta=(q-p).length
            while mark<dist+delta:
                m=p.lerp(q,(mark-dist)/delta)
                axis=(q-p).normalized()
                if m.xy.length>6.11 and abs(m.z-h)>.20:
                    shell_mesh(adapter,key+'.strap',tk,[m-.017*axis,m+.017*axis],outer+.004,outer-.0002,'band')
                mark+=1.55
            dist+=delta
        piece(key+'.outlet','trim',start,V((0,1,0)),(.133,.095),tk)
        piece(key+'.split','trim',end-rvec(a)*.105,rvec(a),(.245,.406,.275),tk)
        ff=frames(path)
        # At the lid the pair separates toward the last bay and the first transfer tube.
        tangent=Z.cross(rvec(a))
        orient=1 if ff[-1][0].dot(tangent)>0 else -1
        # Rotate the cross-section on the straight vertical run to align the pair with the lid.
        k=next(k for k,(p,q) in enumerate(zip(path,path[1:])) if q.z-p.z>2)
        for j in range(k+1,len(ff)):
            normal=(path[min(j+1,len(path)-1)]-path[j-1]).normalized()
            ff[j]=(orient*tangent,normal.cross(orient*tangent))
        # Interpolate the rotation through the rise for both tubes.
        turn=math.atan2(Z.dot(ff[k][0].cross(orient*tangent)),ff[k][0].dot(orient*tangent))
        lower,upper=path[k:k+2]
        for j in range(1,21):
            side=Quaternion(Z,turn*j/21)@ff[k][0]
            ff.insert(k+j,(side,Z.cross(side)))
            path.insert(k+j,lower.lerp(upper,j/21))
        results=[]
        for service,s in [('FA',orient),('FR',-orient)]:
            n=tk+'.'+service
            member=[p+side*(s*spacing/2) for p,(side,up) in zip(path,ff)]
            obj=swept(n,tk,service,member,[up for side,up in ff])
            pos=member[-1]
            if service=='FA':
                target=row['end_deg']-7 if i%2 else row['end_deg']-11
                final=at(4.57,target,top)
                route=[pos,at(4.83,a+1.28,h),at(4.57,a+3.7,h),at(4.57,target,h),final]
                dst=tk+'C'
                piece(n+'.socket',service,final+Z*.02,Z,(.089,.06),tk)
            else:
                target=math.degrees(math.atan2(anchor.y,anchor.x))%360
                final=V((anchor.x,anchor.y,top+.19))
                sweep=arc(4.10,a-6,target+4,top+.19) if a-target>12 else []
                route=[pos,at(4.83,a-1.28,h),at(4.10,a-3,top+.19),*sweep,
                       at(4.10,target,top+.19),final]
                dst=tag
                piece(n+'.tee',service,final,Z,(.041,.092),tk)
            tail=fillet_path(route,.145)[0]
            tf=frames(tail)
            tip=swept(n+'.branch',tk,service,tail,[up for side,up in tf])
            # Short terminal collars surround the ends of the lagging.
            def trim(q,d):
                for j in range(len(q)-1):
                    l=(q[j+1]-q[j]).length
                    if l>d: return [q[j].lerp(q[j+1],d/l)]+q[j+1:]
                    d-=l
                raise ValueError(n)
            exposed=trim(tail,.181)
            if service=='FR':
                exposed=trim(exposed[::-1],.10)[::-1]
            cover(n,tk,exposed,.027,.078)
            obj['interface']=tip['interface']=dst
            results.append(dict(service=service,target=dst,start=list(member[0]),end=list(final),
                                length_m=length(member)+length(tail)))
        return dict(tank=tk,source=tag,pair_length_m=length(path),members=results,wall_angle=a,z=h)

    routes=[branch(row) for row in study['tanks']]

    return SimpleNamespace(
        at=at,
        lag=lag,
        new=new,
        od=od,
        outer=outer,
        pipes=pipes,
        routes=routes,
        spacing=spacing,
    )
