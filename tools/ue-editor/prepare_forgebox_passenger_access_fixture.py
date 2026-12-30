'''Separate narrow passenger and standard station access fixtures, accepted maps not saved.'''
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor()
def value(result):return result[0] if isinstance(result,tuple) else result
def cube(label,x0,x1,y0,y1,top):
    a=sub.spawn_actor_from_class(u.StaticMeshActor,V((x0+x1)/2,(y0+y1)/2,top-50),u.Rotator());assert a
    a.set_actor_label(label);a.set_actor_scale3d(V((x1-x0)/100,(y1-y0)/100,1))
    c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll');return a
src='/Game/HOE/Maps/Forgebox_NarrowRailDriveTest';dst='/Game/HOE/Maps/Forgebox_NarrowPassengerWalkTest'
assert not u.EditorAssetLibrary.does_asset_exist(dst) and level.new_level_from_template(dst,src)
lead=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=='HOERailVehiclePrototype')
car=value(u.HOEForgeboxRailAuthoring.append_wagon(lead,u.HOEForgeboxWagonKind.PASSENGER));assert car,car
car.set_actor_label('Forgebox_PassengerWalk_Car');assert level.save_current_level();print('HOE PASSENGER FIXTURE PASS',dst,car.get_actor_location())
src='/Game/HOE/Maps/Forgebox_StandardSteamPlayTest';dst='/Game/HOE/Maps/Forgebox_StandardAccessTest'
assert not u.EditorAssetLibrary.does_asset_exist(dst) and level.new_level_from_template(dst,src)
lead=next(a for a in sub.get_all_level_actors() if a.get_class().get_name()=='HOEStandardRailVehicle');cars=list(G(lead,'consist_wagons'))
base=lead.get_actor_location().y;top=lead.get_actor_location().z+115.;xmin=min(a.get_actor_location().x-G(a,'rear_link_pivot').x for a in cars)-300.;xmax=lead.get_actor_location().x+1100.
cube('Forgebox_Access_StationPlatform',xmin,xmax,base+175,base+460,top)
for i in range(5):cube('Forgebox_Access_RampStep'+str(i),xmax+i*38,xmax+(i+1)*38,base+175,base+460,top-(i+1)*(top+5.)/6.)
coach=next(a for a in cars if any('DayCoach' in G(p,'mesh').get_name() for p in G(a,'standard_parts')))
ps=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Forgebox_Play_Start');ps.set_actor_location(V(coach.get_actor_location().x-928,base+260,top+93),False,True);ps.set_actor_rotation(u.Rotator(yaw=-90),False)
assert level.save_current_level();print('HOE PASSENGER FIXTURE PASS',dst,ps.get_actor_location(),top)