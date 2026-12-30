"""Survey two distinct rotated placement anchors for the R479 editor templates. No landscape edit."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
assert not any(a.get_actor_label().startswith("Forgebox_AssemblyAnchor_") for a in actors)
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
other=[a for a in actors if a not in land]
sites=[]
def trace(x,y):
    r=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,other,unreal.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple()[5].z if h and h.to_tuple()[0] else None
def find_site(kind,yaw,local_x,local_y,pad):
    a=math.radians(yaw);cos,sin=math.cos(a),math.sin(a)
    for x0,y0 in [(-2138000.,-884000.),(-2138000.,-872000.),(-2138000.,-899000.),(-2168000.,-881000.),(-2140000.,-862000.),(-2167000.,-865000.)]:
        reach=math.ceil(math.hypot(max(abs(local_x[0]),abs(local_x[1])),max(abs(local_y[0]),abs(local_y[1]))))+500
        if any(math.hypot(x0-x,y0-y)<reach+r+1000 for x,y,z,t,r in sites):continue
        blocked=False
        for actor in other:
            q=actor.get_actor_location()
            if abs(q.x-x0)<reach and abs(q.y-y0)<reach:blocked=True;break
            if actor.get_actor_label().startswith(("Forgebox_","HOE_R479_","R479_")):
                c,e=actor.get_actor_bounds(False)
                if c.x+e.x>x0-reach and c.x-e.x<x0+reach and c.y+e.y>y0-reach and c.y-e.y<y0+reach:blocked=True;break
        if blocked:continue
        hs=[trace(x0+dx*cos-dy*sin,y0+dx*sin+dy*cos) for dx in range(local_x[0],local_x[1]+1,500) for dy in range(local_y[0],local_y[1]+1,500)]
        if None in hs:continue
        z=math.ceil(max(hs)+pad);thick=z-min(hs)+20
        if thick<1600:
            sites.append((x0,y0,z,thick,reach))
            print("HOE ASSEMBLY SITE",kind,x0,y0,z,thick,yaw)
            return sites[-1]
    raise RuntimeError("No suitable isolated location "+kind)
turn=find_site("Turnout",35,(-4500,6500),(-1500,1000),30.)
table=find_site("Turntable",-30,(-3000,3000),(-3000,3000),150.)
folder="HOE_Forgebox_Testbed/NativeAssemblies"
with unreal.ScopedEditorTransaction("HOE Forgebox: isolated assembly anchors"):
    anchors=[]
    for kind,site,yaw in (("Turnout",turn,35),("Turntable",table,-30)):
        x,y,z,t,_=site
        a=sub.spawn_actor_from_class(unreal.TargetPoint,unreal.Vector(x,y,z),unreal.Rotator(yaw=yaw))
        a.set_actor_label("Forgebox_AssemblyAnchor_"+kind);a.set_folder_path(folder)
        # Embed surveyed support depth in tag for test-only foundation generation.
        a.set_editor_property("tags",[unreal.Name("ForgeboxSupportCm_"+str(round(t,6)))])
        anchors.append(a)
    sub.set_selected_level_actors([anchors[0]])
aim=anchors[0].get_actor_location()
cam=aim+unreal.Vector(-1100,1800,1250)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(cam,unreal.MathLibrary.find_look_at_rotation(cam,aim))
print("HOE ASSEMBLY ANCHORS READY",len(sub.get_all_level_actors()))
