"""Choose an isolated bridge span, preferring an actual shallow ravine. Mark only endpoints."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
assert not any(a.get_actor_label().startswith("Forgebox_RopeAnchor_") for a in actors)
# Own measurement-only material palette, not any production material.
for name in ("wood","dark"):
    m=unreal.load_asset("/Game/HOE/Editor/Tools/ForgeboxMeasurements/"+name)
    assert m
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes",True)
        assert unreal.EditorAssetLibrary.save_loaded_asset(m,False)
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
other=[a for a in actors if a not in land]
def trace(x,y):
    r=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,other,unreal.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple()[5].z if h and h.to_tuple()[0] else None
# Survey 18m span and adjacent ground. Prefer a real depression; otherwise an elevated test span.
options=[]
for x0,y0 in [(-2148000.,-899000.),(-2148000.,-908000.),(-2138000.,-912000.),(-2178000.,-889000.),(-2168000.,-910000.),(-2147000.,-872000.)]:
    for yaw in (15,60,90):
        a=math.radians(yaw);dx,dy=math.cos(a),math.sin(a)
        blocked=False
        for actor in other:
            q=actor.get_actor_location()
            if abs(q.x-x0)<2800 and abs(q.y-y0)<2800:blocked=True;break
            if actor.get_actor_label().startswith(("Forgebox_","HOE_R479_","R479_")):
                c,e=actor.get_actor_bounds(False)
                if c.x+e.x>x0-2800 and c.x-e.x<x0+2800 and c.y+e.y>y0-2800 and c.y-e.y<y0+2800:blocked=True;break
        if blocked:continue
        L=1800.
        hs=[trace(x0+L*i/18*dx,y0+L*i/18*dy) for i in range(19)]
        if None in hs:continue
        a0,a1=hs[0]+25,hs[-1]+25
        if abs(a1-a0)>300:continue
        # A true depression must clear the 120cm sag across every interior sample.
        gap=min((1-i/18)*a0+(i/18)*a1-480*(i/18)*(1-i/18)-hs[i] for i in range(19))
        score=(hs[0]+hs[-1])/2-min(hs[4:15])
        if gap>=20 and score>=100:options.append((1,score,x0,y0,dx,dy,a0,a1,hs))
        else:
            high=max(hs)+350.
            options.append((0,score,x0,y0,dx,dy,high,high+100.,hs))
assert options,"No suitable isolated bridge location"
actual,score,x0,y0,dx,dy,z0,z1,hs=max(options,key=lambda o:(o[0],o[1]))
L=1800.
start=unreal.Vector(x0,y0,z0);end=unreal.Vector(x0+L*dx,y0+L*dy,z1)
folder="HOE_Forgebox_Testbed/RopeBridge"
with unreal.ScopedEditorTransaction("HOE Forgebox: bridge test anchors"):
    a=sub.spawn_actor_from_class(unreal.TargetPoint,start,unreal.Rotator())
    b=sub.spawn_actor_from_class(unreal.TargetPoint,end,unreal.Rotator())
    a.set_actor_label("Forgebox_RopeAnchor_A");b.set_actor_label("Forgebox_RopeAnchor_B")
    a.set_folder_path(folder);b.set_folder_path(folder)
    a.set_editor_property("tags",[unreal.Name("ForgeboxGround_"+str(round(hs[0],3)))])
    b.set_editor_property("tags",[unreal.Name("ForgeboxGround_"+str(round(hs[-1],3)))])
    sub.set_selected_level_actors([a,b])
aim=(start+end)*.5
cam=aim+unreal.Vector(-1100,-1600,1000)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE ROPE SITE",bool(actual),score,start,end,"ground",hs[0],hs[-1],"actors",len(sub.get_all_level_actors()))
