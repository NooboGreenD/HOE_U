"""Read-only saved road fixture reload and actual SIE collision/mesh/fence proof in isolated GameModeBase world."""
import unreal as u,math,hashlib,array,pathlib,time,traceback
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RoadProfilesTest" in w.get_path_name() and not level.is_in_play_in_editor()
source=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadProfileActor");assert source
land=next(a for a in u.GameplayStatics.get_all_actors_of_class(w,u.Landscape) if a.get_actor_label()=="Forgebox_Road_SyntheticLandscape")
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==32131 and all(math.isfinite(z) for z in heights)
sha=hashlib.sha256(array.array("f",heights).tobytes()).hexdigest();assert sha=="ecfcb4dee048e53c026f5c4962e89f69466c6d795e15392b8f491949cd8a32af";print("HOE ROAD RELOAD HEIGHT SHA",sha)
expected={"CobbledIntercity":(3,97,54,53,"Cobble"),"RuralGravel":(2,97,0,0,"Gravel"),"DirtCartRoad":(3,97,0,0,"Dirt"),"Footpath":(1,157,0,0,"Footpath")}
def check(world,label):
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor);roads=u.GameplayStatics.get_all_actors_of_class(world,source);assert len(roads)==4,len(roads)
    for a in roads:
        name=a.get_actor_label().removeprefix("Forgebox_Road_");slots,stations,np,nf,art=expected[name]
        mesh=G(a,"road_mesh");posts=G(a,"fence_posts");panels=G(a,"fence_panels")
        assert G(a,"last_build_valid") and G(a,"last_valid_sample_count")==stations and mesh.get_num_sections()==slots
        assert mesh.get_material(0).get_name()=="M_RoadProfile_"+art and mesh.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
        if slots>=2:assert mesh.get_material(1).get_name()=="M_RoadProfile_Shoulder"
        if slots==3:assert mesh.get_material(2).get_name()=="M_RoadProfile_Shoulder"
        assert posts.get_instance_count()==np and panels.get_instance_count()==nf
        if np:
            assert G(posts,"static_mesh").get_name()=="SM_RoadProfile_Fence_PostA" and G(panels,"static_mesh").get_name()=="SM_RoadProfile_Fence_Rail"
            for i in range(nf):
                t=panels.get_instance_transform(i,True);assert (t.translation-posts.get_instance_transform(i,True).translation).length()<.02
                assert (u.MathLibrary.transform_location(t,V(200,0,0))-posts.get_instance_transform(i+1,True).translation).length()<.1
        q=a.survey_road(False);assert G(q,"valid") and G(q,"missing_samples")==0 and G(q,"landscape_hits")==3*stations,G(q,"status")
        rows=G(q,"stations");maxerr=0.
        for i in range(1,len(rows)-1,max(1,len(rows)//12)):
            p=G(rows[i],"crown_position")
            r=u.SystemLibrary.line_trace_single(world,p+V(0,0,400),p-V(0,0,400),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[x for x in actors if x!=a],u.DrawDebugTrace.NONE,True)
            h=r[1] if isinstance(r,tuple) else r;assert h and h.to_tuple()[0] and h.to_tuple()[9]==a,a.get_name();maxerr=max(maxerr,abs(h.to_tuple()[5].z-p.z))
        assert maxerr<.2,(a.get_name(),maxerr)
        print("HOE ROAD "+label+" PASS",name,"sections",slots,"fences",np,nf,"hits",3*stations,"collision cm",maxerr)
check(w,"RELOAD")
BASE=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor");root=BASE.parent.parent/'HOE'/'Saved'/'Persistence'
def profiles():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=profiles();config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''};old={k:config.get_editor_property(k) for k in props}
for k,v in props.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
def restore():
    for k,v in old.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    unchanged=profiles()==before;print('HOE ROAD SIE PROFILE UNCHANGED',unchanged,len(before));return unchanged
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
                    check(gw,"SIE");success=True;phase=2;level.editor_request_end_play()
            elif time.monotonic()-mark>90.:raise RuntimeError("No isolated SIE world")
        elif phase==2 and not level.is_in_play_in_editor():
            print("HOE ROAD RELOAD SIE SESSION", "PASS" if restore() and success else "FAIL");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE ROAD RELOAD SIE FAIL",e,traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=2;level.editor_request_end_play()
        else:restore();u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
