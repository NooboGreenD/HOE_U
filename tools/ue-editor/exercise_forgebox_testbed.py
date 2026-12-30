"""Exercise only named Forgebox sandbox fixtures on Chernokorye_CityBuilding."""
import math
import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():
    raise RuntimeError("Not the authorized test level")
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = sub.get_all_level_actors()
cls = unreal.load_class(None, "/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
foot = next((a for a in actors if a.get_actor_label()=="Forgebox_01_Footpath_SCurve"), None)
land = [a for a in actors if "Landscape" in a.get_class().get_name()]
if not cls or not foot or not land or not hasattr(foot, "rebuild_spline"):
    raise RuntimeError("Expected Forgebox 0.2 runtime, saved Footpath and terrain")
mesh = unreal.load_asset("/Game/HOE/Editor/Tools/M_HOE_SidewalkPaving_World")
lamp_mesh = unreal.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_LampPost")
road_mesh = unreal.load_asset("/Game/HOE/Editor/Tools/SM_HOE_RoadSurfaceSpline")
if not mesh or not lamp_mesh or not road_mesh:
    raise RuntimeError("Expected existing project test assets")
def terrain_z(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world,unreal.Vector(x,y,30000),
        unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,
        [a for a in sub.get_all_level_actors() if a not in land],unreal.DrawDebugTrace.NONE,True)
    if isinstance(hit,tuple):
        if not hit[0]:raise RuntimeError("Terrain trace miss")
        hit=hit[1]
    if hit is None:raise RuntimeError("Terrain trace miss")
    data=hit.to_tuple()
    if not data[0]:raise RuntimeError("Terrain trace unblocked")
    return data[5].z

def component_count(actor):
    return len(actor.get_components_by_class(unreal.SplineMeshComponent)) + sum(
        c.get_instance_count() for c in actor.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent))

def repeat(actor):
    actor.rebuild_spline()
    first=actor.get_editor_property("generated_pieces")
    actor.rebuild_spline()
    second=actor.get_editor_property("generated_pieces")
    actual=component_count(actor)
    if first < 1 or first != second or actual != first:
        raise RuntimeError(f"Bad generation {actor.get_actor_label()}: {first}/{second}/{actual}")
    print("HOE FORGEBOX REBUILD PASS",actor.get_actor_label(),first,actor.get_editor_property("generation_status"))

def configure_layer(layer, mesh, spacing, scale, snap, offset, mat=None):
    layer.set_editor_property("mesh", mesh)
    layer.set_editor_property("spacing_cm", spacing)
    layer.set_editor_property("scale", scale)
    layer.set_editor_property("snap_layer_to_terrain",snap)
    layer.set_editor_property("ground_offset_cm",offset)
    if mat:layer.set_editor_property("material_override",mat)
    return layer

with unreal.ScopedEditorTransaction("HOE Forgebox: validate terrain layer"):
    foot.modify()
    layers=foot.get_editor_property("spline_layers")
    if len(layers)!=1:raise RuntimeError("Expected one footpath layer")
    layers[0]=configure_layer(layers[0],road_mesh,400,unreal.Vector(1,.5,1),True,15,mesh)
    foot.set_editor_property("spline_layers",layers)
    repeat(foot)
    # Verify both component geometry and paired layer materials.
    errors=[]
    for c in foot.get_components_by_class(unreal.SplineMeshComponent):
        if c.get_material(0)!=mesh:errors.append("Wrong material")
        try:
            for local in (c.get_start_position(),c.get_end_position()):
                pos=unreal.MathLibrary.transform_location(c.get_world_transform(),local)
                err=abs(pos.z-terrain_z(pos.x,pos.y)-15)
                if err>3:errors.append(f"Ground offset error {err:.1f} cm")
        except Exception as exc:
            print("HOE FORGEBOX GEOMETRY READ LIMIT",str(exc))
            break
    if errors:raise RuntimeError("; ".join(errors[:8]))
    print("HOE FORGEBOX TERRAIN LAYER PASS",foot.get_actor_label(),len(foot.get_components_by_class(unreal.SplineMeshComponent)))

existing = next((a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_02_Split_Source")),None)
if existing is None:
    x0,y0=-2177280,-904200
    coords=[(x0-2800,y0),(x0-800,y0),(x0+800,y0+1000),(x0+3000,y0+1000)]
    points=[unreal.Vector(x,y,terrain_z(x,y)+20) for x,y in coords]
    with unreal.ScopedEditorTransaction("HOE Forgebox: create independent split test"):
        a=sub.spawn_actor_from_class(cls,points[0],unreal.Rotator())
        a.set_actor_label("Forgebox_02_Split_Source")
        a.set_folder_path("HOE_Forgebox_Testbed")
        a.set_editor_property("route_id","Forgebox_Testbed_Split")
        a.set_editor_property("family",unreal.HOEWorldSplineFamily.FOOTPATH)
        road=configure_layer(unreal.HOESplineLayer(),road_mesh,400,unreal.Vector(1,.5,1),True,15,mesh)
        deco=configure_layer(unreal.HOESplineLayer(),lamp_mesh,1000,unreal.Vector(1,1,1),True,0)
        deco.set_editor_property("placement",unreal.HOESplinePlacement.REPEATED_MESH)
        deco.set_editor_property("offset",unreal.Vector(0,200,0))
        a.set_editor_property("spline_layers",[road,deco])
        p=a.get_components_by_class(unreal.SplineComponent)[0]
        p.clear_spline_points(False)
        for v in points:p.add_spline_point(v,unreal.SplineCoordinateSpace.WORLD,False)
        for i in range(len(points)):p.set_spline_point_type(i,unreal.SplinePointType.CURVE,False)
        p.update_spline()
        repeat(a)
        sub.set_selected_level_actors([a])
        print("HOE FORGEBOX SPLIT SOURCE READY",a.get_actor_label(),p.get_spline_length())
else:
    print("HOE FORGEBOX SPLIT SOURCE ALREADY EXISTS",existing.get_actor_label())
unreal.EditorLevelLibrary.save_current_level()
