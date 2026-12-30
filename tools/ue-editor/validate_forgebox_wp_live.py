"""SIE actual source movement across a separate 3km World Partition map.
UE 5.8 standalone SIE uses the level editing viewport location as a runtime streaming source."""
import unreal,time,traceback
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert w and "Forgebox_WP_StreamingTest" in w.get_path_name(),w
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
assert cls
def sample():
    labels=[a.get_actor_label() for a in unreal.GameplayStatics.get_all_actors_of_class(w,cls)]
    ids=sorted(int(s.split("_")[-1]) for s in labels if s.startswith("Forgebox_WPRoute_Section_"))
    return ids,"Forgebox_WPRoute_Master" in labels
def move(x):
    unreal.EditorLevelLibrary.set_level_viewport_camera_info(unreal.Vector(x,800,400),unreal.Rotator(pitch=-10,yaw=0))
    print("HOE WP SOURCE MOVED",x)
phase=0;handle=None;started=time.monotonic();last_print=0.;last_ids=None;stable=0.
move(500.)
def callback(dt):
    global phase,handle,started,last_print,last_ids,stable
    try:
        if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()!=w:raise RuntimeError("PIE ended")
        now=time.monotonic()
        if now-started>70:raise RuntimeError("streaming timeout phase "+str(phase)+" "+str(sample()))
        ids,master=sample()
        if ids!=last_ids:
            last_ids=ids;stable=now
            print("HOE WP LOADED",phase,ids,"master",master)
        if now-stable<1.5 or not master:return
        if phase==0 and 0 in ids and 11 not in ids:
            print("HOE WP START PASS",ids);phase=1;move(299500.);started=now;last_ids=None
        elif phase==1 and 11 in ids and 0 not in ids:
            print("HOE WP END PASS",ids);phase=2;move(150000.);started=now;last_ids=None
        elif phase==2 and (5 in ids or 6 in ids) and 0 not in ids and 11 not in ids:
            print("HOE WP MIDDLE PASS",ids);phase=3;move(500.);started=now;last_ids=None
        elif phase==3 and 0 in ids and 11 not in ids:
            print("HOE WP ACTUAL STREAMING PASS",ids,"master always loaded",master)
            unreal.unregister_slate_post_tick_callback(handle);handle=None
    except Exception as e:
        print("HOE WP ACTUAL STREAMING FAIL",str(e),traceback.format_exc())
        if handle is not None:unreal.unregister_slate_post_tick_callback(handle);handle=None
handle=unreal.register_slate_post_tick_callback(callback)
print("HOE WP ACTUAL STREAMING START")
