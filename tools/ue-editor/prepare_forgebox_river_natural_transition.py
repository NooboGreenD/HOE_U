"""Staged, unexecuted: independent 108m natural-bed slope transition and actual crest fit. Never edits old fixtures."""
import unreal as u, math, array, hashlib, bisect, time, traceback
V=u.Vector; V2=u.Vector2D; G=lambda a,p:a.get_editor_property(p); S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RiverNaturalTransitionTest";LAYER="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/LI_TransitionTrack"
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH) and not eal.does_asset_exist(LAYER)
assert level.new_level(PATH,False);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
def spawn(cls,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,p,rot);assert a;a.set_actor_label(label);return a
rcls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERiverSplineActor")
a=spawn(rcls,"Forgebox_Natural_Transition",V());S(a,"rebuild_on_construction",False)
assert a.apply_preset(u.HOERiverPreset.MOUNTAIN_TORRENT)
p=G(a,"profile")
for key,val in {"water_width_cm":500.,"depth_cm":100.,"bank_width_cm":150.,"bank_rise_cm":50.,"sample_step_cm":50.,"natural_bed":True,"natural_seed":1947,"natural_bank_variation":.12,"natural_bed_relief":.18,"fit_natural_bank_crests":False}.items():S(p,key,val)
S(a,"profile",p)
s=G(a,"path_spline");s.clear_spline_points(False);s.set_closed_loop(False,False)
def zgrade(x):
    t=max(0.,min(1.,(x-3600.)/2400.))
    drop=.09*(min(x,3600.)+2400.*(t-t**3+.5*t**4))
    return 700.-drop,.09*(1.-t*t*(3.-2*t))
for i,x in enumerate(range(0,10801,600)):
    z,g=zgrade(x);s.add_spline_point(V(x-5400.,0.,z),u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
    s.set_tangent_at_spline_point(i,V(600.,0.,-600.*g),u.SplineCoordinateSpace.LOCAL,False)
s.update_spline()
base="/Game/HOE/Art/Environment/Forgebox/RiverLookdev/Materials/M_RiverLookdev_"
bank="/Game/HOE/Art/Environment/Forgebox/RiverBankArt/SurfaceVariants/M_RiverBankArt_"
for k,n in (("water_material","Water"),("shallow_material","Shallow"),("bed_material","Bed"),("wet_bank_material","WetBank"),("bank_material","Bank")):
    # Old art is read-only placeholder; final unified water graph later.
    mat=u.load_asset(bank+n+"Blend") if n in ("Bed","WetBank","Bank") else u.load_asset(base+n)
    assert mat;S(a,k,mat)
a.rebuild_river();assert G(a,"last_build_valid"),G(a,"generation_status")
q=a.survey_river_terrain(10000.);assert G(q,"valid"),G(q,"status")
rows=G(q,"stations");assert len(rows)>150
xs=[G(r,"bed_position").x for r in rows];assert all(x<y for x,y in zip(xs,xs[1:]))
def mix(x,y,t):return x+(y-x)*t
def crossrow(i):
    r=rows[i];d=G(r,"distance_cm")*.01;seed=1947*.01371
    sig=lambda shift:.6*math.sin(d*.43+seed+shift)+.4*math.sin(d*.91-seed*.7+shift*1.6)
    lh=250*(1+.12*sig(.2));rh=250*(1+.12*sig(2.1));lb=150*(1+.12*sig(3.8));rb=150*(1+.12*sig(5.1))
    # Surface Z at same distance, use native sampled spline not approximation.
    z=s.get_location_at_distance_along_spline(G(r,"distance_cm"),u.SplineCoordinateSpace.WORLD).z
    rr=G(r,"right_bank_position");ll=G(r,"left_bank_position")
    return d,z,lh,rh,lb,rb,ll.z-z,rr.z-z
rr=[crossrow(i) for i in range(len(rows))]
def h(x,y):
    idx=max(0,min(len(xs)-2,bisect.bisect_right(xs,x)-1));t=max(0.,min(1.,(x-xs[idx])/(xs[idx+1]-xs[idx])))
    d,z,lh,rh,lb,rb,lr,rrise=[mix(j,k,t) for j,k in zip(rr[idx],rr[idx+1])]
    side=y>=0;half=rh if side else lh;b=rb if side else lb;rise=rrise if side else lr;q=abs(y)
    if q<=half:
        # Keep independent physical Landscape below rounded authored bed; no coincident faces.
        return z-145.
    if q<=half+b:
        f=(q-half)/b;return z+mix(0.,rise,f)-4.
    return z+rise-4.+8.*math.sin(y*.004)*min(1.,(q-half-b)/500.)
NX=253;NY=127;QUAD=50.;X0=-6300.;Y0=-3150.
heights=[h(X0+i*QUAD,Y0+j*QUAD) for j in range(NY) for i in range(NX)]
grid=u.HoeLandscapeGrid()
for k,v in (("coarse_x",NX),("coarse_y",NY),("upsample",1),("quad_cm",QUAD),("origin",V2(X0,Y0)),("proxy_components",2)):S(grid,k,v)
land=lib.create_landscape(w,u.load_asset(bank+"LandscapeBlend"),LAYER,grid,heights,[],[]);assert land;land.set_actor_label("Forgebox_Natural_SyntheticLandscape")
worldsettings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(worldsettings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
sun=spawn(u.DirectionalLight,"Forgebox_Natural_Sun",V(0,0,2000),u.Rotator(pitch=-42,yaw=-28));S(sun.get_component_by_class(u.DirectionalLightComponent),"intensity",4.)
spawn(u.SkyAtmosphere,"Forgebox_Natural_Sky",V())
sky=spawn(u.SkyLight,"Forgebox_Natural_SkyLight",V());sk=sky.get_component_by_class(u.SkyLightComponent);sk.set_mobility(u.ComponentMobility.MOVABLE);S(sk,"real_time_capture",True)
coords=[V2(X0+i*QUAD,Y0+j*QUAD) for j in range(NY) for i in range(NX)]
def saved_hash():
    heights=list(lib.sample_saved_landscape(land,coords));assert len(heights)==NX*NY and all(math.isfinite(z) for z in heights)
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
def trace(p,ignore):
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,500),p-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None
def verify():
    before=saved_hash();p=G(a,"profile");S(p,"fit_natural_bank_crests",True);S(a,"profile",p);a.rebuild_river();assert G(a,"last_build_valid"),G(a,"generation_status")
    q=a.survey_river_terrain(10000.);assert G(q,"valid") and G(q,"missing_samples")==0,G(q,"status")
    stations=G(q,"stations");others=[x for x in sub.get_all_level_actors() if x!=a];max_err=0.;max_crest=0.
    for i,r in enumerate(stations):
        max_crest=max(max_crest,abs(G(r,"left_bank_clearance_cm")-.75),abs(G(r,"right_bank_clearance_cm")-.75))
        if i%7==0 and 0<i<len(stations)-1:
            pos=G(r,"bed_position");hit=trace(pos,others);assert hit and hit[9]==a;max_err=max(max_err,abs(hit[5].z-pos.z))
    assert max_crest<.1 and max_err<.2,(max_crest,max_err)
    assert saved_hash()==before
    print("HOE NATURAL RIVER ACTUAL FIT PASS",G(q,"status"),"max crest cm",max_crest,"actual bed collision cm",max_err,"height hash",before)
    assert eal.save_loaded_asset(u.load_asset(LAYER),False) and level.save_current_level()
    print("HOE NATURAL RIVER MAP SAVED",PATH)
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();handle=None
def cb(dt):
    global handle
    if time.monotonic()-mark<7.:return
    u.unregister_slate_post_tick_callback(handle);handle=None
    try:verify()
    except Exception as e:print("HOE NATURAL RIVER FIXTURE FAIL",e,traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(cb)
