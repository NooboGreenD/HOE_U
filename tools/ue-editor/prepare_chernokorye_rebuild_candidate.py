"""New working candidate on the copied W04 Landscape, not a production map edit."""
import unreal as u, math, json, os, traceback
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
SRC="/Game/HOE/Maps/Chernokorye_CityBuilding"
DST="/Game/HOE/Maps/Chernokorye_RebuildCandidate"
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
assert (D/"manifest.json").exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor()
assert u.EditorAssetLibrary.does_asset_exist(SRC)
assert not u.EditorAssetLibrary.does_asset_exist(DST),"Candidate already exists; inspect before reuse"
assert level.new_level_from_template(DST,SRC)
w=ue.get_editor_world();assert w.get_path_name().split(".")[0]==DST
V=u.Vector
# H07 local hero alignment, world-space existing (no scaled or moved original).
O=V(-2337128.629,-856211.793,3671.268)
A=math.radians(74.61460876464841);c,s=math.cos(A),math.sin(A)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):
 x,y=(v.x-O.x)/100,(v.y-O.y)/100
 return [x*c+y*s,y*c-x*s,(v.z-O.z)/100]
actors=sub.get_all_level_actors()
land=[a for a in actors if isinstance(a,u.LandscapeProxy)]
assert land,"No copied live terrain"
ign=[a for a in actors if a not in land]
def trace(x,y,ignore):
 p=at(x,y);hit=u.SystemLibrary.line_trace_single(w,p+V(0,0,18000),p-V(0,0,18000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
 h=hit[1] if isinstance(hit,tuple) else hit
 if not h:return None
 z=h.to_tuple()
 if not z[0]:return None
 comp=z[10] if len(z)>10 else None
 own=comp.get_owner() if comp and hasattr(comp,"get_owner") else None
 return {"pos":local(z[5]),"actor":own.get_actor_label() if own else "?"}
grid=[]
for i in range(-38,39,2):
 for j in range(-18,37,2):
  grid.append({"x":i,"y":j,"terrain":trace(i,j,ign),"top":trace(i,j,[])})
# Existing candidate copy is an isolated terrain reference with former Forgebox experiments, not main map.
report={"world":w.get_path_name(),"source":SRC,"layout_frame":{"origin_cm":[O.x,O.y,O.z],"yaw":74.61460876464841},"landscape_labels":[a.get_actor_label() for a in land],"actors_before":[{"label":a.get_actor_label(),"class":a.get_class().get_name(),"loc":local(a.get_actor_location())} for a in actors],"grid":grid,"missing":sum(1 for g in grid if not g["terrain"])}
(D/"pilot_candidate_ground.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
assert report["missing"]==0,"Candidate terrain does not cover original H07 position; preserve copy, no place"
cam=at(25,25,11)
aim=at(0,8,2)
ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
# Candidate level save only; original untouched. No actor edits yet.
assert level.save_current_level()
print("CHERNOKORYE_REBUILD_CANDIDATE_READY",DST,len(grid),len(land),len(actors))
