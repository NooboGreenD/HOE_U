"""Actual visual and operational tower/gate traversability, isolated test map only."""
import unreal as u, math
V=u.Vector
G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
game=ue.get_game_world();live=bool(game and "Forgebox_FortressWallDetailTest" in game.get_path_name())
w=game if live else ue.get_editor_world();assert w and "Forgebox_FortressWallDetailTest" in w.get_path_name()
OLD=("SM_HOE_Tower_ShellSector30_Proto","SM_HOE_Tower_DoorSector30_Proto","SM_HOE_Tower_ObservationRoof_Proto","SM_HOE_GatehouseFinalLanding_Proto")
NEW=("SM_Fortress_Tower_ShellSector30_Detailed","SM_Fortress_Tower_DoorSector30_Detailed","SM_Fortress_Tower_ObservationRoof_Detailed","SM_Fortress_GatehouseFinalLanding_Detailed_Compat")
GATE_SCALE=(3.,3500/1880,2500/1200)

def actors():return u.GameplayStatics.get_all_actors_of_class(w,u.Actor)
def find(name):return next(a for a in actors() if a.get_actor_label()==name)
def trace(a,p,q,capsule=False,complex=True):
    ignore=[v for v in actors() if v!=a]
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ignore,u.DrawDebugTrace.NONE,True)
    result=(u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args))
    h=result[1] if isinstance(result,tuple) else result
    return h.to_tuple() if h and h.to_tuple()[0] else None

def physical(t,p,scale):
    return t.transform_location(V(*[float(x)*100/s for x,s in zip(p,scale)]))

def matches(aa,at,bb,bt,scale,p,q,require=None,capsule=False,complex=True,tolerance=1.):
    ap,aq=physical(at,p,scale),physical(at,q,scale)
    bp,bq=physical(bt,p,scale),physical(bt,q,scale)
    a=trace(aa,ap,aq,capsule,complex);b=trace(bb,bp,bq,capsule,complex)
    if require=="clear":assert a is None,(aa.get_actor_label(),p,q,"baseline is blocked")
    if require=="blocked":assert a is not None,(aa.get_actor_label(),p,q,"baseline is open")
    assert (a is None)==(b is None),(p,q,a,b,"detailed opening differs")
    if a and not capsule:
        da=(a[5]-ap).length();db=(b[5]-bp).length()
        assert abs(da-db)<=tolerance,(p,q,da,db,tolerance)
        return da
    return None

def portal_tests(a,at,b,bt,complex=True,stairs=True):
    N=0;motions=0
    for y in (-4.45,0.,4.45):
        matches(a,at,b,bt,GATE_SCALE,(-15,y,1.),(15,y,1.),"clear",complex=complex);N+=1
    # Geometric width is 12m, but prototype rail/side features can block a
    # capsule near aisle edges. Preserve baseline classifications and require
    # a real central 4m corridor; do not pretend edge lanes are all walkable.
    for y in (-4.45,-2.,0.,2.,4.45):
        p,q=(-15,y,1.),(15,y,1.)
        require="clear" if abs(y)<=2. else None
        original=trace(a,physical(at,p,GATE_SCALE),physical(at,q,GATE_SCALE),True,complex)
        detailed=trace(b,physical(bt,p,GATE_SCALE),physical(bt,q,GATE_SCALE),True,complex)
        print("HOE FORTRESS GATE CAPSULE LANE",y,"prototype",("blocked" if original else "clear"),"detail",("blocked" if detailed else "clear"))
        matches(a,at,b,bt,GATE_SCALE,p,q,require,True,complex);motions+=1
    for z,Z in ((20,17.55),(25,23.4),(35,29.55)):
        d=matches(a,at,b,bt,GATE_SCALE,(0,0,z),(0,0,z-8),"blocked",complex=complex)
        assert abs(d-(z-Z)*100)<1.,(z,Z,d);N+=1
    d=matches(a,at,b,bt,GATE_SCALE,(0,0,1),(0,0,16),"blocked",complex=complex)
    assert abs(d-1250)<1.;N+=1
    for sign in (-1,1):
        d=matches(a,at,b,bt,GATE_SCALE,(0,0,6),(0,sign*10,6),"blocked",complex=complex)
        assert abs(d-600)<1.;N+=1
        for x in (-1.65,1.65):
            matches(a,at,b,bt,GATE_SCALE,(x,0,1.7),(x,sign*7.5,1.7),"clear",complex=complex);N+=1
            matches(a,at,b,bt,GATE_SCALE,(x,0,3.21),(x,sign*7.5,3.21),"blocked",complex=complex);N+=1
    if stairs:
        def points(mirror):
            for side in (-1,1):
                for i in range(180 if side<0 else 144):
                    ang=-math.pi/2+(i+.5)*math.pi/18
                    z=(i+1)*.1625 if i<144 else 23.4+(i-143)*6.15/36
                    yield (6.9+1.96*math.sin(ang),mirror*(side*11.5+1.96*math.cos(ang)),z+.1)
        def baseline(mirror):
            n=0
            for p in points(mirror):
                pp=physical(at,p,GATE_SCALE);qq=physical(at,(p[0],p[1],p[2]-.5),GATE_SCALE)
                h=trace(a,pp,qq,False,complex)
                if h and abs((h[5]-pp).length()-10)<1.:n+=1
            return n
        signs={m:baseline(m) for m in (-1,1)};mirror=max(signs,key=signs.get)
        assert signs[mirror]==324,("baseline stair sample coordinate convention",signs)
        for p in points(mirror):
            q=(p[0],p[1],p[2]-.5)
            d=matches(a,at,b,bt,GATE_SCALE,p,q,"blocked",complex=complex)
            assert abs(d-10)<1.,(p,d);N+=1
    print("HOE FORTRESS GATE PASS",N,"line probes",motions,"70x180 capsules", "all 324 stair datums" if stairs else "", "VISUAL" if complex else "OPERATIONAL")

def door_tests(a,at,b,bt,complex=True):
    N=0;S=(1.,1.,1.)
    for y in (-1,0,1):
        matches(a,at,b,bt,S,(5,y,2.59),(10,y,2.59),"clear",complex=complex);N+=1
        matches(a,at,b,bt,S,(5,y,2.61),(10,y,2.61),"blocked",complex=complex);N+=1
    matches(a,at,b,bt,S,(5,0,1.),(10,0,1.),"clear",True,complex)
    print("HOE FORTRESS TOWER DOOR PASS",N,"probes 260cm lintel + capsule", "VISUAL" if complex else "OPERATIONAL")

def roof_tests(a,at,b,bt,complex=True):
    S=(1.,1.,1.);angles=range(30,151,30)
    def p(i,m):return 5*math.cos(math.radians(i)),m*5*math.sin(math.radians(i)),3.
    def count(m):
        cl=0
        for i in angles:
            x,y,z=p(i,m)
            if trace(a,physical(at,(x,y,z),S),physical(at,(x,y,-1),S),False,complex) is None:cl+=1
        return cl
    c={m:count(m) for m in (-1,1)};mirror=max(c,key=c.get);assert c[mirror]==len(angles),c
    for i in angles:
        x,y,z=p(i,mirror);matches(a,at,b,bt,S,(x,y,z),(x,y,-1),"clear",complex=complex)
    print("HOE FORTRESS ROOF OPENING PASS",len(angles),"vertical passage probes", "VISUAL" if complex else "OPERATIONAL")

def shell_tests(a,at,b,bt,complex=True):
    S=(1.,1.,1.)
    # Radial hollow center, outer wall hit; matching source distinguishes solid fill from shell.
    for z in (.6,1.8,2.6):
        matches(a,at,b,bt,S,(0,0,z),(5,0,z),"clear",complex=complex)
        matches(a,at,b,bt,S,(5,0,z),(10,0,z),"blocked",complex=complex,tolerance=2.)
    print("HOE FORTRESS SHELL PASS 6 probes", "VISUAL" if complex else "OPERATIONAL")

def standalone_visual(old,new):
    assert not live
    spawned=[]
    try:
        for i,(m0,m1) in enumerate(zip(old,new)):
            pair=[]
            for j,m in enumerate((m0,m1)):
                a=sub.spawn_actor_from_class(u.StaticMeshActor,V(120000+i*10000,50000+j*10000,0));assert a
                spawned.append(a);a.set_actor_label("Fortress_TowerGate_Audit_%d_%d"%(i,j))
                c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(m);c.set_collision_profile_name("BlockAll")
                if i==3:a.set_actor_scale3d(V(*GATE_SCALE))
                pair.append((a,c.get_world_transform()))
            (a,at),(b,bt)=pair
            (shell_tests,door_tests,roof_tests,portal_tests)[i](a,at,b,bt,True)
        print("HOE FORTRESS TOWER GATE VISUAL GEOMETRY PASS without collision proxies")
    finally:
        for a in reversed(spawned):assert sub.destroy_actor(a)

def locate(actor,name):
    out=[]
    for c in actor.get_components_by_class(u.StaticMeshComponent):
        m=G(c,"static_mesh")
        if m and m.get_name()==name:
            if isinstance(c,u.InstancedStaticMeshComponent):
                out.extend(c.get_instance_transform(i,True) for i in range(c.get_instance_count()))
            else:out.append(c.get_world_transform())
    return sorted(out,key=lambda t:(t.translation.x,t.translation.y,t.translation.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w))

def operational():
    # Main validation compares every component record and transform. This tests
    # actual isolated generated actors' gate passages; standalone visual checks
    # handle door/roof internal geometry where other adjacent tower pieces overlap.
    for mode in ("Straight","Curve"):
        a=find("Fortress_"+mode+"_Proto");b=find("Fortress_"+mode+"_Detail")
        for i,(old,new) in enumerate(zip(OLD,NEW)):
            po=locate(a,old);det=locate(b,new)
            assert len(po)==len(det),(mode,old,len(po),len(det))
            if i<3:assert po,(mode,old)
            elif mode=="Curve":
                assert po,"Fixed gate did not spawn"
                # Actual gate layout may adjoin wall/towers beyond the module bounds;
                # compare the passable center on the zero-elevation strip directly.
                for at,bt in zip(po,det):
                    for y in (-4.45,-2.,0.,2.,4.45):
                        matches(a,at,b,bt,GATE_SCALE,(-14.3,y,1.),(14.3,y,1.),"clear",complex=False)
                        matches(a,at,b,bt,GATE_SCALE,(-14.3,y,1.),(14.3,y,1.),"clear" if abs(y)<=2. else None,True,False)
            else:assert not po,(mode,old)
            print("HOE FORTRESS TOWER GATE GENERATED",mode,old,len(po))
    print("HOE FORTRESS TOWER GATE OPERATIONAL PASS", "SIE" if live else "EDITOR")

if globals().get("RUN_OPERATIONAL",False):operational()