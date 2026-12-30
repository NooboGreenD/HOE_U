"""Actual panel backend creation and section/Play guard, no saved original map changes."""
import unreal as u, math, hashlib, array, pathlib, time, traceback
V=u.Vector; V2=u.Vector2D; G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem); level=u.get_editor_subsystem(u.LevelEditorSubsystem); sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world(); assert w and "Forgebox_RoadProfilesTest" in w.get_path_name() and not level.is_in_play_in_editor()
source=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadProfileActor"); assert source
api=u.HOEForgeboxRoadSectionAuthoring
land=next(a for a in u.GameplayStatics.get_all_actors_of_class(w,u.Landscape) if a.get_actor_label()=="Forgebox_Road_SyntheticLandscape")
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
def terrain_hash():
    heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==32131 and all(math.isfinite(z) for z in heights)
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
def snapshot():
    return sorted((a.get_name(),a.get_actor_label(),G(a,"last_valid_sample_count"),G(a,"last_valid_fence_posts"),G(a,"last_valid_fence_panels"),G(a,"generation_status")) for a in u.GameplayStatics.get_all_actors_of_class(w,source))
def unpack(r):
    if isinstance(r,tuple):return r[0],str(r[-1])
    if isinstance(r,str):return None,r
    return r,str(r)
sha=terrain_hash();assert sha=="ecfcb4dee048e53c026f5c4962e89f69466c6d795e15392b8f491949cd8a32af";old=snapshot();assert len(old)==4
kinds=[(u.HOERoadProfileKind.COBBLED_INTERCITY,600,"Cobble"),(u.HOERoadProfileKind.RURAL_GRAVEL,450,"Gravel"),(u.HOERoadProfileKind.DIRT_CART_ROAD,320,"Dirt"),(u.HOERoadProfileKind.FOOTPATH,120,"Footpath")]
created=[]
try:
    for i,(kind,wide,key) in enumerate(kinds):
        pos=V(-3000.,-1800.+i*1000.,500.)
        a,status=unpack(api.create_road_profile(kind,pos));assert a and a.get_class()==source,str(status);created.append(a)
        assert G(a,"last_build_valid") and (a.get_actor_location()-pos).length()<.01
        p=G(a,"profile");assert abs(G(p,"carriageway_width_cm")-wide)<.01 and G(a,"terrain_fit")==u.HOERoadTerrainFit.AUTHORED_DATUM
        assert G(p,"uv_along_tile_cm")==200 and G(p,"uv_across_tile_cm")==200 and not G(p,"left_fence") and not G(p,"right_fence")
        assert G(a,"road_mesh").get_material(0).get_name()=="M_RoadProfile_"+key
        assert G(a,"fence_post_mesh").get_name()=="SM_RoadProfile_Fence_PostA" and G(a,"fence_panel_mesh").get_name()=="SM_RoadProfile_Fence_Rail"
        assert G(a,"fence_posts").get_instance_count()==0 and G(a,"fence_panels").get_instance_count()==0
        q=a.survey_road(True);assert G(q,"valid") and G(q,"missing_samples")==0 and G(q,"landscape_hits")>0,G(q,"status")
        print("HOE ROAD PANEL CREATE PASS",key,wide,G(q,"landscape_hits"),status)
    a=created[0];r=api.build_road_sections(a,20000.,False);print("HOE ROAD PANEL EXPLICIT REJECT",r);assert not unpack(r)[0]
    sections,status=unpack(api.build_road_sections(a,20000.,True));assert len(sections)==1,status
    assert api.validate_road_sections(a), "validate failed"
    assert api.restore_road_source(a), "restore failed"
    assert G(a,"road_mesh").is_visible() and G(a,"road_mesh").get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
    print("HOE ROAD PANEL SECTION/RESTORE PASS",status)
finally:
    for a in created:
        if u.SystemLibrary.is_valid(a):sub.destroy_actor(a)
assert old==snapshot() and sha==terrain_hash();print("HOE ROAD PANEL ORIGINAL/TERRAIN UNCHANGED",sha)
root=pathlib.Path(r"E:\HOE_5\HOE_U\HOE\Saved\Persistence")
def profiles():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=profiles();cfg=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''};oldcfg={k:cfg.get_editor_property(k) for k in props}
for k,v in props.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
def restore():
    for k,v in oldcfg.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    return profiles()==before
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;mark=time.monotonic();ready=None;handle=None;success=False;busy=False
def callback(dt):
    global phase,mark,ready,handle,success,busy
    if busy:return
    busy=True
    try:
        if phase==0:level.editor_play_simulate();phase=1;mark=time.monotonic()
        elif phase==1:
            gw=ue.get_game_world()
            if gw and "Forgebox_RoadProfilesTest" in gw.get_path_name():
                if ready is None:ready=time.monotonic()
                elif time.monotonic()-ready>2.:
                    a,status=unpack(api.create_road_profile(kinds[0][0],V(0.,0.,500.)));assert not a,status
                    assert len(u.GameplayStatics.get_all_actors_of_class(gw,source))==4 and len(snapshot())==4
                    print("HOE ROAD PANEL PLAY GUARD PASS",status);success=True;phase=2;level.editor_request_end_play()
            elif time.monotonic()-mark>90.:raise RuntimeError("No isolated SIE world")
        elif phase==2 and not level.is_in_play_in_editor():
            print("HOE ROAD PANEL BACKEND SESSION", "PASS" if restore() and success else "FAIL");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE ROAD PANEL BACKEND FAIL",e,traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=2;level.editor_request_end_play()
        else:restore();u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
