"""Read-only export fixed turnout and 5 separate actuators. Manifest includes exact A/B poses."""
import bpy as b,json
from mathutils import Matrix,Vector
from pathlib import Path
assert b.data.filepath.endswith("Turnout.blend")
scene=b.context.scene
names={"BladeStraight":"Blade straight","BladeBranch":"Blade branch","Crossing":"Swing crossing","Lever":"Lever","Stretcher":"Stretcher"}
reflect=Matrix.Diagonal((1.,-1.,1.))
def pos(v):return [100*v.x,-100*v.y,100*v.z]
scene.frame_set(41);b.context.view_layer.update()
end={key:b.data.objects[name].matrix_world.copy() for key,name in names.items()}
scene.frame_set(1);b.context.view_layer.update()
start={key:b.data.objects[name].matrix_world.copy() for key,name in names.items()}
allmesh=[o for o in scene.objects if o.type=="MESH" and not any(c.name.startswith("99") for c in o.users_collection)]
def parent_group(o):
    p=o.parent
    while p:
        for key,name in names.items():
            if p.name==name:return key
        p=p.parent
    return "Fixed"
groups={k:[o for o in allmesh if parent_group(o)==k] for k in ["Fixed",*names]}
assert all(groups.values())
dg=b.context.evaluated_depsgraph_get()
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\turnout_preview_export")
out.mkdir(parents=True,exist_ok=True)
manifest={}
for key,group in groups.items():
    pivot=start[key].translation if key!="Fixed" else Vector((0,0,0))
    copies=[]
    for o in group:
        eo=o.evaluated_get(dg)
        me=b.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
        me.transform(Matrix.Translation(-pivot)@eo.matrix_world)
        mo=b.data.objects.new(o.name+"_Preview",me);scene.collection.objects.link(mo);copies.append(mo)
    b.ops.object.select_all(action="DESELECT")
    for o in copies:o.select_set(True)
    b.context.view_layer.objects.active=copies[0]
    if len(copies)>1:b.ops.object.join()
    obj=b.context.object
    name="SM_Forgebox_TurnoutPreview_"+key
    obj.name=name;obj.data.name=name;obj.matrix_world=Matrix.Identity(4)
    bounds=[(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]
    p=out/(name+".fbx")
    b.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={"MESH"},apply_unit_scale=True,apply_scale_options="FBX_SCALE_ALL",axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="AUTO",add_leaf_bones=False,mesh_smooth_type="FACE")
    delta=(reflect@end[key].to_3x3()@start[key].to_3x3().inverted()@reflect).to_quaternion() if key!="Fixed" else Matrix.Identity(3).to_quaternion()
    endpivot=end[key].translation if key!="Fixed" else pivot
    manifest[key]={"file":str(p),"bounds_m":bounds,"start_pivot_ue_cm":pos(pivot),"end_pivot_ue_cm":pos(endpivot),"delta_quat_ue_xyzw":[delta.x,delta.y,delta.z,delta.w],"vertices":len(obj.data.vertices),"materials":[s.material.name if s.material else "" for s in obj.material_slots]}
    print("HOE TURNOUT EXPORT",key,manifest[key])
    b.data.objects.remove(obj,do_unlink=True)
(out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
