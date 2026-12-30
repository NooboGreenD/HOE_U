"""Explicit optional showcase-only scupper regression. No accepted map or BP changes."""
import unreal as u
from pathlib import Path
TEST="/Game/HOE/Maps/Forgebox_FortressArtShowcase"
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
wall=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Showcase_Fortress_Detailed")
api=u.HOEForgeboxFortressDecorAuthoring;TAG="HOE.Fortress.Showcase.Scupper.v1"

def check(r):assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r;return r

def decor():
    found=[c for c in wall.get_components_by_class(u.InstancedStaticMeshComponent) if TAG in [str(t) for t in G(c,"component_tags")]]
    assert len(found)<=1,found
    return found[0] if found else None

def xyz(v):return (v.x,v.y,v.z)
def tr(t):return xyz(t.translation)+(t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w)+xyz(t.scale3d)

def structure():
    rows=[]
    for c in wall.get_components_by_class(u.StaticMeshComponent):
        if TAG in [str(t) for t in G(c,"component_tags")]:continue
        m=G(c,"static_mesh")
        if not m:continue
        if isinstance(c,u.InstancedStaticMeshComponent):
            for i in range(c.get_instance_count()):rows.append((m.get_name(),str(c.get_collision_profile_name()),tr(c.get_instance_transform(i,True))))
        elif isinstance(c,u.SplineMeshComponent):
            rows.append((m.get_name(),str(c.get_collision_profile_name()),tr(c.get_world_transform())+xyz(c.get_start_position())+xyz(c.get_end_position())+xyz(c.get_start_tangent())+xyz(c.get_end_tangent())))
        else:rows.append((m.get_name(),str(c.get_collision_profile_name()),tr(c.get_world_transform())))
    return sorted(rows)

def instances(c):return [tr(c.get_instance_transform(i,True)) for i in range(c.get_instance_count())]
def equal(a,b):return len(a)==len(b) and all(max(abs(x-y) for x,y in zip(p,q))<.05 for p,q in zip(a,b))

def collision():
    s=wall.get_components_by_class(u.SplineComponent)[0];out=[]
    ignore=[v for v in sub.get_all_level_actors() if v!=wall]
    for i in range(1,int(s.get_spline_length()//200)):
        d=i*200.;p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+V(0,0,2340)
        q=u.SystemLibrary.line_trace_single(w,p+V(0,0,80),p-V(0,0,120),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
        h=q[1] if isinstance(q,tuple) else q
        x=h.to_tuple() if h else None
        out.append(xyz(x[5]) if x and x[0] else None)
    return out

def check_collision(a,b):assert len(a)==len(b) and all((p is None and q is None) or (p is not None and q is not None and max(abs(x-y) for x,y in zip(p,q))<.05) for p,q in zip(a,b))

baseline=structure();hits=collision();assert baseline and sum(x is not None for x in hits)>=20
assert decor() is None or decor().get_instance_count()==0,"Refuse to overwrite nonempty manual showcase dressing"
try:
    print("HOE FORTRESS SCUPPER APPLY",check(api.apply_showcase_scuppers(wall,True)))
    c=decor();assert c and c.get_instance_count()>0
    path=c.get_path_name();first=instances(c)
    assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    assert c.get_material(0).get_name()=="M_Fortress_Weathered_Metal"
    assert G(c,"static_mesh").get_name()=="SM_Fortress_Scupper"
    assert structure()==baseline;check_collision(hits,collision())
    print("HOE FORTRESS SCUPPER IDEMPOTENCE",check(api.apply_showcase_scuppers(wall,True)))
    c=decor();assert c.get_path_name()==path and equal(first,instances(c))
    print("HOE FORTRESS SCUPPER CLEAR",check(api.apply_showcase_scuppers(wall,False)))
    assert decor() and decor().get_instance_count()==0
    u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO")
    c=decor();assert c and equal(first,instances(c)),"Undo did not restore exact decoration instances"
    u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO")
    c=decor();assert c and c.get_instance_count()==0,"Redo did not clear exact decoration instances"
    print("HOE FORTRESS SCUPPER UNDO REDO PASS")
    print("HOE FORTRESS SCUPPER RESTORE",check(api.apply_showcase_scuppers(wall,True)))
    c=decor();assert c and equal(first,instances(c)) and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    assert structure()==baseline;check_collision(hits,collision())
    for i in range(c.get_instance_count()):print("HOE FORTRESS SCUPPER POSITION",i,c.get_instance_transform(i,True))
    assert level.save_current_level()
    print("HOE FORTRESS SCUPPER SHOWCASE PASS",len(first),"identical component on reapply",len(baseline),"structural records unchanged",len(hits),"collision probes unchanged")
except Exception:
    r=api.apply_showcase_scuppers(wall,False)
    assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r
    assert structure()==baseline;check_collision(hits,collision());assert level.save_current_level()
    print("HOE FORTRESS SCUPPER REVERTED on failure")
    raise