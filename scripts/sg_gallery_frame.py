"""D-096 transverse links, removable panels and open plenum steelwork."""
import bpy
from mathutils import Vector
from sg_components import block, group, geom, instance, mat, oldbounds as bounds

from sg_row import fastener, part, step, stations, joints, planes, levels, X

def links_and_panels(row=6.4):
    Y=Vector((0,1,0))
    cross=mat('Row strut','177d84')
    brace=mat('Diagonal brace','e05924')
    panel=mat('Insulation cassette','b8cbd4')
    panel2=mat('Panel joint','7e99a6')
    slate=mat('Clevis plate','304855')
    endcap=mat('Splice face','e4aa4b')
    def link(g,label,a,b,w,h,m):
        d=Vector(b)-Vector(a)
        obj=part(g,label,(0,0,0),(d.length,w,h),m,.004)
        obj.rotation_euler=d.to_track_quat('X','Z').to_euler()
        obj.location=(Vector(a)+Vector(b))/2
        return obj
    # Template for a single transverse braced frame, from row X=0 to X=6.4.
    # Bolt plates sandwich the splice. All diagonals start outside the jacket.
    portal=group('H | Transverse link and removable zigzag')
    def gusset(cx,z,side,direction):
        x=cx+side*.39
        v=[(cx,z),(x,z),(cx,z+direction*.39)]
        for sy in [-1,1]:
            pts=[(a,y*sy,b) for y in [.052,.065] for a,b in v]
            faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
            if sy*side*direction>0:faces=[f[::-1] for f in faces]
            geom(portal,'Clevis cheek',pts,faces,slate)
            fastener(portal,'Pin cap',(cx+side*.137,.065*sy,z+direction*.14),sy*Y,.033)
    for z in levels:
        for s in [-1,1]:
            x=0 if s==1 else row
            # Bolt heads outside the center of the splice leave room for the tongue.
            part(portal,'Adapter',(x+s*.699,0,z),(.024,.076,.16),cross)
            part(portal,'Through panel stub',(x+s*1.0505,0,z),(.679,.105,.132),cross)
            for offset in [1.402,1.426]:
                part(portal,'Bolted flange',(x+s*offset,0,z),(.024,.209,.237),endcap)
            for dy in [-.08,.08]:
                for dz in [-.085,.085]:
                    fastener(portal,'Coupling bolt',(x+s*1.438,dy,z+dz),X*s,.015)
        part(portal,'Horizontal strut',(row/2,0,z),(row-2*1.438,.125,.156),cross,.003)
    for j in range(2):
        lo,hi=levels[j:j+2]
        a,b=(1.58,row-1.58) if j==0 else (row-1.58,1.58)
        direction=1 if b>a else -1
        # Place the brace between the two clevis cheeks.
        gusset(a,lo+.078,direction,1)
        gusset(b,hi-.078,-direction,-1)
        link(portal,'Diagonal %d'%(j+1),(a+direction*.07,0,lo+.148),(b-direction*.07,0,hi-.148),.104,.137,brace)
    pair=group('J | Three braced bays across A and B')
    for j,y in enumerate(planes,1):instance(pair,'Cross-frame %d'%j,portal,(0,y,0))
    # Each connection is at a cassette seam. At the frame stations a fixed
    # narrow strip around the stub leaves the neighboring broad panels free.
    jacket=group('K | Removable side panel envelopes')
    for s in [-1,1]:
        for i,y in enumerate(stations):
            part(jacket,'Lower panel',(s*2.40,y,1.0),(.4,step-.014,3.56),panel,.009)
            part(jacket,'Shoulder',(s*1.72,y,2.98),(1.76,step-.014,.40),panel2,.008)
            y0,y1=joints[i:i+2]
            y0+=.18 if y0 in planes else .007
            y1-=.18 if y1 in planes else .007
            for j in range(6):
                part(jacket,'Upper lift-out panel',(s*1.04,(y0+y1)/2,3.18+1.895*(j+.5)),(.4,y1-y0,1.883),panel,.008)
        for y in planes:
            for lo,hi in zip([3.18]+[z+.115 for z in levels],[z-.115 for z in levels]+[14.55]):
                part(jacket,'Fixed strip',(s*1.04,y,(lo+hi)/2),(.4,.34,hi-lo),panel2,.006)
            for z in levels:
                for q in [-1,1]:
                    part(jacket,'Stub reveal',(s*1.04,y+q*.13,z),(.4,.080,.23),panel2)
    return pair,jacket


def underframe(sills):
    top=-.79
    ground=-3.49
    def find(g,n):return next(o for o in g.objects if o.name.startswith(n))
    def near(a,b):assert abs(a-b)<.0001
    col=bpy.data.collections.__getitem__
    half=11.75
    gapend=11.70
    depth=.50
    flange=.026
    post_y=[-11.40,-7.08,-2.36,2.36,7.08,11.40]
    # X is across a generator. Local Y runs from reactor end to turbine end.
    ochre=mat('Central girder','d38a2b')
    blue=mat('Outrigger girder','2c6596')
    iron=mat('Post and cleat','41576c')
    shoe=mat('Base and cap','788c97')
    edge=mat('Inlet edge rail','597681')
    bolt=mat('Anchor','bbcbd2')
    frame=group('Frame | three longitudinal I beams')
    legs=group('Frame | plenum posts and shoes')
    lip=group('Air | edge seals and end returns')
    full=group('Frame | all six banks')
    spec=[]
    for seat,side,width,m in [('Feedwater sole',-1,.24,blue),('Central plinth',0,.362,ochre),('Steam sole',1,.24,blue)]:
        x,_,z=bounds(find(sills,seat))
        near(z[0],top)
        axis=round(sum(x)/2,5)
        web_half=.010 if side==0 else .008
        halfwidth=width/2+.010
        left,right=axis-halfwidth,axis+halfwidth
        assert left<x[0]<x[1]<right
        spec.append((left,right))
        name=seat.split()[0]
        for level,Z in [('head',top-flange),('foot',top-depth)]:
            block(frame,name+' | '+level,left,right,-half,half,Z,Z+flange,m,.003)
        block(frame,name+' | web',axis-web_half,axis+web_half,-half,half,top-depth+flange,top-flange,m,.002)
        for i,y in enumerate(post_y):
            key=name+' %02d'%(i+1)
            for s in (-1,1):
                low,high=sorted((axis+s*web_half,axis+s*(halfwidth-.016)))
                block(frame,key+' | bearing stiffener',low,high,y-.008,y+.008,top-depth+flange,top-flange,m,.002)
            cap=top-depth
            block(legs,key+' | cap',left,right,y-.17,y+.17,cap-.028,cap,shoe,.004)
            block(legs,key+' | post',axis-.105,axis+.105,y-.105,y+.105,ground+.034,cap-.028,iron,.009)
            block(legs,key+' | shoe',axis-.192,axis+.192,y-.205,y+.205,ground,ground+.034,shoe,.005)
            for a in (-1,1):
                for b in (-1,1):
                    u,v=axis+.15*a,y+.158*b
                    block(legs,key+' | anchor',u-.018,u+.018,v-.018,v+.018,ground+.034,ground+.056,bolt,.006)
    slots=[(spec[0][1],spec[1][0]),(spec[1][1],spec[2][0])]
    for l,r in slots:
        for s in (-1,1):
            a,b=sorted([s*gapend,s*half])
            block(lip,'End trim',l,r,a,b,top-.12,top,edge,.003)
    for a,b in [(-1.25,spec[0][0]),(spec[2][1],1.25)]:
        block(lip,'Outer seat closure',a,b,-half,half,top-.12,top,edge,.003)
    grey=mat('Jacket edging','819aaa')
    for side in (-1,1):
        for q in stations[:-1]:
            block(lip,'Skirt splice',side*1.25-.005,side*1.25+.005,q+1.107,q+1.253,-.79,-.077,grey,.001)
    steel=group('Frame | posts and girders')
    for g in frame,legs:
        full.children.link(g)
        steel.children.link(g)
    full.children.link(lip)
    braces=group('Frame | end bracing')
    for parent in ('Frame | all six banks','Frame | posts and girders'):
        col(parent).children.link(braces)
    orange=mat('End diagonals','e55b2a')
    clay=mat('Brace end plates','a9411e')
    cut=mat('Cut steel','92adc2')
    wall=.016
    size=.100
    pad=.012

    def hollow_post(o):
        (l,r),(a,b),(lo,hi)=bounds(o)
        pts=[]
        faces=[]
        for z in (lo,hi):
            for t in (0,wall):
                pts.extend([(l+t,a+t,z),(r-t,a+t,z),(r-t,b-t,z),(l+t,b-t,z)])
        for i in range(4):
            j=(i+1)%4
            faces.extend([(i,j,j+8,i+8),(j+4,i+4,i+12,j+12),
                          (j,i,i+4,j+4),(i+8,j+8,j+12,i+12)])
        mesh=bpy.data.meshes.new(o.name+' | SHS 210 x 16')
        mesh.from_pydata(pts,[],faces)
        mesh.materials.append(o.active_material)
        mesh.materials.append(cut)
        for f in mesh.polygons:
            if f.index%4>=2:f.material_index=1
        o.data=mesh
        o.modifiers[0].width=.002
        o['wall_mm']=wall*1000

    posts=[o for o in legs.objects if o.name.endswith(' | post')]
    assert len(posts)==18
    for o in posts:hollow_post(o)
    def center(o):
        return Vector([sum(v)/2 for v in bounds(o)])
    def brace(name,p,q):
        # Square envelope with plumb cuts against two flat pads on the post faces.
        u=Vector((q.x-p.x,q.y-p.y,0)).normalized()
        side=Vector((-u.y,u.x,0))
        ends=[]
        for s,post,z in [(1,p,-3.27),(-1,q,-1.505)]:
            c=Vector((post.x,post.y,z))+s*u*(.105+pad/2)
            d=Vector((abs(u.x)*pad/2+abs(side.x)*.08,abs(u.y)*pad/2+abs(side.y)*.08,.148))
            block(braces,name+' | pad',c.x-d.x,c.x+d.x,c.y-d.y,c.y+d.y,c.z-d.z,c.z+d.z,clay,.002)
            ends.append(c+s*u*pad/2)
        run=ends[1]-ends[0]
        dz=.5*size*run.length/run.dot(u)
        assert dz<.148
        v=[c+i*side*size/2+Vector((0,0,j*dz)) for c in ends
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        f=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        o=geom(braces,name+' | diagonal',v,f,orange)
        mod=o.modifiers.new('Edge','BEVEL');mod.width=.003;mod.segments=2
        o['envelope_mm']=size*1000

    for end,idx,next_idx in [('A',1,2),('B',6,5)]:
        def axis(rail,k):return center(legs.objects[f'{rail} {k:02} | post'])
        for rail in ['Steam','Feedwater']:
            outer=axis(rail,idx)
            brace(end+' '+rail+' longitudinal',axis(rail,next_idx),outer)
    cross=group('Frame | center X braces')
    for parent in (full,col('Frame | posts and girders')):
        parent.children.link(cross)
    teal=mat('Center cross braces','149d93')
    joint=mat('Center brace pads','176369')
    section=.080
    offset=.055
    pad=.012
    foot=bounds(frame.objects['Central | foot'])[2][0]
    z_heel=-3.245
    def add_diagonal(name,start,end):
        # Cut vertically against the post plate and horizontally against the girder plate.
        # Separate planes allow the X members to pass without a mesh intersection.
        s=1 if end>start else -1
        x=s*offset
        y=start+s*.105
        y0=y+s*pad
        y1=end-s*.36
        z1=foot-pad
        block(cross,name+' post pad',x-.047,x+.047,min(y,y0),max(y,y0),
              z_heel-.115,z_heel+.115,joint,.001)
        block(cross,name+' girder pad',x-.075,x+.075,y1-.15,y1+.15,z1,foot,joint,.001)
        dy,dz=y1-y0,z1-z_heel
        d=section*.5*(dy**2+dz**2)**.5
        # Profile is counterclockwise in YZ when viewed from +X.
        profile=[(y0,z_heel-d/abs(dy)),(y1+s*d/dz,z1),
                 (y1-s*d/dz,z1),(y0,z_heel+d/abs(dy))]
        if s<0:profile.reverse()
        vertices=[(xx,yy,zz) for xx in (x-section/2,x+section/2) for yy,zz in profile]
        faces=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        o=geom(cross,name+' diagonal',vertices,faces,teal)
        bevel=o.modifiers.new('Edges','BEVEL');bevel.width=.002;bevel.segments=2
        o['envelope_mm']=section*1000
    for tag,i in [('A',0),('B',4)]:
        a,b=post_y[i:i+2]
        add_diagonal(tag+' | center forward',a,b)
        add_diagonal(tag+' | center reverse',b,a)
    ties=group('Frame | top ties')
    ends=group('Frame | transverse crosses')
    for parent in ('Frame | all six banks','Frame | posts and girders'):
        for g in (ties,ends):col(parent).children.link(g)
    green=mat('Horizontal ties','79ad43')
    olive=mat('Tie bearing plates','497630')
    orange=bpy.data.materials['End diagonals']
    rust=bpy.data.materials['Brace end plates']
    pad=.012
    tie=.100
    section=.080
    offset=.050

    def post(rail,i):
        return legs.objects[f'{rail} {i:02} | post']

    def transverse(name,x1,x2,y,z1,z2):
        # End cuts lie in the vertical faces of the connection plates.
        h=.5*section*(1+((z2-z1)/(x2-x1))**2)**.5
        assert h<.116
        for x,sign,z in ((x1,-1,z1),(x2,1,z2)):
            a,b=sorted((x,x+sign*pad))
            block(ends,name+(' left' if sign<0 else ' right'),a,b,y-.046,y+.046,z-.118,z+.118,rust,.001)
        v=[(x,y+i*section/2,z+j*h) for x,z in ((x1,z1),(x2,z2))
           for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        f=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        o=geom(ends,name+' diagonal',v,f,orange)
        bevel=o.modifiers.new('Edge','BEVEL');bevel.width=.002;bevel.segments=2
        o['envelope_mm']=section*1000

    for i,y in enumerate(post_y,1):
        center=post('Central',i)
        top=bounds(center)[2][1]
        z=top-.072
        for rail in ('Feedwater','Steam'):
            n=f'Row {i} {rail}'
            left,right=sorted((center,post(rail,i)),key=lambda o:bounds(o)[0][0])
            x1=bounds(left)[0][1]+pad
            x2=bounds(right)[0][0]-pad
            block(ties,n+' left',x1-pad,x1,y-.072,y+.072,z-.07,z+.07,olive,.001)
            block(ties,n+' right',x2,x2+pad,y-.072,y+.072,z-.07,z+.07,olive,.001)
            block(ties,n+' tie',x1,x2,y-tie/2,y+tie/2,z-tie/2,z+tie/2,green,.002)
            if i in (1,6):
                transverse(n+' rising',x1,x2,y-offset,-3.27,-1.61)
                transverse(n+' falling',x1,x2,y+offset,-1.61,-3.27)
    return full,steel
