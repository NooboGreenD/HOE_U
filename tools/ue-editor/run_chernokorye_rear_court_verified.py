"""Delayed exact physical preflight/assembly and reload of one candidate-only courtyard."""
import unreal as u,os,json,runpy,re,traceback,time
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1" and os.environ.get("HOE_C1_STAGE2A_OWNER_VISUAL_APPROVED")=="1"
R=Path(r"E:/HOE_5/HOE_U/tools/ue-editor");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
normalize=lambda s:re.sub(r"0x[0-9A-Fa-f]+","0xADDR",str(s));G=lambda a,p:a.get_editor_property(p)
def snap(a):
 rows=[]
 for c in a.get_components_by_class(u.SceneComponent):
  row=[c.get_name(),c.get_class().get_path_name(),normalize(c.get_world_transform())]
  if isinstance(c,u.StaticMeshComponent):
   m=G(c,"static_mesh");row += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]]
   if isinstance(c,u.InstancedStaticMeshComponent):
    n=c.get_instance_count();row += [n,[normalize(c.get_instance_transform(i,False)) for i in range(n)]]
  if isinstance(c,u.LightComponent):
   props={}
   for k in ("intensity","light_color","temperature","use_temperature","cast_shadows","attenuation_radius","source_radius","source_length"):
    try:props[k]=normalize(G(c,k))
    except Exception:pass
   row += [props]
  rows.append(row)
 return [a.get_actor_label(),a.get_class().get_path_name(),normalize(a.get_actor_transform()),sorted(rows,key=lambda x:x[0])]
def actors():return {a.get_name():snap(a) for a in sub.get_all_level_actors()}
mode=os.environ.get("HOE_C1_REAR_COURT_WRAPPER_MODE","preflight");assert mode in ("preflight","assemble","readback")
os.environ["HOE_C1_REAR_MAIN_ONLY"]="1";expected_spurs=0
u.EditorPythonScripting.set_keep_python_script_alive(True)
state={"handle":None,"start":time.monotonic(),"phase":0,"before":None,"finish":None,"busy":False}
def stop():
 if state["handle"] is not None:u.unregister_slate_post_tick_callback(state["handle"]);state["handle"]=None
 u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
 if state["busy"] or time.monotonic()-state["start"]<8:return
 state["busy"]=True
 try:
  if state["phase"]==0:
   before=actors();state["before"]=before
   east=json.loads((D/"manual_posad_stage2a_saved_snapshot.json").read_text(encoding="utf8"));assert all(before.get(k)==v for k,v in east.items())
   if mode=="readback":
    expected=json.loads((D/"manual_rear_court_saved_snapshot.json").read_text(encoding="utf8"));assert before==expected
    os.environ["HOE_C1_REAR_COURT_ACTION"]="readback";runpy.run_path(str(R/"assemble_chernokorye_rear_court_manual.py"),run_name="__main__")
    assert actors()==before;stop();return
   assert before==east
   os.environ["HOE_C1_RAIL_CHECK_AREA"]="rear";runpy.run_path(str(R/"verify_chernokorye_stage2a_rail_exclusion.py"),run_name="__main__")
   os.environ["HOE_C1_REAR_COURT_ACTION"]="preflight";runpy.run_path(str(R/"assemble_chernokorye_rear_court_manual.py"),run_name="__main__");assert actors()==before
   if mode=="preflight":stop();return
   os.environ["HOE_C1_REAR_COURT_ACTION"]="assemble";os.environ["HOE_C1_STAGE2A_RAIL_EXCLUSION_VERIFIED"]="1";os.environ["HOE_C1_REAR_COURT_DEFER_VERIFY"]="1"
   ns=runpy.run_path(str(R/"assemble_chernokorye_rear_court_manual.py"),run_name="__main__");fn=ns.get("finish_physical_checks");assert callable(fn);state["finish"]=fn
   state["phase"]=1;state["start"]=time.monotonic();return
  state["finish"]()
  report=json.loads((D/"manual_rear_court_assembled_unsaved.json").read_text(encoding="utf8"))
  assert report["assembled_unsaved"] and report["rear_door_capsules_clear"]==expected_spurs and report["main_branch_joins_clear"]==expected_spurs and report["arch_sidewalk_seams_clear"]==2
  before=state["before"];after=actors()
  assert all(after.get(k)==v for k,v in before.items()) and len(after)==len(before)+1 and any(v[0]=="C1RearCourt_WalkwayAndGuards" for k,v in after.items()if k not in before)
  dirty=u.EditorLoadingAndSavingUtils.get_dirty_content_packages();assert all(p.get_path_name().startswith("/Game/HOE/World/West/Chernokorye/RebuildPilot/RearCourt/") for p in dirty)
  assert all(p.get_path_name()=="/Game/HOE/Maps/Chernokorye_RebuildCandidate" for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
  for p in dirty:
   a=u.load_asset(p.get_path_name());assert a and u.EditorAssetLibrary.save_loaded_asset(a,False)
  assert level.save_current_level();assert after==actors()
  (D/"manual_rear_court_saved_snapshot.json").write_text(json.dumps(after),encoding="utf8")
  (D/"manual_rear_court_saved.json").write_text(json.dumps(dict(status="REAR_COURT_EXPLICIT_SAVE_PASS",previous_count=len(before),new_count=len(after),proof=report),indent=2),encoding="utf8")
  print("REAR COURT EXPLICIT SAVE PASS",len(after))
  stop()
 except Exception:
  (D/("rear_court_wrapper_"+mode+"_error.txt")).write_text(traceback.format_exc(),encoding="utf8");u.log_error(traceback.format_exc());stop()
 finally:
  state["busy"]=False
state["handle"]=u.register_slate_post_tick_callback(tick)
