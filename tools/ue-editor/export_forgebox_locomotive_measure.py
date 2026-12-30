import bpy as b
from mathutils import Matrix,Vector
from pathlib import Path
src=b.data.filepath
assert src.endswith("VeinLocomotive_07_rigid.blend"),src
dg=b.context.evaluated_depsgraph_get()
objs=[o for o in b.context.scene.objects if o.type=='MESH' and not any(c.name.startswith(('98 ','99 ')) for c in o.users_collection)]
assert len(objs)>100
copies=[]
for o in objs:
    eo=o.evaluated_get(dg)
    me=b.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
    me.transform(eo.matrix_world)
    mo=b.data.objects.new(o.name+"_Measure",me)
    b.context.scene.collection.objects.link(mo);copies.append(mo)
b.ops.object.select_all(action='DESELECT')
for o in copies:o.select_set(True)
b.context.view_layer.objects.active=copies[0]
b.ops.object.join()
obj=b.context.object
obj.name="SM_Forgebox_VeinLocomotive_Measure07"
obj.data.name=obj.name
obj.matrix_world=Matrix.Identity(4)
print("HOE MEASURE MODEL", len(objs),len(obj.data.vertices), tuple(obj.dimensions), [(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)])
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\measure_export\SM_Forgebox_VeinLocomotive_Measure07.fbx")
out.parent.mkdir(parents=True,exist_ok=True)
b.ops.export_scene.fbx(filepath=str(out),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False)
print("HOE MEASURE EXPORT",out,out.stat().st_size)

