"""Compare exact Blueprint-generated wall geometry and collision, editor or actual SIE."""
import unreal as u
import math
from collections import Counter

TEST="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
V=u.Vector
G=lambda a,p:a.get_editor_property(p)
xyz=lambda v:(float(v.x),float(v.y),float(v.z))
xy=lambda v:(float(v.x),float(v.y))
quat=lambda q:(float(q.x),float(q.y),float(q.z),float(q.w))
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
game=ue.get_game_world()
live=bool(game and "Forgebox_FortressWallDetailTest" in game.get_path_name())
w=game if live else ue.get_editor_world()
assert w and "Forgebox_FortressWallDetailTest" in w.get_path_name()
actors=u.GameplayStatics.get_all_actors_of_class(w,u.Actor)
find=lambda name:next(a for a in actors if a.get_actor_label()==name)
api=u.HOEForgeboxFortressWallAuthoring
OLD=("SM_HOE_Wall_Core610_Proto","SM_HOE_Wall_Core610_CurveProto",
     "SM_HOE_Wall_Parapet610_Proto","SM_HOE_Wall_Parapet610_CurveProto")
NEW=("SM_Fortress_Core610_Straight","SM_Fortress_Core610_Curve",
     "SM_Fortress_Parapet610_StraightA","SM_Fortress_Parapet610_CurveA")
NORMALIZE=dict(zip(NEW,OLD))
NORMALIZE.update({NEW[i]+"_LODTrial":OLD[i] for i in (2,3)})
NORMALIZE.update({NEW[i]+"_Weathered":OLD[i] for i in range(4)})
NORMALIZE.update({NEW[i]+"_Weathered_LODTrial":OLD[i] for i in (2,3)})
NORMALIZE.update({NEW[i]+"_Weathered_AuthoredLOD":OLD[i] for i in (2,3)})
TOWER_GATE_MAP={
    "SM_Fortress_Tower_ShellSector30_Detailed":"SM_HOE_Tower_ShellSector30_Proto",
    "SM_Fortress_Tower_DoorSector30_Detailed":"SM_HOE_Tower_DoorSector30_Proto",
    "SM_Fortress_Tower_ObservationRoof_Detailed":"SM_HOE_Tower_ObservationRoof_Proto",
    "SM_Fortress_GatehouseFinalLanding_Detailed_Compat":"SM_HOE_GatehouseFinalLanding_Proto"}
NORMALIZE.update(TOWER_GATE_MAP)
ALL_NEW=set(NORMALIZE)

def spline(a):
    s=a.get_components_by_class(u.SplineComponent);assert len(s)==1,s;return s[0]

def tr_values(t,actor_origin):
    return xyz(t.translation-actor_origin)+quat(t.rotation)+xyz(t.scale3d)

def records(actor,detailed):
    origin=actor.get_actor_location()
    rows=[]
    wall_seen=Counter()
    for c in actor.get_components_by_class(u.StaticMeshComponent):
        m=G(c,"static_mesh")
        if not m:continue
        name=m.get_name();norm=NORMALIZE.get(name,name)
        n=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1
        if n==0:continue
        if norm in OLD:
            wall_seen[name]+=n
            assert name in (ALL_NEW if detailed else OLD),(actor.get_actor_label(),name,n)
            if detailed:
                for i in range(len(G(m,"static_materials"))):
                    material=c.get_material(i)
                    assert material and "M_Fortress_" in material.get_name(),(name,i,material)
        profile=str(c.get_collision_profile_name())
        if isinstance(c,u.SplineMeshComponent):
            ct=c.get_world_transform()
            # Positions of deforming sections are compared in normalized world
            # coordinates. Tangents/scales and mesh role must also match exactly.
            start=ct.transform_location(c.get_start_position())-origin
            end=ct.transform_location(c.get_end_position())-origin
            data=xyz(start)+xyz(end)+xyz(c.get_start_tangent())+xyz(c.get_end_tangent())+xy(c.get_start_scale())+xy(c.get_end_scale())
            rows.append((norm,"Spline",profile,data))
        elif isinstance(c,u.InstancedStaticMeshComponent):
            for i in range(n):
                t=c.get_instance_transform(i,True);assert t,(name,i)
                rows.append((norm,"Instance",profile,tr_values(t,origin)))
        else:
            rows.append((norm,"Static",profile,tr_values(c.get_world_transform(),origin)))
    assert wall_seen,(actor.get_actor_label(),wall_seen)
    rows.sort(key=lambda r:r[:3]+tuple(round(x,2) for x in r[3]))
    return rows,wall_seen

def compare(a,b):
    assert len(a)==len(b),(len(a),len(b))
    maxerr=0.
    for x,y in zip(a,b):
        assert x[:3]==y[:3],(x,y)
        assert len(x[3])==len(y[3])
        err=max(abs(p-q) for p,q in zip(x[3],y[3]));maxerr=max(maxerr,err)
        assert err<.25,(x,y,err)
    return maxerr

def path(a):
    s=spline(a)
    return tuple(xyz(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL))
                 for i in range(s.get_number_of_spline_points()))

def trace(a,p,q,capsule=False):
    ignore=[v for v in actors if v!=a]
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    result=(u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else
            u.SystemLibrary.line_trace_single(w,p,q,*args))
    h=result[1] if isinstance(result,tuple) else result
    return h.to_tuple() if h and h.to_tuple()[0] else None

def route(s,d,y=0):
    p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
    right=s.get_right_vector_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
    return p+right*y+V(0,0,2340),right

for mode in ("Straight","Curve"):
    proto=find("Fortress_"+mode+"_Proto")
    detail=find("Fortress_"+mode+"_Detail")
    assert path(proto)==path(detail)
    P0,pseen=records(proto,False);D0,dseen=records(detail,True)
    err=compare(P0,D0)
    if mode=="Straight":
        assert {OLD[0],OLD[2]}<={NORMALIZE[n] for n in dseen},(mode,dseen)
    else:
        assert {OLD[1],OLD[3]}<={NORMALIZE[n] for n in dseen},(mode,dseen)
    expected=globals().get("EXPECTED_WALL_MESHES")
    if expected:
        wanted={expected[0],expected[2]} if mode=="Straight" else {expected[1],expected[3]}
        assert set(dseen)==wanted,(mode,dseen,wanted,"stale detailed component")
    print("HOE FORTRESS GENERATED",mode,len(P0),"bounds-equivalent maxerror",err,"prototype",dict(pseen),"detail",dict(dseen))
    if not live:
        before=path(detail)
        for _ in range(2):
            r=api.rebuild_fixture_wall(detail);assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r
            assert path(detail)==before
            compare(D0,records(detail,True)[0])
    sp=spline(proto);sd=spline(detail)
    L=sp.get_spline_length();assert abs(L-sd.get_spline_length())<.2
    probes=0;guards=0;sweeps=0;max_floor_error=0.;prev=None
    for d in (200.*i for i in range(1,int(L//200.))):
        good=True
        for off in (-200.,0.,200.):
            p,r=route(sp,d,off);q,_=route(sd,d,off)
            a=trace(proto,p+V(0,0,70),p-V(0,0,100))
            # Compare only source actual deck, not intentional tower/door/gate gaps.
            if not a or abs(a[5].z-p.z)>5.:
                good=False;continue
            b=trace(detail,q+V(0,0,70),q-V(0,0,100))
            assert b,(mode,d,off,"No detail deck collision")
            error=abs((a[5].z-p.z)-(b[5].z-q.z))
            assert error<1.6,(mode,d,off,error,a[5],b[5])
            max_floor_error=max(max_floor_error,error);probes+=1
        if good:
            p,right=route(sp,d);q,rr=route(sd,d)
            a=trace(proto,p+V(0,0,50),p+right*450+V(0,0,50))
            if a and 300.<u.MathLibrary.vector_distance(p+V(0,0,50),a[5])<350.:
                b=trace(detail,q+V(0,0,50),q+rr*450+V(0,0,50))
                assert b,(mode,d,"No detail parapet")
                da=u.MathLibrary.vector_distance(p+V(0,0,50),a[5])
                db=u.MathLibrary.vector_distance(q+V(0,0,50),b[5])
                assert abs(da-db)<3.0,(mode,d,da,db)
                guards+=1
            if prev is not None:
                pp,_=route(sp,prev);qq,_=route(sd,prev)
                if trace(proto,pp+V(0,0,100),p+V(0,0,100),True) is None:
                    assert trace(detail,qq+V(0,0,100),q+V(0,0,100),True) is None,(mode,d,"New obstruction")
                    sweeps+=1
            prev=d
        else:prev=None
    assert probes>=20 and guards>=4 and sweeps>=4,(mode,probes,guards,sweeps)
    print("HOE FORTRESS COLLISION PASS",mode,"floor/guard/sweeps",probes,guards,sweeps,"max floor error cm",max_floor_error,"actual SIE" if live else "editor")
if not live:assert level.save_current_level()
print("HOE FORTRESS VALIDATOR PASS",("SIE" if live else "EDITOR"))
