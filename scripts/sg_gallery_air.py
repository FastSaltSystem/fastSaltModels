"""Gallery structure and ventilation at the installed D-096 coordinates."""
import math
import bpy
from mathutils import Vector
from sg_components import block, group, geom, mat


def fans():
    G = -9.1  # site elevation of original grade
    Y, Z = -14.12, 1.29
    face = -12.45
    left,right=-38.2372,-21.28
    pitch = (right-left)/3
    centers = [left+(i+.5)*pitch+.75 for i in range(3)]
    half = .708
    zlo,zhi = 1.36,2.47
    def paint(name, rgb):
        mat=bpy.data.materials.new('SG fans | '+name)
        mat.diffuse_color=tuple((int(rgb[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
        return mat

    blue=paint('Motor enamel','265690')
    rib=paint('Cooling fins','5087b6')
    shell=paint('Fan scroll','109296')
    edge=paint('Scroll flange','62cbc8')
    dark=paint('Recess','132e3f')
    steel=paint('Skid','42596b')
    zinc=paint('Galvanized','acbfc8')
    slab=paint('Concrete','d2d9dc')
    guard=paint('Guards','ffae30')
    white=paint('White','ffffff')
    ice=mat('Louvres','cbe9e9')
    bank=bpy.data.collections.new('SG air | Three supply fans')
    panels=bpy.data.collections.new('SG air | Natural draft bays')
    bank.children.link(panels)
    def mesh(name, pts, faces, mat, bevel=0):
        data=bpy.data.meshes.new(tag+' | '+name)
        data.from_pydata(pts,[],faces)
        data.materials.append(mat)
        data.update()
        o=bpy.data.objects.new(data.name,data)
        group.objects.link(o)
        o.location=(xc,Y,G+Z)
        if bevel:
            b=o.modifiers.new('Rounded edges','BEVEL')
            b.width=bevel
            b.segments=3
        return o

    def extrude(name, a, b, mat, bevel=0):
        n=len(a)
        return mesh(name,a+b,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[
            (i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat,bevel)

    def box(name,x,X,y,H,z,T,mat,b=0):
        assert X>x and H>y and T>z,name
        def layer(h):return [(x,y,h),(X,y,h),(X,H,h),(x,H,h)]
        return extrude(name,layer(z),layer(T),mat,b)

    def ring(name,x,X,r,R,mat,y=0,z=0,n=64):
        pts=[(ax,y+rad*math.cos(t*math.tau/n),z+rad*math.sin(t*math.tau/n))
             for ax,rad in [(x,r),(x,R),(X,R),(X,r)] for t in range(n)]
        faces=[]
        for k in range(4):
            for i in range(n):
                j=(i+1)%n
                h=(k+1)%4
                faces.append((k*n+i,k*n+j,h*n+j,h*n+i))
        obj=mesh(name,pts,faces,mat)
        for p in obj.data.polygons:
            p.use_smooth=p.index//n in (1,3)
        return obj

    def cyl(name,x,X,r,mat,y=0,z=0,n=48):
        def rim(a):return [(a,y+r*math.cos(i*math.tau/n),z+r*math.sin(i*math.tau/n)) for i in range(n)]
        obj=extrude(name,rim(x),rim(X),mat)
        for p in list(obj.data.polygons)[2:]:p.use_smooth=True
        return obj

    def badge(text,x,y,z,size):
        data=bpy.data.curves.new(text,'FONT')
        data.body=text
        data.size=size
        data.align_x=data.align_y='CENTER'
        data.materials.append(white)
        o=bpy.data.objects.new(tag+' | '+text,data)
        group.objects.link(o)
        o.location=(xc+x,Y+y,G+Z+z)
        o.rotation_euler.x=math.pi/2

    group=panels
    tag='Bypass'
    xc=0
    def louvre(x,X,top):
        # Closed damper behind each weather grille for the fan-on view.
        y=face-Y
        box('Damper face',x,X,y+.31,y+.35,.28-Z,top-Z,dark)
        for a in (x,X-.07):
            box('Jamb',a,a+.07,y-.04,y+.31,.28-Z,top-Z,steel)
        for i in range(9):
            h=.34+.25*i
            if h+.14>top:break
            def lip(z,d):return [(x+.07,d,z),(X-.07,d,z),(X-.07,d+.08,z),(x+.07,d+.08,z)]
            extrude('Weather blade',lip(h-Z,y-.06),lip(h+.14-Z,y+.22),ice)
    start=left
    for xc0 in centers:
        louvre(start,xc0-half-.055,2.55)
        louvre(xc0-half-.055,xc0+half+.055,zlo-.05)
        box('Header trim',xc0-half-.055,xc0+half+.055,face-Y,face-Y+.30,zhi-Z+.048,2.55-Z,steel)
        start=xc0+half+.055
    louvre(start,right,2.55)

    def scroll():
        # Tangential top discharge. The hub axis runs east-west.
        stop=math.atan2(zlo-Z,.81)
        yz=[(1.17,zhi-Z),(1.17,zlo-Z)]
        for i in range(97):
            t=i/96
            ang=stop-(stop+1.5*math.pi)*t
            radius=math.hypot(.81,zlo-Z)*(1-t)+(zhi-Z)*t
            yz.append((radius*math.cos(ang),radius*math.sin(ang)))
        yz.reverse()
        def rim(x):return [(x,y,z) for y,z in yz]
        body=extrude('Volute',rim(-half+.041),rim(half-.041),shell,.015)
        for face_poly in list(body.data.polygons)[2:98]:
            face_poly.use_smooth=True
        body['wheel_diameter_m']=1.378
        body['nominal_outlet_m2']=2*half*(zhi-zlo)
        for x in (-half,half-.042):
            extrude('Rolled seam',[(x,y*1.023,z*1.023) for y,z in yz],
                    [(x+.042,y*1.023,z*1.023) for y,z in yz],edge,.006)
        # Intake bell, wheel representation and front guard.
        cyl('Inlet shadow',half+.001,half+.011,.703,dark)
        cyl('Wheel backplate',.72,.745,.689,steel)
        cyl('Hub',.746,.98,.16,zinc)
        for i in range(12):
            t=math.tau*i/12
            blade=[(.16,0),(.16,.03),(.60,.21),(.60,.18)]
            def vane(x):
                return [(x,y*math.cos(t)-z*math.sin(t),z*math.cos(t)+y*math.sin(t)) for y,z in blade]
            extrude('Wheel vane',vane(.748),vane(.87),zinc)
        ring('Intake neck',.717,1.05,.615,.665,steel)
        ring('Bell mouth',.99,1.08,.59,.725,edge)
        ring('Guard rim',1.08,1.112,.585,.635,guard)
        for i in range(1,9):
            ring('Guard hoop',1.084,1.105,i*.071-.007,i*.071+.007,dark)
        for i in range(8):
            t=math.tau*i/8
            def spoke(x):
                return [(x,y*math.cos(t)-z*math.sin(t),z*math.cos(t)+y*math.sin(t)) for y,z in
                        [(0,-.012),(.6,-.012),(.6,.012),(0,.012)]]
            extrude('Guard spoke',spoke(1.106),spoke(1.122),dark)
        cyl('Cap',1.1,1.13,.1,guard)
        for i in range(16):
            t=math.tau*i/16
            cyl('Flange bolt',1.08,1.1,.018,zinc,.677*math.cos(t),.677*math.sin(t),8)
        for a,b,m in [(1.17,1.28,zinc),(1.28,1.4,dark),(1.4,face-Y,zinc)]:
            box('Delivery neck',-half,half,a,b,zlo-Z,zhi-Z,m,.009)
        for y in (1.17,1.28,1.4,face-Y-.038):
            box('Discharge flange',-half-.047,half+.047,y,y+.038,zlo-Z-.048,zhi-Z+.048,steel,.005)
        # Skid, bearing stand and coupling
        box('Inertia pad',-2.9,.91,-1.10,1.06,-Z,-Z+.15,slab,.025)
        for y in (-.46,.32):
            box('Base rail',-2.81,.855,y,y+.14,-Z+.15,-Z+.28,steel,.012)
        for x in (-.7,.56):
            for y in (-.54,.34):
                box('Scroll shoe',x,x+.14,y,y+.20,-Z+.28,-.53,shell,.012)
        box('Bearing pedestal',-1.24,-.8,-.29,.29,-Z+.28,-.15,steel,.02)
        cyl('Drive shaft',-1.74,-.705,.09,zinc)
        cyl('Bearing housing',-1.17,-.80,.214,blue)
        cyl('Coupling guard',-1.64,-1.19,.19,guard)
        for y in (-.32,.23):
            box('Motor pedestal',-2.75,-1.58,y,y+.09,-Z+.28,-.40,steel,.01)
        box('Mounting plate',-2.78,-1.55,-.38,.38,-.41,-.335,zinc,.012)
        drive=cyl('185 kW motor',-2.57,-1.64,.356,blue)
        drive['rated_power_kW']=185
        for i in range(24):
            t=math.tau*i/24
            cyl('Cooling rib',-2.52,-1.73,.022,rib,.355*math.cos(t),.355*math.sin(t),8)
        for x in (-2.56,-1.72):cyl('End shield',x,x+.075,.39,blue)
        cyl('Motor cowl',-2.8,-2.56,.372,rib)
        cyl('Motor grille',-2.814,-2.8,.302,dark)
        for i in range(1,6):ring('Motor guard',-2.83,-2.815,i*.053,i*.053+.012,zinc)
        box('Terminal box',-2.36,-1.93,-.17,.17,.32,.55,blue,.028)
        box('Cover',-2.38,-1.91,-.187,.187,.53,.57,rib,.012)
        box('Motor rating',-2.56,-1.68,-.405,-.35,-.108,.108,dark,.01)
        badge('185 kW',-2.12,-.41,0,.158)
        box('Identification plate',-.50,.50,-1.097,-.914,-.17,.17,steel,.017)
        badge(tag,0,-1.10,0,.235)

    fans=[]
    for i,xc in enumerate(centers,1):
        tag=f'SF-0{i}'
        group=bpy.data.collections.new(tag+' | Centrifugal fan and drive')
        bank.children.link(group)
        fans.append(group)
        scroll()

    for o in bank.all_objects:
        o.location+=Vector((-6.5,-10.75,0))
    return bank


grade=-9.1
half=21.75
intake_edge=-44.8972
xpos=dict(A=-31.25514,B=-35.63287,C=-40.010605)
def paint(name, color):
    m=bpy.data.materials.new('Ventilation | '+name)
    m.diffuse_color=tuple((int(color[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
    return m

ice=paint('Louvres','cbe9e9')
aqua=paint('Supply','22aeae')
deep=paint('Plenum','157384')
steel=paint('Seams','435968')
zinc=paint('Casing','b4c0ca')
light=paint('Fascia','e2e9ee')
dark=paint('Inside','243545')
white=paint('Lettering','ffffff')
def mesh(c,n,v,f,m,bevel=0):
    data=bpy.data.meshes.new(n)
    data.from_pydata(v,[],f)
    data.materials.append(m)
    ob=bpy.data.objects.new(n,data)
    c.objects.link(ob)
    ob.location.z=grade
    if bevel:
        mod=ob.modifiers.new('Edge radius','BEVEL')
        mod.width=bevel
        mod.segments=3
    return ob

def rect(x0,x1,y0,y1,z):
    return [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]

def loft(c,n,bottom,top,m,b=0):
    return mesh(c,n,bottom+top,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,b)

def box(c,n,x,X,y,Y,z,Z,m,b=0):
    assert X>x and Y>y and Z>z,n
    return loft(c,n,rect(x,X,y,Y,z),rect(x,X,y,Y,Z),m,b)

def label(c,n,x,y,z,size,front=False):
    f=bpy.data.curves.new(n,'FONT')
    f.body=n
    f.align_x='CENTER'
    f.align_y='CENTER'
    f.size=size
    f.extrude=.003 if front else 0
    f.materials.append(white)
    o=bpy.data.objects.new('SG label | '+n,f)
    c.objects.link(o)
    o.location=(x,y,grade+z)
    if front:o.rotation_euler.x=math.pi/2

def arrow(c,x,y,z,length,m,up=False):
    v=[(-.11,-.5),(.11,-.5),(.11,.08),(.28,.08),(0,.5),(-.28,.08),(-.11,.08)]
    pts=[(x,y+a*length,z+b*length) if up else (x+a*length,y+b*length,z) for a,b in v]
    mesh(c,'Direction',pts,[tuple(range(7))],m)

bank_colors={key:mat('Bank '+key,color) for key,color in zip('ABC',('188583','42679f','c57b2d'))}

def supply():
    pit=group('Annex | shared air plenum')
    x0,x1=-50.8492,-26.8892
    dy=10.75
    deck=-7
    blue=mat('Plenum sides','178891')
    steel=mat('Plenum floor','4a6479')
    block(pit,'West plenum return',x0,intake_edge,-half-.12,-half+.14,-8.82,-7.4,blue)
    south,north=-12.45-dy,half-1.55
    block(pit,'Plenum floor',x0,x1,south,north,-9.9,-9.7,steel)
    for x in (x0,x1-.16):block(pit,'Plenum side',x,x+.16,south,north,-9.7,-7.4,blue)
    block(pit,'Plenum north',x0,x1,north-.16,north,-9.7,-7.4,blue)
    block(pit,'Intake sill',x0,x1,south,south+.16,-9.7,-8.82,blue)
    block(pit,'South lintel',x0,x1,-half,-half+1,-7.4,deck,blue)
    block(pit,'East plenum return',-27.78,-27.0492,-21.87,-21.61,-8.82,-7.4,mat('Jacket edging','819aaa'))
    intake=group('SG air | South louvres')
    left,right=intake_edge,-27.62
    soffit=1.7
    for x in (left,right-.16):
        box(intake,'Intake cheek',x,x+.16,south,-21.75,soffit,2.55,aqua)
    box(intake,'Intake back',left+.16,right-.16,-21.9,-21.75,soffit,2.55,deep)
    box(intake,'Weather cap',left-.08,right+.08,-23.34,-21.75,2.55,2.71,aqua,.03)
    for x in (-41.161,-35.5086,-29.8562):arrow(intake,x,-22.51,2.72,.98,white)
    return [pit,fans(),intake]


def stack():
    skin=group('SG air | Stack enclosure')
    barrels=group('SG air | Open flues')
    stack_h,stack_y,duct_w=45,25.10,2.22
    low,high=9.4236-grade,11.7536-grade
    west,east=min(xpos.values())-1.53,max(xpos.values())+1.53
    front,back=stack_y-1.54,stack_y+1.54
    top=stack_h-2
    box(skin,'Stack footing',west-.24,east+.24,front-.24,back+.24,0,.5,steel,.07)
    for x in (west,east-.16):
        box(skin,'Stack side',x,x+.16,front,back,.50,top,zinc)
    box(skin,'Stack back',west+.16,east-.16,back-.16,back,.50,top,zinc)
    for a,b in [(.50,low-.10),(high+.10,top)]:
        box(skin,'Stack face',west+.16,east-.16,front,front+.16,a,b,light)
    last=west+.16
    for x in sorted(xpos.values()):
        box(skin,'Stack pier',last,x-duct_w/2-.155,front,front+.16,low-.1,high+.1,light)
        last=x+duct_w/2+.155
    box(skin,'Stack corner',last,east-.16,front,front+.16,low-.1,high+.1,light)
    for y in (front-.035,back):
        for z in [4,8,*range(16,int(top-1),4),top-.15]:
            z=high+.22 if z==20 and y<stack_y else z
            box(skin,'Horizontal joint',west,east,y,y+.04,z,z+.08,steel)
    for k,x in xpos.items():
        m=bank_colors[k]
        for seam_offset in (-1.15,1.15):
            box(skin,k+' | vertical seam',x+seam_offset-.034,x+seam_offset+.034,front-.06,front,high+.1,top,zinc)
        box(skin,k+' | stack badge',x-1.05,x+1.05,front-.076,front,top-3.8,top-1.35,m,.025)
        label(skin,k,x,front-.09,top-2.58,1.75,True)
        a=x-duct_w/2
        b=x+duct_w/2
        y0,y1=stack_y-1.11,stack_y+1.11
        # Hollow flue, including a throat where the incoming duct meets it.
        for edge in (a,b-.095):
            box(barrels,k+' | flue wall',edge,edge+.095,y0,y1,low+.055,stack_h,steel)
        box(barrels,k+' | flue back',a+.095,b-.095,y1-.095,y1,low+.055,stack_h,dark)
        box(barrels,k+' | upturn',a+.095,b-.095,y0,y0+.095,high-.15,stack_h,steel)
        box(barrels,k+' | turn floor',a+.095,b-.095,y0,y1-.095,low+.055,low+.15,dark)
        for z in [top+.12,stack_h-.25]:
            for edge in (a-.05,b):
                box(barrels,k+' | rim',edge,edge+.05,y0-.05,y1+.05,z,z+.19,m)
            for edge in (y0-.05,y1):
                box(barrels,k+' | rim',a,b,edge,edge+.05,z,z+.19,m)
    # Cap deck fitted around the three open shafts.
    last=west+.16
    for x in sorted(xpos.values()):
        box(skin,'Coping infill',last,x-1.11,front+.16,back-.16,top-.14,top,zinc)
        for y,Y in [(front+.16,stack_y-1.11),(stack_y+1.11,back-.16)]:
            box(skin,'Coping edge',x-1.11,x+1.11,y,Y,top-.14,top,zinc)
        last=x+1.11
    box(skin,'Coping infill',last,east-.16,front+.16,back-.16,top-.14,top,zinc)
    return [barrels,skin]


def exhaust(axes):
    hood=group('Air | six collectors')
    trunks=group('Air | three trunks')
    low=9.4236
    centers=dict(A=-31.255,B=-35.633,C=-40.011)
    palette=bank_colors
    colors={key:mat('Duct '+key,color) for key,color in zip('ABC',('008787','335e9d','b3712d'))}
    hoodwall=mat('Hood side','a4b8c7')
    casing=mat('Collector','b4c0ca')
    bore=2.13
    th=.100
    r=bore/2+th
    top=low+2*r
    z=low+r
    y0=21.91
    y1=23.99
    fx=1.11
    jacket=mat('Duct | aluminium jacket','a4bac9')
    lining=mat('Duct | interior','507082')
    edge=mat('Duct | seams','405c71')
    pale=mat('Duct | lettering','ffffff')
    warm=mat('Duct | section edges','df9c49')
    counter=mat('Duct | transition jacket','7596a9')
    reducers=group('Air | three tapered adapters')
    cuffs=group('Air | seams and sleeve trims')
    # Each transition has four walls and no end caps. The flue axes are taken from the actual liners.
    def transition(k,x,xf):
        outer=[];inner=[]
        for y,xc,a,b in [(y0,x,r,1.065),(y1,xf,fx,1.015)]:
            for target,d in [(outer,a),(inner,b)]:
                target.extend([(xc+i*d,y,z+j*d) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        faces=[]
        for i in range(4):
            j=(i+1)%4
            faces.extend([(i,j,j+4,i+4),(i+8,i+12,j+12,j+8),(i,i+8,j+8,j),(i+4,j+4,j+12,i+12)])
        obj=geom(reducers,k+' | square reducer',outer+inner,faces,counter)
        obj.data.materials.append(lining)
        for p in obj.data.polygons:
            if p.index%4==1:p.material_index=1
        return obj
    def ring(c,k,x,y,a,dep,t,m):
        for j in (-1,1):
            w=x+j*(a+t/2)
            block(c,k+' | vertical trim',w-t/2,w+t/2,y-dep/2,y+dep/2,z-a,z+a,m,.005)
            b=z+j*(a+t/2)
            block(c,k+' | horizontal trim',x-a-t,x+a+t,y-dep/2,y+dep/2,b-t/2,b+t/2,m,.005)
    def channel(k,label,x0,x1,a,b,l,h,inside):
        o=block(trunks,k+' | '+label,x0,x1,a,b,l,h,jacket,0)
        o.data.materials.append(lining)
        o.data.polygons[inside].material_index=1
        return o
    def openhood(key,x,y):
        lower,upper=8.448003,9.1736
        base=dict(A=(-50.64394,-27.09314),B=(-50.64382,-27.09284),C=(-50.64359,-27.09260))[key[0]]
        color=casing
        xc=xpos[key[0]]
        for sign in (-1,1):
            t=y+sign*.772
            block(hood,key+' | seating rail',-50.6692,-27.0692,t-.02,t+.02,8.34,8.38,palette[key[0]],0)
            t=y+sign*.775
            block(hood,key+' hood side',-50.6692,-27.0692,t-.017,t+.017,6.16,8.34,hoodwall)
        block(trunks,key+' | nameplate',xc-.84,xc+.84,y-.49,y+.49,11.7916,11.8246,palette[key[0]],.02)
        label(trunks,key,xc,y,11.8346-grade,.78)
        # Open, tapered sheet surfaces fitted to the old support rails.
        rings=[]
        for a,b,h,zz in [(base[0],base[1],.792,8.38),(base[0],base[1],.792,lower),(x-r,x+r,.68,upper)]:
            rings.append([(a,y-h,zz),(b,y-h,zz),(b,y+h,zz),(a,y+h,zz)])
        faces=[(4*i+j,4*i+(j+1)%4,4*i+4+(j+1)%4,4*i+4+j) for i in (0,1) for j in range(4)]
        o=geom(hood,key+' | open collector',sum(rings,[]),faces,color)
        o.data.materials.append(colors[key[0]])
        for p in list(o.data.polygons)[:4]:p.material_index=1
        for sign in (-1,1):
            for partname,w,h,l,up,m in [('neck',r,.68,upper,low-.07,colors[key[0]]),('rim',r+.04,.72,low-.07,low,edge)]:
                t=x+sign*w
                block(hood,key+' | '+partname+' sides',min(t,x+sign*1.065),max(t,x+sign*1.065),y-h,y+h,l,up,m,.003)
                t=y+sign*h
                block(hood,key+' | '+partname+' ends',x-1.065,x+1.065,min(t,y+sign*.58),max(t,y+sign*.58),l,up,m,.003)
    for k,x in centers.items():
        m=colors[k];u=axes[k+'2'];v=axes[k+'1']
        start=u-.91
        channel(k,'west liner',x-r,x-1.065,start,y0,low,top,3)
        channel(k,'east liner',x+1.065,x+r,start,y0,low,top,5)
        channel(k,'roof',x-1.065,x+1.065,start,y0,top-th,top,0)
        channel(k,'end closure',x-1.065,x+1.065,start,start+th,low,top-th,4)
        for a,b in [(start+th,u-.58),(u+.58,v-.58),(v+.58,y0)]:
            channel(k,'soffit',x-1.065,x+1.065,a,b,low,low+th,1)
        block(trunks,k+' | stripe',x-.33,x+.33,start+.03,y0-.10,top,top+.012,m,.004)
        for j in '12':openhood(k+j,x,axes[k+j])
        # Retain the D-096 seam pattern when spacing the insulated banks.
        old_start=(1.5-2*'ABC'.index(k))*5.5-.91
        for i in range(1,25):
            t=old_start+2.36*i
            if t>18.42:break
            if abs(t-old_start-.91-5.5)<=.82:continue
            y=start+(t-old_start)*(y0-start)/(19.66-old_start)
            for center in (u,v):
                if abs(y-center)<.80:y=center+math.copysign(.83,y-center)
            ring(cuffs,k,x,y,r,.052,.024,edge)
        for y in (start+.08*(y0-start)/(19.66-old_start),21.15,21.83):ring(cuffs,k,x,y,r,.082,.039,m)
        xf=xpos[k]
        transition(k,x,xf)
        ring(cuffs,k,xf,23.86,fx+.006,.084,.04,m)
        # Arrow marks identify northward flow for each pair.
        for y in (u+2.65,v+1.8):
            if y<18:
                geom(trunks,k+' | direction',[(x+a,y+b,top+.014) for a,b in [(-.09,-.52),(.09,-.52),(.09,.02),(.23,.02),(0,.45),(-.23,.02),(-.09,.02)]],[tuple(range(7))],pale)
    return [hood,trunks,cuffs,reducers]


def building():
    roof,wall,craneRise,dx=20.95,-57.6592,7.7,-6.50
    ductx=(-31.255,-35.633,-40.011)
    steel=mat('Column','4a6479')
    edge=mat('Rail','718c9e')
    concrete=mat('Wall','ccd6dc')
    trim=mat('Seam','93a8bb')
    bridge=group('Gallery | overhead crane and columns')
    shell=group('Gallery | walls and roof')
    ex=-23.3
    eave=roof-.2
    for side in (-1,1):
        y=side*(half-.65)
        for x in [wall+.42,-51.78,-47.7,-42.35,-37.85,-33.42,-28.66,ex-.55]:
            block(bridge,'Gallery column',x-.17,x+.17,y-.185,y+.185,grade,10.65+craneRise,steel)
        block(bridge,'Runway',wall,ex-.28,y-.2,y+.2,10.41+craneRise,10.89+craneRise,steel)
        block(bridge,'Track',wall,ex-.28,y-.08,y+.08,10.89+craneRise,11.0+craneRise,edge)
    gold=mat('Bridge','dc9549')
    iron=mat('Trolley','41596e')
    for x in (-42.1386,-41.0386):
        block(bridge,'Travel bridge',x-.27,x+.27,-21.25,21.25,18.73,19.57,gold,.04)
    block(bridge,'Trolley',-42.7886,-40.3886,3.25,5.35,19.47,19.95,iron,.05)
    block(bridge,'Hoist',-41.7986,-41.3786,3.76,4.84,16.96,17.54,gold,.06)
    for y in (4,4.6):
        curve=bpy.data.curves.new('Line','CURVE')
        curve.dimensions='3D'
        curve.bevel_depth=.033
        curve.materials.append(iron)
        cable=curve.splines.new('POLY')
        cable.points.add(1)
        for point,z in zip(cable.points,(19.45,17.25)):
            point.co=(-41.5886,y,z,1)
        bridge.objects.link(bpy.data.objects.new('Line',curve))
    block(shell,'Roof',wall,ex,-half,half,eave,roof,concrete)
    for i in range(-9,10):
        block(shell,'Standing seam',wall,ex,i*43.5/19.5-.038,i*43.5/19.5+.038,roof,roof+.045,trim)
    block(shell,'North lower',wall,ex,half-.38,half,grade,9.3036,concrete)
    block(shell,'North upper',wall,ex,half-.38,half,11.8736,eave,concrete)
    p=wall
    for x in sorted(ductx):
        block(shell,'North pier',p,x-1.285,half-.38,half,9.3036,11.8736,concrete)
        p=x+1.285
    block(shell,'North pier',p,ex,half-.38,half,9.3036,11.8736,concrete)
    for x,X,z in [(wall,intake_edge,grade),(intake_edge,-21.12+dx,-6.36),(-21.12+dx,ex,grade)]:
        block(shell,'South wall',x,X,-half,-half+.38,z,eave,concrete)
    for i in range(1,8):
        x=wall+i*4.45
        block(shell,'Panel joint',x,x+.07,-half-.06,-half,-6.37,eave,trim)
    # East wall has a central 22 m opening and two wings outside the salt lines.
    link=-20.21
    for s in (-1,1):
        ya,yb=sorted((s*19.0,s*half))
        block(shell,'End return',ex-.26,ex,ya,yb,grade,eave,concrete)
        ya,yb=sorted((s*11,s*19.0))
        block(shell,'Over branches',ex-.26,ex,ya,yb,-1.32,eave,concrete)
        block(shell,'Branch sill',ex-.26,ex,ya,yb,grade,-6.94,concrete)
        block(shell,'Branch cap',ex,link,ya,yb,-1.32,-1.12,concrete)
        block(shell,'Branch end',link-.18,link,ya,yb,grade,-1.32,concrete)
        block(shell,'Branch return',ex,link,*sorted((s*18.82,s*19.0)),grade,-1.32,concrete)
        ya,yb=sorted((s*10.62,s*11))
        block(shell,'Close portal',link-.18,-17.889,ya,yb,-6.94,-1.32,concrete)
        block(shell,'Portal side',ex,-17.889,ya,yb,-1.32,13.05,concrete)
        block(shell,'Portal base',ex,-17.889,ya,yb,grade,-6.94,concrete)
    block(shell,'Portal head',ex-.26,ex,-11,11,13.05,eave,concrete)
    for j in range(96):
        y=-11+j*22/96
        x=-math.sqrt(441-(y+11/96)**2)
        block(shell,'Portal roof',ex,x,y,y+22/96,13.05,13.25,concrete,0)
    return [bridge,shell]


def access(axes):
    gallery=group('Access | retained aisles and pipe seats')
    deck_end,deck_top=-26.48,2.1
    base=mat('Deck','bdcbd4')
    strip=mat('Aisle','bacbd4')
    face=mat('Fascia','718c9e')
    railmat=mat('Rail','edb74b')
    for a,b in [(-57.6592,-50.6192),(-26.9292,-26.4792)]:
        block(gallery,'Deck end',a,b,-20.75,21.75,-7.4,-7,base)
        block(gallery,'Fascia',a,b,-20.75,-20.58,-9.1,-7.4,face)
        block(gallery,'Base slab',a,b,-21.75,21.75,-9.5,-9.1,base)
    block(gallery,'North fascia',-57.6592,-26.96652,20.95,21.13,-9.1,-7.4,face)
    block(gallery,'Pump aisle',-27.0392,-17.889,-18.9,18.9,-9.5,-9.1,base)
    block(gallery,'Raised deck face',-26.6392,-26.4792,-20.75,21.75,-9.1,-7.4,face)
    for a,b,count in [(-20.73,-19.77,1),(-18.56725,20.99054,35)]:
        for i in range(count+1):
            t=a+i*(b-a)/count
            block(gallery,'Rail post',-26.5762,-26.5272,t-.025,t+.025,-7,-5.95,railmat)
        for z in (-6.45,-5.95):
            block(gallery,'Deck rail',-26.5792,-26.5202,a if count==1 else -18.57,min(b,20.7),z,z+.05,railmat)
    block(gallery,'Deck infill Deck end',-27.1192,-26.9292,-20.75,21.75,-7.4,-7,base,0)
    block(gallery,'Deck infill Base slab',-27.1192,-26.9292,-21.75,21.75,-9.5,-9.1,base,0)
    a=-20.75
    for b in sorted(axes.values())+[23]:
        block(gallery,'Retained deck strip',-50.6192,-27.1192,a,b-1.25,-7.4,-7,strip,.004)
        a=b+1.25
    for i in range(12):
        x=deck_end+i*.27
        z=deck_top-i*deck_top/12
        box(gallery,'Annex stair',x,x+.27,-19.73,-18.60,0,z,steel,.01)
        box(gallery,'Step nosing',x+.226,x+.267,-19.73,-18.60,z,z+.005,ice)
    gold=paint('Edge protection','ecac36')
    def rail(x,y,X,Y,z,Z):
        length=math.hypot(X-x,Y-y)
        u,v=.026*(Y-y)/length,-.026*(X-x)/length
        lo=[(x-u,y-v,z),(x+u,y+v,z),(X+u,Y+v,Z),(X-u,Y-v,Z)]
        loft(gallery,'Annex rail',lo,[(a,b,c+.05) for a,b,c in lo],gold,.006)
    for y in (-19.70,-18.63):
        for i in (0,3,6,9,12):
            x=deck_end+i*.27
            z=deck_top-i*deck_top/12
            box(gallery,'Stair post',x-.02,x+.02,y-.02,y+.02,z,z+1.05,gold)
        for z in (.52,1.04):rail(deck_end,y,deck_end+3.24,y,z+deck_top,z)
    return gallery
