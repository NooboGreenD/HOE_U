"""Survey isolated ground for native landscape-only path, bank and pipe authoring."""
import unreal, math
w=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert w and "Chernokorye_CityBuilding" in w.get_path_name()
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=sub.get_all_level_actors()
assert not any(a.get_actor_label() in ("HOE Footpath","HOE River Bank","HOE Steam Pipe","Forgebox_TerrainProp") for a in actors)
land=[a for a in actors if "Landscape" in a.get_class().get_name()]
other=[a for a in actors if a not in land]
def ground(x,y):
    h=unreal.SystemLibrary.line_trace_single(w,unreal.Vector(x,y,30000),unreal.Vector(x,y,-15000),unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,other,unreal.DrawDebugTrace.NONE,True)
    hit=h[1] if isinstance(h,tuple) else h
    t=hit.to_tuple() if hit else None
    return t[5].z if t and t[0] else None
options=[]; blocked=0; missing=0; steep=0; first_blockers=[]; first_misses=[]
for x,y in [(x,y) for x in range(-2188000,-2120000,5000) for y in range(-925000,-855000,5000)]:
    ok=True
    for a in other:
        q=a.get_actor_location()
        if abs(q.x-x)<4000 and abs(q.y-y)<4000:ok=False;first_blockers.append((a.get_actor_label(),x,y));break
        if a.get_actor_label().startswith(("Forgebox_","HOE_R479_","R479_","HOE_RopeBridge_")):
            c,e=a.get_actor_bounds(False)
            if c.x+e.x>x-4000 and c.x-e.x<x+4000 and c.y+e.y>y-4000 and c.y-e.y<y+4000:ok=False;first_blockers.append((a.get_actor_label(),x,y));break
    if not ok:blocked+=1;continue
    hs=[ground(x+dx,y+dy) for dx in (0,600,1200,1800,2400) for dy in (0,500,1000,1500,2000)]
    if None in hs:missing+=1;first_misses.append((x,y,hs[:3]));continue
    if max(hs)-min(hs)>=800:steep+=1;continue
    options.append((max(hs)-min(hs),x,y,hs[0]))
print("HOE INFRA SURVEY",len(land),blocked,missing,steep,len(options),first_blockers[:10],first_misses[:5],ground(-2168000,-910000)); assert options,"No isolated suitable site"
score,x,y,z=min(options)
assert not any(a.get_actor_label()=="Forgebox_InfrastructureOrigin" for a in actors)
a=sub.spawn_actor_from_class(unreal.TargetPoint,unreal.Vector(x-1000,y,z),unreal.Rotator());a.set_actor_label("Forgebox_InfrastructureOrigin");a.set_folder_path("HOE_Forgebox_Testbed/Infrastructure")
sub.set_selected_level_actors([a]);aim=unreal.Vector(x+600,y+1000,z);c=aim+unreal.Vector(-1100,-2000,1100)
unreal.EditorLevelLibrary.set_level_viewport_camera_info(c,unreal.MathLibrary.find_look_at_rotation(c,aim))
print("HOE INFRA SITE",x,y,z,score,"selected origin. Create native Footpath, Steam Pipe, River Bank in this order; validator relocates them.")