"""Unsaved exact C1 provisional 18m front gate fixture; no asset or map saves.
Root-exclusive editor slot + exact map/current readonly survey required. Reports
actual geometry and collisions including any failures; no force-prune or old edits.
"""
import unreal as u,os,json,math,time,hashlib,traceback,re
from pathlib import Path
assert os.environ.get('HOE_C1_GATE18_FIXTURE_AUTHORIZED')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ['HOE_C1_GATE18_FIXTURE_MAP']==MAP
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap');H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=H(FILE);assert old==os.environ['HOE_C1_GATE18_FIXTURE_EXPECTED_SHA256'].lower()
SUR=Path(os.environ['HOE_C1_GATE18_FIXTURE_SURVEY']);assert SUR.is_absolute() and SUR.drive.upper()=='D:'
J=json.loads(SUR.read_text());assert J['map']==MAP and J['map_sha256']==old
R=[r for r in J['rows'] if r['name']=='FrontGateStraight'];assert len(R)==1 and R[0]['control_points']==[[36.,-52.1],[36.,52.1]]
assert R[0]['full_tower_reserve']['missing_terrain']==0 and all(k.startswith('Landscape') for k in R[0]['full_tower_reserve']['top_counts']),('current gate reserve occupied',R[0]['full_tower_reserve'])
OUT=Path(os.environ['HOE_C1_GATE18_FIXTURE_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label() for a in actors);assert len(labels)==int(os.environ['HOE_C1_GATE18_FIXTURE_EXPECTED_ACTORS'])==J['actor_count'];assert labels.count('C1_Rebuild_WallSegment_01_18m')==1
V=u.Vector;G=lambda a,p:a.get_editor_property(p);C=J['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));L=10420.;P='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';cls=u.load_class(None,P+'.'+P.rsplit('/',1)[1]+'_C');assert cls

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def prop(a,n,v=None):
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:a.set_editor_property(key,v,notify_mode=u.PropertyAccessChangeNotifyMode.ALWAYS)
            return G(a,key)
        except Exception as e:last=e
    raise last

def spline(a):ss=a.get_components_by_class(u.SplineComponent);assert len(ss)==1;return ss[0]
def xform(t):return {'translation_c1_m':local(t.translation),'rotation_xyzw':[getattr(t.rotation,k) for k in ('x','y','z','w')],'scale':[t.scale3d.x,t.scale3d.y,t.scale3d.z]}
def hit(p,q,only=True,capsule=False,complex=True):
    ig=[a for a in sub.get_all_level_actors() if a!=wall] if only else [];args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ig,u.DrawDebugTrace.NONE,True)
    r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;return t if t and t[0] else None

def compname(h):return h[10].get_name() if h and h[10] else None

def bounds(ps):return [[min(p[k] for p in ps) for k in range(3)],[max(p[k] for p in ps) for k in range(3)]]
def bbox(t,bb):return bounds([local(t.transform_location(V(x,y,z))) for x in (bb.min.x,bb.max.x) for y in (bb.min.y,bb.max.y) for z in (bb.min.z,bb.max.z)])
def overlaps(b,r):return all(b[0][i]<r[1][i] and b[1][i]>r[0][i] for i in range(3))
start=world(36.,-52.1);end=world(36.,52.1);assert abs((end-start).length()-L)<.001
wall=None;states=[];initial=None;handle=None;busy=False;phase=0;when=time.monotonic()
try:
    wall=sub.spawn_actor_from_class(cls,start);assert wall;wall.set_actor_location(start,False,True);wall.set_actor_rotation(u.MathLibrary.find_look_at_rotation(start,end),True);wall.set_actor_label('C1_Temporary_Gate18Fixture_NO_SAVE')
    for n,v in [('ModularTowers',True),('CurvedWallSections',True),('ClosedLoop',False),('FixedGateModule',True),('AdditionalGatePointIndices',[]),('TowerSpacingCm',9000.),('GateEnabled',True),('GateDistanceCm',5210.)]:
        got=prop(wall,n,v);assert got==v or isinstance(v,list) and list(got)==v,(n,got,v)
    s=spline(wall);s.set_spline_points([V(),V(L,0,0)],u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(0,u.SplinePointType.LINEAR,False);s.set_spline_point_type(1,u.SplinePointType.LINEAR,False);s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    assert prop(wall,'WallHeightCm',1800.)==1800.
except Exception:
    if wall:sub.destroy_actor(wall)
    raise

def state(full):
    s=spline(wall);assert abs(s.get_spline_length()-L)<.1 and (s.get_location_at_spline_point(0,u.SplineCoordinateSpace.WORLD)-start).length()<.1 and (s.get_location_at_spline_point(1,u.SplineCoordinateSpace.WORLD)-end).length()<.1
    ts=[float(x) for x in prop(wall,'ResolvedTowerStationsCm')];roof=str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(wall,False));comps=[];gs=[]
    for c in wall.get_components_by_class(u.StaticMeshComponent):
        m=G(c,'static_mesh')
        if not m:continue
        n=m.get_name();bb=m.get_bounding_box();row={'component':c.get_name(),'mesh':m.get_path_name(),'collision_profile':str(c.get_collision_profile_name()),'count':1}
        T=[c.get_instance_transform(i,True) for i in range(c.get_instance_count())] if isinstance(c,u.InstancedStaticMeshComponent) else [c.get_world_transform()]
        if isinstance(c,u.SplineMeshComponent):
            cc,ex,_=u.SystemLibrary.get_component_bounds(c);row['bounds']=[bounds([local(V(x,y,z)) for x in (cc.x-ex.x,cc.x+ex.x) for y in (cc.y-ex.y,cc.y+ex.y) for z in (cc.z-ex.z,cc.z+ex.z)])];row['bounds_kind']='conservative transformed world AABB for actual spline'
        else:row['bounds']=[bbox(t,bb) for t in T];row['bounds_kind']='actual local mesh bounds transformed per instance'
        row['count']=len(T);row['transforms']=[xform(t) for t in T];comps.append(row)
        if 'GatehouseFinalLanding' in n:gs.extend(T)
    result={'stations_cm':ts,'roof_report':roof,'components':comps,'gate_count':len(gs),'gate_transform':xform(gs[0]) if len(gs)==1 else None}
    if not full:return result
    issues=[]
    if len(ts)!=2 or max(abs(a-b) for a,b in zip(sorted(ts),(0.,10420.)))>.1:issues.append('mandatory stations not exact two endpoints')
    if '18 samples' not in roof or '0 redundant tread candidates' not in roof:issues.append('roof support/redundancy not verified')
    if len(gs)!=1:issues.append('gate transform not unique');result['issues']=issues;return result
    gate=gs[0];sc=gate.scale3d;physical=lambda x,y,z:gate.transform_location(V(x*100/3.,y*100/(3500/1880),z*100/(2500/1200)))
    # Gate actual transformed source staircase geometry at 18m. Check both
    # simple/complex channels. Heights scale, never pretend 25m stair unchanged.
    stairs=[]
    for complex in (False,True):
        signs=[]
        for mirror in (-1,1):
            n=0;err=[]
            for side in (-1,1):
                for i in range(180 if side<0 else 144):
                    ang=-math.pi/2+(i+.5)*math.pi/18;z=(i+1)*.1625 if i<144 else 23.4+(i-143)*6.15/36;x=6.9+1.96*math.sin(ang);y=mirror*(side*11.5+1.96*math.cos(ang));top=physical(x,y,z);p=top+V(0,0,10);q=top-V(0,0,30);h=hit(p,q,True,False,complex)
                    if h and abs(h[5].z-top.z)<1.:n+=1;err.append(abs(h[5].z-top.z))
            signs.append({'mirror':mirror,'hits':n,'max_error_cm':max(err,default=None)})
        stairs.append({'complex':complex,'mirrors':signs});
        if max(x['hits'] for x in signs)!=324:issues.append('gate stairs 324 scaled source datums failed: '+str(complex))
    lanes=[]
    for y in (-2.,0.,2.):
        p=physical(-15,y,0)+V(0,0,100);q=physical(15,y,0)+V(0,0,100)
        for only in (True,False):
            h=hit(p,q,only,True,False);lanes.append({'offset':y,'isolated':only,'clear':not bool(h),'blocking_component':compname(h)})
            if h:issues.append('portal capsule blocked '+str((y,only,compname(h))))
    deck=[]
    for d in list(range(1500,3301,200))+list(range(7100,8901,200)):
        p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+V(0,0,1640);h=hit(p+V(0,0,250),p-V(0,0,250),True,False,False);e=abs(h[5].z-p.z) if h else None;deck.append({'station_cm':d,'height_error_cm':e,'component':compname(h)})
        if e is None or e>1.:issues.append('deck datum failed '+str(d))
    # Detailed gate geometry exact projection against civic hall/undercroft and
    # service return reserves; conservative overlap is a blocker for placement,
    # not proof solid triangles physically intersect.
    reserves={'CivicWholeEnvelope':[[42.85,14.55,-11.],[67.115,42.2,18.36]],'ServiceReturn':[[43.4,42.2,-1.],[45.2,48.,1.4]],'ServiceTie':[ [42.85,46.75,-1.],[43.4,48.,1.4]]}
    projection={key:[{'component':r['component'],'mesh':r['mesh'],'instance':i,'bounds':b} for r in comps for i,b in enumerate(r['bounds']) if overlaps(b,res)] for key,res in reserves.items()}
    if any(projection.values()):issues.append('conservative gate/wall projection overlaps civic reserve; exact triangle/sweep required before civic or gate save')
    result.update(stair_samples=stairs,portal_capsules=lanes,deck_samples=deck,projection_overlaps=projection,issues=issues);return result

def close():
    global handle
    if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
    u.EditorPythonScripting.set_keep_python_script_alive(False)
def cleanup():
    if wall:assert sub.destroy_actor(wall)
    assert H(FILE)==old and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels

def tick(dt):
    global phase,when,busy,initial
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        if phase==0:initial=state(False);assert prop(wall,'WallHeightCm',1800.)==1800.;phase=1;when=time.monotonic();return
        states.append(state(True))
        if phase==1:assert prop(wall,'WallHeightCm',1800.)==1800.;phase=2;when=time.monotonic();return
        stable=states[0]['stations_cm']==states[1]['stations_cm'] and states[0]['roof_report']==states[1]['roof_report'] and states[0]['components']==states[1]['components']
        cleanup();close();OUT.write_text(json.dumps({'map':MAP,'map_sha256':old,'survey_sha256':H(SUR),'initial':initial,'normal_rebuilds':states,'stable_exact_generated_components':stable,'status':'PASS' if stable and all(not r['issues'] for r in states) else 'DIAGNOSTIC_BLOCKER','saved':False},indent=2),encoding='utf-8');print('HOE C1 GATE18 FIXTURE COMPLETE',stable,[r['issues'] for r in states])
    except Exception:
        try:cleanup()
        finally:close()
        if not OUT.exists():OUT.write_text(json.dumps({'status':'FAIL','traceback':traceback.format_exc(),'saved':False,'initial':initial,'states':states},indent=2),encoding='utf-8')
        print('HOE C1 GATE18 FAIL NO SAVE',traceback.format_exc())
    finally:busy=False
u.EditorPythonScripting.set_keep_python_script_alive(True);handle=u.register_slate_post_tick_callback(tick)
