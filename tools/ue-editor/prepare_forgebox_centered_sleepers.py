"""Move editor camera to an empty, terrain-checked test location before native preset spawn."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
assert land
# 110m long shallow curve, well outside previous physical turnout.
x0,y0=-2156000.,-875000.
for a in actors:
    q=a.get_actor_location()
    assert a in land or not (x0-1800<q.x<x0+13000 and y0-2000<q.y<y0+2500),("Occupied area",a.get_actor_label())
def trace(x,y):
    result=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a for a in actors if a not in land],unreal.DrawDebugTrace.NONE,True)
    h=result[1] if isinstance(result,tuple) else result
    assert h and h.to_tuple()[0],("No terrain",x,y)
    return h.to_tuple()[5].z
hs=[trace(x0+x,y0+y) for x in range(0,11001,500) for y in (-1000,0,1000,1500)]
z=math.ceil(max(hs)+20);thick=z-min(hs)+20
assert thick<1800.,("choose a flatter area",thick)
sub.clear_actor_selection_set()
cam=unreal.Vector(x0-1200,y0-900,z+1400)
aim=unreal.Vector(x0,y0,z)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE CENTERED SLEEPER SITE",x0,y0,z,thick)