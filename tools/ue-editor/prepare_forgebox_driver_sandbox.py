'''Author a standalone gameplay sandbox only; locomotive art and source track untouched.'''
import unreal as u
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and 'Forgebox_LocomotiveArtTest' in w.get_path_name() and not level.is_in_play_in_editor()
old=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Forgebox_LocoArt_Track');layers=list(G(old,'spline_layers'));assert layers
path='/Game/HOE/Maps/Forgebox_NarrowRailDriveTest';assert not u.EditorAssetLibrary.does_asset_exist(path)
source=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\audio')
dest='/Game/HOE/Art/Transportation/Forgebox/Audio'
tools=u.AssetToolsHelpers.get_asset_tools()
for n in ('SFX_R479_Whistle_Single','SFX_R479_Whistle_Double'):
    if not u.EditorAssetLibrary.does_asset_exist(dest+'/'+n):
        task=u.AssetImportTask();S(task,'filename',str(source/(n+'.wav')));S(task,'destination_path',dest);S(task,'destination_name',n);S(task,'automated',True);S(task,'replace_existing',False);S(task,'save',True)
        tools.import_asset_tasks([task]);assert u.EditorAssetLibrary.does_asset_exist(dest+'/'+n),G(task,'imported_object_paths')
    sound=u.load_asset(dest+'/'+n);assert sound and sound.get_class().get_name()=='SoundWave'
    print('HOE DRIVER SOUND',sound.get_path_name(),G(sound,'duration'))
whistle=u.load_asset(dest+'/SFX_R479_Whistle_Double')
lantern=u.load_asset('/Game/MedievalVillage/Meshes/SM_VillageLantern');assert lantern;box=lantern.get_bounding_box()
size=box.max-box.min;print('HOE DRIVER LANTERN BOUNDS',box.min,box.max,size)
assert size.z>1 and size.z<300
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
cls=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
ok=lambda r:r[0] if isinstance(r,tuple) else(r is True or r=='')
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path('Forgebox_DriverTest');return a
def cube(label,p,scale,movable=False):
    a=spawn(u.StaticMeshActor,label,p);a.set_actor_scale3d(scale);c=a.get_components_by_class(u.StaticMeshComponent)[0]
    c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll')
    if movable:S(c,'mobility',u.ComponentMobility.MOVABLE)
    return a
with u.ScopedEditorTransaction('Forgebox narrow-gauge gameplay sandbox'):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(settings,'default_game_mode',u.load_class(None,'/Script/HOE.HoeGameMode'))
    cube('Forgebox_Driver_Floor',V(12500,0,-55),V(280,30,1))
    cube('Forgebox_Driver_Blocker',V(12500,1200,100),V(.8,.8,2),True)
    key=spawn(u.DirectionalLight,'Forgebox_Driver_Key',V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));S(key.get_components_by_class(u.DirectionalLightComponent)[0],'intensity',4.)
    fill=spawn(u.DirectionalLight,'Forgebox_Driver_Fill',V(0,0,1200),u.Rotator(pitch=-50,yaw=150));fc=fill.get_components_by_class(u.DirectionalLightComponent)[0];S(fc,'intensity',1.);S(fc,'cast_shadows',False)
    t=spawn(cls('HOEWorldSplineActor'),'Forgebox_Driver_Track',V());S(t,'route_id','Forgebox_Driver_Line');S(t,'family',u.HOEWorldSplineFamily.NARROW_GAUGE);S(t,'rail_head_offset_cm',15.5);S(t,'spline_layers',layers)
    spl=G(t,'path_spline');spl.clear_spline_points(False)
    for i,x in enumerate((0.,25000.)):
        spl.add_spline_point(V(x,0,0),u.SplineCoordinateSpace.WORLD,False);spl.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
    spl.update_spline();t.rebuild_spline();assert G(t,'generated_pieces')>0
    net=spawn(cls('HOERailRouteNetwork'),'Forgebox_Driver_Network',V());assert ok(net.bake_selected_splines([t],25.))
    cursor=u.HOERailCursor();S(cursor,'segment_id','Forgebox_Driver_Line');S(cursor,'distance_cm',5000.);S(cursor,'forward',True)
    r=u.HOEForgeboxRailAuthoring.create_locomotive(net,cursor);v=r[0] if isinstance(r,tuple) else r;assert v,r;v.set_actor_label('Forgebox_Driver_Lead')
    assert ok(u.HOEForgeboxRailAuthoring.set_locomotive_art(v,True))
    S(v,'player_drive_enabled',True);S(v,'initial_test_throttle',0.);S(v,'driver_whistle_sound',whistle)
    mesh=G(v,'driver_lantern_mesh');mesh.set_static_mesh(lantern);mesh.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    # Hook center verified in revision.py: Blender (.985,-.864,2.478); UE cm (+98.5,+86.4,+247.8).
    # Fit the existing lantern, do not modify its source asset.
    scale=min(1.,36./size.z)
    center=(box.max+box.min)*.5
    mesh.set_relative_scale3d(V(scale,scale,scale))
    mesh.set_relative_location(V(98.5-center.x*scale,86.4-center.y*scale,244.-box.max.z*scale),False,True)
    light=G(v,'driver_lantern_light');light.set_relative_location(center,False,True)
    S(light,'intensity',450.);S(light,'attenuation_radius',600.)
    start=spawn(u.PlayerStart,'Forgebox_Driver_Start',V(4860,-155,92),u.Rotator(yaw=90))
    print('HOE DRIVER START',start.get_actor_location(),'lead',v.get_actor_location(),'entry',G(v,'driver_entry'),'steps',list(G(v,'driver_speed_steps_kmh')))
sub.set_selected_level_actors([]);aim=v.get_actor_location()+V(0,0,135);cam=aim+V(-650,-700,335);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print('HOE DRIVER EDITOR PASS',len(sub.get_all_level_actors()),v.get_actor_location(),whistle.get_path_name(),lantern.get_path_name())
