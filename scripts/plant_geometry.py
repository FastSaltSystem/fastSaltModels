"""Shared Blender collection, mesh and material constructors."""
import math
from math import cos, pi, sin

import bpy
from mathutils import Matrix, Vector
import numpy as np


def group(n):return bpy.data.collections.new(n)

def mat(label,hexcode):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
def geom(c,n,v,f,m):
    mesh=bpy.data.meshes.new(n)
    mesh.from_pydata(v,[],f)
    mesh.materials.append(m)
    o=bpy.data.objects.new(n,mesh)
    c.objects.link(o)
    return o


def smooth(pts,r):
    pts=[Vector(p) for p in pts]
    path=[pts[0]]
    for idx,(a,b,c) in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=u.angle(v)
        if angle<.001:continue
        turn=r
        t=min(turn*math.tan(angle/2),(.93 if idx==0 else .485)*(a-b).length,(.93 if idx==len(pts)-3 else .485)*(b-c).length)
        axis=u.cross(v).normalized()
        centre=b-t*u+axis.cross(u)*t/math.tan(angle/2)
        start=b-t*u-centre
        count=max(5,round(angle*13))
        path.extend(centre+Matrix.Rotation(angle*j/count,3,axis)@start for j in range(count+1))
    path.append(pts[-1])
    return path
def sweep(c,n,path,r,m,N=40,cap=True):
    verts=[];faces=[]
    for i,p in enumerate(path):
        f=(path[i+1]-p).normalized() if i<len(path)-1 else (p-path[i-1]).normalized()
        if i:f=(f+(p-path[i-1]).normalized()).normalized()
        if i==0:x=f.orthogonal().normalized()
        else:x=prev.rotation_difference(f)@x
        y=f.cross(x).normalized();prev=f
        radius=r if not callable(r) else r(i,p)
        verts.extend(p+radius*(x*cos(j*2*pi/N)+y*sin(j*2*pi/N)) for j in range(N))
        if i:
            k=i*N
            faces.extend((k+j-N,k+(j+1)%N-N,k+(j+1)%N,k+j) for j in range(N))
    if cap:faces.extend([tuple(reversed(range(N))),tuple(range(len(verts)-N,len(verts)))])
    o=geom(c,n,verts,faces,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o


def caps(ob):
    # Swept pipes have two end polygons after the side quads.
    mesh = ob.data
    for cap in mesh.polygons[-2:]:
        assert len(cap.vertices) > 4
        xyz = np.array([ob.matrix_basis @ mesh.vertices[i].co for i in cap.vertices], dtype=float)
        yield xyz.mean(axis=0), np.linalg.norm(xyz-xyz.mean(axis=0), axis=1).mean()


def fitted_view(shots, title, key, groups, direction, h=1360, w=2080):
    D = bpy.data
    win = bpy.context.window
    sc = D.scenes.new(title)
    win.scene = sc
    for g in groups:
        sc.collection.children.link(g)
    cam = D.objects.new(key+' camera', D.cameras.new(key))
    sc.collection.objects.link(cam)
    sc.camera = cam
    eye = Vector(direction).normalized()
    if eye.z != 1:
        cam.rotation_euler = (-eye).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.clip_end = 500
    bpy.context.view_layer.update()
    # Include the bounds of collection instances in the framing.
    rot = cam.rotation_euler.to_matrix()
    inverse = rot.transposed()
    corners = []
    for g in groups:
        for o in g.objects:
            if o.instance_collection:
                for part in o.instance_collection.objects:
                    transform = o.matrix_world @ part.matrix_basis
                    corners.extend(inverse @ (transform @ Vector(p)) for p in part.bound_box)
            else:
                corners.extend(inverse @ (o.matrix_world @ Vector(p)) for p in o.bound_box)
    corners = np.array(corners)
    lo, hi = corners.min(0), corners.max(0)
    cam.location = rot @ Vector((hi+lo)/2) + eye*145
    cam.data.ortho_scale = 1.09*max(hi[0]-lo[0], (hi[1]-lo[1])*w/h)
    sc.unit_settings.system = 'METRIC'
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.view_settings.view_transform = 'Standard'
    sc.world = D.worlds.new(key)
    sc.world.color = (.91, .94, .97)
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.studio_light = 'paint.sl'
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.curvature_ridge_factor = 1.25
    sh.curvature_valley_factor = 1.2
    sh.show_specular_highlight = False
    sc.display.render_aa = '8'
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.filepath = '//'+key+'.png'
    sc.render.image_settings.file_format = 'PNG'
    shots.append((sc, key))
