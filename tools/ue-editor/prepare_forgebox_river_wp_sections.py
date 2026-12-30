"""New WP-only river section test. No stable river world or Landscape is modified."""
import unreal as u,math
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH="/Game/HOE/Maps/Forgebox_RiverWPSectionsTest"
assert not level.is_in_play_in_editor()
if u.EditorAssetLibrary.does_asset_exist(PATH):
    # Retry only on the newly created blank fixture after the first run stopped before spawning any river.
    w=ue.get_editor_world();assert w and PATH in w.get_path_name(),"Refuse to reopen/overwrite arbitrary existing fixture"
    value=u.WorldPartitionBlueprintLibrary.get_actor_descs();descs=value[1] if isinstance(value,tuple) else value
    assert not any(str(G(d,"label")).startswith("Forgebox_RiverWP") for d in descs),"Existing WP river output: refusing replacement"
else:assert level.new_level(PATH,True);w=ue.get_editor_world()
assert w and PATH in w.get_path_name()
settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));wp=G(settings,"world_partition");assert wp
# UE 5.8 does not expose this flag in Python on all builds; actual SIE streaming is the acceptance test.
try:
    if not G(wp,"enable_streaming"):S(wp,"enable_streaming",True)
    assert G(wp,"enable_streaming")
except Exception as e:
    if isinstance(e,AssertionError):raise
    print("HOE RIVER WP FLAG NOT EXPOSED",str(e))
S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERiverSplineActor");api=u.HOEForgeboxRiverSectionAuthoring
source=sub.spawn_actor_from_class(cls,V(),u.Rotator());source.set_actor_label("Forgebox_RiverWP_Source");source.set_folder_path("Forgebox_RiverWP")
S(source,"rebuild_on_construction",False);assert source.apply_preset(u.HOERiverPreset.WIDE_RIVER);s=G(source,"path_spline");s.clear_spline_points(False)
for i in range(13):
    x=i*25000.;s.add_spline_point(V(x,2500.*math.sin(x/25000.),4000.-x*.01),u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
    s.set_scale_at_spline_point(i,V(1.,1.+.15*math.sin(x/30000.),1.+.1*math.cos(x/25000.)),False)
s.update_spline()
p=G(source,"profile");S(p,"sample_step_cm",350.);S(source,"profile",p);S(source,"uv_origin_cm",50000.)
source.rebuild_river();assert G(source,"last_build_valid"),G(source,"generation_status")
def source_snapshot():
    s=G(source,"path_spline");p=G(source,"profile");xyz=lambda v:(v.x,v.y,v.z);fields=("water_width_cm","depth_cm","shallow_fraction","bank_width_cm","bank_rise_cm","flow_speed_cm_per_second","max_downhill_grade_pct","rapid_grade_pct","sample_step_cm","uv_tile_cm");return (s.get_spline_length(),tuple(G(p,f) for f in fields),G(source,"uv_origin_cm"),tuple((xyz(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)),xyz(s.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)),xyz(s.get_scale_at_spline_point(i))) for i in range(s.get_number_of_spline_points())))
def outputs():return sorted([a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_RiverWP_Source_Section_")],key=lambda a:G(a,"section_index"))
def unpack(r):
    if isinstance(r,tuple) and len(r)==2:return r
    if isinstance(r,str):return True,r
    return False,repr(r)
before=source_snapshot()
# The API refuses to generate duplicate source and section geometry without opt-in.
a,msg=unpack(api.build_river_sections(source,20000.,False));assert not a and not outputs() and source_snapshot()==before,msg
assert G(source,"water_mesh").is_visible() and G(source,"channel_mesh").is_visible()
a,msg=unpack(api.build_river_sections(source,20000.,True));assert len(a)==16,msg
ids=[x.get_path_name() for x in a];assert len(set(ids))==16
ok,detail=unpack(api.validate_river_sections(source));assert ok,detail;print("HOE RIVER WP FIRST SPLIT",detail)
assert source_snapshot()==before
for i in range(2):
    a2,detail=unpack(api.build_river_sections(source,20000.,True));assert [x.get_path_name() for x in a2]==ids and len(outputs())==16,detail
    ok,detail=unpack(api.validate_river_sections(source));assert ok,detail
print("HOE RIVER WP IDEMPOTENCE SAME IDENTITIES",len(ids))
a3,detail=unpack(api.build_river_sections(source,25000.,True));assert len(a3)==13 and [x.get_path_name() for x in a3]==ids[:len(a3)],detail
ok,detail=unpack(api.validate_river_sections(source));assert ok,detail
u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO")
assert len(outputs())==16,(len(outputs()),"undo")
ok,detail=unpack(api.validate_river_sections(source));assert ok,detail
u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO")
assert len(outputs())==13,(len(outputs()),"redo")
ok,detail=unpack(api.validate_river_sections(source));assert ok,detail
print("HOE RIVER WP RESIZE UNDO REDO PASS",detail)
ok,detail=unpack(api.restore_river_source(source));assert ok and not outputs(),detail
assert source_snapshot()==before and G(source,"water_mesh").is_visible() and G(source,"channel_mesh").is_visible()
print("HOE RIVER WP RESTORE SOURCE PASS",detail)
a4,detail=unpack(api.build_river_sections(source,20000.,True));assert len(a4)==16,detail
ok,detail=unpack(api.validate_river_sections(source));assert ok,detail
assert source_snapshot()==before
print("HOE RIVER WP ACTUAL SEAMS PASS",detail)
sub.set_selected_level_actors([]);u.EditorLevelLibrary.set_level_viewport_camera_info(V(500.,1800.,5000.),u.Rotator(pitch=-15,yaw=0))
# Only this new world's own packages may be saved.
packages=list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
assert packages and all("Forgebox_RiverWPSectionsTest" in p.get_path_name() for p in packages),[p.get_path_name() for p in packages]
assert u.EditorLoadingAndSavingUtils.save_packages(packages,True)
print("HOE RIVER WP SECTION MAP SAVED",len(outputs()),len(packages));print("HOE RIVER WP SAVED IDENTITIES",[(a.get_name(),G(a,"section_index")) for a in outputs()])






