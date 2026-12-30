"""Non-destructive measurement export of 6 rigid locomotor pieces with exact pivots."""
import bpy as b,json
from mathutils import Matrix,Vector
from pathlib import Path
assert b.data.filepath.endswith("VeinLocomotive_07_rigid.blend")
b.context.scene.frame_set(1)
dg=b.context.evaluated_depsgraph_get()
objs=[o for o in b.context.scene.objects if o.type=="MESH" and not any(c.name.startswith(("98 ","99 ")) for c in o.users_collection)]
pairs=[("WheelFront","Wheelset_Front","Axle_0"),("WheelRear","Wheelset_Rear","Axle_1"),("RodLeft","Rod_Left","SideRod_-1"),("RodRight","Rod_Right","SideRod_1"),("Vein","Vein_WPO","Vein_WPO")]
moving={name for _,name,_ in pairs}
groups=[("Body",[o for o in objs if o.name not in moving],Vector((0,0,0)))]
for key,name,pivot in pairs:
    o=b.data.objects[name];p=b.data.objects[pivot]
    assert o in objs
    groups.append((key,[o],p.matrix_world.translation.copy()))
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\rigid_preview_export")
out.mkdir(parents=True,exist_ok=True)
manifest={}
for key,group,pivot in groups:
    copies=[]
    for o in group:
        eo=o.evaluated_get(dg)
        me=b.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
        me.transform(Matrix.Translation(-pivot)@eo.matrix_world)
        mo=b.data.objects.new(o.name+"_Preview",me);b.context.scene.collection.objects.link(mo);copies.append(mo)
    b.ops.object.select_all(action="DESELECT")
    for o in copies:o.select_set(True)
    b.context.view_layer.objects.active=copies[0]
    if len(copies)>1:b.ops.object.join()
    obj=b.context.object
    name="SM_Forgebox_Loco07_Preview_"+key
    obj.name=name;obj.data.name=name;obj.matrix_world=Matrix.Identity(4)
    bounds=[(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]
    p=out/(name+".fbx")
    b.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={"MESH"},apply_unit_scale=True,apply_scale_options="FBX_SCALE_ALL",axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="AUTO",add_leaf_bones=False)
    manifest[key]={"file":str(p),"pivot_blender_m":list(pivot),"pivot_ue_cm":[100*pivot.x,-100*pivot.y,100*pivot.z],"bounds_m":bounds,"vertices":len(obj.data.vertices),"materials":[s.material.name if s.material else "" for s in obj.material_slots],"colors":[a.name for a in obj.data.color_attributes]}
    print("HOE RIGID EXPORT",key,manifest[key])
    b.data.objects.remove(obj,do_unlink=True)
(out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
assert sum(m["vertices"] for m in manifest.values())==263806,manifest
