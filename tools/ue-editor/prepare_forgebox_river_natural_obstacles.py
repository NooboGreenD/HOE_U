"""Staged, unexecuted. Requires saved natural transition map, unified shader and enabled GeometryScript Python.
No arbitrary obstacle scan. Actual LOD0 triangles intersect local water plane; material instance persists world-space slots.
"""
import unreal as u, math
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and any(n in w.get_path_name() for n in ("Forgebox_RiverNaturalTransitionTest","Forgebox_RiverNaturalAquaticTest")) and not level.is_in_play_in_editor()
assert hasattr(u,"GeometryScript_AssetUtils") and hasattr(u,"GeometryScript_MeshQueries"),"GeometryScript absent; do not approximate with AABB"
a=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=="Forgebox_Natural_Transition")
s=G(a,"path_spline");L=s.get_spline_length();matbase="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/Materials";parent=u.load_asset(matbase+"/M_RiverNatural_unified")
assert parent and not eal.does_asset_exist(matbase+"/MI_RiverNatural_TransitionObstacles")
def mesh(name):return u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_"+name)
def unit2(p):
    n=math.hypot(p.x,p.y);assert n>1.e-6;return p.x/n,p.y/n
def tri_world(actor):
    comp=actor.get_component_by_class(u.StaticMeshComponent);m=G(comp,"static_mesh");dm=u.DynamicMesh()
    opt=u.GeometryScriptCopyMeshFromAssetOptions();lod=u.GeometryScriptMeshReadLOD()
    # Source model LOD0 contains exact originally imported vertices; fail closed if not readable.
    result=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(m,dm,opt,lod)
    assert dm.get_triangle_count()>0,(m.get_name(),result)
    transform=comp.get_world_transform()
    out=[]
    q=u.GeometryScript_MeshQueries
    idnames=[n for n in dir(q) if "num_triangle" in n]
    count=next((getattr(q,n)(dm) for n in idnames if "count" not in n),dm.get_triangle_count())
    fn=getattr(q,"get_triangle_positions",None)
    method=getattr(dm,"get_triangle_positions",None)
    assert fn or method,("No triangle API",idnames,[n for n in dir(q) if "triangle" in n])
    for tid in range(count):
        result=fn(dm,tid) if fn else method(tid)
        assert isinstance(result,tuple) and len(result)==4,result
        valid,A,B,C=result
        if valid:out.append(tuple(u.MathLibrary.transform_location(transform,x) for x in (A,B,C)))
    assert len(out)==dm.get_triangle_count()
    return out
def local_frame(distance):
    c=s.get_location_at_distance_along_spline(distance,u.SplineCoordinateSpace.WORLD);t=s.get_direction_at_distance_along_spline(distance,u.SplineCoordinateSpace.WORLD)
    tx,ty=unit2(t);grade=t.z/math.hypot(t.x,t.y);sign=-1. if G(a,"reverse_flow") else 1.
    return c,tx*sign,ty*sign,grade*sign
def silhouette(actor,distance):
    c,tx,ty,grade=local_frame(distance);nx,ny=-ty,tx
    def signed(p):return p.z-c.z-grade*((p.x-c.x)*tx+(p.y-c.y)*ty)
    intersections=[];lo,hi=1.e30,-1.e30
    for tri in tri_world(actor):
        values=[signed(p) for p in tri];lo=min(lo,*values);hi=max(hi,*values)
        for i,j in ((0,1),(1,2),(2,0)):
            A,B=tri[i],tri[j];da,db=values[i],values[j]
            if da*db<0.:intersections.append(A+(B-A)*(da/(da-db)))
    if not intersections or lo>=-1. or hi<=1.:return None
    along=[(p.x-c.x)*tx+(p.y-c.y)*ty for p in intersections];across=[(p.x-c.x)*nx+(p.y-c.y)*ny for p in intersections]
    ax,ay=(min(along)+max(along))*.5,(min(across)+max(across))*.5
    rx,ry=(max(along)-min(along))*.5,(max(across)-min(across))*.5
    if rx<5. or ry<5.:return None
    return (c.x+ax*tx+ay*nx,c.y+ax*ty+ay*ny,tx,ty,rx,ry,lo,hi)
def bed_hit(c):
    others=[x for x in sub.get_all_level_actors() if x!=a]
    r=u.SystemLibrary.line_trace_single(w,c+V(0,0,50),c-V(0,0,500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,others,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r;assert h and h.to_tuple()[0] and h.to_tuple()[9]==a;return h.to_tuple()[5]
created=[]
try:
    records=[]
    for i,(frac,key,yaw) in enumerate(((.18,"Boulder",25.),(.33,"Snag",77.),(.72,"Boulder",-20.),(.87,"Snag",60.))):
        d=L*frac;c,tx,ty,grade=local_frame(d);m=mesh(key);assert m
        box=m.get_bounding_box();height=box.max.z-box.min.z;assert height>1.
        # Root actual bed, extend mesh to cross water by at least 12cm. Scaling remains bounded.
        bed=bed_hit(c);scale=min(4.,(c.z-bed.z+24.)/height);assert scale>.1
        actor=sub.spawn_actor_from_class(u.StaticMeshActor,bed+V(0,0,-box.min.z*scale-2.),u.Rotator(yaw=yaw));assert actor;created.append(actor)
        actor.set_actor_label("Forgebox_Natural_ExplicitObstacle_%d_%s"%(i,key));comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(m);comp.set_collision_profile_name("NoCollision");actor.set_actor_scale3d(V(scale,scale,scale))
        result=silhouette(actor,d);assert result,(key,"No actual mesh plane crossing")
        records.append(result);print("HOE NATURAL OBSTACLE ACTUAL TRIANGLE CROSS",key,result)
    # Negative control: fully above water plane must not register, no material slot allocated.
    c,tx,ty,grade=local_frame(L*.5);ctrl=sub.spawn_actor_from_class(u.StaticMeshActor,c+V(0,0,300));assert ctrl;created.append(ctrl);ctrl.get_component_by_class(u.StaticMeshComponent).set_static_mesh(mesh("Boulder"))
    assert silhouette(ctrl,L*.5) is None;assert sub.destroy_actor(ctrl);created.remove(ctrl)
    instance=assets.create_asset("MI_RiverNatural_TransitionObstacles",matbase,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());assert instance
    ml.set_material_instance_parent(instance,parent)
    vectors={str(n) for n in ml.get_vector_parameter_names(parent)}
    scalars={str(n) for n in ml.get_scalar_parameter_names(parent)}
    print("HOE NATURAL OBSTACLE PARAMETER NAMES",sorted(vectors),sorted(scalars))
    # UE5.8 MaterialEditingLibrary.cpp setters write value then return an unmodified false bool.
    # Require named parameter actually present and getter match; do not treat the broken return flag as truth.
    for i,(x,y,tx,ty,rx,ry,lo,hi) in enumerate(records):
        n="Obstacle"+str(i)
        for key,val in (("_Center",u.LinearColor(x,y,0.,0.)),("_Direction",u.LinearColor(tx,ty,0.,0.))):
            parameter=n+key;assert parameter in vectors,parameter
            ml.set_material_instance_vector_parameter_value(instance,parameter,val)
            read=ml.get_material_instance_vector_parameter_value(instance,parameter)
            assert max(abs(getattr(read,c)-getattr(val,c)) for c in "rgba")<.001,(parameter,read,val)
        for key,val in (("_AlongRadiusCm",rx),("_AcrossRadiusCm",ry),("_Strength",min(1.,ry/50.))):
            parameter=n+key;assert parameter in scalars,parameter
            ml.set_material_instance_scalar_parameter_value(instance,parameter,val)
            assert abs(ml.get_material_instance_scalar_parameter_value(instance,parameter)-val)<.001,parameter
    print("HOE NATURAL OBSTACLE PARAMETER READBACK PASS",len(records)*5)
    assert eal.save_loaded_asset(instance,False)
    S(a,"water_material",instance);S(a,"shallow_material",instance);a.rebuild_river();assert G(a,"last_build_valid")
    assert level.save_current_level();print("HOE NATURAL EXPLICIT OBSTACLE MATERIAL PASS",len(records),"world-space persisted; no CFD")
except Exception:
    # Only newly created test actors, no accepted content.
    for obj in created:
        if u.SystemLibrary.is_valid(obj):sub.destroy_actor(obj)
    raise
