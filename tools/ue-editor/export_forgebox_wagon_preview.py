"""Read-only R479 family export: body, independent wheelsets/couplings, and passenger safety bars."""
import bpy as b, json, hashlib, math
from pathlib import Path
from mathutils import Matrix,Vector
root=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\narrow_gauge_wagons\R479")
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\wagon_preview_export");out.mkdir(parents=True,exist_ok=True)
manifest={}
def pos(v):return [100*v.x,-100*v.y,100*v.z]
for kind in ("Ore","Water","Timber","Freight","Passenger"):
    src=root/kind/(kind+".blend");digest=hashlib.sha256(src.read_bytes()).hexdigest()
    b.ops.wm.open_mainfile(filepath=str(src));sc=b.context.scene;sc.frame_set(1)
    names={"WheelFront":b.data.objects["Axle_0"],"WheelRear":b.data.objects["Axle_1"],"LinkFront":b.data.objects["Link_Front"],"LinkRear":b.data.objects["Link_Rear"]}
    if kind=="Passenger":
        bars=sorted([o for o in sc.objects if o.type=="EMPTY" and o.name.startswith("Entry bar")],key=lambda o:o.name);assert len(bars)==2
        names["EntryBar1"],names["EntryBar2"]=bars
    for o in names.values():o.rotation_euler.y=0.
    b.context.view_layer.update()
    keys={o:key for key,o in names.items()}
    objects=[o for o in sc.objects if o.type=="MESH" and not any(c.name.startswith("99") for c in o.users_collection) and not o.name.startswith("Studio")]
    def group(o):
        p=o.parent
        while p:
            if p in keys:return keys[p]
            p=p.parent
        return "Body"
    groups={key:[o for o in objects if group(o)==key] for key in ["Body",*names]}
    assert all(groups.values()),(kind,[(key,len(v)) for key,v in groups.items()])
    dg=b.context.evaluated_depsgraph_get();entry={}
    for key,grouped in groups.items():
        pivot=names[key].matrix_world.translation.copy() if key!="Body" else Vector((0,0,0))
        copies=[]
        for o in grouped:
            eo=o.evaluated_get(dg);me=b.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
            me.transform(Matrix.Translation(-pivot)@eo.matrix_world)
            mo=b.data.objects.new(o.name+"_Preview",me);sc.collection.objects.link(mo);copies.append(mo)
        b.ops.object.select_all(action="DESELECT")
        for o in copies:o.select_set(True)
        b.context.view_layer.objects.active=copies[0]
        if len(copies)>1:b.ops.object.join()
        obj=b.context.object
        name="SM_Forgebox_Wagon_"+kind+"_"+key;obj.name=name;obj.data.name=name;obj.matrix_world=Matrix.Identity(4)
        bounds=[(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]
        p=out/(name+".fbx")
        b.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={"MESH"},apply_unit_scale=True,apply_scale_options="FBX_SCALE_ALL",axis_forward="-Y",axis_up="Z",bake_anim=False,path_mode="AUTO",add_leaf_bones=False,mesh_smooth_type="FACE")
        m={"file":str(p),"pivot_ue_cm":pos(pivot),"bounds_m":bounds,"vertices":len(obj.data.vertices),"materials":[s.material.name if s.material else "" for s in obj.material_slots]}
        if key.startswith("EntryBar"):m["open_y_degrees"]=90*names[key]["lift_Y_sign"]
        entry[key]=m
        print("HOE WAGON EXPORT",kind,key,len(obj.data.vertices),m["pivot_ue_cm"],flush=True)
        b.data.objects.remove(obj,do_unlink=True)
    for k in ("WheelFront","WheelRear"):assert abs(entry[k]["pivot_ue_cm"][2]-47.9)<.001
    for k in ("LinkFront","LinkRear"):assert abs(entry[k]["pivot_ue_cm"][2]-84.5)<.001
    assert hashlib.sha256(src.read_bytes()).hexdigest()==digest
    manifest[kind]={"source_hash":digest,"parts":entry,"wheel_radius_cm":47.9,"tread_centers_cm":85.,"coupler_pin_height_cm":84.5}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print("HOE WAGON EXPORT PASS",kind,len(entry),flush=True)
print("HOE WAGON FAMILY EXPORT PASS",len(manifest),sum(len(x["parts"]) for x in manifest.values()),flush=True)