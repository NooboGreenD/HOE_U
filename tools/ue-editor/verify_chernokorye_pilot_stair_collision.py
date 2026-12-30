"""Read-only stair diagnosis by default; optional candidate-only precise collision proxy."""
import math,json,os,hashlib
from pathlib import Path
import unreal as u
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
action=os.environ.get("HOE_C1_STAIR_ACTION","preflight");assert action in ("preflight","repair","repair2","readback")
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
old=json.loads((D/"manual_posad_pilot_result.json").read_text(encoding="utf8"))
v2=json.loads((D/"manual_posad_lookdev_result.json").read_text(encoding="utf8"))
O=u.Vector(-2337128.629,-856211.793,3671.268);a=math.radians(74.61460876464841);c,s=math.cos(a),math.sin(a);V=u.Vector
def at(x,y,z):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):
 x,y=(v.x-O.x)/100,(v.y-O.y)/100
 return x*c+y*s,y*c-x*s,(v.z-O.z)/100
actors=sub.get_all_level_actors()
foundation=next(a for a in actors if a.get_actor_label()=="C1Pilot_Foundations")
comp=foundation.get_component_by_class(u.StaticMeshComponent)
G=lambda o,p:o.get_editor_property(p);S=lambda o,p,v:o.set_editor_property(p,v)
mesh=G(comp,"static_mesh");path="/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev"
src=path+"/Meshes/SM_W04_ManualPilot_StreetscapeV2";dest=path+"/Collision/SM_W04_ManualPilot_StreetscapeV2_Collision"
assert mesh.get_path_name().split(".")[0]==src
smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);eal=u.EditorAssetLibrary
pts=[]
homes={h["id"]:h for h in old["homes"]}
for step in v2["steps"]:
 h=homes[step["id"]];dx,dy,z=h["door"];f=h["front"];rise=step["rise_cm"]/100;dr=step["tread_cm"]/100
 for i in range(step["count"]):
  x,y=(dx+.74+(i+.5)*dr,f+.68) if h["side"]==-1 else (dx,f-(i+.5)*dr)
  pts.append((h["id"],x,y,z-rise*(i+1)))
assert len(pts)==66
def measure():
 out=[]
 for id,x,y,z in pts:
  rr=u.SystemLibrary.line_trace_single(w,at(x,y,z+.30),at(x,y,z-.30),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
  h=rr[1] if isinstance(rr,tuple)else rr
  rec=dict(id=id,x=x,y=y,expected_z=z)
  if h and h.to_tuple()[0]:
   hit=h.to_tuple();p=local(hit[5]);rec.update(error_cm=abs((p[2]-z)*100),actual_z=p[2],actor=hit[9].get_actor_label() if hit[9] else None,component=hit[10].get_name() if hit[10] else None)
  else:rec.update(error_cm=None)
  out.append(rec)
 return out
def score(out):return sum(r["error_cm"] is not None and r["error_cm"]<=.25 for r in out)
before=measure();report=dict(action=action,before=before,score_before=score(before),saved=False)
if action=="repair":
 assert not eal.does_asset_exist(dest)
 physical=Path(r"E:/HOE_5/HOE_U/HOE/Content/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Meshes/SM_W04_ManualPilot_StreetscapeV2.uasset")
 backup=D/"BeforeExactStairCollision_StreetscapeV2.uasset"
 assert backup.exists() and hashlib.sha256(physical.read_bytes()).digest()==hashlib.sha256(backup.read_bytes()).digest()
 assert G(mesh,"complex_collision_mesh") is None
 proxy=eal.duplicate_asset(src,dest);assert proxy
 n=smes.get_nanite_settings(proxy);S(n,"enabled",False);smes.set_nanite_settings(proxy,n,True);assert not G(smes.get_nanite_settings(proxy),"enabled")
 assert proxy.get_num_triangles(0)==mesh.get_num_triangles(0)
 S(mesh,"complex_collision_mesh",proxy);assert G(mesh,"complex_collision_mesh")==proxy
 S(G(mesh,"body_setup"),"collision_trace_flag",u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 comp.set_static_mesh(None);comp.set_static_mesh(mesh);comp.set_collision_profile_name("BlockAll")
 after=measure();report.update(after=after,score_after=score(after),proxy_triangles=proxy.get_num_triangles(0))
 improved=score(after)>score(before) and all(a["error_cm"] is not None and (b["error_cm"] is None or a["error_cm"]<=max(.25,b["error_cm"]+.01)) for a,b in zip(after,before))
 if improved:
  assert eal.save_loaded_asset(proxy,False)
  assert eal.save_loaded_asset(mesh,False)
  report["saved"]=True
if action=="repair2":
 # Direct precise collision instead of relying on Nanite fallback or external proxy.
 proxy=G(mesh,"complex_collision_mesh");assert proxy and proxy.get_path_name().split(".")[0]==dest
 report["before_collision_profile"]=str(comp.get_collision_profile_name());report["before_collision_enabled"]=str(comp.get_collision_enabled())
 report["before_trace_flag"]=str(G(G(mesh,"body_setup"),"collision_trace_flag"))
 S(mesh,"complex_collision_mesh",None)
 S(G(mesh,"body_setup"),"collision_trace_flag",u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 n=smes.get_nanite_settings(mesh);S(n,"enabled",False);smes.set_nanite_settings(mesh,n,True);assert not G(smes.get_nanite_settings(mesh),"enabled")
 S(G(mesh,"body_setup"),"collision_trace_flag",u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 comp.set_static_mesh(None);comp.set_static_mesh(mesh);comp.set_collision_profile_name("BlockAll")
 after=measure();report.update(after=after,score_after=score(after),after_trace_flag=str(G(G(mesh,"body_setup"),"collision_trace_flag")))
 if all(a["error_cm"] is not None and a["actor"]=="C1Pilot_Foundations" for a in after) and score(after)>=53:
  assert eal.save_loaded_asset(mesh,False);report["saved"]=True
if action=="readback":
 assert (G(mesh,"complex_collision_mesh") and G(mesh,"complex_collision_mesh").get_path_name().split(".")[0]==dest) or not G(smes.get_nanite_settings(mesh),"enabled")
report["map_saved"]=False;(D/("pilot_stair_collision_"+action+".json")).write_text(json.dumps(report,indent=2),encoding="utf8");print("PILOT TREADS",action,score(before),report.get("score_after"),report["saved"])
