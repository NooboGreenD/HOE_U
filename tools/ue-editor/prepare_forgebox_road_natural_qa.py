"""Staged, unexecuted. New independent actual Landscape + 30/60 degree natural road profiles. No old maps/terrain touched."""
import unreal as u, math, hashlib, array, time, traceback
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RoadNaturalQATest";LAYER="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/LI_RoadNaturalTrack"
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH) and not eal.does_asset_exist(LAYER)
assert level.new_level(PATH,False);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
def spawn(cls,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,p,rot);assert a;a.set_actor_label(label);return a
NX=253;NY=253;Q=50.;X0=-6300.;Y0=-6300.
def terrain(x,y):return 150.+.027*x+.012*y+10.*math.sin(x/1100.)*math.cos(y/1800.)
heights=[terrain(X0+i*Q,Y0+j*Q) for j in range(NY) for i in range(NX)]
grid=u.HoeLandscapeGrid()
for k,val in (("coarse_x",NX),("coarse_y",NY),("upsample",1),("quad_cm",Q),("origin",V2(X0,Y0)),("proxy_components",2)):S(grid,k,val)
landmat=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverLookdev/Materials/M_RiverLookdev_Landscape");assert landmat
land=lib.create_landscape(w,landmat,LAYER,grid,heights,[],[]);assert land;land.set_actor_label("Forgebox_RoadNatural_SyntheticLandscape")
worldsettings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(worldsettings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
sun=spawn(u.DirectionalLight,"Forgebox_RoadNatural_Sun",V(0,0,2000),u.Rotator(pitch=-42,yaw=-28));S(sun.get_component_by_class(u.DirectionalLightComponent),"intensity",4.)
spawn(u.SkyAtmosphere,"Forgebox_RoadNatural_Sky",V());sky=spawn(u.SkyLight,"Forgebox_RoadNatural_SkyLight",V());sk=sky.get_component_by_class(u.SkyLightComponent);sk.set_mobility(u.ComponentMobility.MOVABLE);S(sk,"real_time_capture",True)
api=u.HOEForgeboxRoadSectionAuthoring
kinds=[(u.HOERoadProfileKind.COBBLED_INTERCITY,"Cobble",30,-4400.,0.),(u.HOERoadProfileKind.RURAL_GRAVEL,"Gravel",60,-1700.,0.),(u.HOERoadProfileKind.DIRT_CART_ROAD,"Dirt",30,900.,1.5),(u.HOERoadProfileKind.FOOTPATH,"Footpath",60,3500.,0.)]
roads=[]
for kind,name,degrees,y,rut in kinds:
    result=api.create_road_profile(kind,V(-4000.,y,200.));a=result[0] if isinstance(result,tuple) else result;assert a,result
    a.set_actor_label("Forgebox_RoadNatural_"+name);S(a,"rebuild_on_construction",False)
    s=G(a,"path_spline");s.clear_spline_points(False)
    R=4000.;theta=math.radians(degrees);seg=theta/8.
    # circular custom-tangent arc with XY chord-length tangents; real fit samples Landscape.
    for i in range(9):
        t=i*seg;x=R*math.sin(t);yy=R*(1.-math.cos(t));pos=V(x,yy,terrain(x-4000,yy+y)-200.)
        s.add_spline_point(pos,u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
        s.set_tangent_at_spline_point(i,V(R*seg*math.cos(t),R*seg*math.sin(t),.027*R*seg*math.cos(t)+.012*R*seg*math.sin(t)),u.SplineCoordinateSpace.LOCAL,False)
    s.update_spline()
    p=G(a,"profile")
    for k,val in (("natural_surface",True),("natural_clearance_cm",.75),("natural_crown_pct",1.5),("natural_rut_depth_cm",rut),("sample_step_cm",60.)):S(p,k,val)
    S(a,"profile",p);S(a,"terrain_fit",u.HOERoadTerrainFit.LANDSCAPE_CENTER_AND_SHOULDER_EDGES);roads.append(a)
coords=[V2(X0+i*Q,Y0+j*Q) for j in range(NY) for i in range(NX)]
def saved_hash():
    heights=list(lib.sample_saved_landscape(land,coords));assert len(heights)==NX*NY and all(math.isfinite(z) for z in heights)
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
def trace(p,ignore):
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,300),p-V(0,0,300),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None
def check():
    before=saved_hash();allactors=sub.get_all_level_actors()
    for a in roads:
        a.rebuild_road();assert G(a,"last_build_valid"),G(a,"generation_status")
        q=a.survey_road(False);assert G(q,"valid") and G(q,"missing_samples")==0,G(q,"status")
        p=G(a,"profile");s=G(a,"path_spline");half=G(p,"carriageway_width_cm")*.5
        lw=G(p,"left_shoulder_cm");rw=G(p,"right_shoulder_cm");cols=[-half-lw,-half-lw*.5]+[half*i/3. for i in range(-3,4)]+[half+rw*.5,half+rw]
        n=0;worst=0.;toeworst=0.
        for r in list(G(q,"stations"))[1:-1:4]:
            assert abs(G(r,"left_clearance_cm")-.75)<.02 and abs(G(r,"right_clearance_cm")-.75)<.02
            d=G(r,"distance_cm");c=G(r,"crown_position");t=s.get_direction_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);length=math.hypot(t.x,t.y);right=V(-t.y/length,t.x/length,0.)
            for i,x in enumerate(cols):
                # Exact outer edge is zero-area ray ambiguity; survey exact toe, probe 0.25cm inside physical strip.
                if i==0:x+=.25
                elif i==len(cols)-1:x-=.25
                pos=c+right*x
                lh=trace(pos,[obj for obj in allactors if not isinstance(obj,u.LandscapeProxy)])
                rh=trace(pos,[obj for obj in allactors if obj!=a])
                assert lh and rh and rh[9]==a,(a.get_actor_label(),i,pos,"land hit",lh,"road hit",rh)
                clearance=rh[5].z-lh[5].z
                crown=half*G(p,"natural_crown_pct")*.01*max(0.,1.-(abs(x)/half)**2)
                rut=max(0.,1.-abs(abs(x)/half-2./3.)*5.);expected=.75+max(0.,crown-G(p,"natural_rut_depth_cm")*rut*rut)
                worst=max(worst,abs(clearance-expected))
                if i in (0,len(cols)-1):toeworst=max(toeworst,abs(clearance-.75))
                n+=1
        # Actual finite-width toe coverage at the interpolation of adjacent authored rows.
        rows=list(G(q,"stations"));edge_err=0.;edge_checks=0
        for j in range(1,len(rows)-2,8):
            A,B=rows[j],rows[j+1]
            cm=(G(A,"crown_position")+G(B,"crown_position"))*.5
            for key in ("left_outer_position","right_outer_position"):
                outer=(G(A,key)+G(B,key))*.5
                d=cm-outer;d.z=0.;length=math.hypot(d.x,d.y);assert length>1.
                inward=V(d.x/length,d.y/length,0.)
                # Exact theoretical toe is surveyed above. Physically bracket boundary by interior and exterior rays.
                hit=trace(outer+inward*.5,[obj for obj in allactors if obj!=a])
                outside=trace(outer-inward*1.5,[obj for obj in allactors if obj!=a])
                assert hit and hit[9]==a and not outside,(a.get_actor_label(),key,j,hit,outside)
                edge_err=max(edge_err,abs(hit[5].z-outer.z));edge_checks+=1
        assert edge_err<.5,(a.get_actor_label(),edge_err)
        print("HOE ROAD NATURAL FINITE TOE PASS",a.get_actor_label(),edge_checks,"max cm",edge_err)
        assert worst<.25 and toeworst<.25,(a.get_actor_label(),worst,toeworst)
        print("HOE ROAD NATURAL ACTUAL CROSS FIT PASS",a.get_actor_label(),n,"max cm",worst,"toe cm",toeworst,G(q,"status"))
    assert saved_hash()==before
    assert eal.save_loaded_asset(u.load_asset(LAYER),False) and level.save_current_level()
    print("HOE ROAD NATURAL MAP SAVED",PATH,"height hash",before,len(coords))
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();handle=None
def cb(dt):
    global handle
    if time.monotonic()-mark<7.:return
    u.unregister_slate_post_tick_callback(handle);handle=None
    try:check()
    except Exception as e:print("HOE ROAD NATURAL QA FAIL",e,traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(cb)
