'''Create independent narrow 4-car shunt/sweep fixture, without touching accepted maps.'''
import unreal as u
from pathlib import Path
import hashlib
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor()
root=Path(r'E:\HOE_5\HOE_U\HOE\Content\HOE\Maps')
protected=[root/(x+'.umap') for x in ('Forgebox_NarrowRailDriveTest','Forgebox_NarrowRailCouplingTest','Forgebox_NarrowCollisionSweepTest','Forgebox_NarrowRailPlayTest','Forgebox_StandardCollisionSweepTest','Forgebox_NarrowPassengerWalkTest')]
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
src='/Game/HOE/Maps/Forgebox_NarrowRailDriveTest';dst='/Game/HOE/Maps/Forgebox_NarrowMultiCollisionTest'
assert not u.EditorAssetLibrary.does_asset_exist(dst) and level.new_level_from_template(dst,src)
lead=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=='HOERailVehiclePrototype');net=G(lead,'route_network')
for kind in (u.HOEForgeboxWagonKind.ORE,u.HOEForgeboxWagonKind.WATER,u.HOEForgeboxWagonKind.TIMBER):
    r=u.HOEForgeboxRailAuthoring.append_wagon(lead,kind);a=r[0] if isinstance(r,tuple) else r;assert a,r
cars=list(G(lead,'consist_wagons'));assert len(cars)==3
last=cars[-1];center=G(lead,'initial_cursor');assert str(G(center,'segment_id'))=='Forgebox_Driver_Line' and G(center,'forward')
# Existing narrow source coordinates: reverse visual yaw, rear link +X, rail cursor positive lead direction.
cur=u.HOERailCursor();cur.set_editor_property('segment_id','Forgebox_Driver_Line');cur.set_editor_property('distance_cm',G(center,'distance_cm')+last.get_actor_location().x-lead.get_actor_location().x-G(last,'rear_link_pivot').x-G(lead,'coupler_pin_gap_cm')-146.8);cur.set_editor_property('forward',True)
r=u.HOEForgeboxRailAuthoring.create_parked_wagon(net,cur,u.HOEForgeboxWagonKind.ORE);park=r[0] if isinstance(r,tuple) else r;assert park,r
park.set_actor_label('Forgebox_MultiSweep_ParkedOre')
a=sub.spawn_actor_from_class(u.StaticMeshActor,V(0,20000,200),u.Rotator());assert a
a.set_actor_label('Forgebox_ConsistSweepBlocker');a.set_actor_scale3d(V(1,1.3,1.5));c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_editor_property('mobility',u.ComponentMobility.MOVABLE);c.set_collision_profile_name('BlockAll')
assert level.save_current_level();assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
print('HOE NARROW MULTI SWEEP FIXTURE PASS',[(x.get_actor_location(),G(x,'rear_link_pivot')) for x in cars],park.get_actor_location(),len(before))