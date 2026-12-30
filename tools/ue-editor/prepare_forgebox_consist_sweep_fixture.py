'''Duplicate two rail fixtures and add only a movable test cube, never save accepted source maps.'''
import unreal as u
V=u.Vector
level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor()
for family,source in [('Standard','Forgebox_StandardSteamPlayTest'),('Narrow','Forgebox_NarrowRailCouplingTest')]:
    src='/Game/HOE/Maps/'+source;dst='/Game/HOE/Maps/Forgebox_'+family+'CollisionSweepTest'
    assert not u.EditorAssetLibrary.does_asset_exist(dst),dst
    assert level.new_level_from_template(dst,src),dst
    a=sub.spawn_actor_from_class(u.StaticMeshActor,V(0,20000,200),u.Rotator());assert a
    a.set_actor_label('Forgebox_ConsistSweepBlocker');a.set_actor_scale3d(V(1,1.3,1.5))
    c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_editor_property('mobility',u.ComponentMobility.MOVABLE);c.set_collision_profile_name('BlockAll')
    assert level.save_current_level();print('HOE CONSIST SWEEP FIXTURE PASS',dst,a.get_actor_location())