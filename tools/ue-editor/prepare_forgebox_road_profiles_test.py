"""Independent road profile fixture: synthetic Landscape only, no existing world/road modifications."""
import unreal as u,math,time,traceback,hashlib,array,pathlib
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
PATH="/Game/HOE/Maps/Forgebox_RoadProfilesTest";LAYER="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles/Test/LI_Track"
BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles"
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH) and not eal.does_asset_exist(LAYER)
# Original artist pack is imported only to the new independent profile folder, before authoring the isolated map.
art_paths=[BASE+"/Materials/M_RoadProfile_"+k for k in ("Cobble","Gravel","Dirt","Footpath","Shoulder")]+[BASE+"/Meshes/SM_RoadProfile_Fence_"+k for k in ("PostA","PostB","Rail")]
if not all(eal.does_asset_exist(p) for p in art_paths):
    assert not any(eal.does_asset_exist(p) for p in art_paths),"Partial road art import; inspect before retry"
    p=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\import_forgebox_road_profiles_art.py");scope={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
assert all(eal.does_asset_exist(p) for p in art_paths)
assert level.new_level(PATH,False);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
NX=253;NY=127;QUAD=50.;X0=-6300.;Y0=-3150.
# Intentionally nearly flat across road lanes: isolate crown/terrain-fit behavior before testing complex lateral grades.
heights=[100.+.01*(X0+i*QUAD)+8.*math.sin((X0+i*QUAD)/1800.) for j in range(NY) for i in range(NX)]
grid=u.HoeLandscapeGrid()
for k,v in (("coarse_x",NX),("coarse_y",NY),("upsample",1),("quad_cm",QUAD),("origin",V2(X0,Y0)),("proxy_components",2)):S(grid,k,v)
# Existing read-only technical test terrain material supports Track; new isolated Landscape/Layers only.
landmat=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/SurfaceVariants/M_RiverBankArt_LandscapeBlend");assert landmat
land=lib.create_landscape(w,landmat,LAYER,grid,heights,[],[]);assert land
land.set_actor_label("Forgebox_Road_SyntheticLandscape");land.set_folder_path("Forgebox_RoadProfilesTest")
coords=[V2(X0+i*QUAD,Y0+j*QUAD) for j in range(NY) for i in range(NX)]
def sha():
    z=list(lib.sample_saved_landscape(land,coords));assert len(z)==NX*NY and all(math.isfinite(x) for x in z)
    return hashlib.sha256(array.array("f",z).tobytes()).hexdigest()
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadProfileActor");assert cls

def spawn(cls,label,pos,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(cls,pos,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_RoadProfilesTest");return a
profiles=[("CobbledIntercity",u.HOERoadProfileKind.COBBLED_INTERCITY,-2200.),("RuralGravel",u.HOERoadProfileKind.RURAL_GRAVEL,-750.),("DirtCartRoad",u.HOERoadProfileKind.DIRT_CART_ROAD,650.),("Footpath",u.HOERoadProfileKind.FOOTPATH,2100.)]
roads=[]
# Actual imported art is required by this fixture variant.
mat_suffix={"CobbledIntercity":"Cobble","RuralGravel":"Gravel","DirtCartRoad":"Dirt","Footpath":"Footpath"}
for i,(label,kind,y) in enumerate(profiles):
    a=spawn(cls,"Forgebox_Road_"+label,V(0,0,0));S(a,"rebuild_on_construction",False);a.set_actor_location(V(0,0,0),False,True);assert a.apply_profile(kind),G(a,"generation_status")
    s=G(a,"path_spline");s.clear_spline_points(False);s.set_closed_loop(False,False)
    for j,x in enumerate(range(-5400,5401,900)):
        q=V(float(x),y+105.*math.sin(x/2500.),200.+.01*x);s.add_spline_point(q,u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(j,u.SplinePointType.CURVE,False)
        s.set_scale_at_spline_point(j,V(1.,1.+.085*math.sin(x/1900.),1.),False)
    s.update_spline();p=G(a,"profile")
    S(p,"uv_along_tile_cm",200.);S(p,"uv_across_tile_cm",200.) # artist manifest 2m repeat, physical UV preserved
    if i==0:
        S(p,"left_fence",True);S(p,"right_fence",False);S(p,"fence_panel_native_length_cm",200.)
        S(a,"fence_post_mesh",u.load_asset(BASE+"/Meshes/SM_RoadProfile_Fence_PostA"));S(a,"fence_panel_mesh",u.load_asset(BASE+"/Meshes/SM_RoadProfile_Fence_Rail"))
    if i==1:S(p,"right_shoulder_cm",0.) # prove asymmetric independent shoulder geometry
    if i==3:S(p,"left_shoulder_cm",0.);S(p,"right_shoulder_cm",0.)
    S(a,"profile",p);S(a,"terrain_fit",u.HOERoadTerrainFit.LANDSCAPE_CENTER_AND_SHOULDER_EDGES);S(a,"uv_origin_cm",12345.)
    for prop,name in (("carriageway_material","M_RoadProfile_"+mat_suffix[label]),("left_shoulder_material","M_RoadProfile_Shoulder"),("right_shoulder_material","M_RoadProfile_Shoulder")):
        path=BASE+"/Materials/"+name
        if eal.does_asset_exist(path):S(a,prop,u.load_asset(path))
    roads.append(a)

sun=spawn(u.DirectionalLight,"Forgebox_Road_Sun",V(0,0,2000),u.Rotator(pitch=-42,yaw=-25));c=sun.get_component_by_class(u.DirectionalLightComponent);S(c,"intensity",4.);S(c,"atmosphere_sun_light",True)
spawn(u.SkyAtmosphere,"Forgebox_Road_Sky",V());sky=spawn(u.SkyLight,"Forgebox_Road_SkyLight",V(0,0,1000));c=sky.get_component_by_class(u.SkyLightComponent);c.set_mobility(u.ComponentMobility.MOVABLE);S(c,"real_time_capture",True)

def trace(p,keep):
    ignored=[a for a in sub.get_all_level_actors() if a not in keep]
    result=u.SystemLibrary.line_trace_single(w,p+V(0,0,1000),p-V(0,0,1000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,u.DrawDebugTrace.NONE,True)
    h=result[1] if isinstance(result,tuple) else result;assert h and h.to_tuple()[0],p
    t=h.to_tuple();assert t[9] in keep;return t[5],t[9]

def survey(a,authored):
    q=a.survey_road(authored);assert G(q,"valid") and G(q,"missing_samples")==0,G(q,"status")
    rows=G(q,"stations");assert G(q,"landscape_hits")==3*len(rows)
    assert all(G(r,"landscape_mask")==7 for r in rows)
    return q,rows

def check(a,i):
    a.rebuild_road();assert G(a,"last_build_valid"),G(a,"generation_status")
    mesh=G(a,"road_mesh");expected=(3,2,3,1)[i];assert mesh.get_num_sections()==expected,(i,mesh.get_num_sections(),expected)
    q,rows=survey(a,False);p=G(a,"profile");maxerr=0.
    for index in range(1,len(rows)-1,max(1,len(rows)//17)):
        r=rows[index];center=G(r,"crown_position");hit,_=trace(center,[a]);maxerr=max(maxerr,abs(hit.z-center.z))
        d=G(r,"distance_cm");s=G(a,"path_spline");right=s.get_right_vector_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);scale=s.get_scale_at_distance_along_spline(d).y;half=.5*G(p,"carriageway_width_cm")*scale
        for side in (-1.,1.):
            at=center+right*(half*.92*side);surface,_=trace(at,[a]);terrain,_=trace(at,[land]);assert surface.z-terrain.z>2.,(a.get_actor_label(),surface.z-terrain.z)
        ground,_=trace(center,[land]);rise=half*G(p,"crown_crossfall_pct")*.01
        assert abs(center.z-ground.z-5.-rise)<.20,(a.get_actor_label(),center.z,ground.z,rise)
    assert maxerr<.2,(a.get_actor_label(),maxerr)
    authored,_=survey(a,True)
    assert G(authored,"max_fill_cm")>30.,G(authored,"status")
    print("HOE ROAD PROFILE EDITOR PASS",a.get_actor_label(),G(a,"generation_status"),"mesh slots",expected,"max center collision error",maxerr,G(q,"status"),"authored",G(authored,"status"))
    return q,rows

def verify():
    before=sha();audit=lib.audit_landscape(land,2,1);assert G(audit,"components")==2 and G(audit,"missing_components")==0 and G(audit,"mismatched_edge_samples")==0
    for i,a in enumerate(roads):
        q,rows=check(a,i);before_count=G(a,"last_valid_sample_count");check(a,i);assert G(a,"last_valid_sample_count")==before_count
    # True terrain-only drape ignores an unrelated raised blocking actor.
    a=roads[0];q,rows=survey(a,False);r=rows[len(rows)//2];center=G(r,"crown_position")
    blocker=spawn(u.StaticMeshActor,"Forgebox_Road_SurveyProofBlocker",center+V(0,0,180));c=blocker.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    _,who=trace(center,[a,land,blocker]);assert who==blocker
    a.rebuild_road();q2,r2=survey(a,False);assert (G(r2[len(r2)//2],"crown_position")-center).length()<.02 and G(q2,"landscape_hits")==G(q,"landscape_hits")
    assert sub.destroy_actor(blocker);print("HOE ROAD LANDSCAPE BLOCKER IGNORED PASS")
    # Strict missing terrain rejects and preserves last valid generated local mesh/collision.
    s=G(a,"path_spline");n=s.get_number_of_spline_points()-1;old=s.get_location_at_spline_point(n,u.SplineCoordinateSpace.LOCAL);old_count=G(a,"last_valid_sample_count");prior_hit,_=trace(center,[a])
    s.set_location_at_spline_point(n,old+V(12000.,0,0),u.SplineCoordinateSpace.LOCAL,True);a.rebuild_road();assert not G(a,"last_build_valid") and "Missing Landscape" in G(a,"generation_status"),G(a,"generation_status")
    assert G(a,"last_valid_sample_count")==old_count and G(a,"road_mesh").get_num_sections()==3
    hit,_=trace(center,[a]);assert (hit-prior_hit).length()<.02
    s.set_location_at_spline_point(n,old,u.SplineCoordinateSpace.LOCAL,True);check(a,0);print("HOE ROAD STRICT MISSING RETAINED LAST VALID GEOMETRY PASS")
    # Actual imported art HISM fence: exact global lattice and each panel endpoint on the next post ground datum.
    a=roads[0];posts=G(a,"fence_posts");panels=G(a,"fence_panels");count=posts.get_instance_count();L=G(a,"last_valid_length_cm");first=math.ceil((G(a,"uv_origin_cm")-.00001)/200.)*200.-G(a,"uv_origin_cm")
    assert G(a,"last_build_valid") and count==math.floor((L-first+.00001)/200.)+1 and panels.get_instance_count()==count-1 and count>40
    assert G(posts,"static_mesh").get_name()=="SM_RoadProfile_Fence_PostA" and G(panels,"static_mesh").get_name()=="SM_RoadProfile_Fence_Rail"
    endpoint_error=0.
    for k in range(count-1):
        x=posts.get_instance_transform(k,True).translation;y=posts.get_instance_transform(k+1,True).translation;panel=panels.get_instance_transform(k,True)
        endpoint_error=max(endpoint_error,(u.MathLibrary.transform_location(panel,V(200,0,0))-y).length())
        assert (panel.translation-x).length()<.02 and abs(panel.scale3d.x*200.-(y-x).length())<.05
    assert endpoint_error<.1 and posts.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and panels.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    print("HOE ROAD OPTIONAL FENCE HISM PASS",count,count-1,"unique lattice posts/exact panel endpoints",endpoint_error,"cm; art meshes, visual collision off")
    # Width transaction and actual road collision after Undo/Redo.
    original=G(G(a,"profile"),"carriageway_width_cm")
    with u.ScopedEditorTransaction("Independent road width proof"):
        a.modify();p=G(a,"profile");S(p,"carriageway_width_cm",original+60.);S(a,"profile",p);a.rebuild_road()
    assert G(a,"last_build_valid")
    u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO");assert abs(G(G(a,"profile"),"carriageway_width_cm")-original)<.01;assert G(a,"last_build_valid")
    u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO");assert abs(G(G(a,"profile"),"carriageway_width_cm")-original-60.)<.01;assert G(a,"last_build_valid")
    u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO");assert abs(G(G(a,"profile"),"carriageway_width_cm")-original)<.01;check(a,0)
    print("HOE ROAD WIDTH UNDO REDO PASS")
    assert sha()==before;print("HOE ROAD LANDSCAPE HASH UNCHANGED",before,NX*NY)
    li=u.load_asset(LAYER);assert li and eal.save_loaded_asset(li,False);assert level.save_current_level();print("HOE ROAD PROFILE MAP SAVED",PATH)
    sub.set_selected_level_actors([])

views=[("Overview",V(0,0,150.),V(-2800,3500,4100)),("CobbleFence",V(0,-2240,110.),V(-500,-2900,780)),("Gravel",V(0,-750,110.),V(-420,-1150,660)),("DirtPath",V(0,1120,110.),V(-450,1700,800))]
u.EditorPythonScripting.set_keep_python_script_alive(True);mark=time.monotonic();handle=None;phase=0;busy=False;idx=0
def callback(dt):
    global handle,phase,mark,busy,idx
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>4.:
            verify();phase=1;mark=now
        elif phase==1 and now-mark>10.:
            label,aim,cam=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=2;mark=now
        elif phase==2 and now-mark>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE ROAD PROFILE SHOT",views[idx][0]);phase=3;mark=now
        elif phase==3 and now-mark>2.:
            idx+=1
            if idx==len(views):
                print("HOE ROAD PROFILE SESSION PASS");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=1;mark=now-10.
    except Exception as e:
        print("HOE ROAD PROFILE FAIL",e,traceback.format_exc())
        if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
        u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)

