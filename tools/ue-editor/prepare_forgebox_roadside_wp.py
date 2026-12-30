"""Staged independent 3 km WP interrupted roadside output, exact source restore/rebuild and persisted lamps."""
import unreal as u,math
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RoadsideWPTest";BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles"
assert not level.is_in_play_in_editor() and not u.EditorAssetLibrary.does_asset_exist(PATH)
assert level.new_level(PATH,True);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));wp=G(settings,"world_partition");assert wp
S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
source=u.HOEForgeboxRoadSectionAuthoring.create_road_profile(u.HOERoadProfileKind.COBBLED_INTERCITY,V())[0];assert source
source.set_actor_label("Forgebox_RoadsideWP_Source");S(source,"rebuild_on_construction",False)
s=G(source,"path_spline");s.clear_spline_points(False)
for i in range(13):
    x=i*25000.;s.add_spline_point(V(x,0.,4000.-x*.01),u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
s.update_spline();p=G(source,"profile")
for k,v in (("sample_step_cm",350.),("natural_surface",True),("left_fence",True),("right_fence",True),("interrupted_fence_runs",True),("fence_run_length_cm",10000.),("fence_run_gap_cm",400.),("road_lamps",True),("lamp_lights",True),("lamp_interval_cm",10000.),("lamp_outset_cm",65.)):S(p,k,v)
mesh=u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps/SM_Forgebox_RoadLamp_Cobbled");assert mesh;S(source,"road_lamp_mesh",mesh);b=mesh.get_bounding_box();sign=1 if b.max.y>-b.min.y else -1
S(p,"lamp_arm_positive_y",sign>0);S(p,"lamp_emitter_local_cm",V(0.,54.*sign,273.));S(source,"profile",p)
mat=u.load_asset("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/M_RoadNatural_Cobble");assert mat
for prop in ("carriageway_material","left_shoulder_material","right_shoulder_material"):S(source,prop,mat)
source.rebuild_road();assert G(source,"last_build_valid"),G(source,"generation_status")
api=u.HOEForgeboxRoadSectionAuthoring
counts=tuple(G(source,k).get_instance_count() for k in ("fence_posts","fence_panels","lamp_posts"))
assert counts[0]>2500 and counts[1]>2500 and counts[2]>10
def split():
    r,msg=api.build_road_sections(source,20000.,True);assert len(r)==16,msg
    assert api.validate_road_sections(source)
    for i,k in enumerate(("fence_posts","fence_panels","lamp_posts")):assert sum(G(x,k).get_instance_count() for x in r)==counts[i]
    assert sum(len(G(x,"lamp_light_components")) for x in r)==counts[2]
    return r
a=split();assert api.restore_road_source(source) and G(source,"lamp_posts").is_visible()
assert tuple(G(source,k).get_instance_count() for k in ("fence_posts","fence_panels","lamp_posts"))==counts
a=split();ids=[x.get_name() for x in a];b=split();assert ids==[x.get_name() for x in b]
sub.set_selected_level_actors([]);u.EditorLevelLibrary.set_level_viewport_camera_info(V(500.,1800.,5000.),u.Rotator(pitch=-15,yaw=0))
packages=list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
assert packages and all("Forgebox_RoadsideWPTest" in p.get_path_name() for p in packages)
assert u.EditorLoadingAndSavingUtils.save_packages(packages,True)
print("HOE ROADSIDE WP MAP SAVED",len(a),counts,"restore and exact repeated identities",ids)
