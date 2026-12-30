"""Saved independent 3km road WP reload and actual SIE streaming/collision proof; no saves or profile mutations."""
import unreal as u,time,traceback,pathlib,hashlib
BASE=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor");ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);V=u.Vector;G=lambda a,p:a.get_editor_property(p)
w=ue.get_editor_world();assert w and "Forgebox_RoadsideWPTest" in w.get_path_name() and not level.is_in_play_in_editor()
wp=u.WorldPartitionBlueprintLibrary;r=wp.get_actor_descs();descs=r[1] if isinstance(r,tuple) else r
wanted=[d for d in descs if str(G(d,"label")).startswith("Forgebox_RoadsideWP_Source")];assert len(wanted)==17,(len(wanted),[str(G(d,"label")) for d in wanted])
wp.load_actors([G(d,"guid") for d in wanted]);sub=u.get_editor_subsystem(u.EditorActorSubsystem);acts=sub.get_all_level_actors()
master=next(a for a in acts if a.get_actor_label()=="Forgebox_RoadsideWP_Source");api=u.HOEForgeboxRoadSectionAuthoring
r=api.validate_road_sections(master);ok,msg=(True,r) if isinstance(r,str) else (r if isinstance(r,tuple) and len(r)==2 else (False,repr(r)));assert ok,msg
parts=sorted([a for a in acts if a.get_actor_label().startswith("Forgebox_RoadsideWP_Source_Section_")],key=lambda a:G(a,"section_index"));assert len(parts)==16
print("HOE ROADSIDE WP RELOAD IDENTITIES",[(a.get_name(),G(a,"section_index")) for a in parts]);print("HOE ROADSIDE WP RELOAD DATA SEAMS PASS",msg)
root=BASE.parent.parent/'HOE'/'Saved'/'Persistence'
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''};old={k:config.get_editor_property(k) for k in props}
for k,v in props.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
def restore():
    for k,v in old.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    unchanged=hashes()==before;print('HOE ROADSIDE WP LIVE PROFILE UNCHANGED',unchanged,len(before));return unchanged
sec=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadSectionActor");src=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadProfileActor");assert sec and src
u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-2;started=time.monotonic();last_ids=None;stable=0.;handle=None;success=False;busy=False;positions=[500.,299500.,150000.,500.]
def move(x):
    u.EditorLevelLibrary.set_level_viewport_camera_info(V(x,1800.,4000.-x*.01+600.),u.Rotator(pitch=-12,yaw=0));print("HOE ROADSIDE WP LIVE SOURCE MOVED",x)
def collide(gw,a):
    p=a.get_actor_location();r=u.SystemLibrary.line_trace_single(gw,p+V(0,0,500),p-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r;assert h and h.to_tuple()[0] and h.to_tuple()[9]==a,(a.get_name(),h)
    err=abs(p.z-h.to_tuple()[5].z);assert err<.1,err;return err

def callback(dt):
    global phase,started,last_ids,stable,handle,success,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-2:level.editor_play_simulate();phase=-1;started=now
        elif phase==-1:
            gw=ue.get_game_world()
            if gw and "Forgebox_RoadsideWPTest" in gw.get_path_name():phase=0;move(positions[phase]);started=now
            elif now-started>90.:raise RuntimeError('No game world')
        elif phase in range(4):
            gw=ue.get_game_world();assert gw and "Forgebox_RoadsideWPTest" in gw.get_path_name()
            if now-started>75.:raise RuntimeError('Road streaming timed out phase '+str(phase)+' ids '+str(last_ids))
            p={G(a,"section_index"):a for a in u.GameplayStatics.get_all_actors_of_class(gw,sec)};ids=sorted(p)
            if ids!=last_ids:last_ids=ids;stable=now;print("HOE ROADSIDE WP LIVE LOADED",phase,ids)
            if now-stable<1.5:return
            ready=(0 in ids and 15 not in ids) if phase in (0,3) else ((15 in ids and 0 not in ids) if phase==1 else ((7 in ids or 8 in ids) and 0 not in ids and 15 not in ids))
            if not ready:return
            masters=u.GameplayStatics.get_all_actors_of_class(gw,src);assert not masters or all(not a.get_actor_enable_collision() for a in masters),"Authoring source collides in game"
            index=0 if phase in (0,3) else (15 if phase==1 else (7 if 7 in ids else 8));a=p[index]
            c=G(a,"road_mesh");posts=G(a,"fence_posts");panels=G(a,"fence_panels")
            assert c.get_num_sections()==3 and all(c.get_material(i).get_name()=="M_RoadNatural_Cobble" for i in range(3))
            lamps=G(a,"lamp_posts");assert lamps.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION;assert len(G(a,"lamp_light_components"))==lamps.get_instance_count()
            assert posts.get_instance_count()>0 and panels.get_instance_count()>0 and posts.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and panels.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
            err=collide(gw,a);print("HOE ROADSIDE WP LIVE PHASE PASS",phase,ids,"crown error cm",err,"fence",posts.get_instance_count(),panels.get_instance_count(),"source actors",len(masters));phase+=1
            if phase==4:success=True;level.editor_request_end_play()
            else:move(positions[phase]);started=now;last_ids=None
        elif phase==4 and not level.is_in_play_in_editor():
            print("HOE ROADSIDE WP LIVE SESSION", "PASS" if restore() and success else "FAIL")
            u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE ROADSIDE WP LIVE FAIL",e,traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=4;level.editor_request_end_play()
        else:restore();u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
