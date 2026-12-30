"""Read-only Blender export of authoring modules; original input .blend never saved."""
import bpy as b,json
from mathutils import Matrix,Vector
from pathlib import Path
assert b.data.filepath.endswith("Straight.blend")
collection=b.data.collections["4 metres"]
objs=[o for o in collection.all_objects if o.type=="MESH"]
rail=[o for o in objs if o.name.startswith("Rail")]
sleeper=[o for o in objs if not o.name.startswith("Rail") and abs(o.matrix_world.translation.x-.25)<.01]
assert len(rail)==2 and len(sleeper)==11
groups=[("Full4m",objs,Vector((0,0,0))),("RailPair4m",rail,Vector((0,0,0))),("SleeperFasteners",sleeper,Vector((.25,0,0)))]
dg=b.context.evaluated_depsgraph_get()
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\track_preview_export")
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
    b.ops.object.join()
    obj=b.context.object
    name="SM_Forgebox_TrackPreview_"+key
    obj.name=name;obj.data.name=name;obj.matrix_world=Matrix.Identity(4)
    bounds=[(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]
    p=out/(name+".fbx")
    b.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={"MESH"},apply_unit_scale=True,apply_scale_options="FBX_SCALE_ALL",axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="AUTO",add_leaf_bones=False,mesh_smooth_type="FACE")
    manifest[key]={"file":str(p),"bounds_m":bounds,"vertices":len(obj.data.vertices),"materials":[s.material.name if s.material else "" for s in obj.material_slots]}
    print("HOE TRACK EXPORT",key,manifest[key])
    b.data.objects.remove(obj,do_unlink=True)
(out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
