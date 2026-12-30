"""Export authored turntable rigid parts read-only. Exact hierarchical pivots and sampled keyed poses."""
import bpy as b,json,math
from pathlib import Path
from mathutils import Matrix,Vector
assert b.data.filepath.endswith("Turntable.blend")
scene=b.context.scene
deck=b.data.objects["Deck"]
names={"Deck":deck,"Drive":b.data.objects["Drive"],"Indicator":b.data.objects["Indicator"],"Selector":b.data.objects["Selector lever"],"Flag":b.data.objects["Lock flag"]}
for prefix,count in (("Lock",4),("Barrier",2),("Roller",4)):
    objs=sorted([o for o in scene.objects if o.type=="EMPTY" and (o.name==prefix or o.name.startswith(prefix+"."))],key=lambda o:o.name)
    assert len(objs)==count,(prefix,[o.name for o in objs])
    for i,o in enumerate(objs):names[prefix+str(i+1)]=o
deck_children={k for k,o in names.items() if o.parent==deck}
assert deck_children=={"Drive","Lock1","Lock2","Lock3","Lock4","Barrier1","Barrier2","Roller1","Roller2","Roller3","Roller4"},deck_children
keys={o:k for k,o in names.items()}
reflect=Matrix.Diagonal((1.,-1.,1.))
def pos(v):return [100*v.x,-100*v.y,100*v.z]
def pose(k):
    o=names[k]
    return (deck.matrix_world.inverted()@o.matrix_world if k in deck_children else o.matrix_world).copy()
frames=(1,7,10,12,13,31,49,50,52,55,61,121,181,241)
samples={}
for frame in frames:
    scene.frame_set(frame);b.context.view_layer.update()
    samples[frame]={k:pose(k) for k in names}
scene.frame_set(1);b.context.view_layer.update()
start=samples[1]
allmesh=[o for o in scene.objects if o.type in {"MESH","FONT","CURVE"} and not any(c.name.startswith(("90","99")) for c in o.users_collection)]
def group(o):
    p=o.parent
    while p:
        if p in keys:return keys[p]
        p=p.parent
    return "Fixed"
groups={k:[o for o in allmesh if group(o)==k] for k in ["Fixed",*names]}
assert all(groups.values()),[(k,len(v)) for k,v in groups.items()]
dg=b.context.evaluated_depsgraph_get()
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\turntable_preview_export");out.mkdir(parents=True,exist_ok=True)
manifest={}
for key,objects in groups.items():
    pivot=start[key].translation if key!="Fixed" else Vector((0,0,0))
    parent_frame=deck.matrix_world.inverted() if key in deck_children else Matrix.Identity(4)
    copies=[]
    for o in objects:
        eo=o.evaluated_get(dg)
        me=b.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
        if not me.vertices:continue
        me.transform(Matrix.Translation(-pivot)@parent_frame@eo.matrix_world)
        mo=b.data.objects.new(o.name+"_Preview",me);scene.collection.objects.link(mo);copies.append(mo)
    assert copies,key
    b.ops.object.select_all(action="DESELECT")
    for o in copies:o.select_set(True)
    b.context.view_layer.objects.active=copies[0]
    if len(copies)>1:b.ops.object.join()
    obj=b.context.object
    name="SM_Forgebox_TurntablePreview_"+key;obj.name=name;obj.data.name=name;obj.matrix_world=Matrix.Identity(4)
    bounds=[(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]
    p=out/(name+".fbx")
    b.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={"MESH"},apply_unit_scale=True,apply_scale_options="FBX_SCALE_ALL",axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="AUTO",add_leaf_bones=False,mesh_smooth_type="FACE")
    poses={}
    if key!="Fixed":
        for frame in frames:
            m=samples[frame][key]
            q=(reflect@m.to_3x3()@start[key].to_3x3().inverted()@reflect).to_quaternion()
            poses[str(frame)]={"location":pos(m.translation),"rotation_xyzw":[q.x,q.y,q.z,q.w]}
    manifest[key]={"file":str(p),"bounds_m":bounds,"rest_pivot_ue_cm":pos(pivot),"parent":"Deck" if key in deck_children else "Root","vertices":len(obj.data.vertices),"materials":[s.material.name if s.material else "" for s in obj.material_slots],"poses":poses}
    if key.startswith("Roller"):
        # Roller local X axis at rest, converted as an axial vector for FBX reflection.
        a=start[key].to_3x3()@Vector((1,0,0));a=-(reflect@a);manifest[key]["axis_ue"]=[a.x,a.y,a.z]
    print("HOE TURNTABLE EXPORT",key,len(obj.data.vertices),manifest[key]["rest_pivot_ue_cm"],manifest[key]["parent"],bounds)
    b.data.objects.remove(obj,do_unlink=True)
(out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
print("HOE TURNTABLE EXPORT PASS",len(manifest))