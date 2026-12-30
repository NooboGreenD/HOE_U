"""Staged, unexecuted. Dedicated same/mixed profile T/X/Y/2-arm junction collision fixture.
Requires independent RoadJunction and Roadside source compiled; not a main-map generator.
"""
import unreal as u,math,array,hashlib,time,traceback
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RoadJunctionQATest";LAYER="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/LI_JunctionTrack"
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH) and not eal.does_asset_exist(LAYER)
assert level.new_level(PATH,False);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
def spawn(cls,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,p,rot);assert a;a.set_actor_label(label);return a
NX=505;NY=253;Q=100.;X0=-25200.;Y0=-12600.
heights=[0.]*(NX*NY);grid=u.HoeLandscapeGrid()
for k,val in (("coarse_x",NX),("coarse_y",NY),("upsample",1),("quad_cm",Q),("origin",V2(X0,Y0)),("proxy_components",2)):S(grid,k,val)
landmat=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/SurfaceVariants/M_RiverBankArt_LandscapeBlend");assert landmat
land=lib.create_landscape(w,landmat,LAYER,grid,heights,[],[]);assert land
worldsettings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(worldsettings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
sun=spawn(u.DirectionalLight,"Forgebox_Junction_Sun",V(0,0,2000),u.Rotator(pitch=-42,yaw=-28));S(sun.get_component_by_class(u.DirectionalLightComponent),"intensity",3.)
spawn(u.SkyAtmosphere,"Forgebox_Junction_Sky",V());sky=spawn(u.SkyLight,"Forgebox_Junction_SkyLight",V());sk=sky.get_component_by_class(u.SkyLightComponent);sk.set_mobility(u.ComponentMobility.MOVABLE);S(sk,"real_time_capture",True)
api=u.HOEForgeboxRoadSectionAuthoring;join=u.HOEForgeboxRoadJunctionAuthoring
kinds={"Cobble":u.HOERoadProfileKind.COBBLED_INTERCITY,"Gravel":u.HOERoadProfileKind.RURAL_GRAVEL,"Dirt":u.HOERoadProfileKind.DIRT_CART_ROAD,"Footpath":u.HOERoadProfileKind.FOOTPATH}
def mat(key):return u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/M_RoadNatural_"+key)
cases=[("T",V(-14000,-5500,.75),[(0,"Cobble"),(90,"Cobble"),(180,"Cobble")]),("X",V(0,-5500,.75),[(0,"Gravel"),(90,"Gravel"),(180,"Gravel"),(270,"Gravel")]),("Y",V(14000,-5500,.75),[(0,"Cobble"),(120,"Gravel"),(240,"Dirt")]),("Transition",V(0,6500,.75),[(0,"Cobble"),(180,"Footpath")])]
records=[]
for name,center,arms in cases:
    sources=[];starts=[]
    for i,(angle,key) in enumerate(arms):
        res=api.create_road_profile(kinds[key],center+V(0,0,100));a=res[0] if isinstance(res,tuple) else res;assert a
        a.set_actor_label("Forgebox_Junction_"+name+"_Source_"+str(i));S(a,"rebuild_on_construction",False)
        s=G(a,"path_spline");s.clear_spline_points(False);theta=math.radians(angle);far=V(6000*math.cos(theta),6000*math.sin(theta),0.)
        start=i%2==0;starts.append(start)
        for j,pos in enumerate((V(),far) if start else (far,V())):s.add_spline_point(pos,u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(j,u.SplinePointType.LINEAR,False)
        s.update_spline();p=G(a,"profile");S(p,"natural_surface",True);S(p,"sample_step_cm",100.)
        if key=="Cobble":
            S(p,"left_fence",True);S(p,"right_fence",True);S(p,"interrupted_fence_runs",True);S(p,"fit_roadside_to_landscape",True)
        S(a,"profile",p);S(a,"terrain_fit",u.HOERoadTerrainFit.LANDSCAPE_CENTER_AND_SHOULDER_EDGES)
        for prop in ("carriageway_material","left_shoulder_material","right_shoulder_material"):S(a,prop,mat(key))
        sources.append(a)
    records.append((name,center,arms,sources,starts))
coords=[V2(X0+i*Q,Y0+j*Q) for j in range(NY) for i in range(NX)]
def saved_hash():
    heights=list(lib.sample_saved_landscape(land,coords));assert len(heights)==NX*NY and all(math.isfinite(z) for z in heights)
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
def trace(P,allowed):
    ignore=[x for x in sub.get_all_level_actors() if x not in allowed]
    r=u.SystemLibrary.line_trace_single(w,P+V(0,0,100),P-V(0,0,100),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None
def unpack(r):
    if isinstance(r,tuple):return r
    if isinstance(r,str):return True,r
    return None,str(r)
def verify():
    before=saved_hash()
    for name,c,arms,sources,starts in records:
        for a in sources:a.rebuild_road();assert G(a,"last_build_valid"),G(a,"generation_status")
        prior_names={a.get_name() for a in sub.get_all_level_actors()}
        node,msg=unpack(join.build_road_junction(sources,starts,c,1000.,2500.,mat(arms[0][1]),True,True));assert node,msg
        node.set_actor_label("Forgebox_Junction_"+name+"_Node");assert join.validate_road_junction(node)
        assert G(node,"arm_count")==len(arms) and G(node,"output_count")>=len(arms)
        outputs=[a for a in sub.get_all_level_actors() if isinstance(a,u.HOERoadSectionActor) and a.get_name() not in prior_names]
        assert len(outputs)==G(node,"output_count")
        assert trace(c,[node]) and not trace(c,outputs)
        for angle,key in arms:
            t=math.radians(angle);d=V(math.cos(t),math.sin(t),0.)
            # Probe both sides of exact 10m shared row; no duplicate collision inside either owned region.
            ins=c+d*999.;outs=c+d*1001.
            assert trace(ins,[node]) and not trace(ins,outputs)
            assert trace(outs,outputs) and not trace(outs,[node])
        assert join.restore_road_junction(node)
        for a in sources:assert G(a,"road_mesh").is_visible() and G(a,"road_mesh").get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
        prior_names={a.get_name() for a in sub.get_all_level_actors()}
        node,msg=unpack(join.build_road_junction(sources,starts,c,1000.,2500.,mat(arms[0][1]),True,True));assert node,msg
        node.set_actor_label("Forgebox_Junction_"+name+"_Node");assert join.validate_road_junction(node)
        print("HOE ROAD JUNCTION ACTUAL PASS",name,len(arms),G(node,"output_count"),"real owned collision both sides, restore/rebuild")
    assert saved_hash()==before and eal.save_loaded_asset(u.load_asset(LAYER),False) and level.save_current_level()
    print("HOE ROAD JUNCTION MAP SAVED",PATH,"height hash",before)
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();handle=None
def cb(dt):
    global handle
    if time.monotonic()-mark<7.:return
    u.unregister_slate_post_tick_callback(handle);handle=None
    try:verify()
    except Exception as e:print("HOE ROAD JUNCTION ACTUAL FAIL",e,traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(cb)
