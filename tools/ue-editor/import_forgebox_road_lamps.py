"""Staged, unexecuted. Independent profile lamp FBX import only, reuse read-only proven StandardRail materials."""
import unreal as u,json,math
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RoadNaturalQATest" in w.get_path_name() and not level.is_in_play_in_editor()
src=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\RoadLamps");man=json.loads((src/"manifest.json").read_text(encoding="utf-8-sig"))
BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps"
assert not eal.does_directory_exist(BASE) or not eal.list_assets(BASE,recursive=True),"Refuse replacing existing candidate lamps"
matbase="/Game/HOE/Art/Transportation/Forgebox/StandardRail/Materials/M_StdRail_"
materials={k:u.load_asset(matbase+k) for m in man.values() for k in m["material_slots"]};assert all(materials.values())
def imp(m,force,yaw,replace=False):
    ui=u.FbxImportUI()
    for k,v in (("import_mesh",True),("import_as_skeletal",False),("import_materials",False),("import_textures",False),("automated_import_should_detect_type",False),("mesh_type_to_import",u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,"static_mesh_import_data")
    for k,v in (("combine_meshes",True),("import_uniform_scale",1.),("convert_scene",True),("convert_scene_unit",True),("force_front_x_axis",force),("import_rotation",u.Rotator(yaw=yaw)),("auto_generate_collision",False),("normal_import_method",u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
    task=u.AssetImportTask();name=Path(m["file"]).stem
    for k,v in (("filename",str(src/m["file"])),("destination_path",BASE),("destination_name",name),("automated",True),("replace_existing",replace),("save",False),("options",ui),("factory",u.FbxFactory())):S(task,k,v)
    assets.import_asset_tasks([task]);a=u.load_asset(BASE+"/"+name);assert a;return a
def err(mesh,m,sign):
    lo,hi=m["bounds_source_m"];expect=[100*x for x in lo+hi]
    if sign<0:expect[1],expect[4]=-expect[4],-expect[1]
    b=mesh.get_bounding_box();got=[b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z]
    return max(abs(a-c) for a,c in zip(expect,got))
result={}
for key in ("Cobbled","Gravel","Dirt"):
    m=man[key];mesh=imp(m,True,90.)
    best=min((err(mesh,m,sign),sign) for sign in (-1,1))
    if best[0]>.6:
        # Only the just-created candidate, unsaved; verified standard convention may vary for source axes.
        mesh=imp(m,True,0.,replace=True);best=min((err(mesh,m,sign),sign) for sign in (-1,1))
    assert best[0]<=.6,(key,best)
    sign=best[1];b=mesh.get_bounding_box();assert abs(b.min.z)<.1
    used=[]
    for i,slot in enumerate(G(mesh,"static_materials")):
        options=(str(G(slot,"material_slot_name")),str(G(slot,"imported_material_slot_name")))
        mat=next((k for k in options if k in materials),None);assert mat,options;mesh.set_material(i,materials[mat]);used.append(mat)
    assert set(used)==set(m["material_slots"]),(key,used)
    ex,ey,ez=m["emitter_source_m"];emitter=(100*ex,100*ey*sign,100*ez);assert b.min.y<emitter[1]<b.max.y and b.min.z<emitter[2]<b.max.z
    result[key]={"mesh":mesh.get_path_name(),"emitter_local_cm":emitter,"arm_towards_local_y_sign":1 if emitter[1]>0 else -1,"minimum_from_center_cm":100*m["minimum_from_road_center_m"],"bounds_error_cm":best[0],"slots":used}
    assert eal.save_loaded_asset(mesh,False)
    print("HOE ROAD LAMP IMPORT PASS",key,result[key])
print("HOE ROAD LAMPS IMPORT THREE PROFILE VARIANTS PASS",json.dumps(result))
