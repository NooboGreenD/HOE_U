"""Actual saved WP/SIE cluster isolation: two short mixed Y roads and rivers, with exact plant half-open ownership."""
import unreal as u,time,traceback,pathlib,hashlib,math
G=lambda a,p:a.get_editor_property(p);V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
name='Forgebox_JunctionAquaticWPTest';prefix='Forgebox_JunctionAquaticWP_';w=ue.get_editor_world();assert w and name in w.get_path_name() and not level.is_in_play_in_editor()
wp=u.WorldPartitionBlueprintLibrary;r=wp.get_actor_descs();descs=r[1] if isinstance(r,tuple) else r;wanted=[d for d in descs if str(G(d,'label')).startswith(prefix)];assert len(wanted)>40;wp.load_actors([G(d,'guid') for d in wanted]);acts=sub.get_all_level_actors()
cls=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
node_cls=cls('HOERoadJunctionActor');road_cls=cls('HOERoadSectionActor');plant_cls=cls('HOERiverAquaticSectionActor');river_cls=cls('HOERiverSectionActor');road_src=cls('HOERoadProfileActor');river_src=cls('HOERiverSplineActor')
def cluster(a):return 0 if a.get_actor_location().x<150000. else 1
def signature(plants):
    groups=set();data=[]
    for a in plants:
        idx=G(a,'section_index');sp=G(a,'species_index');k=(idx,sp);assert k not in groups;groups.add(k);assert a.validate_installed();comp=G(a,'plants');assert comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        for i,p in enumerate(G(a,'instances')):
            d=G(p,'distance_cm');assert idx*2500.<=d<(idx+1)*2500.;q=G(p,'flow_direction');assert abs(math.hypot(q.x,q.y)-1.)<.001
            t=comp.get_instance_transform(i,True);xyz=t.translation;data.append((idx,sp,round(d,4),round(xyz.x,3),round(xyz.y,3),round(xyz.z,3),round(G(p,'speed01'),6),round(G(p,'phase'),6)))
    return sorted(data)
expected={}
for i in (0,1):
    node=next(a for a in acts if a.get_actor_label()==prefix+str(i)+'_Junction');assert u.HOEForgeboxRoadJunctionAuthoring.validate_road_junction(node)
    source=next(a for a in acts if a.get_actor_label()==prefix+str(i)+'_RiverSource');assert u.HOEForgeboxRiverSectionAuthoring.validate_river_sections(source)
    plants=[a for a in acts if isinstance(a,u.HOERiverAquaticSectionActor) and cluster(a)==i];expected[i]=signature(plants);assert len(expected[i])>8
    print('HOE JUNCTION AQUATIC WP SAVED RELOAD PASS',i,len(plants),len(expected[i]))
root=pathlib.Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence');hashes=lambda:{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')};before=hashes()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''};old={k:config.get_editor_property(k) for k in props}
for k,v in props.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
def restore():
    for k,v in old.items():config.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    return hashes()==before
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=-2;started=time.monotonic();last=None;stable=0.;handle=None;success=False;busy=False;positions=[0,1,0]
def move(i):u.EditorLevelLibrary.set_level_viewport_camera_info(V(i*300000.+500.,3500.,5000.),u.Rotator(pitch=-12,yaw=0))
def hit(gw,p,allowed,all_relevant):
    ignore=[a for a in all_relevant if a not in allowed];r=u.SystemLibrary.line_trace_single(gw,p+V(0,0,500),p-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True);h=r[1] if isinstance(r,tuple) else r;return h.to_tuple() if h and h.to_tuple()[0] else None
def callback(dt):
    global phase,started,last,stable,handle,success,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-2:level.editor_play_simulate();phase=-1;started=now
        elif phase==-1:
            gw=ue.get_game_world()
            if gw and name in gw.get_path_name():phase=0;move(0);started=now
            elif now-started>90.:raise RuntimeError('No game world')
        elif phase in range(3):
            gw=ue.get_game_world();assert gw and name in gw.get_path_name();assert now-started<75.,('stream timeout',phase,last)
            nodes=u.GameplayStatics.get_all_actors_of_class(gw,node_cls);roads=u.GameplayStatics.get_all_actors_of_class(gw,road_cls);plants=u.GameplayStatics.get_all_actors_of_class(gw,plant_cls);rivers=u.GameplayStatics.get_all_actors_of_class(gw,river_cls);all_relevant=list(nodes)+list(roads)+list(plants)+list(rivers)
            ix=positions[phase];keys=tuple(sorted((cluster(a),a.get_name()) for a in all_relevant))
            if keys!=last:last=keys;stable=now
            if now-stable<1.5:return
            if len(nodes)!=1 or len(roads)!=6 or len(plants)<3 or len(rivers)<4 or any(cluster(a)!=ix for a in all_relevant):return
            if sum(len(G(a,'instances')) for a in plants)!=len(expected[ix]):return
            assert signature(plants)==expected[ix]
            for k in (road_src,river_src):assert all(not a.get_actor_enable_collision() for a in u.GameplayStatics.get_all_actors_of_class(gw,k))
            node=nodes[0];c=node.get_actor_location();h=hit(gw,c,[node],all_relevant);assert h and h[9]==node
            for angle in (0,120,240):
                t=math.radians(angle);d=V(math.cos(t),math.sin(t),0.);ins=c+d*999.;outs=c+d*1001.
                h=hit(gw,ins,[node],all_relevant);assert h and h[9]==node;h=hit(gw,outs,list(roads),all_relevant);assert h and h[9] in roads
            # Real plants remain rooted one cm below independently streamed river bed collision.
            q=plants[0];p=G(q,'plants').get_instance_transform(0,True).translation;h=hit(gw,p,list(rivers),all_relevant);assert h and h[9] in rivers;assert abs(p.z-h[5].z+1.)<.2
            print('HOE JUNCTION AQUATIC WP LIVE PHASE PASS',phase,'cluster',ix,'node/pieces',len(nodes),len(roads),'plants',len(expected[ix]),'river pieces',len(rivers));phase+=1
            if phase==3:success=True;level.editor_request_end_play()
            else:move(positions[phase]);started=now;last=None
        elif phase==3 and not level.is_in_play_in_editor():
            print('HOE JUNCTION AQUATIC WP LIVE SESSION','PASS' if restore() and success else 'FAIL');u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print('HOE JUNCTION AQUATIC WP LIVE FAIL',e,traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=3;level.editor_request_end_play()
        else:restore();u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
