"""Staged, unexecuted. Separate duplicate of verified natural river, actual plant collision/instance data proof."""
import unreal as u,math,hashlib,array
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p)
eal=u.EditorAssetLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
SRC="/Game/HOE/Maps/Forgebox_RiverNaturalTransitionTest";PATH="/Game/HOE/Maps/Forgebox_RiverNaturalAquaticTest"
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH)
assert level.new_level_from_template(PATH,SRC);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
source=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Natural_Transition")
assert G(G(source,"profile"),"natural_bed") and G(source,"last_build_valid")
land=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_Natural_SyntheticLandscape")
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
def terrain_hash():
    heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==32131
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
before=terrain_hash();assert before=="5a106882840450688e64f0024bcdcc01cf7f40de8ab15a33329a8256a89fb20c"
base="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/AquaticPlants/Meshes/SM_RiverAquatic_"
species=[u.load_asset(base+x) for x in ("Ribbon","LeafClump","CoarseReeds")];assert all(species)
api=u.HOEForgeboxRiverAquaticAuthoring
def build():
    result=api.build_aquatic_plants(source,species,2500.,1947,.85);a,status=result;assert a,status;return a,status
def check(parts):
    data=[]
    for a in parts:
        assert a.validate_installed();comp=G(a,"plants");assert comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        ix=G(a,"section_index");items=list(G(a,"instances"))
        for i,p in enumerate(items):
            d=G(p,"distance_cm");assert ix*2500.<=d<(ix+1)*2500.
            direction=G(p,"flow_direction");assert abs(math.hypot(direction.x,direction.y)-1.)<.001
            t=comp.get_instance_transform(i,True);base=t.translation
            ignore=[x for x in sub.get_all_level_actors() if x!=source]
            r=u.SystemLibrary.line_trace_single(w,base+V(0,0,500),base-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
            h=r[1] if isinstance(r,tuple) else r;assert h and h.to_tuple()[0] and h.to_tuple()[9]==source
            assert abs(base.z-h.to_tuple()[5].z+1.)<.1
            data.append((a.get_name(),d,t.translation.x,t.translation.y,t.translation.z,G(p,"speed01"),G(p,"phase")))
    return sorted(data)
first,status=build();d0=check(first);assert len(d0)>8
second,status=build();d1=check(second);assert d0==d1
assert min(x[-2] for x in d1)<max(x[-2] for x in d1)
assert terrain_hash()==before and level.save_current_level()
print("HOE AQUATIC ACTUAL PLACEMENT PASS",len(d1),"stable identities",len(second),"terrain hash",before,"local flow spread",min(x[-2] for x in d1),max(x[-2] for x in d1),"no collision")
