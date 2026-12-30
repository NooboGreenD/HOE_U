"""Run clean actual candidate preflight, compare all existing actors then explicitly save only new Stage2A."""
import unreal as u,os,json,runpy,re,traceback,time
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
assert os.environ.get("HOE_C1_STAGE2A_OWNER_VISUAL_APPROVED")=="1"
R=Path(r"E:/HOE_5/HOE_U/tools/ue-editor");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
normalize=lambda s:re.sub(r"0x[0-9A-Fa-f]+","0xADDR",str(s))
G=lambda a,p:a.get_editor_property(p)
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
mode=os.environ.get("HOE_C1_STAGE2A_WRAPPER_MODE","preflight");assert mode in ("preflight","assemble","readback")
def actors():return {a.get_name():snap(a) for a in sub.get_all_level_actors()}
try:
 before=actors()
 if mode=="readback":
  previous=json.loads((D/"manual_posad_stage2a_before_actor_snapshot.json").read_text(encoding="utf8"));assert all(before.get(k)==v for k,v in previous.items())
  expected=json.loads((D/"manual_posad_stage2a_saved_snapshot.json").read_text(encoding="utf8"));assert before==expected
  assert any(v[0]=="C1Stage2A_EastStreet" for v in before.values())
  (D/"manual_posad_stage2a_reload.json").write_text(json.dumps(dict(status="RELOAD_ACTORS_EXACT_PASS",actors=len(before),previous_actors=len(previous))),encoding="utf8")
  runpy.run_path(str(R/"readback_chernokorye_stage2a_physical.py"),run_name="__main__")
  print("STAGE2A VERIFIED RELOAD PASS",len(before))
 else:
  assert not any(v[0].startswith("C1Stage2A_") for v in before.values())
  assert len(before)==212,len(before)
  runpy.run_path(str(R/"verify_chernokorye_stage2a_rail_exclusion.py"),run_name="__main__")
  os.environ["HOE_C1_STAGE2A_ACTION"]="preflight"
  runpy.run_path(str(R/"assemble_chernokorye_manual_posad_stage2a.py"),run_name="__main__")
  assert before==actors()
  if mode=="assemble":
   (D/"manual_posad_stage2a_before_actor_snapshot.json").write_text(json.dumps(before),encoding="utf8")
   os.environ["HOE_C1_STAGE2A_ACTION"]="assemble"
   os.environ["HOE_C1_STAGE2A_RAIL_EXCLUSION_VERIFIED"]="1"
   os.environ["HOE_C1_STAGE2A_DEFER_VERIFY"]="1"
   ns=runpy.run_path(str(R/"assemble_chernokorye_manual_posad_stage2a.py"),run_name="__main__")
   finish=ns.get("finish_physical_checks");assert callable(finish),"Expected deferred physical verification"
   os.environ["HOE_C1_STAGE2A_PENDING_DEFERRED"]="1"
   t0=time.monotonic();hndl=None
   def finish_tick(dt):
    global hndl
    if time.monotonic()-t0<8.:return
    try:
     u.unregister_slate_post_tick_callback(hndl);hndl=None
     finish()
     report=json.loads((D/"manual_posad_stage2a_assembled_unsaved.json").read_text(encoding="utf8"));assert report["assembled_unsaved"] and report["door_capsules_clear"]==4 and report["road_seam_probes_clear"]==3 and report["sidewalk_seam_probes_clear"]==4
     after=actors();assert all(after.get(k)==v for k,v in before.items())
     assert len(after)-len(before)==report["actors_created"] and all(v[0].startswith("C1Stage2A_")for k,v in after.items()if k not in before)
     dirty=u.EditorLoadingAndSavingUtils.get_dirty_content_packages();assert all(p.get_path_name().startswith("/Game/HOE/World/West/Chernokorye/RebuildPilot/Stage2A/") for p in dirty),[p.get_path_name()for p in dirty]
     dirty_maps=u.EditorLoadingAndSavingUtils.get_dirty_map_packages();assert all(p.get_path_name()=="/Game/HOE/Maps/Chernokorye_RebuildCandidate" for p in dirty_maps)
     eal=u.EditorAssetLibrary
     for p in dirty:
      name=p.get_path_name();asset=u.load_asset(name);assert asset
      assert eal.save_loaded_asset(asset,False)
     assert level.save_current_level()
     aftersave=actors();assert after==aftersave
     (D/"manual_posad_stage2a_saved_snapshot.json").write_text(json.dumps(aftersave),encoding="utf8")
     (D/"manual_posad_stage2a_saved.json").write_text(json.dumps(dict(status="STAGE2A_SAVED_PASS",prior_actor_count=len(before),new_actor_count=report["actors_created"],proof=report),indent=2),encoding="utf8")
     print("STAGE2A EXPLICIT SAVE PASS",len(before),len(aftersave))
    except Exception:
     (D/"stage2a_delayed_validation_error.txt").write_text(traceback.format_exc(),encoding="utf8");u.log_error(traceback.format_exc())
    finally:
     os.environ["HOE_C1_STAGE2A_PENDING_DEFERRED"]="0"
     u.EditorPythonScripting.set_keep_python_script_alive(False)
   hndl=u.register_slate_post_tick_callback(finish_tick)
   print("STAGE2A CREATED; WAITING FOR COLLISION INITIALIZATION")
except Exception:
 (D/("stage2a_wrapper_"+mode+"_error.txt")).write_text(traceback.format_exc(),encoding="utf8")
 raise
