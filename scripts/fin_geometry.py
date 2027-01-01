"""Common fin geometry for the clearance study and the vessel-cooling model."""
import math
from math import pi, sin, cos, sqrt
import bpy, bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

Z=V((0,0,1))
def axis(a):
    return V((cos(a),sin(a),0))
def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons])
def span(pts):
    return min(pts),max(pts)
def angular_distance(a,b):
    return abs((a-b+pi)%(2*pi)-pi)


def material(name,color,metallic=.35):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if bpy.app.version<(5,0,0):m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Metallic'].default_value=metallic
    p.inputs['Roughness'].default_value=.38
    return m

def clip(intervals,lo,hi):
    result=[]
    for a,b in intervals:
        for c,d in [(a,min(lo,b)),(max(a,hi),b)]:
            if d-c>.09:result.append((c,d))
    return result


def fin_bank(building,wall,mounts,amber,fins,stats,tanks=(),obstacles=None,double=True,behind=True):
    objs=building.objects
    obstacles=obstacles or {}
    coords=[wall.matrix_world@v.co for v in wall.data.vertices]
    lower=max(p.xy.length for p in coords if p.z<-8.3)
    upper=max(p.xy.length for p in coords)
    pipes=[]
    for name in ('cold_inlet','hot_outlet'):
        for i in range(1,4):
            ob=objs[f'reactor.{name}_{i}.pipe']
            vs=[ob.matrix_world@v.co for v in ob.data.vertices]
            c=sum(vs,V())/len(vs)
            z0,z1=span([p.z for p in vs])
            pipes.append((math.atan2(c.y,c.x),(z1+z0)/2,(z1-z0)/2,name))
    shell=bvh(wall)
    depth=.050
    thick=.005
    base_pitch=.100
    def make_bank(name,radius,low,high,kind):
        # Round the repeat count to a multiple of three for the three nozzle pairs.
        count=3*round(2*pi*radius/base_pitch/3)
        # Preserve all original positions and add one at each midpoint.
        if double:count*=2
        pieces=[]
        for i in range(count):
            a=2*pi*(i+(0. if double else .5))/count
            d=axis(a)
            t=Z.cross(d)
            intervals=[(low,high)]
            if kind=='cold_inlet' and behind:
                for angle,half,z0,z1 in mounts:
                    if angular_distance(a,angle)<half+.016/radius:
                        intervals=clip(intervals,z0-.020,z1+.020)
            elif kind=='cold_inlet':
                for angle,half,top in tanks:
                    if angular_distance(a,angle)<half+.016/radius:
                        intervals=clip(intervals,-10,top+.03)
            for angle,z,r,k in pipes:
                if k!=kind or angular_distance(angle,a)>pi/2:continue
                lateral=(radius-.003)*sin(angular_distance(a,angle))
                if lateral<r+.04:
                    dz=sqrt((r+.04)**2-lateral**2)
                    intervals=clip(intervals,z-dz,z+dz)
            for lo,hi in intervals:
                # Seat both fin roots on the actual polygonal wall, including facets
                # that straddle a shell edge. Check attachment at three heights.
                pts=[]
                for sign in [-1,1]:
                    p=d*(radius+.08)+t*(sign*thick/2)
                    hits=[]
                    for z in (lo+.001,(lo+hi)/2,hi-.001):
                        hit=shell.ray_cast(p+z*Z,-d,.09)[0]
                        assert hit is not None,(name,i,z)
                        hits.append(hit-z*Z)
                    assert (hits[0]-hits[2]).length<.0001
                    pts.append(hits[1])
                pieces.append((i,lo,hi,pts,d))
        def geometry(parts,pad=0.):
            verts,faces=[],[]
            for i,lo,hi,(a,b),d in parts:
                a,b=a-Z.cross(d)*pad,b+Z.cross(d)*pad
                section=[a-d*pad,a+d*(depth+pad),b+d*(depth+pad),b-d*pad]
                j=len(verts)
                verts.extend(p+Z*z for z in (lo-pad,hi+pad) for p in section)
                faces.extend(tuple(j+k for k in face) for face in
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            return verts,faces
        def clashes(parts,pad):
            vv,ff=geometry(parts,pad)
            tr=BVHTree.FromPolygons(vv,ff)
            return {n:sorted(set(x//6 for x,y in pairs)) for n,obs in obstacles.items() if (pairs:=tr.overlap(obs))}
        # Omit any entire segment that encroaches on a service crossing.
        hits=clashes(pieces,.004)
        skipped={i for indices in hits.values() for i in indices}
        keep=[p for j,p in enumerate(pieces) if j not in skipped]
        assert keep and not clashes(keep,0.)
        if tanks and behind and name=='lower':
            # Confirm each back has a full array, including the spaces between pad rows.
            checks={}
            for j,(angle,half,top) in enumerate(tanks,1):
                tag=f'TK-FM-{j:02d}'
                back=bvh(objs[tag+'.back'])
                gaps=[]
                for i,lo,hi,pts,d in keep:
                    # Only count fins fully inside the tank shadow. At double density
                    # some centerlines coincide exactly with a tank edge.
                    if not lo<-6.3<hi or angular_distance(math.atan2(d.y,d.x),angle)>=half-thick/(2*radius):continue
                    tip=(pts[0]+pts[1])/2+d*depth-Z*6.3
                    p,normal,index,gap=back.ray_cast(tip,d,.20)
                    assert p is not None and .089<gap<.092,(tag,i,gap)
                    gaps.append(gap)
                assert abs(len(gaps)-half*count/pi)<1,(tag,len(gaps))
                checks[tag]=dict(midheight_fins=len(gaps),gap_mm=[round(f(gaps)*1000,2) for f in (min,max)])
            stats['tank_passages']=checks
            assert not skipped,hits
        mesh=bpy.data.meshes.new(name)
        vertices,faces=geometry(keep)
        mesh.from_pydata(vertices,[],faces)
        mesh.materials.append(amber)
        mesh.update()
        assert not mesh.validate()
        bm=bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold for e in bm.edges)
        length=sum(p[2]-p[1] for p in keep)
        assert abs(bm.calc_volume()-length*depth*thick)<.0001
        bm.free()
        ob=bpy.data.objects.new('reactor.vessel.fins.'+name,mesh)
        building.collection.objects.link(ob)
        ob['projection_m']=depth
        ob['thickness_m']=thick
        ob['pitch_m']=2*pi*radius/count
        ob['length_m']=length
        ob['segments']=len(keep)
        fins.append(ob)
        stats[name]=dict(radius_m=radius,nominal_count=count,stations=len(set(x[0] for x in keep)),
            segments=len(keep),pitch_mm=round(2000*pi*radius/count,2),length_m=round(length,3),
            side_area_m2=round(2*depth*length,3),skipped_segments=len(skipped),
            excluded_near=list(hits),remaining_mesh_contacts=[])
    make_bank('lower',lower,-8.30,-3.71,'cold_inlet')
    make_bank('upper',upper,-3.67,-2.14,'hot_outlet')
