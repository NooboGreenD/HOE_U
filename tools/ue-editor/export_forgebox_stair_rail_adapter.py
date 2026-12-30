"""Create only a separate flat rail adapter from the authored sloped Rail; original .blend never saved."""
import bpy as b,math,json,bmesh
from pathlib import Path
from mathutils import Matrix,Vector
assert b.data.filepath.endswith("StoneStairs_02.blend")
src=b.data.objects["Rail"];dg=b.context.evaluated_depsgraph_get();m=b.data.meshes.new_from_object(src.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
m.transform(Matrix.Rotation(math.atan2(.17,.4),4,"Y"))
lo=Vector([min(v.co[i] for v in m.vertices) for i in range(3)]);hi=Vector([max(v.co[i] for v in m.vertices) for i in range(3)]);mid=(lo+hi)*.5
m.transform(Matrix.Translation(-mid));m.update()
bm=bmesh.new();bm.from_mesh(m);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
bounds=[min(v.co[i] for v in m.vertices) for i in range(3)],[max(v.co[i] for v in m.vertices) for i in range(3)]
size=[bounds[1][i]-bounds[0][i] for i in range(3)]
assert size[0]>.9 and .04<size[1]<.1 and .02<size[2]<.14,(size,bounds)
name="SM_StairRailStraightAdapter";obj=b.data.objects.new(name,m);b.context.scene.collection.objects.link(obj)
b.ops.object.select_all(action="DESELECT");obj.select_set(True);b.context.view_layer.objects.active=obj
out=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\stair_rail_adapter_export");out.mkdir(exist_ok=True)
path=out/(name+".fbx");assert not path.exists()
b.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={"MESH"},use_mesh_modifiers=False,axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",bake_anim=False,mesh_smooth_type="FACE",use_tspace=True,path_mode="STRIP",add_leaf_bones=False)
info=dict(fbx=path.name,size_m=size,bounds_local_m=bounds,materials=[s.material.name for s in obj.material_slots],source="StoneStairs_02.blend:Rail, flattened by +atan2(0.17,0.40) around Y, centered",triangles=len(m.polygons))
(out/"manifest.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
print("HOE STAIR RAIL ADAPTER PASS",info)