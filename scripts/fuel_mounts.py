"""Placement of the three pressure assemblies in the installed pose."""
from types import SimpleNamespace
import bpy, math
from mathutils import Vector as V, Matrix
from fuel_gas import pts, ctr, rvec, Z, finish
deck=-.6
radius=6.72


def place_units(building,layout,targets,geom):
    ochre=finish("Fuel pressure units | brass",(.94,.31,.042))
    rim=finish("Fuel pressure units | bright trim",(1,.57,.09))
    units={}
    results={}
    for i,theta in enumerate((165,285,45),1):
        foot=building.objects[f'equipment.fuel_pressure_server_{i}.foot']
        group=[o for o in geom() if o['group'].startswith(f'FM | P{i} ')]+[foot]
        units[i]=group
        base=ctr(foot)
        base.z=min(p.z for p in pts(foot))
        new=radius*rvec(theta)+deck*Z
        # Orient the existing gauge faces toward the inner aisle.
        first=building.objects[f'FM.V-FM-0{2*i}']
        d=ctr(building.objects[first.name+'.badge'])-ctr(first)
        R=Matrix.Rotation(math.radians(theta+180)-math.atan2(d.y,d.x),4,'Z')
        transform=Matrix.Translation(new)@R@Matrix.Translation(-base)
        ref=(ctr(first)+ctr(building.objects[f'FM.V-FM-0{2*i-1}']))*.5
        compare=[]
        for sector in targets[i]:
            row=layout['tanks'][sector-1]
            angle=(row['start_deg']+row['end_deg'])/2
            center=rvec(angle)*((layout['tank_inner_m']+layout['tank_outer_m'])/2)+Z*layout['top_m']
            compare.append(dict(tank=row['tank'],floor_m=(ref-center).length,catwalk_m=(transform@ref-center).length))
        results[i]=dict(degrees=theta,distances=compare)
        for o in group:
            o.matrix_world=transform@o.matrix_world
            o['fuel_pressure_unit']=i
            if o.name.startswith('FM.V-FM-') and (o.name.count('.')==1 or '.band' in o.name):
                o.data.materials.clear()
                o.data.materials.append(rim if '.band' in o.name else ochre)
        print(i,base,new,len(group),compare,flush=True)
    bpy.context.view_layer.update()

    return SimpleNamespace(
        results=results,
        units=units,
    )
