"""Stretch the newly selected native NarrowGauge preset onto an isolated graded curve; only owned test actor."""
import unreal,math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sel=sub.get_selected_level_actors()
assert len(sel)==1 and sel[0].get_actor_label()=="HOE Narrow Gauge",("Select freshly spawned native preset",sel)
a=sel[0];assert a.get_class().get_name()=="HOEWorldSplineActor"
layers=a.get_editor_property("spline_layers")
assert len(layers)==2
assert "RailPair4m" in layers[0].get_editor_property("mesh").get_name()
assert "SleeperFasteners" in layers[1].get_editor_property("mesh").get_name()
assert layers[1].get_editor_property("center_repeated_meshes") and layers[1].get_editor_property("spacing_cm")==50
assert a.get_editor_property("rail_head_offset_cm")==15.5

# Native HISM first use may mark only our preview palette usage flags; explicitly persist those.
for name in ("wood","iron","edge","rim"):
    m=unreal.load_asset("/Game/HOE/Editor/Tools/ForgeboxMeasurements/"+name)
    assert m
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes",True)
    assert m.get_editor_property("used_with_instanced_static_meshes")
    assert unreal.EditorAssetLibrary.save_loaded_asset(m,False)
print("HOE CENTERED MATERIAL FLAGS SAVED",4)
x0,y0=-2156000.,-875000.
actors=sub.get_all_level_actors()
land=[v for v in actors if "Landscape" in v.get_class().get_name()]
for v in actors:
    q=v.get_actor_location()
    assert v==a or v in land or not (x0-1800<q.x<x0+13000 and y0-2000<q.y<y0+2500),("Occupied area",v.get_actor_label())
def trace(x,y):
    result=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[v for v in actors if v not in land],unreal.DrawDebugTrace.NONE,True)
    h=result[1] if isinstance(result,tuple) else result
    assert h and h.to_tuple()[0],("No terrain",x,y)
    return h.to_tuple()[5].z
hs=[trace(x0+x,y0+y) for x in range(0,11001,500) for y in (-1000,0,1000,1500)]
z=math.ceil(max(hs)+20);thick=z-min(hs)+20
assert thick<1800.,("choose a flatter area",thick)
p=a.get_components_by_class(unreal.SplineComponent)[0]
with unreal.ScopedEditorTransaction("HOE Forgebox: centered sleeper fixture"):
    a.modify();a.set_actor_label("Forgebox_CenteredSleepers");a.set_folder_path("HOE_Forgebox_Testbed/CenteredSleepers")
    a.set_actor_location(unreal.Vector(x0,y0,z),False,False);a.set_actor_rotation(unreal.Rotator(),False)
    a.set_editor_property("route_id","Forgebox_CenteredSleepers")
    p.clear_spline_points(False)
    # Continuous smooth shallow S, 110m long. Grade intentionally fixed above surveyed terrain.
    for i,(dx,dy) in enumerate([(0,0),(2750,500),(5500,1000),(8250,500),(11000,0)]):
        p.add_spline_point(unreal.Vector(x0+dx,y0+dy,z),unreal.SplineCoordinateSpace.WORLD,False)
        p.set_spline_point_type(i,unreal.SplinePointType.CURVE,False)
    p.update_spline()
    bed=unreal.HOESplineLayer()
    bed.set_editor_property("mesh",unreal.load_asset("/Engine/BasicShapes/Cube"))
    bed.set_editor_property("spacing_cm",400.)
    bed.set_editor_property("scale",unreal.Vector(1,1.8,thick/100))
    bed.set_editor_property("offset",unreal.Vector(0,0,-thick/2-1))
    bed.set_editor_property("material_override",unreal.load_asset("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark"))
    bed.set_editor_property("collision_profile","NoCollision")
    a.set_editor_property("spline_layers",list(layers)+[bed])
    a.rebuild_spline()
    length=p.get_spline_length();n=math.ceil(length/50);rails=math.ceil(length/400)
    h=a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent);assert len(h)==1 and h[0].get_instance_count()==n
    assert a.get_editor_property("generated_pieces")==2*rails+n
    print("HOE CENTERED SLEEPER SOURCE PASS",length,n,rails,z,thick)
sub.set_selected_level_actors([a])
cam=unreal.Vector(x0+3500,y0-3500,z+2600)
aim=unreal.Vector(x0+5500,y0+500,z)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))