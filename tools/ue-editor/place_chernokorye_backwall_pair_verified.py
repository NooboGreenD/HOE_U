"""Opt-in two independent terrain-clear C1 rear wall runs. Root slot only.
ASSEMBLE default no-save preview; SAVE requires separate approval; READBACK
repeats actual collision/roof/transform and compares exact source snapshots.
No gate, no StreetSpline_Test2 edits, no primary map or BP changes.
"""
import unreal as u,os,json,math,time,hashlib,traceback,re
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap');H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert os.environ.get('HOE_C1_BACKWALL_PAIR_AUTHORIZED')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ['HOE_C1_BACKWALL_PAIR_MAP']==MAP
mode=os.environ['HOE_C1_BACKWALL_PAIR_MODE'];assert mode in ('PREVIEW','SAVE','READBACK')
if mode=='SAVE':assert os.environ.get('HOE_C1_BACKWALL_PAIR_SAVE_AUTHORIZED')=='1'
old=H(FILE);assert old==os.environ['HOE_C1_BACKWALL_PAIR_EXPECTED_SHA256'].lower()
SUR=D/'Upper-survey-20261230_034003.json';assert H(SUR)=='450f62502ed53387c56ce579a3ae486a6fc5191d7ebE3c37a8b61a835e6ee5ed'.lower()
J=json.loads(SUR.read_text());assert J['map']==MAP;OUT=Path(os.environ['HOE_C1_BACKWALL_PAIR_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);C=J['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));P='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';cls=u.load_class(None,P+'.'+P.rsplit('/',1)[1]+'_C');assert cls
RUNS=[('BackWest','C1_Rebuild_WallSegment_02_BackWest_18m',(-119.,33.),(-119.,-36.)),('NorthwestFlank','C1_Rebuild_WallSegment_03_Northwest_18m',(-53.,76.),(-97.,61.))]
tag='C1_Rebuild_BackwallPair_20261230';names={r[1] for r in RUNS};walls={};labels=[];initial=[];states=[];handle=None;busy=False;phase=0

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def norm(v):return re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v))
def prop(a,n,v=None):
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:a.set_editor_property(key,v,notify_mode=u.PropertyAccessChangeNotifyMode.ALWAYS)
            return G(a,key)
        except Exception as e:last=e
    raise last

def spline(a):ss=a.get_components_by_class(u.SplineComponent);assert len(ss)==1;return ss[0]
def snap(a):
    rows=[]
    for c in a.get_components_by_class(u.SceneComponent):
        r=[c.get_name(),c.get_class().get_path_name(),norm(c.get_world_transform())]
        if isinstance(c,u.StaticMeshComponent):
            m=G(c,'static_mesh');r += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())],str(c.get_collision_enabled()),str(c.get_collision_profile_name())]
            if isinstance(c,u.InstancedStaticMeshComponent):r += [c.get_instance_count(),[norm(c.get_instance_transform(i,False)) for i in range(c.get_instance_count())]]
            if isinstance(c,u.SplineMeshComponent):r += [norm(c.get_start_position()),norm(c.get_end_position()),norm(c.get_start_tangent()),norm(c.get_end_tangent()),norm(c.get_start_scale()),norm(c.get_end_scale())]
        if isinstance(c,u.LightComponent):
            p={}
            for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
                try:p[k]=norm(G(c,k))
                except Exception:pass
            r.append(p)
        rows.append(r)
    return [a.get_actor_label(),a.get_class().get_path_name(),norm(a.get_actor_transform()),sorted(rows,key=lambda x:x[0]),norm(G(a,'tags'))]
def snapshot(exclude):return {a.get_name():snap(a) for a in sub.get_all_level_actors() if a.get_actor_label() not in exclude}
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
def generated_digest(a):
    # Normal construction may recreate transient NODE component names. Compare
    # exact generated class, transform, spline geometry, mesh and collision, not
    # editor-generated component identity. Prior actors still exact full snapshot.
    s=snap(a);s[3]=sorted([r[1:] for r in s[3]],key=lambda r:json.dumps(r,sort_keys=True));return digest(s)
def trace(p,q,ignore,capsule=False,complex=False):
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ignore,u.DrawDebugTrace.NONE,True);r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;return t if t and t[0] else None

def ground(p,ignore):
    h=trace(p+V(0,0,35000),p-V(0,0,45000),ignore);assert h;return local(h[5])[2],h[10].get_owner().get_actor_label()

def close():
    global handle
    if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
    u.EditorPythonScripting.set_keep_python_script_alive(False)
def cleanup():
    for a in list(walls.values()):assert sub.destroy_actor(a)
    assert snapshot(names)==baseline and H(FILE)==old

actors=sub.get_all_level_actors();labels=[a.get_actor_label() for a in actors];assert len(labels)==int(os.environ['HOE_C1_BACKWALL_PAIR_EXPECTED_ACTORS']);assert labels.count('C1_Rebuild_WallSegment_01_18m')==1 and labels.count('StreetSpline_Test2')==1
baseline=snapshot(names);land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;pre=[]
# Repeat actual current terrain+top every surveyed point (even if other city
# work has changed map). Do not use prior terrain-only as permission to place.
for key,label,A,B in RUNS:
    r=next(r for r in J['rows'] if r['name']==key);assert r['control_points']==[list(A),list(B)] and r['full_tower_reserve']['missing_terrain']==0 and all(k.startswith('Landscape') for k in r['full_tower_reserve']['top_counts'])
    ig=[a for a in actors if a not in land];ig_top=[a for a in actors if mode=='READBACK' and a.get_actor_label() in names];errors=[]
    for q in r['points']:
        p=world(q['x'],q['y']);z,who=ground(p,ig);zz,top=ground(p,ig_top);assert who.startswith('Landscape') and top.startswith('Landscape') and abs(z-q['terrain']['z'])<.25 and abs(zz-z)<.02,(label,q,z,zz,who,top);errors.append(abs(z-q['terrain']['z']))
    pre.append({'label':label,'actual_current_probes':len(errors),'max_terrain_delta_m':max(errors)})
if mode=='READBACK':
    oldproof=Path(os.environ['HOE_C1_BACKWALL_PAIR_SAVED_REPORT']);assert oldproof.is_absolute() and oldproof.drive.upper()=='D:';proof=json.loads(oldproof.read_text());assert proof['status']=='SAVED' and proof['saved_map_sha256']==old and proof['baseline_sha256']==digest(baseline)
    for key,label,A,B in RUNS:
        q=[a for a in actors if a.get_actor_label()==label];assert len(q)==1;walls[label]=q[0]
else:
    assert not names.intersection(labels)
    try:
        for key,label,A,B in RUNS:
            s0=world(*A);s1=world(*B);L=(s1-s0).length();a=sub.spawn_actor_from_class(cls,s0);assert a;walls[label]=a;a.set_actor_location(s0,False,True);a.set_actor_rotation(u.MathLibrary.find_look_at_rotation(s0,s1),True);a.set_actor_label(label);a.set_folder_path('C1_Rebuild/VerifiedWallSegments');a.set_editor_property('tags',[tag,label])
            for n,v in [('ModularTowers',True),('CurvedWallSections',True),('ClosedLoop',False),('GateEnabled',False),('TowerSpacingCm',9000.)]:assert prop(a,n,v)==v
            s=spline(a);s.set_spline_points([V(),V(L,0,0)],u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(0,u.SplinePointType.LINEAR,False);s.set_spline_point_type(1,u.SplinePointType.LINEAR,False);s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER);assert prop(a,'WallHeightCm',1800.)==1800.
    except Exception:
        cleanup();raise

def validate(label,A,B):
    a=walls[label];s=spline(a);s0=world(*A);s1=world(*B);L=(s1-s0).length();d=(s1-s0)/L;side=V(-d.y,d.x,0)
    assert a.get_class().get_path_name()==cls.get_path_name() and not prop(a,'GateEnabled') and prop(a,'WallHeightCm')==1800. and abs(s.get_spline_length()-L)<.1 and (s.get_location_at_spline_point(0,u.SplineCoordinateSpace.WORLD)-s0).length()<.1 and (s.get_location_at_spline_point(1,u.SplineCoordinateSpace.WORLD)-s1).length()<.1
    ts=list(prop(a,'ResolvedTowerStationsCm'));assert len(ts)==1 and abs(ts[0])<.1,(label,ts)
    roof=str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(a,False));assert '9 samples' in roof and '0 redundant tread candidates' in roof,(label,roof)
    r,t=([c for c in a.get_components_by_class(u.InstancedStaticMeshComponent) if c.get_name()==n] for n in ('ModularObservationRoofs','ModularTreads'));assert len(r)==len(t)==1 and r[0].get_instance_count()==1 and t[0].get_instance_count()==129
    ignore=[v for v in sub.get_all_level_actors() if v!=a];igland=[v for v in sub.get_all_level_actors() if v not in land];stations=list(range(1000,int(L)-1000,200))+[L-1000.];fe=[];ce=[];sweeps=0;foot=[]
    def at(x,y,z):return s.get_location_at_distance_along_spline(x,u.SplineCoordinateSpace.WORLD)+side*y+V(0,0,1640+z)
    for off in (-200.,0.,200.):
        for x in stations:
            p=at(x,off,0);h=trace(p+V(0,0,250),p-V(0,0,250),ignore);assert h;fe.append(abs(h[5].z-p.z));c=trace(at(x,off,135),at(x,off,70),ignore,True);assert c and not c[1] and c[6].z>.9;ce.append(abs(c[4].z-at(x,off,90).z))
        for x,y in zip(stations,stations[1:]):
            for z in (95.,100.):assert trace(at(x,off,z),at(y,off,z),ignore,True) is None,(label,x,y,off,'isolated blocked')
            assert trace(at(x,off,100),at(y,off,100),[],True) is None,(label,x,y,off,'full scene blocked');sweeps+=1
    assert max(fe)<.1 and max(ce)<1.
    # Near-ground face exists at real side terrain +10cm. Refuse hanging
    # core rather than assuming entire actor lower bounds are its foundation.
    for x in range(1500,int(L)-1000,300):
        base=s.get_location_at_distance_along_spline(x,u.SplineCoordinateSpace.WORLD)
        for sign in (-1,1):
            edge=base+side*(sign*384);z,_=ground(edge,igland);p=base+side*(sign*550);q=base;p.z=q.z=C[2]+100*z+10.;h=trace(p,q,ignore);assert h,(label,'near-ground side face missing',x,sign,z);foot.append({'station_cm':x,'side':sign,'ground_z_m':z,'face_hit_c1_m':[round(v,6) for v in local(h[5])],'mesh':G(h[10],'static_mesh').get_path_name() if isinstance(h[10],u.StaticMeshComponent) and G(h[10],'static_mesh') else h[10].get_class().get_path_name()})
    return {'label':label,'length_cm':L,'roof':roof,'tower_stations':ts,'treads':129,'deck_probes':len(fe),'max_deck_error_cm':max(fe),'max_capsule_contact_error_cm':max(ce),'full_scene_short_sweeps':sweeps,'near_ground_face_probes':foot,'generated_geometry_sha256':generated_digest(a)}
when=time.monotonic()
def tick(dt):
    global phase,when,busy
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        if mode!='READBACK' and phase==0:
            initial.extend([{'label':k,'roof':str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(a,False))} for k,a in walls.items()]);[prop(a,'WallHeightCm',1800.) for a in walls.values()];phase=1;when=time.monotonic();return
        st=[validate(label,A,B) for _,label,A,B in RUNS];states.append(st);assert snapshot(names)==baseline
        if mode!='READBACK' and phase==1:[prop(a,'WallHeightCm',1800.) for a in walls.values()];phase=2;when=time.monotonic();return
        if mode=='READBACK':
            assert st==proof['stable_states'][-1],('saved geometry/collision readback differs',st,proof['stable_states'][-1]);status='READBACK_PASS';saved=old
        else:
            assert states[0]==states[1],('normal rebuilds differ',states);status='PREVIEW_PASS';saved=None
            if mode=='SAVE':
                assert H(FILE)==old;close();assert level.save_current_level();saved=H(FILE);status='SAVED'
            else:cleanup()
        close();OUT.write_text(json.dumps({'status':status,'mode':mode,'survey_sha256':H(SUR),'previous_map_sha256':old,'saved_map_sha256':saved,'baseline_actor_count':len(baseline),'baseline_sha256':digest(baseline),'preflight':pre,'initial_roof_not_counted_as_pass':initial,'stable_states':states},indent=2),encoding='utf-8');print('HOE C1 BACKWALL PAIR',status,len(baseline),[r['deck_probes'] for r in st])
    except Exception:
        e=traceback.format_exc()
        try:
            if mode!='READBACK' and H(FILE)==old:cleanup()
        finally:close()
        if not OUT.exists():OUT.write_text(json.dumps({'status':'FAIL','traceback':e,'initial':initial,'states':states},indent=2),encoding='utf-8')
        print('HOE C1 BACKWALL PAIR FAIL',e)
    finally:busy=False
u.EditorPythonScripting.set_keep_python_script_alive(True);handle=u.register_slate_post_tick_callback(tick)
