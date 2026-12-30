"""Read-only W04 survey in visible Province_West editor. No map save, no Play."""
import json, math, os, traceback
from pathlib import Path
import unreal as u
ROOT=Path("D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
OUT=ROOT/"city_live_survey.json"
OX,OY,OZ=-2314473.044,-905127.998,11962.568
A=math.radians(102.35445404); C,S=math.cos(A),math.sin(A)
def local(v):
 x,y=(v.x-OX)/100,(v.y-OY)/100
 return [round(x*C+y*S,4),round(y*C-x*S,4),round((v.z-OZ)/100,4)]
def world(x,y,z):
 return u.Vector(OX+100*(x*C-y*S), OY+100*(x*S+y*C), OZ+100*z)
def vec(v):return [v.x,v.y,v.z]
def dirty():
 a=u.EditorLoadingAndSavingUtils
 return sorted(p.get_path_name() for p in list(a.get_dirty_map_packages())+list(a.get_dirty_content_packages()))
def run():
 ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
 lv=u.get_editor_subsystem(u.LevelEditorSubsystem)
 assert not lv.is_in_play_in_editor()
 assert ed.get_editor_world().get_path_name()=="/Game/HOE/Maps/Province_West.Province_West"
 bef=dirty(); print("CHERNOKORYE_SURVEY_START",bef)
 wp=u.WorldPartitionBlueprintLibrary; val=wp.get_actor_descs()
 descs=val[1] if isinstance(val,tuple) else val
 rows=[]; ids=[]
 # Geographic bounds in the historical local gate frame; first survey includes quarry and city.
 for d in descs:
  b=d.get_editor_property("bounds"); p,q=b.get_editor_property("min"),b.get_editor_property("max")
  corners=[local(u.Vector(x,y,z)) for x in (p.x,q.x) for y in (p.y,q.y) for z in (p.z,q.z)]
  mn=[min(k[i] for k in corners) for i in range(3)]; mx=[max(k[i] for k in corners) for i in range(3)]
  if mx[0]<-320 or mn[0]>1250 or mx[1]<-520 or mn[1]>500:continue
  label=str(d.get_editor_property("label")); cls=d.get_editor_property("native_class").get_name()
  package=str(d.get_editor_property("actor_package"))
  rows.append({"label":label,"class":cls,"package":package,"min_local":mn,"max_local":mx})
  if label.startswith(("W04_","C1_","West_River_","Station_castle")) or cls in ("Landscape","LandscapeStreamingProxy"):
   ids.append(d.get_editor_property("guid"))
 (ROOT/"city_wp_descriptors.json").write_text(json.dumps(rows,ensure_ascii=False),encoding="utf-8")
 print("CHERNOKORYE_SURVEY_DESCRIPTORS",len(rows),"load",len(ids))
 wp.load_actors(ids)
 print("CHERNOKORYE_SURVEY_LOADED")
 acts=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
 loaded=[]
 for a in acts:
  name=a.get_actor_label(); cls=a.get_class().get_name()
  if not (name.startswith(("W04_","C1_","West_River_","Station_castle")) or cls in ("Landscape","LandscapeStreamingProxy")):continue
  center,extent=a.get_actor_bounds(False)
  meshes=[]
  for comp in a.get_components_by_class(u.StaticMeshComponent):
   mesh=comp.static_mesh
   if mesh:
    try:
     b=mesh.get_bounding_box()
     meshes.append({"asset":mesh.get_path_name(),"local_min":vec(b.min),"local_max":vec(b.max),"scale":vec(comp.get_world_transform().scale3d)})
    except Exception: meshes.append({"asset":mesh.get_path_name()})
  loaded.append({"label":name,"class":cls,"package":a.get_package().get_path_name(),"pos":local(a.get_actor_location()),"bounds_center":local(center),"bounds_extent_cm":vec(extent),"meshes":meshes})
 cam=world(740,-360,150)
 look=world(245,0,-25)
 ed.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,look))
 aft=dirty()
 OUT.write_text(json.dumps({"world":ed.get_editor_world().get_path_name(),"actors":loaded,"dirty_before":bef,"dirty_after":aft,"camera":[vec(cam),vec(look)]},ensure_ascii=False,indent=2),encoding="utf-8")
 print("CHERNOKORYE_SURVEY_DONE",len(loaded),"dirty",aft)
try:run()
except Exception:
 (ROOT/"city_live_error.txt").write_text(traceback.format_exc(),encoding="utf8")
 u.log_error(traceback.format_exc())
