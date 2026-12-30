"""Independent 3km authored-road WP section authoring fixture. No main map, Landscape or legacy road edits."""
import unreal as u,math
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RoadWPSectionsTest";BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles"
assert not level.is_in_play_in_editor()
if u.EditorAssetLibrary.does_asset_exist(PATH):
    # Retry only on an intentionally blank new test map; never overwrite actual saved road section fixtures.
    w=ue.get_editor_world();assert w and PATH in w.get_path_name()
    r=u.WorldPartitionBlueprintLibrary.get_actor_descs();descs=r[1] if isinstance(r,tuple) else r
    assert not any(str(G(d,"label")).startswith("Forgebox_RoadWP") for d in descs),"Existing road WP source/output: refusing replacement"
else:assert level.new_level(PATH,True);w=ue.get_editor_world()
assert w and PATH in w.get_path_name()
settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));wp=G(settings,"world_partition");assert wp
try:
    if not G(wp,"enable_streaming"):S(wp,"enable_streaming",True)
    assert G(wp,"enable_streaming")
except Exception as e:
    if isinstance(e,AssertionError):raise
    print("HOE ROAD WP FLAG NOT EXPOSED",str(e))
S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadProfileActor");api=u.HOEForgeboxRoadSectionAuthoring;assert cls
source=sub.spawn_actor_from_class(cls,V(),u.Rotator());assert source;source.set_actor_label("Forgebox_RoadWP_Source");source.set_folder_path("Forgebox_RoadWP")
S(source,"rebuild_on_construction",False);source.set_actor_location(V(),False,True);assert source.apply_profile(u.HOERoadProfileKind.COBBLED_INTERCITY)
s=G(source,"path_spline");s.clear_spline_points(False);s.set_closed_loop(False,False)
for i in range(13):
    x=i*25000.;s.add_spline_point(V(x,2500.*math.sin(x/25000.),4000.-x*.01),u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
    s.set_scale_at_spline_point(i,V(1.,1.+.15*math.sin(x/30000.),1.),False)
s.update_spline();p=G(source,"profile")
for k,v in (("sample_step_cm",350.),("uv_along_tile_cm",200.),("uv_across_tile_cm",200.),("right_shoulder_cm",0.),("left_fence",True),("right_fence",False),("fence_panel_native_length_cm",200.)):S(p,k,v)
S(source,"profile",p);S(source,"uv_origin_cm",50000.)
for key,path in (("carriageway_material","Materials/M_RoadProfile_Cobble"),("left_shoulder_material","Materials/M_RoadProfile_Shoulder"),("right_shoulder_material","Materials/M_RoadProfile_Shoulder"),("fence_post_mesh","Meshes/SM_RoadProfile_Fence_PostA"),("fence_panel_mesh","Meshes/SM_RoadProfile_Fence_Rail")):
    asset=u.load_asset(BASE+"/"+path);assert asset;S(source,key,asset)
source.rebuild_road();assert G(source,"last_build_valid"),G(source,"generation_status")
def source_snapshot():
    s=G(source,"path_spline");p=G(source,"profile");xyz=lambda v:(v.x,v.y,v.z)
    fields=("carriageway_width_cm","left_shoulder_cm","right_shoulder_cm","crown_crossfall_pct","shoulder_fall_pct","maximum_shoulder_fit_pct","sample_step_cm","uv_along_tile_cm","uv_across_tile_cm","min_bend_radius_cm","max_grade_pct","left_fence","right_fence","fence_spacing_cm","fence_outset_cm","fence_panel_native_length_cm")
    # UE reflects MaxShoulderFitPct as max_shoulder_fit_pct, not maximum_shoulder_fit_pct.
    fields=tuple("max_shoulder_fit_pct" if x=="maximum_shoulder_fit_pct" else x for x in fields)
    return (s.get_spline_length(),tuple(G(p,f) for f in fields),G(source,"uv_origin_cm"),tuple((xyz(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)),xyz(s.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)),xyz(s.get_scale_at_spline_point(i))) for i in range(s.get_number_of_spline_points())))
def outputs():return sorted([a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_RoadWP_Source_Section_")],key=lambda a:G(a,"section_index"))
def unpack(r):
    if isinstance(r,tuple) and len(r)==2:return r
    if isinstance(r,str):return True,r
    return False,repr(r)
def validate():
    ok,msg=unpack(api.validate_road_sections(source));assert ok,msg;return msg
before=source_snapshot();np=G(source,"fence_posts").get_instance_count();nf=G(source,"fence_panels").get_instance_count();assert np>1500 and nf==np-1
r,msg=unpack(api.build_road_sections(source,20000.,False));assert not r and not outputs() and source_snapshot()==before,msg
assert G(source,"road_mesh").is_visible() and G(source,"fence_posts").is_visible() and G(source,"fence_panels").is_visible()
a,msg=unpack(api.build_road_sections(source,20000.,True));assert len(a)==16,msg
ids=[x.get_path_name() for x in a];assert len(set(ids))==16
print("HOE ROAD WP FIRST SPLIT",validate());assert source_snapshot()==before
# After source is deliberately edited while its output is suppressed, existing section validation must reject stale output.
s=G(source,"path_spline");scale=s.get_scale_at_spline_point(6);s.set_scale_at_spline_point(6,V(scale.x,scale.y*1.07,scale.z),True)
ok,msg=unpack(api.validate_road_sections(source));assert not ok,msg
s.set_scale_at_spline_point(6,scale,True);assert source_snapshot()==before;print("HOE ROAD WP STALE SOURCE REJECT PASS",validate())
for _ in range(2):
    aa,msg=unpack(api.build_road_sections(source,20000.,True));assert [x.get_path_name() for x in aa]==ids and len(outputs())==16,msg;validate()
print("HOE ROAD WP IDEMPOTENCE SAME IDENTITIES",len(ids))
a,msg=unpack(api.build_road_sections(source,25000.,True));assert len(a)==13 and [x.get_path_name() for x in a]==ids[:len(a)],msg;validate()
u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO");assert len(outputs())==16;validate()
u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO");assert len(outputs())==13;print("HOE ROAD WP RESIZE UNDO REDO PASS",validate())
ok,msg=unpack(api.restore_road_source(source));assert ok and not outputs(),msg
assert source_snapshot()==before and G(source,"road_mesh").is_visible() and G(source,"fence_posts").is_visible() and G(source,"fence_panels").is_visible()
assert G(source,"fence_posts").get_instance_count()==np and G(source,"fence_panels").get_instance_count()==nf
print("HOE ROAD WP RESTORE SOURCE PASS",msg)
a,msg=unpack(api.build_road_sections(source,20000.,True));assert len(a)==16,msg
assert source_snapshot()==before;print("HOE ROAD WP ACTUAL DATA SEAMS PASS",validate())
assert sum(G(x,"fence_posts").get_instance_count() for x in a)==np and sum(G(x,"fence_panels").get_instance_count() for x in a)==nf
sub.set_selected_level_actors([]);u.EditorLevelLibrary.set_level_viewport_camera_info(V(500.,1800.,5000.),u.Rotator(pitch=-15,yaw=0))
packages=list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
assert packages and all("Forgebox_RoadWPSectionsTest" in p.get_path_name() for p in packages),[p.get_path_name() for p in packages]
assert u.EditorLoadingAndSavingUtils.save_packages(packages,True)
print("HOE ROAD WP SECTION MAP SAVED",len(outputs()),len(packages),np,nf)
print("HOE ROAD WP SAVED IDENTITIES",[(a.get_name(),G(a,"section_index")) for a in outputs()])
