"""Author three geometry-free rail topology fixtures with shared exact turnout endpoints."""
import unreal
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():raise RuntimeError("Not test map")
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
if not cls:raise RuntimeError("Forgebox runtime not loaded")
actors=sub.get_all_level_actors()
x,y,z=-2155000,-890000,3500
def v(a,b,c=0):return unreal.Vector(x+a,y+b,z+c)
# The three paths contain exact matching endpoint and +X tangent at switch. Geometry intentionally off;
# final switch mesh must be authored separately, never overlap two sets of rails.
definitions=[("Forgebox_09_Turnout_Stem","Forgebox_Turnout_Stem",[v(-3000,0),v(0,0)]),
("Forgebox_10_Turnout_Straight","Forgebox_Turnout_Straight",[v(0,0),v(3000,0)]),
("Forgebox_11_Turnout_Branch","Forgebox_Turnout_Branch",[v(0,0),v(1500,300),v(3000,900)])]
created=[]
for label,route,points in definitions:
    a=next((x for x in actors if x.get_actor_label()==label),None)
    if a is None:
        a=sub.spawn_actor_from_class(cls,points[0],unreal.Rotator())
        a.set_actor_label(label);a.set_folder_path("HOE_Forgebox_Testbed/TurnoutTopology")
        a.set_editor_property("route_id",route);a.set_editor_property("family",unreal.HOEWorldSplineFamily.NARROW_GAUGE)
        a.set_editor_property("generate_geometry",False)
        p=a.get_components_by_class(unreal.SplineComponent)[0]
        p.clear_spline_points(False)
        for q in points:p.add_spline_point(q,unreal.SplineCoordinateSpace.WORLD,False)
        for i in range(len(points)):
            p.set_spline_point_type(i,unreal.SplinePointType.CURVE_CUSTOM_TANGENT,False)
            tangent=unreal.Vector(1500,0,0) if i==0 or len(points)==2 else unreal.Vector(1500,600 if i==2 else 300,0)
            p.set_tangent_at_spline_point(i,tangent,unreal.SplineCoordinateSpace.WORLD,False)
        p.update_spline();a.rebuild_spline()
    created.append(a)
sub.set_selected_level_actors(created)
print("HOE TURNOUT SOURCE READY",len(created),[a.get_actor_label() for a in created])
unreal.EditorLevelLibrary.save_current_level()

