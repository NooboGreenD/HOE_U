"""Survey a distinct 65 m test strip, clone only accepted R479 spline layers and bake a unique graph.
No changes to previous fixtures or landscape. Native panel and editor API tested on this separate network."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
assert not any(a.get_actor_label().startswith("Forgebox_Authoring_") for a in actors), "Authoring fixture already exists"
master=next(a for a in actors if a.get_actor_label()=="Forgebox_CenteredSleepers_Master")
lands=[a for a in actors if "Landscape" in a.get_class().get_name()]
ignore=[a for a in actors if a not in lands]
def trace(x,y):
    result=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
    h=result[1] if isinstance(result,tuple) else result
    return h.to_tuple()[5].z if h and h.to_tuple()[0] else None
# Bound candidate area against existing fixture actor centers AND their relevant mesh bounds.
# Global sky/world actors intentionally excluded; terrain queried via trace only.
site=None
for dx,dy in [(0,-6000),(0,6000),(13000,0),(-9000,0),(0,-10000),(0,10000)]:
    x0,y0=-2156000.+dx,-875000.+dy
    blocked=False
    for a in ignore:
        q=a.get_actor_location()
        if x0-1200<q.x<x0+7700 and y0-2000<q.y<y0+2000:blocked=True;break
        if not a.get_actor_label().startswith(("Forgebox_","HOE Narrow Gauge")):continue
        origin,extent=a.get_actor_bounds(False)
        if origin.x+extent.x>x0-800 and origin.x-extent.x<x0+7300 and origin.y+extent.y>y0-1200 and origin.y-extent.y<y0+1200:
            blocked=True;break
    if blocked:continue
    hs=[trace(x0+x,y0+y) for x in range(0,6501,500) for y in (-500,0,500)]
    if None in hs:continue
    z=math.ceil(max(hs)+20);thick=z-min(hs)+20
    if thick<1500:
        site=(x0,y0,z,thick);break
assert site,"No isolated suitable test strip"
x0,y0,z,thick=site
print("HOE AUTHORING SITE",site)
cls=lambda n:unreal.load_class(None,"/Script/HOEWorldBuilderRuntime."+n)
assert cls("HOEWorldSplineActor") and cls("HOERailRouteNetwork")
folder="HOE_Forgebox_Testbed/NativeAuthoring"
with unreal.ScopedEditorTransaction("HOE Forgebox: separate native authoring test strip"):
    track=sub.spawn_actor_from_class(cls("HOEWorldSplineActor"),unreal.Vector(x0,y0,z),unreal.Rotator())
    track.set_actor_label("Forgebox_Authoring_Track");track.set_folder_path(folder)
    track.set_editor_property("family",master.get_editor_property("family"))
    track.set_editor_property("route_id","Forgebox_Authoring_R479")
    track.set_editor_property("rail_head_offset_cm",15.5)
    layers=list(master.get_editor_property("spline_layers"))
    assert len(layers)==3 and "RailPair4m" in layers[0].get_editor_property("mesh").get_name()
    layers[-1].set_editor_property("scale",unreal.Vector(1,1.8,thick/100))
    layers[-1].set_editor_property("offset",unreal.Vector(0,0,-thick/2-1))
    track.set_editor_property("spline_layers",layers)
    track.set_editor_property("generate_geometry",True)
    p=track.get_components_by_class(unreal.SplineComponent)[0]
    p.clear_spline_points(False)
    for i,dx in enumerate((0.,6500.)):
        p.add_spline_point(unreal.Vector(x0+dx,y0,z),unreal.SplineCoordinateSpace.WORLD,False)
        p.set_spline_point_type(i,unreal.SplinePointType.LINEAR,False)
    p.update_spline();track.rebuild_spline()
    assert abs(p.get_spline_length()-6500.)<.1
    assert track.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)[0].get_instance_count()==130
    net=sub.spawn_actor_from_class(cls("HOERailRouteNetwork"),track.get_actor_location(),unreal.Rotator())
    net.set_actor_label("Forgebox_Authoring_Network");net.set_folder_path(folder)
    r=net.bake_selected_splines([track],25.)
    assert (r[0] if isinstance(r,tuple) else (r is True or r=="")),r
    assert len(net.get_editor_property("graph").get_editor_property("segments"))==1
    sub.set_selected_level_actors([net])
aim=unreal.Vector(x0+3000,y0,z)
cam=aim+unreal.Vector(-1100,-2000,1100)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE AUTHORING STRIP READY",net.get_actor_label(),len(sub.get_all_level_actors()))
