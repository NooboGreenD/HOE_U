"""Finish human scale placement from the saved isolated showcase collision, then capture."""
import unreal as u
from pathlib import Path
TEST="/Game/HOE/Maps/Forgebox_FortressArtShowcase"
V=u.Vector;R=u.Rotator;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();find=lambda n:next((a for a in actors if a.get_actor_label()==n),None)
wall=find("Showcase_Fortress_Detailed");assert wall and find("Showcase_HumanScale_Gate")
s=wall.get_components_by_class(u.SplineComponent)[0]
assert s.get_number_of_spline_points()==4
ignore=[a for a in actors if a!=wall]
def line(p,q):
    r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None
    return t if t and t[0] else None
def deck(d):return s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+V(0,0,2340)
existing=find("Showcase_HumanScale_Deck")
if existing:
    p=existing.get_actor_location();h=line(p+V(0,0,70),p-V(0,0,100));assert h and abs(h[5].z-p.z)<5.,("Existing deck reference not supported",p,h)
else:
    supported=[];all_hits=[];chosen=None
    for d in range(600,int(s.get_spline_length())-600,100):
        p=deck(d);q=deck(d+550)
        a=line(p+V(0,0,70),p-V(0,0,100));b=line(q+V(0,0,70),q-V(0,0,100))
        if a:
            all_hits.append((d,p.z,a[5].z))
            if abs(a[5].z-p.z)<5.:supported.append(d)
        if a and b and abs(a[5].z-p.z)<5. and abs(b[5].z-q.z)<5. and not line(p+V(0,0,170),q+V(0,0,170)) and chosen is None:chosen=d
    print("HOE FORTRESS SHOWCASE RELOAD DECK SUPPORT",len(supported),"all vertical hits",len(all_hits),"first samples",all_hits[:5],"chosen",chosen)
    assert chosen is not None,"No supported clear deck after saved-map reload; do not fabricate human position"
    p=deck(chosen+500);yaw=s.get_rotation_at_distance_along_spline(chosen,u.SplineCoordinateSpace.WORLD).yaw
    a=sub.spawn_actor_from_class(u.SkeletalMeshActor,p,R(yaw=yaw));assert a
    a.set_actor_location(p,False,True);a.set_actor_rotation(R(yaw=yaw),True);a.set_actor_label("Showcase_HumanScale_Deck");a.set_folder_path("Fortress Art Showcase")
    c=a.get_components_by_class(u.SkeletalMeshComponent)[0]
    body=u.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple");assert body
    c.set_skeletal_mesh_asset(body);c.set_collision_profile_name("NoCollision")
    idle=u.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")
    if idle:
        c.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE);c.set_animation(idle);c.set_position(.5,False)
    center,extent,radius=u.SystemLibrary.get_component_bounds(c);assert 150.<2*extent.z<230.
    print("HOE FORTRESS SHOWCASE RELOAD HUMAN PLACED",2*extent.z,p,"support at",line(p+V(0,0,70),p-V(0,0,100))[5])
    sub.set_selected_level_actors([]);assert level.save_current_level()
# Read-only verification in this saved-map session before beauty views.
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
for name in ("validate_forgebox_fortress_showcase_reload.py","capture_forgebox_fortress_showcase.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)