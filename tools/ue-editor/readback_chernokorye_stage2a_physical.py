"""Read-only delayed reopened East street physical proof from the exact saved manifest."""
import unreal as u,json,math,os
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
def clean():return not(list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages()))
assert clean()
saved=json.loads((D/"manual_posad_stage2a_saved.json").read_text(encoding="utf8"));assert saved["status"]=="STAGE2A_SAVED_PASS";r=saved["proof"]
O=u.Vector(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;theta=math.radians(YAW);c,s=math.cos(theta),math.sin(theta);V=u.Vector
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
actors=list(sub.get_all_level_actors());A={a.get_actor_label():a for a in actors}
f=A["C1Stage2A_FittedStone"];oldf=A["C1Pilot_Foundations"];road=A["C1Stage2A_EastStreet"];oldroad=A["C1Pilot_Street"]
assert road.get_editor_property("last_build_valid")
sm=f.get_component_by_class(u.StaticMeshComponent).get_editor_property("static_mesh");assert not u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm).get_editor_property("enabled")
assert sm.get_editor_property("body_setup").get_editor_property("collision_trace_flag")==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
others=[a for a in actors if a!=f]
def trace(x,y,ignore,zhi=180,zlo=-180,tc=False):
 rr=u.SystemLibrary.line_trace_single(w,at(x,y,zhi),at(x,y,zlo),u.TraceTypeQuery.ECC_VISIBILITY,tc,ignore,u.DrawDebugTrace.NONE,True)
 h=rr[1] if isinstance(rr,tuple)else rr;return h.to_tuple() if h and h.to_tuple()[0] else None
max_error=0.;count=0
for q in r["support_probe_records"]:
 x,y=q["xy"];z=q["z"];targets=[]
 if q["kind"]=="threshold":
  target=A[q["threshold_simple_hit"]["actor"]];targets.append((target,z,[a for a in actors if a!=target]))
  top=q["expected_visible_z"];who=A[q["union_simple_hit"]["actor"]];targets.append((who,top,[a for a in actors if a not in (target,f)]))
 else:
  target=A[q["support_hit"]["actor"]];targets.append((target,z,[a for a in actors if a!=target]))
  if "union_hit" in q:
   who=A[q["union_hit"]["actor"]];targets.append((who,q["expected_visible_z"],[a for a in actors if a not in (who,f)]))
 for a,ez,ignored in targets:
  for tc in (False,True):
   h=trace(x,y,ignored,ez+.25,ez-.25,tc);assert h and h[9]==a,(q,tc)
   err=abs(local(h[5])[2]-ez);assert err<.025,(q,tc,err);max_error=max(max_error,err);count+=1
 if q["kind"] in ("tread","landing","approach_ramp"):
  h=trace(x,y,[],z+.25,z-.25);assert h and h[9]==target and abs(local(h[5])[2]-z)<.025,(q,"world top")
plan=json.loads((R/"docs/w04/chernokorye-lower-posad-stage2-porch-options.json").read_text(encoding="utf8"));houses={x["id"]:x for x in r["houses"]}
for q in plan:
 X,Y,_=q["root_local_xyz"];ang=math.radians(q["yaw_world_deg"]-YAW);a,b=math.cos(ang),math.sin(ang);W,L=q["whole_dimensions_m"];d=2.38 if q["id"].endswith("A")else 2.66;front=-L/2
 def pos(x,y):return X+x*a-y*b,Y+x*b+y*a
 z=houses[q["id"]]["actual_root_z"]+.20+1.12;aa=at(*pos(d,front-.65),z);bb=at(*pos(d,front+1.5),z)
 rr=u.SystemLibrary.capsule_trace_single(w,aa,bb,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
 h=rr[1]if isinstance(rr,tuple)else rr;assert not(h and h.to_tuple()[0]),("door",q["id"])
for lat in (-2.4,0,2.4):
 h0=trace(32.9,12.4+lat,[a for a in actors if a!=oldroad]);h1=trace(33.1,12.4+lat,[a for a in actors if a!=road]);assert h0 and h1 and abs(local(h0[5])[2]-local(h1[5])[2])<.06,("road seam",lat)
for lat in (-4.2,-3.,3.,4.2):
 h0=trace(32.99,12.4+lat,[a for a in actors if a!=oldf]);h1=trace(33.01,12.4+lat,[a for a in actors if a!=f]);assert h0 and h1 and abs(local(h0[5])[2]-local(h1[5])[2])<.025,("paver seam",lat)
assert clean()
out=dict(status="STAGE2A_RELOADED_PHYSICAL_PASS",support_traces=count,max_error_cm=max_error*100,doors=4,road_seams=3,paver_seams=4,no_save=True)
(D/"manual_posad_stage2a_reloaded_physical.json").write_text(json.dumps(out,indent=2),encoding="utf8");print("STAGE2A RELOADED PHYSICAL PASS",out)
