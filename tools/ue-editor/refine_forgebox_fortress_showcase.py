"""One scene-only lookdev refinement; no shared asset default/material edits."""
import unreal as u
from pathlib import Path
TEST="/Game/HOE/Maps/Forgebox_FortressArtShowcase"
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();find=lambda n:next(a for a in actors if a.get_actor_label()==n)
wall=find("Showcase_Fortress_Detailed")
def wall_keys():
    out=[]
    for c in wall.get_components_by_class(u.StaticMeshComponent):
        m=G(c,"static_mesh")
        if m:out.append((c.get_path_name(),m.get_path_name(),c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1,str(c.get_world_transform())))
    return out
# Object pointer formatting can vary; component/material identities and counts
# cannot. The wall actor is deliberately never modified by this refinement.
before=[x[:3] for x in wall_keys()]
ground=find("Showcase_Ground");gc=ground.get_components_by_class(u.StaticMeshComponent)[0]
assert G(gc,"static_mesh").get_name()=="Cube"
assert gc.get_material(0).get_name()=="M_Ashwood_Ground"
ground.set_actor_scale3d(V(2400,2400,1))
meadow=u.load_asset("/Game/HOE/Art/Environment/West/Materials/MI_West_MeadowGrass")
if meadow:gc.set_material(0,meadow)
# Existing project oak assets may be used only with verified exact bark/leaf
# material families. Remove/replace remaining confirmed orange placeholders.
root="/Game/HOE/Art/Environment/West"
bark=u.load_asset(root+"/Materials/MI_West_OakBark");leaf=u.load_asset(root+"/Materials/MI_West_OakLeaf")
rock=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_Boulder")
assert rock and bark and leaf
kept=[];removed=[];changed=[]
def place_mesh(a,c,m,scale):
    c.set_static_mesh(m);c.set_collision_profile_name("NoCollision");a.set_actor_scale3d(V(scale,scale,scale))
    p=a.get_actor_location();p.z=-m.get_bounding_box().min.z*scale;a.set_actor_location(p,False,True)
def oak(a,c,index):
    m=u.load_asset(root+"/Meshes/SM_West_Oak_"+("A" if index%2==0 else "B"))
    if not m:return False
    slots=[]
    for slot in G(m,"static_materials"):
        mat=G(slot,"material_interface")
        n=(str(G(slot,"material_slot_name"))+" "+(mat.get_name() if mat else "")).lower()
        if "bark" in n:slots.append(bark)
        elif "leaf" in n or "leaves" in n:slots.append(leaf)
        else:return False
    if not slots or bark not in slots or leaf not in slots:return False
    place_mesh(a,c,m,1.)
    for i,mat in enumerate(slots):c.set_material(i,mat)
    kept.append(a.get_actor_label());return True
for a in actors:
    n=a.get_actor_label()
    if not (n.startswith("Showcase_Tree_") or n.startswith("Showcase_Dressing_")):continue
    c=a.get_components_by_class(u.StaticMeshComponent)[0];m=G(c,"static_mesh")
    name=m.get_name() if m else ""
    if n.startswith("Showcase_Tree_") and name.startswith("SM_Ashwood_Larch"):
        index=int(n.rsplit("_",1)[-1])
        if index in (0,4,8) and oak(a,c,index):continue
        if index in (2,5,7):
            b=rock.get_bounding_box();size=(b.max-b.min);scale=min(4.,max(.5,260./max(size.x,size.y,size.z)))
            place_mesh(a,c,rock,scale);changed.append(n);continue
        assert sub.destroy_actor(a);removed.append(n)
    elif name=="SM_Ashwood_Shrub":
        # Same confirmed orange faceted placeholder as river bank art review.
        b=rock.get_bounding_box();size=b.max-b.min;scale=min(3.,max(.5,120./max(size.x,size.y,size.z)))
        place_mesh(a,c,rock,scale);changed.append(n)
# Only scene-instance lights change. The cooler daylight and captured ambient
# improve shadow readability while retaining genuine cast shadows.
sun=find("Showcase_WarmSun").get_components_by_class(u.DirectionalLightComponent)[0]
sun.set_editor_property("intensity",4.);sun.set_editor_property("temperature",5600.)
sky=find("Showcase_SkyAmbient").get_components_by_class(u.SkyLightComponent)[0];sky.set_editor_property("intensity",1.55)
if hasattr(sky,"recapture_sky"):sky.recapture_sky()
fog=find("Showcase_AerialPerspective").get_components_by_class(u.ExponentialHeightFogComponent)[0]
fog.set_editor_property("fog_density",.012)
assert [x[:3] for x in wall_keys()]==before
sub.set_selected_level_actors([]);assert level.save_current_level()
print("HOE FORTRESS SHOWCASE REFINED",len(kept),"neutral oak",kept,len(removed),"removed orange trees",removed,len(changed),"neutral rocks",changed,"ground",gc.get_material(0).get_name(),"wall roles unchanged",len(before))
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
for name in ("validate_forgebox_fortress_showcase_reload.py","capture_forgebox_fortress_showcase.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)