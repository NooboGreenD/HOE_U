"""Create separate R479 visual sandbox with a straight route; preserve original maps."""
import unreal as u,json
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_IntegratedRailTest" in w.get_path_name() and not level.is_in_play_in_editor()
old=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Integrated_BaseTrack");layers=list(G(old,"spline_layers"));assert layers
path="/Game/HOE/Maps/Forgebox_LocomotiveArtTest";assert not u.EditorAssetLibrary.does_asset_exist(path)
assert level.new_level(path,False);w=ue.get_editor_world();assert path in w.get_path_name()
cls=lambda n:u.load_class(None,"/Script/HOEWorldBuilderRuntime."+n);ok=lambda r:r[0] if isinstance(r,tuple) else(r is True or r=="")
def spawn(c,label,p,rot=u.Rotator()):
    a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path("Forgebox_LocoArtTest");return a
mapping=json.loads(Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\loco_pbr_transfer\mapping.json").read_text(encoding="utf-8"))["parts"]
base="/Game/HOE/Art/Transportation/Forgebox/VeinLocomotiveR479/Meshes/SM_Loco07_PBR_"
with u.ScopedEditorTransaction("Forgebox locomotive material test"):
    settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
    a=spawn(u.StaticMeshActor,"Forgebox_LocoArt_Floor",V(2000,0,-55));a.set_actor_scale3d(V(60,40,1));c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
    light=spawn(u.DirectionalLight,"Forgebox_LocoArt_Key",V(0,0,1200),u.Rotator(pitch=-45,yaw=-30));S(light.get_components_by_class(u.DirectionalLightComponent)[0],"intensity",4.)
    # Second soft directional fill for readable rivets on the opposite side.
    fill=spawn(u.DirectionalLight,"Forgebox_LocoArt_Fill",V(0,0,1000),u.Rotator(pitch=-50,yaw=150));fc=fill.get_components_by_class(u.DirectionalLightComponent)[0];S(fc,"intensity",1.0);S(fc,"cast_shadows",False)
    t=spawn(cls("HOEWorldSplineActor"),"Forgebox_LocoArt_Track",V());S(t,"route_id","Forgebox_LocoArt_Line");S(t,"family",u.HOEWorldSplineFamily.NARROW_GAUGE);S(t,"rail_head_offset_cm",15.5);S(t,"spline_layers",layers)
    s=G(t,"path_spline");s.clear_spline_points(False)
    for i,x in enumerate((0.,4000.)):
        s.add_spline_point(V(x,0,0),u.SplineCoordinateSpace.WORLD,False);s.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
    s.update_spline();t.rebuild_spline();assert G(t,"generated_pieces")>0
    net=spawn(cls("HOERailRouteNetwork"),"Forgebox_LocoArt_Network",V());assert ok(net.bake_selected_splines([t],25.))
    cursor=u.HOERailCursor();S(cursor,"segment_id","Forgebox_LocoArt_Line");S(cursor,"distance_cm",1500.);S(cursor,"forward",True)
    r=u.HOEForgeboxRailAuthoring.create_locomotive(net,cursor);v=r[0] if isinstance(r,tuple) else r;assert v,r;v.set_actor_label("Forgebox_LocoArt_Lead")
    oldvein=G(G(v,"vein"),"static_mesh");oldveinmat=G(v,"vein").get_material(0);assert oldvein and oldveinmat
    for key,prop in (("Body","visual"),("WheelFront","wheel_front"),("WheelRear","wheel_rear"),("RodLeft","rod_left"),("RodRight","rod_right")):
        c=G(v,prop);oldmesh=G(c,"static_mesh");before=c.get_relative_transform();mesh=u.load_asset(base+key);assert mesh
        a=oldmesh.get_bounding_box();b=mesh.get_bounding_box();assert max(abs(x-y) for p,q in ((a.min,b.min),(a.max,b.max)) for x,y in zip((p.x,p.y,p.z),(q.x,q.y,q.z)))<.1
        c.modify();c.set_static_mesh(mesh);assert G(c,"static_mesh")==mesh
        after=c.get_relative_transform();assert u.MathLibrary.vector_distance(before.translation,after.translation)<.001 and u.MathLibrary.vector_distance(before.scale3d,after.scale3d)<.001
        assert abs(abs(before.rotation.x*after.rotation.x+before.rotation.y*after.rotation.y+before.rotation.z*after.rotation.z+before.rotation.w*after.rotation.w)-1)<.0001
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        if key!="Body":assert u.MathLibrary.vector_distance(after.translation,V(*mapping[key]["pivot_ue_cm"]))<.1,(key,after.translation)
        print("HOE LOCO PBR SWAP",key,after.translation,mesh.get_path_name())
    assert G(G(v,"vein"),"static_mesh")==oldvein and G(v,"vein").get_material(0)==oldveinmat
    assert abs(G(v,"wheel_radius_cm")-47.9)<.001 and abs(G(v,"crank_radius_cm")-17.4)<.001
    S(v,"initial_test_throttle",.6)
sub.set_selected_level_actors([]);aim=v.get_actor_location()+V(0,0,135);cam=aim+V(-650,-700,335);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));assert level.save_current_level()
print("HOE LOCO PBR EDITOR PASS",len(sub.get_all_level_actors()),v.get_actor_location(),oldveinmat.get_path_name())
