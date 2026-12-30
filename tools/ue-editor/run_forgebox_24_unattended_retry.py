"""Verify native reversible R479 art swap on own saved sandbox, plus native tests and live rig."""
import unreal as u,time,traceback,re,gc
from pathlib import Path
BASE=Path(r"E:\HOE_5\HOE_U\tools\ue-editor");LOG=Path(r"E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_24_Unattended_Retry_20261229.log")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);G=lambda a,p:a.get_editor_property(p)
w=ue.get_editor_world();assert w and "Forgebox_LocomotiveArtTest" in w.get_path_name()
v=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_LocoArt_Lead");assert len(sub.get_all_level_actors())==6
props=("visual","wheel_front","wheel_rear","rod_left","rod_right")
parts=lambda:tuple(G(G(v,p),"static_mesh").get_name() for p in props)
api=u.HOEForgeboxRailAuthoring.set_locomotive_art
ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=="")
def transform(t):return (t.translation.x,t.translation.y,t.translation.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w,t.scale3d.x,t.scale3d.y,t.scale3d.z)
def snap():
    n=G(v,"route_network");c=G(v,"initial_cursor");cfg=G(v,"drive_settings");vein=G(v,"vein")
    return (n.get_path_name(),str(G(c,"segment_id")),G(c,"distance_cm"),G(c,"forward"),G(cfg,"max_speed_cm_s"),G(v,"wheel_radius_cm"),G(v,"crank_radius_cm"),G(v,"initial_test_throttle"),tuple(transform(G(v,p).get_relative_transform()) for p in props+("vein",)),G(vein,"static_mesh").get_path_name(),vein.get_material(0).get_path_name(),transform(v.get_actor_transform()),len(G(v,"consist_wagons")))
def art():assert all(n.startswith("SM_Loco07_PBR_") for n in parts()),parts()
def preview():assert all(n.startswith("SM_Forgebox_Loco07_Preview_") for n in parts()),parts()
initial=snap();art()
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;started=time.monotonic();last=0.;wait=None;handle=None;busy=False;success=False
def run(name):
    p=BASE/name;env={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),env,env)
def finish():
    global phase
    if level.is_in_play_in_editor():phase=5;level.editor_request_end_play()
    else:phase=6
def tick(dt):
    global phase,wait,handle,busy,success,last,v,w
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0:
            if now-last<.3:return
            last=now;s=LOG.read_text(encoding="utf-8",errors="replace") if LOG.exists() else ""
            completed=re.findall(r"Test Completed\. Result=\{([^}]+)\}[^\n]*Path=\{(HOE\.Forgebox[^}]+)\}",s)
            if any(r!="Success" for r,_ in completed):raise RuntimeError("native regression failed "+str(completed))
            if len({n for r,n in completed if r=="Success"})==14:
                print("HOE LOCO SWAP NATIVE FOURTEEN PASS",completed);phase=1
            elif now-started>180:raise RuntimeError("native regression timeout")
        elif phase==1:
            r=api(v,False);assert ok(r),r;preview();assert snap()==initial
            r=api(v,False);assert ok(r),r;preview();assert snap()==initial
            r=api(v,True);assert ok(r),r;art();assert snap()==initial
            r=api(v,True);assert ok(r),r;art();assert snap()==initial
            print("HOE LOCO SWAP ROUNDTRIP PASS",parts());phase=2
            u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO");wait=now
        elif phase==2 and now-wait>.3:
            preview();assert snap()==initial;print("HOE LOCO SWAP UNDO PASS",parts())
            u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO");phase=3;wait=now
        elif phase==3 and now-wait>.3:
            art();assert snap()==initial;print("HOE LOCO SWAP REDO PASS",parts())
            # Custom component mesh/override rejection without changing the other parts.
            c=G(v,"visual");m=G(c,"static_mesh");c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));before=parts()
            r=api(v,False);assert not ok(r) and parts()==before,r;c.set_static_mesh(m);art();assert snap()==initial
            orig=c.get_material(0)
            with u.ScopedEditorTransaction("Test custom override rejection"):
                c.modify();c.set_material(0,c.get_material(1))
            before=parts();r=api(v,False);assert not ok(r) and parts()==before,r
            u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO");assert c.get_material(0)==orig and snap()==initial
            assert ok(api(v,True));art();assert snap()==initial;print("HOE LOCO SWAP REJECT PASS",parts())
            assert level.save_current_level();wait=now;phase=4;level.editor_play_simulate()
        elif phase==4:
            game=ue.get_game_world()
            if game and "Forgebox_LocomotiveArtTest" in game.get_path_name():
                if wait is None:wait=now
                elif now-wait>3.:
                    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype");lead=u.GameplayStatics.get_all_actors_of_class(game,cls)[0];m=G(lead,"motion")
                    if abs(G(m,"signed_travel_cm"))<10.:return
                    assert G(m,"speed_cm_s")>1. and G(m,"ready")
                    for p in props:assert G(G(lead,p),"static_mesh").get_name().startswith("SM_Loco07_PBR_")
                    assert not ok(api(lead,False))
                    run("validate_forgebox_loco_rigid_live.py");assert lead.set_drive_command(0.,True)
                    print("HOE LOCO SWAP LIVE PASS",G(m,"signed_travel_cm"));success=True;finish()
            elif now-started>360:raise RuntimeError("SIE did not start")
        elif phase==5 and not level.is_in_play_in_editor():phase=6;wait=now
        if phase==6 and (not success or (wait is not None and now-wait>5.)):
            if success:art();assert snap()==initial
            print("HOE LOCO SWAP SESSION","PASS" if success else "FAIL")
            phase=7;u.unregister_slate_post_tick_callback(handle);handle=None;v=None;w=None;gc.collect();u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE LOCO SWAP FAIL",str(e),traceback.format_exc());success=False;finish()
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick);u.SystemLibrary.execute_console_command(w,"Automation RunTests HOE.Forgebox");print("HOE LOCO SWAP START")
