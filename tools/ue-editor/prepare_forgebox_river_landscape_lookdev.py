"""Synthetic test-only Landscape and original opt-in lookdev; stable 0.27 preview/map never modified."""
import unreal as u, math, bisect, pathlib, hashlib, array, time, traceback, random
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor()
PATH="/Game/HOE/Maps/Forgebox_RiverLandscapeLookdevTest"
BASE="/Game/HOE/Art/Environment/Forgebox/RiverLookdev"
LAYER=BASE+"/Landscape/LI_Track"
assert not eal.does_asset_exist(PATH) and not eal.does_asset_exist(LAYER),"Refuse replacing an existing synthetic test map or layer"
art={"water_material":"Water","shallow_material":"Shallow","bed_material":"Bed","wet_bank_material":"WetBank","bank_material":"Bank","landscape":"Landscape"}
artpaths={k:BASE+"/Materials/M_RiverLookdev_"+n for k,n in art.items()}
if all(eal.does_asset_exist(p) for p in artpaths.values()):
    mats={k:u.load_asset(p) for k,p in artpaths.items()}
else:
    assert not any(eal.does_asset_exist(p) for p in artpaths.values()),"Partial lookdev import; inspect before retry"
    p=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\import_forgebox_river_lookdev.py")
    env={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
    mats=env["materials"]
assert all(mats.values())
assert level.new_level(PATH,False);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
def spawn(cls,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,p,rot);assert a
    a.set_actor_label(label);a.set_folder_path("Forgebox_RiverLandscapeLookdev");return a
rcls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERiverSplineActor");assert rcls
def river(label,preset,points,override):
    a=spawn(rcls,label,V(0,0,0));S(a,"rebuild_on_construction",False)
    s=G(a,"path_spline");s.clear_spline_points(False);s.set_closed_loop(False,False)
    for i,(x,y,z,ws,ds) in enumerate(points):
        s.add_spline_point(V(x,y,z),u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
        s.set_scale_at_spline_point(i,V(1.,ws,ds),False)
    s.update_spline()
    for k,m in mats.items():
        if k!="landscape":S(a,k,m)
    assert a.apply_preset(preset),G(a,"generation_status")
    p=G(a,"profile")
    for k,v in override.items():S(p,k,v)
    S(a,"profile",p);a.rebuild_river();S(a,"rebuild_on_construction",True)
    assert G(a,"last_build_valid"),G(a,"generation_status")
    print("HOE RIVER LANDSCAPE ROUTE",label,G(a,"generation_status"))
    return a
settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)))
S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
pts=[(x,-850+350*math.sin((x+1200)/2600),220-.012*(x+5400),1.+.10*math.sin(x/1700),1.+.075*math.cos(x/1900)) for x in range(-5400,5401,900)]
main=river("Forgebox_Lookdev_Calm",u.HOERiverPreset.WIDE_RIVER,pts,{"water_width_cm":850.,"depth_cm":140.,"bank_width_cm":220.,"bank_rise_cm":60.,"shallow_fraction":.20,"sample_step_cm":75.,"uv_tile_cm":300.})
pts2=[(x,1550+210*math.sin((x-500)/1650),830-.125*(x+5100),1.+.13*math.cos(x/1600),1.+.12*math.sin(x/1800)) for x in range(-5100,5101,850)]
torrent=river("Forgebox_Lookdev_Torrent",u.HOERiverPreset.MOUNTAIN_TORRENT,pts2,{"water_width_cm":330.,"bank_width_cm":100.,"bank_rise_cm":55.,"depth_cm":70.,"sample_step_cm":65.})
rivers=[main,torrent]
# The new test terrain is authored from these actual spline cross-sections BEFORE the read-only verification.
# This is not a terrain-modifying feature of the river actor. No landscape on any other map is opened or touched.
def station_rows(a):
    s=G(a,"path_spline");p=G(a,"profile");L=s.get_spline_length();n=math.ceil(L/90.)
    rows=[]
    for i in range(n+1):
        d=L*i/n;q=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);sc=s.get_scale_at_distance_along_spline(d)
        rows.append((q.x,q.y,q.z,G(p,"water_width_cm")*.5*sc.y,G(p,"depth_cm")*sc.z,G(p,"bank_width_cm")*sc.y,G(p,"bank_rise_cm"),G(p,"shallow_fraction")))
    assert all(x[0]<y[0] for x,y in zip(rows,rows[1:]))
    return rows,[x[0] for x in rows]
plans=[station_rows(a) for a in rivers]
def clamp(t,a=0.,b=1.):return max(a,min(b,t))
def lerp(a,b,t):return a+(b-a)*t
def smooth(t):return t*t*(3.-2.*t)
def crossheight(dist,half,depth,bank,rise,shallow):
    inn=half*(1.-2.*shallow);bottom=.55*inn
    if dist<=bottom:h=-depth
    elif dist<=inn:h=lerp(-depth,-.35*depth,(dist-bottom)/(inn-bottom))
    elif dist<=half:h=lerp(-.35*depth,0.,(dist-inn)/(half-inn))
    elif dist<=half+.4*bank:h=lerp(0.,.6*rise,(dist-half)/(.4*bank))
    elif dist<=half+bank:h=lerp(.6*rise,rise,(dist-half-.4*bank)/(.6*bank))
    else:h=rise
    return h
def near(plan,x,y):
    rows,xs=plan;j=bisect.bisect_left(xs,x);best=None;bd=1.e30
    for i in range(max(0,j-17),min(len(rows)-1,j+17)):
        a,b=rows[i],rows[i+1];dx=b[0]-a[0];dy=b[1]-a[1]
        t=clamp(((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy));nx=lerp(a[0],b[0],t);ny=lerp(a[1],b[1],t)
        d=(x-nx)**2+(y-ny)**2
        if d<bd:bd=d;best=tuple(lerp(a[k],b[k],t) for k in range(2,8))
    assert best is not None
    return math.sqrt(bd),*best
def landheight(x,y):
    base=140.+75.*math.sin(x/2100.)*math.cos(y/1500.)+45.*math.sin((x+y)/1250.)
    best_weight=0.;best=base
    for idx,plan in enumerate(plans):
        d,z,half,depth,bank,rise,shallow=near(plan,x,y);outer=half+bank
        if d<=outer:
            # 18cm support gap through subwater channel, fading to 5cm at the outer crest to avoid coplanar z-fight.
            under=lerp(20. if idx else 16.,5.,smooth(clamp((d-half)/bank)))
            v=z+crossheight(d,half,depth,bank,rise,shallow)-under;weight=1.
        else:
            width=1000. if idx else 800.;weight=1.-smooth(clamp((d-outer)/width));v=z+rise-5.
        if weight>best_weight:best_weight=weight;best=lerp(base,v,weight)
    return best
NX=253;NY=127;QUAD=50.;X0=-6300.;Y0=-3150.
heights=[landheight(X0+i*QUAD,Y0+j*QUAD) for j in range(NY) for i in range(NX)]
assert len(heights)==NX*NY and all(math.isfinite(z) for z in heights)
grid=u.HoeLandscapeGrid()
for k,v in (("coarse_x",NX),("coarse_y",NY),("upsample",1),("quad_cm",QUAD),("origin",V2(X0,Y0)),("proxy_components",2)):
    S(grid,k,v)
land=lib.create_landscape(w,mats["landscape"],LAYER,grid,heights,[],[])
assert land, "Synthetic Landscape creation failed"
land.set_actor_label("Forgebox_Lookdev_SyntheticLandscape");land.set_folder_path("Forgebox_RiverLandscapeLookdev")
print("HOE RIVER SYNTHETIC LANDSCAPE CREATED",NX,NY,len(heights),min(heights),max(heights))
sun=spawn(u.DirectionalLight,"Forgebox_Lookdev_Sun",V(0,0,2000),u.Rotator(pitch=-42,yaw=-28))
sun_c=sun.get_component_by_class(u.DirectionalLightComponent);S(sun_c,"intensity",4.0);S(sun_c,"atmosphere_sun_light",True)
sky=spawn(u.SkyAtmosphere,"Forgebox_Lookdev_Sky",V())
sky_light=spawn(u.SkyLight,"Forgebox_Lookdev_SkyLight",V(0,0,2000))
sc=sky_light.get_component_by_class(u.SkyLightComponent);sc.set_mobility(u.ComponentMobility.MOVABLE);S(sc,"real_time_capture",True);S(sc,"intensity",.9)
# The synthetic heightfield is read back from actual Landscape, not inferred from CPU input.
sample_xy=[V2(X0+i*QUAD,Y0+j*QUAD) for j in range(NY) for i in range(NX)]
def saved_hash():
    result=list(lib.sample_saved_landscape(land,sample_xy))
    assert len(result)==len(sample_xy) and all(math.isfinite(z) for z in result),"Cannot read complete synthetic heightfield"
    return hashlib.sha256(array.array("f",result).tobytes()).hexdigest()
def trace(p,ignore):
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,5000),p-V(0,0,5000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None
def check_survey(a):
    q=a.survey_river_terrain(10000.)
    assert G(q,"valid") and G(q,"missing_samples")==0,G(q,"status")
    stations=G(q,"stations");assert G(q,"landscape_hits")==3*len(stations)
    proxies=[p for p in sub.get_all_level_actors() if isinstance(p,u.LandscapeProxy)]
    others=[p for p in sub.get_all_level_actors() if p not in proxies]
    err=0.;maxcut=0.;maxfill=0.
    for s in stations:
        assert G(s,"landscape_mask")==7
        for pos_key,clear_key in (("bed_position","bed_clearance_cm"),("left_bank_position","left_bank_clearance_cm"),("right_bank_position","right_bank_clearance_cm")):
            p=G(s,pos_key);hit=trace(p,others);assert hit and isinstance(hit[9],u.LandscapeProxy),(pos_key,p,hit)
            clearance=p.z-hit[5].z;err=max(err,abs(clearance-G(s,clear_key)));maxcut=max(maxcut,-clearance);maxfill=max(maxfill,clearance)
    assert err<.1 and abs(maxcut-G(q,"max_cut_cm"))<.1 and abs(maxfill-G(q,"max_fill_cm"))<.1
    print("HOE RIVER POSITIVE SURVEY PASS",a.get_actor_label(),G(q,"status"),"max independent trace error cm",err)
    return q
def verify():
    before=saved_hash();audit=lib.audit_landscape(land,2,1)
    assert G(audit,"components")==2 and G(audit,"missing_components")==0 and G(audit,"mismatched_edge_samples")==0,G(audit,"components")
    for a in rivers:
        a.rebuild_river();assert G(a,"last_build_valid")
        q=check_survey(a)
        assert G(q,"max_fill_cm")>0.
    q=check_survey(main)
    st=G(q,"stations")[len(G(q,"stations"))//2];p=G(st,"bed_position");oldz=G(st,"bed_clearance_cm")
    blocker=spawn(u.StaticMeshActor,"Forgebox_SurveyProofBlocker",p+V(0,0,180))
    bc=blocker.get_component_by_class(u.StaticMeshComponent);bc.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));bc.set_collision_profile_name("BlockAll")
    direct=trace(p,[]);assert direct and direct[9]==blocker,"Expected raised blocker for independent trace"
    q2=check_survey(main);mid=G(q2,"stations")[len(G(q2,"stations"))//2]
    assert abs(G(mid,"bed_clearance_cm")-oldz)<.1,"Raised static blocker changed Landscape-only survey"
    assert sub.destroy_actor(blocker),"Could not remove newly created test-only blocker"
    old=main.get_actor_location()
    # Temporary offsets prove both signed cut and fill; precise restoration, no map save while shifted.
    main.set_actor_location(old+V(0,0,80),False,True);main.rebuild_river()
    up=check_survey(main);assert G(up,"max_fill_cm")>65.
    main.set_actor_location(old-V(0,0,80),False,True);main.rebuild_river()
    dn=check_survey(main);assert G(dn,"max_cut_cm")>50.
    main.set_actor_location(old,False,True);main.rebuild_river();restored=check_survey(main)
    st2=G(restored,"stations")[len(G(restored,"stations"))//2]
    assert abs(G(st2,"bed_clearance_cm")-oldz)<.1
    after=saved_hash();assert after==before,(before,after)
    print("HOE RIVER LANDSCAPE HASH UNCHANGED",before,"all",len(sample_xy),"samples, both offsets, raised blocker ignored")
    return restored
# Hand-placed test-only rocks and reeds, existing project props read only. Keep them outside water.
def decorate():
    rng=random.Random(479)
    meshes=[u.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Rock_A"),
        u.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Rock_B")]
    reeds=u.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Reeds")
    assert all(meshes) and reeds
    for idx,a in enumerate(rivers):
        s=G(a,"path_spline");p=G(a,"profile");L=s.get_spline_length()
        for i in range(6):
            d=L*(.13+.14*i);center=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
            right=s.get_right_vector_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
            sc=s.get_scale_at_distance_along_spline(d);outer=(.5*G(p,"water_width_cm")+G(p,"bank_width_cm"))*sc.y
            sign=-1. if i%2 else 1.
            for is_reed in (False,True):
                mesh=reeds if is_reed else meshes[i%2];box=mesh.get_bounding_box();size=box.max-box.min;assert size.z>1.
                target=(rng.uniform(45.,70.) if is_reed else rng.uniform(24.,65.))
                scale=min(1.7,target/size.z);radius=max(size.x,size.y)*scale*.55
                pos=center+right*(sign*(outer+radius+(15. if is_reed else 35.)+(90. if is_reed else 0.)))
                z=list(lib.sample_saved_landscape(land,[V2(pos.x,pos.y)]))[0]
                if not math.isfinite(z):continue
                a2=spawn(u.StaticMeshActor,("Reed" if is_reed else "Rock")+"_%d_%d"%(idx,i),V(pos.x,pos.y,z-box.min.z*scale),u.Rotator(yaw=rng.uniform(-180.,180.)))
                a2.set_actor_scale3d(V(scale,scale,scale));c=a2.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(mesh);c.set_collision_profile_name("NoCollision")
    print("HOE RIVER LOOKDEV DECOR existing rocks/reeds, outside outer banks only")
# Let the new heightfield/collision settle in this isolated editor before readback.
u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=0;mark=time.monotonic();handle=None;busy=False
views=[("Calm",V(-250,-750,180),V(-1600,-1200,650)),
 ("Torrent",V(-900,1400,300),V(-1750,-900,700)),
 ("Overview",V(0,200,260),V(-6800,5300,4400))]
idx=0
def callback(dt):
    global phase,mark,handle,busy,idx
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>4.:
            verify();decorate()
            li=eal.load_asset(LAYER);assert li and eal.save_loaded_asset(li,False)
            assert level.save_current_level()
            print("HOE RIVER LANDSCAPE LOOKDEV MAP SAVED",PATH,len(sub.get_all_level_actors()))
            sub.set_selected_level_actors([]);phase=1;mark=now
        elif phase==1 and now-mark>15.:
            label,aim,delta=views[idx];cam=aim+delta
            u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=2;mark=now
        elif phase==2 and now-mark>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1")
            print("HOE RIVER LANDSCAPE LOOKDEV SHOT",views[idx][0]);phase=3;mark=now
        elif phase==3 and now-mark>2.:
            idx+=1
            if idx==len(views):
                print("HOE RIVER LANDSCAPE LOOKDEV SESSION PASS")
                u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=1;mark=now-15.
    except Exception as e:
        print("HOE RIVER LANDSCAPE LOOKDEV FAIL",e,traceback.format_exc())
        if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
        u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
