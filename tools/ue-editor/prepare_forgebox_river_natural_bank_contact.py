"""Staged, unexecuted. Natural aquatic duplicate only; actual mesh footprint support, no main map edits."""
import unreal as u,math,random,runpy,hashlib,array
from pathlib import Path
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and "Forgebox_RiverNaturalAquaticTest" in w.get_path_name() and not level.is_in_play_in_editor()
assert not any(a.get_actor_label().startswith("Forgebox_Natural_ContactRock_") for a in sub.get_all_level_actors())
a=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_Natural_Transition")
land=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_Natural_SyntheticLandscape")
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
def terrain_hash():
    heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==32131
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
before=terrain_hash()
helper=runpy.run_path(r"E:\HOE_5\HOE_U\tools\ue-editor\forgebox_natural_bank_contact.py")
q=u.GeometryScript_MeshQueries;assert hasattr(u,"GeometryScript_AssetUtils")
base="/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_"
meshes={k:u.load_asset(base+k) for k in ("Shelf","Boulder","Cobble","Shard","Shingle")};assert all(meshes.values())
def local_tris(m):
    dm=u.DynamicMesh();u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(m,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    ids=[n for n in dir(q) if "num_triangle" in n];count=next((getattr(q,n)(dm) for n in ids if "count" not in n),dm.get_triangle_count())
    fn=getattr(q,"get_triangle_positions",None);method=getattr(dm,"get_triangle_positions",None);assert fn or method
    out=[]
    for tid in range(count):
        ok,A,B,C=fn(dm,tid) if fn else method(tid)
        if ok:out.append((A,B,C))
    assert len(out)==dm.get_triangle_count() and out
    return out
tri={k:local_tris(m) for k,m in meshes.items()}
def ground(x,y,z):
    p=V(x,y,z);ignore=[obj for obj in sub.get_all_level_actors() if obj!=a and not isinstance(obj,u.LandscapeProxy)]
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,500),p-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple()[5].z if h and h.to_tuple()[0] and (h.to_tuple()[9]==a or isinstance(h.to_tuple()[9],u.LandscapeProxy)) else None
q0=a.survey_river_terrain(10000.);assert G(q0,"valid")
rows=list(G(q0,"stations"));rng=random.Random(479);made=[];placed=[];reject=0
for serial,i in enumerate(range(8,len(rows)-8,12)):
    row=rows[i];c=G(row,"bed_position");side=-1 if rng.random()<.5 else 1
    edge=G(row,"left_bank_position" if side<0 else "right_bank_position")
    for j in range(rng.randint(3,5)):
        key=rng.choices(list(meshes),weights=[2,2,4,2,5])[0];m=meshes[key];scale=rng.uniform(.45,.95);yaw=rng.uniform(-180.,180.)
        xy=edge+V(rng.uniform(-95.,95.),side*rng.uniform(25.,100.),0.);z=ground(xy.x,xy.y,xy.z)
        if z is None:reject+=1;continue
        box=m.get_bounding_box();rad=max(box.max.x-box.min.x,box.max.y-box.min.y)*scale*.5
        if any(math.hypot(xy.x-p.x,xy.y-p.y)<.8*(rad+r) for p,r in placed):reject+=1;continue
        actor=sub.spawn_actor_from_class(u.StaticMeshActor,V(xy.x,xy.y,z),u.Rotator(yaw=yaw));assert actor
        comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(m);comp.set_collision_profile_name("NoCollision");actor.set_actor_scale3d(V(scale,scale,scale))
        t=comp.get_world_transform()
        pts=[tuple((v.x,v.y,v.z) for v in (u.MathLibrary.transform_location(t,P) for P in face)) for face in tri[key]]
        try:
            samples,core,height=helper["lower_envelope"](pts,7);fit=helper["solve_vertical"](samples,core,height,ground)
        except ValueError:fit=None
        if not fit:sub.destroy_actor(actor);reject+=1;continue
        actor.set_actor_location(actor.get_actor_location()+V(0,0,fit["translation_z_cm"]),False,True)
        actor.set_actor_label("Forgebox_Natural_ContactRock_%03d_%s"%(len(made),key))
        assert comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION;made.append(actor);placed.append((xy,rad))
        print("HOE BANK ACTUAL FOOTPRINT PASS",actor.get_actor_label(),fit)
print("HOE BANK CANDIDATES",len(made),"rejected",reject,"terrain unchanged",terrain_hash()==before)
assert len(made)>=8 and terrain_hash()==before and level.save_current_level()
print("HOE NATURAL BANK CLUSTERS PASS",len(made),"rejected",reject,"height hash",before)
