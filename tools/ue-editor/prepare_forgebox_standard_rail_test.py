'''Duplicate the accepted R479 play sandbox, add independent standard-gauge track and proxy.'''
import unreal as u, math, hashlib
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
source='/Game/HOE/Maps/Forgebox_NarrowRailPlayTest';dest='/Game/HOE/Maps/Forgebox_StandardRailTest'
assert source in ue.get_editor_world().get_path_name() and not level.is_in_play_in_editor()
retry=u.EditorAssetLibrary.does_asset_exist(dest)
root=Path(r'E:\HOE_5\HOE_U\HOE\Content')
protected=[root/'HOE/Maps/Forgebox_NarrowRailPlayTest.umap',root/'HOE/Art/Kit/Meshes/SM_Kit_Locomotive.uasset']
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
if retry:assert level.load_level(dest)
else:assert level.new_level_from_template(dest,source)
w=ue.get_editor_world();assert dest in w.get_path_name()
assert not any(a.get_actor_label().startswith('Standard_') for a in sub.get_all_level_actors()),'Existing changed fixture; refuse overwrite'
cls=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
ok=lambda r:(r[0] is True or r[0]=='') if isinstance(r,tuple) else (r is True or r=='')
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a
    a.set_actor_label(label);a.set_folder_path('Forgebox_StandardRail');return a
def floor(label,x0,x1,y0,y1,top=-5.):
    a=spawn(u.StaticMeshActor,label,V((x0+x1)/2,(y0+y1)/2,top-50));a.set_actor_scale3d(V((x1-x0)/100,(y1-y0)/100,1))
    c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll');return a
def track(label,points,tangents=None):
    a=spawn(cls('HOEWorldSplineActor'),label,points[0]);S(a,'route_id',label)
    a.configure_standard_rail_preset()
    path=G(a,'path_spline');path.clear_spline_points(False)
    for i,pt in enumerate(points):
        path.add_spline_point(pt,u.SplineCoordinateSpace.WORLD,False)
        if tangents:
            path.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
            path.set_tangents_at_spline_point(i,tangents[i],tangents[i],u.SplineCoordinateSpace.WORLD,False)
        else:path.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
    path.update_spline();a.rebuild_spline()
    result=a.validate_rail_geometry()
    assert ok(result),(label,result,G(a,'generation_status'))
    assert G(a,'generated_pieces')>0,(label,G(a,'generation_status'))
    print('HOE STANDARD TRACK',label,path.get_spline_length(),G(a,'generated_pieces'),result)
    return a
with u.ScopedEditorTransaction('Forgebox isolated full-size railway'):
    # Separate rail route north of accepted R479 test, accessible by a ground link.
    floor('Standard_StationGround',-22000,18000,8500,11500)
    floor('Standard_CurveGround',18000,31500,10000,18000)
    floor('Standard_LeftEnd',-23000,-22000,10500,11500)
    floor('Standard_Platform',-7000,4000,11200,11700,65.)
    main=track('Standard_Straight',[V(-22000,11000,0),V(18000,11000,0)])
    radius=18000.;span=math.pi/8;mag=4*radius*math.tan(span/4)
    points=[];tangents=[]
    for i in range(3):
        t=i*span
        points.append(V(18000+radius*math.sin(t),11000+radius*(1-math.cos(t)),0))
        tangents.append(V(math.cos(t)*mag,math.sin(t)*mag,0))
    curve=track('Standard_Curve',points,tangents)
    net=spawn(cls('HOERailRouteNetwork'),'Standard_Network',V(-22000,11000,0))
    result=net.bake_selected_splines([main,curve],200.)
    assert ok(result),result
    assert G(net,'standard_gauge') and abs(G(net,'standard_gauge_cm')-143.5)<.01 and G(net,'standard_axle_load_tonnes')==18.
    assert ok(net.validate_graph())
    narrow=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Forgebox_Integrated_BaseTrack')
    assert not ok(net.append_open_spline(narrow,200.))
    assert not ok(net.bake_selected_splines([main,narrow],200.))
    assert len(G(G(net,'graph'),'segments'))==2 and ok(net.validate_graph())
    print('HOE STANDARD FAMILY REJECTION PASS')
    # Measure rail centers/scale on actual generated geometry, not just profile defaults.
    comps=main.get_components_by_class(u.SplineMeshComponent)
    assert len(comps)==200,len(comps)
    ys=sorted({round(c.get_start_position().y,3) for c in comps})
    assert ys==[-75.25,75.25],ys
    for c in comps:
        assert abs(c.get_start_scale().x*100-7)<.001
        assert abs(c.get_start_position().z+9-28)<.001
    print('HOE STANDARD GAUGE 143.5cm inner; center gauge 150.5cm; railhead z28cm',ys)
    # Invalid geometric draft must retain the previous valid preview, not clear it.
    tmp=track('Standard_ValidationProbe',[V(-19000,12000,0),V(-15000,12000,0)])
    oldnum=G(tmp,'generated_pieces');path=G(tmp,'path_spline')
    path.set_location_at_spline_point(1,V(-15000,12000,400),u.SplineCoordinateSpace.WORLD,True)
    tmp.rebuild_spline();assert not ok(tmp.validate_rail_geometry()) and G(tmp,'generated_pieces')==oldnum
    assert sub.destroy_actor(tmp)
    print('HOE STANDARD 10% grade rejected; retained',oldnum)
    # Source remains unchanged; standard preview copy only. Not a finished standard locomotive.
    assetroot='/Game/HOE/Art/Transportation/Forgebox/StandardRail'
    u.EditorAssetLibrary.make_directory(assetroot)
    proxy=assetroot+'/SM_Standard_LegacyLoco_Proxy'
    if not u.EditorAssetLibrary.does_asset_exist(proxy):
        assert u.EditorAssetLibrary.duplicate_asset('/Game/HOE/Art/Kit/Meshes/SM_Kit_Locomotive',proxy)
    mesh=u.load_asset(proxy);assert mesh and u.EditorAssetLibrary.save_loaded_asset(mesh,False)
    b=mesh.get_bounding_box();size=b.max-b.min
    print('HOE STANDARD SHARED SOURCE BOUNDS cm',size,b.min,b.max)
    cursor=u.HOERailCursor();S(cursor,'segment_id','Standard_Straight');S(cursor,'distance_cm',18000.);S(cursor,'forward',True)
    t=net.sample_cursor(cursor)
    lead=spawn(cls('HOERailVehiclePrototype'),'Standard_Legacy_Proxy',t.translation,t.rotation.rotator())
    S(lead,'route_network',net);S(lead,'initial_cursor',cursor);S(lead,'standard_gauge_vehicle',True)
    S(lead,'standard_gauge_cm',143.5);S(lead,'standard_axle_load_tonnes',16.)
    S(lead,'visual_yaw_offset',0.);S(lead,'player_drive_enabled',False);S(lead,'initial_test_throttle',0.)
    S(lead,'rear_coupler_offset_cm',850.);S(lead,'coupler_pin_gap_cm',50.)
    cfg=G(lead,'drive_settings');S(cfg,'max_speed_cm_s',1666.67);S(cfg,'acceleration_cm_s2',45.);S(cfg,'brake_cm_s2',90.);S(cfg,'coast_cm_s2',15.);S(cfg,'endpoint_clearance_cm',900.)
    S(lead,'drive_settings',cfg)
    visual=G(lead,'visual');visual.set_static_mesh(mesh);visual.set_relative_rotation(u.Rotator(),False,True)
    visual.set_relative_scale3d(V(1680./size.x,310./size.y,430./size.z))
    visual.set_relative_location(V(0,0,45.-b.min.z*(430./size.z)),False,True)
    visual.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    print('HOE STANDARD PROXY SAVED; visual-only inherited old shell at 16.8x3.10x4.30m; no boarding until fit')
    sub.set_selected_level_actors([lead])
    cam=V(-5000,3500,10000);aim=V(-500,11000,0)
    u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
    assert level.save_current_level()
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in before.items())
print('HOE STANDARD MAP PASS',w.get_path_name(),len(sub.get_all_level_actors()),'protected files unchanged')
