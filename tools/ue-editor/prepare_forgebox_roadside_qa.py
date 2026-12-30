"""Staged, unexecuted. Dedicated roadside fixture, actual fitted Landscape, no main map edits.
Requires roadside candidate source compiled and separate lamp asset importer verified first.
"""
import unreal as u,math,json,array,hashlib,time,traceback
from pathlib import Path
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RoadsideQATest";LAYER="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/LI_RoadsideTrack"
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH) and not eal.does_asset_exist(LAYER)
assert level.new_level(PATH,False);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
def spawn(cls,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,p,rot);assert a;a.set_actor_label(label);return a
NX=505;NY=127;Q=100.;X0=-25200.;Y0=-6300.
heights=[150.+.012*(X0+i*Q)+.008*(Y0+j*Q)+8.*math.sin((X0+i*Q)/2400.) for j in range(NY) for i in range(NX)]
grid=u.HoeLandscapeGrid()
for k,val in (("coarse_x",NX),("coarse_y",NY),("upsample",1),("quad_cm",Q),("origin",V2(X0,Y0)),("proxy_components",2)):S(grid,k,val)
landmat=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/SurfaceVariants/M_RiverBankArt_LandscapeBlend");assert landmat
land=lib.create_landscape(w,landmat,LAYER,grid,heights,[],[]);assert land;land.set_actor_label("Forgebox_Roadside_SyntheticLandscape")
worldsettings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(worldsettings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
sun=spawn(u.DirectionalLight,"Forgebox_Roadside_Sun",V(0,0,2000),u.Rotator(pitch=-42,yaw=-28));S(sun.get_component_by_class(u.DirectionalLightComponent),"intensity",3.)
spawn(u.SkyAtmosphere,"Forgebox_Roadside_Sky",V());sky=spawn(u.SkyLight,"Forgebox_Roadside_SkyLight",V());sk=sky.get_component_by_class(u.SkyLightComponent);sk.set_mobility(u.ComponentMobility.MOVABLE);S(sk,"real_time_capture",True)
manifest=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\RoadLamps\manifest.json").read_text(encoding="utf-8-sig"))
api=u.HOEForgeboxRoadSectionAuthoring
kinds=[(u.HOERoadProfileKind.COBBLED_INTERCITY,"Cobble","Cobbled",0.,32000.,2500.,65.),(u.HOERoadProfileKind.RURAL_GRAVEL,"Gravel","Gravel",2000.,10000.,3000.,40.),(u.HOERoadProfileKind.DIRT_CART_ROAD,"Dirt","Dirt",4000.,10000.,3500.,40.),(u.HOERoadProfileKind.FOOTPATH,"Footpath",None,-2000.,10000.,2500.,35.)]
roads=[]
for kind,name,lamp,y,L,spacing,outset in kinds:
    result=api.create_road_profile(kind,V(-16000.,y,200.));a=result[0] if isinstance(result,tuple) else result;assert a,result
    a.set_actor_label("Forgebox_Roadside_"+name);S(a,"rebuild_on_construction",False)
    s=G(a,"path_spline");s.clear_spline_points(False);s.add_spline_point(V(0,0,0),u.SplineCoordinateSpace.LOCAL,False);s.add_spline_point(V(L,0,0),u.SplineCoordinateSpace.LOCAL,False)
    s.set_spline_point_type(0,u.SplinePointType.LINEAR,False);s.set_spline_point_type(1,u.SplinePointType.LINEAR,False);s.update_spline()
    p=G(a,"profile")
    for k,val in (("natural_surface",True),("sample_step_cm",125.),("fit_roadside_to_landscape",True),("road_lamps",bool(lamp)),("lamp_lights",bool(lamp)),("lamp_interval_cm",spacing),("lamp_outset_cm",outset)):S(p,k,val)
    if name=="Cobble":
        for k,val in (("left_fence",True),("right_fence",True),("interrupted_fence_runs",True),("fence_run_length_cm",10000.),("fence_run_gap_cm",400.)):S(p,k,val)
        # Explicit crossing 150–158m, merged with second interval.
        x1=u.HOERoadsideExclusion();S(x1,"start_cm",15000.);S(x1,"end_cm",15500.);S(x1,"side",0)
        x2=u.HOERoadsideExclusion();S(x2,"start_cm",15300.);S(x2,"end_cm",15800.);S(x2,"side",0);S(p,"roadside_exclusions",[x1,x2])
    if lamp:
        m=manifest[lamp];mesh=u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps/"+Path(m["file"]).stem);assert mesh
        S(a,"road_lamp_mesh",mesh);b=mesh.get_bounding_box();sign=1 if b.min.y<-b.max.y else -1
        x,y0,z=m["emitter_source_m"];S(p,"lamp_emitter_local_cm",V(x*100.,y0*100.*sign,z*100.));S(p,"lamp_arm_positive_y",y0*sign>0.)
        S(p,"lamp_base_half_width_cm",m["base_footprint_max_m"]*50.)
    mat=u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/M_RoadNatural_"+name);assert mat
    for prop in ("carriageway_material","left_shoulder_material","right_shoulder_material"):S(a,prop,mat)
    S(a,"profile",p);S(a,"terrain_fit",u.HOERoadTerrainFit.LANDSCAPE_CENTER_AND_SHOULDER_EDGES);roads.append(a)
coords=[V2(X0+i*Q,Y0+j*Q) for j in range(NY) for i in range(NX)]
def saved_hash():
    heights=list(lib.sample_saved_landscape(land,coords));assert len(heights)==NX*NY and all(math.isfinite(z) for z in heights)
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
def trace_land(P):
    ignore=[a for a in sub.get_all_level_actors() if not isinstance(a,u.LandscapeProxy)]
    r=u.SystemLibrary.line_trace_single(w,P+V(0,0,300),P-V(0,0,300),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r;assert h and h.to_tuple()[0];return h.to_tuple()[5].z
def verify():
    before=saved_hash();gap=[(10000.,10400.),(15000.,15800.),(20400.,20800.),(30800.,31200.)]
    for a in roads:
        a.rebuild_road();assert G(a,"last_build_valid"),G(a,"generation_status")
        p=G(a,"profile");name=a.get_actor_label();post=G(a,"fence_posts");rail=G(a,"fence_panels");lamps=G(a,"lamp_posts");lights=list(G(a,"lamp_light_components"))
        assert lamps.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        assert len(lights)==lamps.get_instance_count()
        for i in range(lamps.get_instance_count()):
            t=lamps.get_instance_transform(i,True);base=t.translation
            assert -9.<base.z-trace_land(base)<.1
            emitter=u.MathLibrary.transform_location(t,G(p,"lamp_emitter_local_cm"));assert (lights[i].get_world_location()-emitter).length()<.02
        if name.endswith("_Cobble"):
            assert post.get_instance_count()>250 and rail.get_instance_count()>240
            for i in range(post.get_instance_count()):
                t=post.get_instance_transform(i,True);d=t.translation.x+16000.
                assert not any(l+.01<d<r-.01 for l,r in gap)
                assert -9.<t.translation.z-trace_land(t.translation)<.1
            for i in range(rail.get_instance_count()):
                t=rail.get_instance_transform(i,True);a0=t.translation.x+16000.;b0=u.MathLibrary.transform_location(t,V(200,0,0)).x+16000.
                assert not any(a0<r-.01 and b0>l+.01 for l,r in gap)
            arr,msg=api.build_road_sections(a,10000.,True);assert len(arr)==4,msg
            assert api.validate_road_sections(a);assert sum(G(x,"lamp_posts").get_instance_count() for x in arr)==lamps.get_instance_count()
            assert api.restore_road_source(a)
        if name.endswith("_Footpath"):assert lamps.get_instance_count()==0 and len(lights)==0
        else:assert lamps.get_instance_count()>2
        print("HOE ROADSIDE ACTUAL PASS",name,"posts",post.get_instance_count(),"panels",rail.get_instance_count(),"lamps",lamps.get_instance_count(),"lights",len(lights))
    assert saved_hash()==before and eal.save_loaded_asset(u.load_asset(LAYER),False) and level.save_current_level()
    print("HOE ROADSIDE ACTUAL MAP SAVED",PATH,"height hash",before)
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();handle=None
def cb(dt):
    global handle
    if time.monotonic()-mark<7.:return
    u.unregister_slate_post_tick_callback(handle);handle=None
    try:verify()
    except Exception as e:print("HOE ROADSIDE ACTUAL FAIL",e,traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(cb)
