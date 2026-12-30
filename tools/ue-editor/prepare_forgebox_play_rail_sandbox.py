'''Duplicate the accepted integrated test only; two real closed routes plus cobbled road.'''
import unreal as u,math,json
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
source='/Game/HOE/Maps/Forgebox_IntegratedRailTest';dest='/Game/HOE/Maps/Forgebox_NarrowRailPlayTest'
assert source in ue.get_editor_world().get_path_name() and not level.is_in_play_in_editor()
assert not u.EditorAssetLibrary.does_asset_exist(dest)
assert level.new_level_from_template(dest,source)
w=ue.get_editor_world();assert dest in w.get_path_name()
cls=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
ok=lambda r:r[0] if isinstance(r,tuple) else (r is True or r=='')
val=lambda r:r[0] if isinstance(r,tuple) else r
find=lambda label:next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
net=find('Forgebox_Integrated_Network');sw=find('Forgebox_Integrated_Turnout');table=find('Forgebox_Integrated_Table');lead=find('Forgebox_Integrated_Lead');base=find('Forgebox_Integrated_BaseTrack')
layers=list(G(base,'spline_layers'));assert layers
assert G(sw,'route_network')==G(table,'route_network')==G(lead,'route_network')==net
folder='Forgebox_PlayTest'
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path(folder);return a
def floor(label,x0,x1,y0,y1,top=-5.):
    a=spawn(u.StaticMeshActor,label,V((x0+x1)/2,(y0+y1)/2,top-50));a.set_actor_scale3d(V((x1-x0)/100,(y1-y0)/100,1))
    c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll');return a
def seg(sid):
    return next(s for s in G(G(net,'graph'),'segments') if str(G(s,'id'))==str(sid))
def endpoint(sid,at_start=False):
    a=G(seg(sid),'samples');s=a[0] if at_start else a[-1];pt=G(s,'position')-V(0,0,15.5);rot=G(s,'rotation')
    f=u.MathLibrary.get_forward_vector(rot);return pt,f*(-1. if at_start else 1.)
def rail(label,sida,sidb,mids,sa=False,sb=False):
    pa,va=endpoint(sida,sa);pb,vb=endpoint(sidb,sb)
    pts=[pa]+[V(*x,0.) if len(x)==2 else V(*x) for x in mids]+[pb]
    a=spawn(cls('HOEWorldSplineActor'),label,pa);S(a,'route_id',label);S(a,'family',u.HOEWorldSplineFamily.NARROW_GAUGE);S(a,'rail_head_offset_cm',15.5);S(a,'spline_layers',layers)
    spl=G(a,'path_spline');spl.clear_spline_points(False)
    for i,x in enumerate(pts):
        spl.add_spline_point(x,u.SplineCoordinateSpace.WORLD,False)
        spl.set_spline_point_type(i,u.SplinePointType.CURVE,False)
    n=len(pts)-1
    for i,f,mag in ((0,va,min(2500.,u.MathLibrary.vector_distance(pts[0],pts[1]))),(n,-vb,min(2500.,u.MathLibrary.vector_distance(pts[-1],pts[-2])))):
        spl.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
        spl.set_tangents_at_spline_point(i,f*mag,f*mag,u.SplineCoordinateSpace.WORLD,False)
    spl.update_spline();a.rebuild_spline();assert G(a,'generated_pieces')>0
    before=len(G(G(net,'graph'),'segments'))
    r=net.append_open_spline(a,25.);assert ok(r),(label,r,pa,pb,va,vb)
    assert len(G(G(net,'graph'),'segments'))==before+1 and ok(net.validate_graph())
    ss=seg(label);samples=G(ss,'samples');minradius=1.e10
    for x,y in zip(samples,samples[1:]):
        v1=u.MathLibrary.get_forward_vector(G(x,'rotation'));v2=u.MathLibrary.get_forward_vector(G(y,'rotation'))
        a0=math.acos(max(-1.,min(1.,v1.x*v2.x+v1.y*v2.y+v1.z*v2.z)))
        if a0>1.e-5:minradius=min(minradius,(G(y,'distance_cm')-G(x,'distance_cm'))/a0)
    print('HOE PLAY RAIL',label,spl.get_spline_length(),'pieces',G(a,'generated_pieces'),'min sampled radius cm',minradius,pa,pb)
    return a
with u.ScopedEditorTransaction('Forgebox play loops sandbox'):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(settings,'default_game_mode',u.load_class(None,'/Script/HOE.HoeGameMode'))
    floor('Forgebox_Play_OuterWest',-22000,-10000,-8500,8500)
    floor('Forgebox_Play_OuterEast',14000,17000,-8500,8500)
    floor('Forgebox_Play_OuterNorth',-10000,14000,6000,8500)
    floor('Forgebox_Play_OuterSouth',-10000,14000,-8500,-6000)
    # Fill just the four outside-square corners of the round pit. Do not cover the circular deck.
    for sx in (-1,1):
        for sy in (-1,1):
            xs=sorted((8700+sx*275.,8700+sx*400.));ys=sorted((sy*275.,sy*400.))
            floor(f'Forgebox_Play_Rim_{sx}_{sy}',*xs,*ys)
    anchor=spawn(u.TargetPoint,'Forgebox_Play_WestTurnoutAnchor',V(-11000,0,0),u.Rotator(yaw=180))
    re=u.HOEForgeboxRailAuthoring.attach_new_rail_assembly(net,anchor,False);assert val(re),re
    sw2=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=='HOERailTurnoutVisual' and a!=sw);sw2.set_actor_label('Forgebox_Play_WestTurnout')
    assert G(sw2,'route_network')==net
    aps=list(G(table,'approach_segments'))
    # Main loop, deck 0/2. Southern outer oval reconnects east exit to western straight.
    rail('Forgebox_Play_LoopMain',aps[0],G(sw2,'straight_branch'),[(13600,350),(15200,-1800),(15100,-4700),(12800,-6800),(-18400,-6800),(-20500,-4700),(-20500,-1700),(-19100,-150)])
    # Branch connector, deck 1/3. Native east turnout diverging branch joins southern port.
    rail('Forgebox_Play_SouthConnector',G(sw,'diverging_branch'),aps[1],[(8100,-1450),(10000,-2700),(10200,-4200),(9300,-4900),(8720,-3900)])
    # Northern outer oval connects north port to native western diverging branch.
    rail('Forgebox_Play_LoopBranch',aps[3],G(sw2,'diverging_branch'),[(8700,4550),(6800,6750),(-17200,6750),(-20200,4750),(-20500,2400),(-19200,1350)])
    # A separate procedural cobbled road over existing floor, parallel to the station approaches.
    road=spawn(cls('HOEWorldSplineActor'),'Forgebox_Play_Road',V(-7000,2600,0));S(road,'family',u.HOEWorldSplineFamily.RURAL_ROAD);S(road,'route_id','Forgebox_Play_Road')
    lay=u.HOESplineLayer();S(lay,'mesh',u.load_asset('/Game/HOE/Editor/Tools/SM_HOE_RoadSurfaceSpline'));S(lay,'material_override',u.load_asset('/Game/HOE/Editor/Tools/M_HOE_RoadCobble_World'));S(lay,'spacing_cm',400.);S(lay,'scale',V(1,1,1));S(lay,'ground_offset_cm',0.)
    S(road,'spline_layers',[lay]);rs=G(road,'path_spline');rs.clear_spline_points(False)
    for i,pt in enumerate([(-8200,2400),(-4200,2500),(1400,2450),(5600,2100),(7000,1750)]):
        rs.add_spline_point(V(*pt,0.),u.SplineCoordinateSpace.WORLD,False);rs.set_spline_point_type(i,u.SplinePointType.CURVE,False)
    rs.update_spline();road.rebuild_spline();assert G(road,'generated_pieces')>0
    S(lead,'player_drive_enabled',True);S(lead,'initial_test_throttle',0.);assert ok(u.HOEForgeboxRailAuthoring.set_locomotive_art(lead,True))
    S(lead,'driver_whistle_sound',u.load_asset('/Game/HOE/Art/Transportation/Forgebox/Audio/SFX_R479_Whistle_Double'))
    lamp=u.load_asset('/Game/MedievalVillage/Meshes/SM_VillageLantern');mesh=G(lead,'driver_lantern_mesh');mesh.set_static_mesh(lamp);mesh.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    box=lamp.get_bounding_box();size=box.max-box.min;scale=min(1.,36./size.z);center=(box.max+box.min)*.5
    mesh.set_relative_scale3d(V(scale,scale,scale));mesh.set_relative_location(V(98.5-center.x*scale,86.4-center.y*scale,244.-box.max.z*scale),False,True)
    G(lead,'driver_lantern_light').set_relative_location(center,False,True)
    pt=lead.get_actor_location();spawn(u.PlayerStart,'Forgebox_Play_Start',pt+V(-140,-155,77),u.Rotator(yaw=90))
    fill=spawn(u.DirectionalLight,'Forgebox_Play_Fill',V(0,0,1400),u.Rotator(pitch=-50,yaw=150));fc=fill.get_components_by_class(u.DirectionalLightComponent)[0];S(fc,'intensity',1.);S(fc,'cast_shadows',False)
assert ok(net.validate_graph()) and ok(table.validate_binding())
print('HOE PLAY GRAPH PASS',len(G(G(net,'graph'),'segments')),len(G(G(net,'graph'),'junctions')),len(G(G(net,'graph'),'gates')))
sub.set_selected_level_actors([]);aim=V(-2000,0,0);cam=V(-2500,-18000,26000);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));assert level.save_current_level()
print('HOE PLAY MAP SAVED',len(sub.get_all_level_actors()),w.get_path_name())
