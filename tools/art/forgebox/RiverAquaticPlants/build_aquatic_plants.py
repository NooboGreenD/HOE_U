"""Staged original aquatic plant modules, Blender background script (NOT executed).
Units meters, bottom pivot, UV0 V normalized height; no baked motion, WPO in UE.
Run only after explicit resource window; outputs in this folder.
"""
import bpy,math,random,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).parent
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1.);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1.);p.inputs["Roughness"].default_value=.48
    return m
materials=[mat("RiverPlant_Olive",(.095,.18,.062)),mat("RiverPlant_Deep",(.035,.105,.065)),mat("RiverPlant_Rust",(.19,.16,.055))]
def build(name,kind,count,height,width,seed):
    rng=random.Random(seed);vertices=[];faces=[];uv_by_vert=[];slot=[]
    for i in range(count):
        theta=2*math.pi*i/count+rng.uniform(-.45,.45);h=height*rng.uniform(.65,1.08);w=width*rng.uniform(.65,1.18)
        x0=rng.uniform(-.045,.045);y0=rng.uniform(-.045,.045);lean=rng.uniform(.07,.22)
        sidex,sidey=-math.sin(theta),math.cos(theta);start=len(vertices);steps=8
        for j in range(steps+1):
            t=j/steps
            cx=x0+math.cos(theta)*lean*t*t;cy=y0+math.sin(theta)*lean*t*t;z=h*t
            if kind=="leaf":half=w*.5*(math.sin(math.pi*t)**.65 if 0<t<1 else .08)
            elif kind=="reed":half=w*.5*(1.-.85*t)*min(1.,.2+t*8.)
            else:half=w*.5*(.65+.35*math.sin(math.pi*t))*(1.-.9*t*t)
            for k,sign in enumerate((-1,1)):
                vertices.append((cx+sidex*half*sign,cy+sidey*half*sign,z));uv_by_vert.append((float(k),t))
        for j in range(steps):
            a=start+2*j;faces.append((a,a+1,a+3,a+2));slot.append(i%len(materials))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name="UV0")
    for p,s in zip(mesh.polygons,slot):
        p.material_index=s
        for loop in p.loop_indices:uv.data[loop].uv=uv_by_vert[mesh.loops[loop].vertex_index]
    for m in materials:mesh.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(ROOT/(name+".fbx")),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_ALL",add_leaf_bones=False)
    lo=[min(v[i] for v in vertices) for i in range(3)];hi=[max(v[i] for v in vertices) for i in range(3)]
    return {"file":name+".fbx","bounds_source_m":[lo,hi],"pivot_m":[0,0,0],"slots":[m.name for m in materials],"quad_count":len(faces),"vertices":len(vertices),"uv0_v":"root 0 tip 1, WPO mask; shader double-sided","collision":"none"}
specs=[("SM_RiverAquatic_Ribbon","ribbon",11,.48,.055,1947),("SM_RiverAquatic_LeafClump","leaf",9,.33,.10,2026),("SM_RiverAquatic_CoarseReeds","reed",7,.68,.035,479)]
manifest={name:build(name,kind,count,height,width,seed) for name,kind,count,height,width,seed in specs}
(ROOT/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"RiverAquaticPlants.blend"))
print("HOE RIVER AQUATIC SOURCE GENERATED",list(manifest))
