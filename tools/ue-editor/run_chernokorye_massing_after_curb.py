"""Independent snapshot of already-verified curb plus West T/rear, then guarded massing run."""
import unreal as u,os,json,runpy,re,traceback,time,hashlib
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U");D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229");U=R/"tools/ue-editor"
mode=os.environ.get("HOE_C1_WEST_MASS_WRAPPER_MODE","preflight");assert mode in ("preflight","assemble","readback")
if mode=="readback":runpy.run_path(str(U/"run_chernokorye_west_massing_verified.py"),run_name="__main__")
else:
 ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
 assert w.get_name()=="Chernokorye_RebuildCandidate" and not level.is_in_play_in_editor()
 norm=lambda s:re.sub(r"0x[0-9A-Fa-f]+","0xADDR",str(s));G=lambda a,p:a.get_editor_property(p)
 def snap(a):
  rows=[]
  for c in a.get_components_by_class(u.SceneComponent):
   row=[c.get_name(),c.get_class().get_path_name(),norm(c.get_world_transform())]
   if isinstance(c,u.StaticMeshComponent):
    m=G(c,"static_mesh");row += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]]
    if isinstance(c,u.InstancedStaticMeshComponent):
     n=c.get_instance_count();row += [n,[norm(c.get_instance_transform(i,False)) for i in range(n)]]
   if isinstance(c,u.LightComponent):
    pr={}
    for k in ("intensity","light_color","temperature","use_temperature","cast_shadows","attenuation_radius","source_radius","source_length"):
     try:pr[k]=norm(G(c,k))
     except Exception:pass
    row += [pr]
   rows.append(row)
  return [a.get_actor_label(),a.get_class().get_path_name(),norm(a.get_actor_transform()),sorted(rows,key=lambda x:x[0])]
 u.EditorPythonScripting.set_keep_python_script_alive(True);t=time.monotonic();handle=None
 def tick(dt):
  global handle
  if time.monotonic()-t<8.:return
  u.unregister_slate_post_tick_callback(handle);handle=None
  try:
   assert not (list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages()))
   expected_map=R/"HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap"
   assert hashlib.sha256(expected_map.read_bytes()).hexdigest().upper()=="4E1159A8D5F317754C0671A83D802C452346C1427A3F41E03BB65479ABF8130C"
   # Prior accepted WestT snapshot and independently reloaded curb report.
   wes=D/"manual_west_t_saved_snapshot.json";old=json.loads(wes.read_text(encoding="utf8"));assert len(old)==257 and hashlib.sha256(wes.read_bytes()).hexdigest().upper()=="9180C4D49AEA5A1E0284659ADDA625C1886EF36A4F57B6B87FA7EC46C8BEC15A"
   cp=json.loads((D/"curb_continuous_westt_reload.json").read_text(encoding="utf8"));assert cp["mode"]=="readback" and cp["prior_actors_exact"]==257 and cp["render_uv_geometry_proof"]["actual_render_uv_numeric_unverified"] is False
   arr=sub.get_all_level_actors();now={a.get_name():snap(a) for a in arr};assert len(now)==258 and all(now.get(k)==v for k,v in old.items())
   n=set(now)-set(old);assert len(n)==1
   actor=next(a for a in arr if a.get_name() in n);assert actor.get_actor_label()==cp["actor"]=="C1Stage2A_CurbStoneContinuous"
   comp=actor.get_component_by_class(u.StaticMeshComponent);assert G(comp,"static_mesh").get_path_name().split(".")[0]==cp["asset"]
   assert comp.get_material(0).get_path_name().split(".")[0]==cp["material"]
   dst=D/"manual_continuous_curb_standard_snapshot.json"
   if dst.exists():assert now==json.loads(dst.read_text(encoding="utf8"))
   else:dst.write_text(json.dumps(now,indent=2),encoding="utf8")
   os.environ["HOE_C1_WEST_MASS_BASELINE"]=str(dst)
   os.environ["HOE_C1_WEST_MASS_BASELINE_SHA256"]=hashlib.sha256(dst.read_bytes()).hexdigest().upper()
   print("CURB STANDARD SNAPSHOT EXACT",len(now),os.environ["HOE_C1_WEST_MASS_BASELINE_SHA256"])
   runpy.run_path(str(U/"run_chernokorye_west_massing_verified.py"),run_name="__main__")
  except Exception:
   (D/"massing_after_curb_error.txt").write_text(traceback.format_exc(),encoding="utf8");u.log_error(traceback.format_exc());u.EditorPythonScripting.set_keep_python_script_alive(False)
 handle=u.register_slate_post_tick_callback(tick)
