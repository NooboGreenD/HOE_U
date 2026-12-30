"""Opt-in single measured C1 rebuild wall segment, NOT production. Explicit root
placement approval and separate save approval required. No gate/terrain/old BP
or old actor mutation. Default authoring preview is removed, no save.
"""
import unreal as u, os, math, time, json, traceback, hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_WALL_PLACEMENT_AUTHORIZED')=='1'
expected='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ.get('HOE_CHERNOKORYE_WALL_PLACEMENT_MAP')==expected
save=os.environ.get('HOE_CHERNOKORYE_WALL_PLACEMENT_SAVE_AUTHORIZED')=='1';OUT=Path(os.environ['HOE_CHERNOKORYE_WALL_PLACEMENT_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
S=Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229\wall_live_survey_v2.json');D=Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229\wall_height_diagnostic.json');source=json.loads(S.read_text());diagnostic=json.loads(D.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert source['map']=='/Game/HOE/Maps/Province_West' and source['missing_terrain_samples']==0 and diagnostic['map']==expected and diagnostic['survey_sha256']==sha(S)
verified=[r for r in diagnostic['heights'] if r['height_cm']==1800. and r['stage']=='stable_rebuild_2'];assert len(verified)==1
v=verified[0];assert v['deck_hits']==v['deck_samples']==72 and v['deck_max_error_cm']<.1 and v['capsule_floor_support_pass'] and v['clear_all_100cm_sweeps'] and v['clear_100cm_sweep_count']==v['total_100cm_sweep_count']==69 and '0 redundant tread candidates' in v['roof_report']
seg=[r for r in source['route_cross_sections'] if r['segment']==1];probes=[p for r in seg for p in r['cross']];assert len(probes)==65 and all(p['terrain'] and p['top'] and p['top']['actor'].startswith('Landscape') for p in probes)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==expected and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);C=source['historical_frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(p):
    x=(p.x-C[0])/100;y=(p.y-C[1])/100;return [x*co+y*si,y*co-x*si,(p.z-C[2])/100]
def hit(p,q,ignore,capsule=False):
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;return t if t and t[0] else None

def prop(a,n,v=None):
    import re
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:a.set_editor_property(key,v,notify_mode=u.PropertyAccessChangeNotifyMode.ALWAYS)
            return G(a,key)
        except Exception as e:last=e
    raise last

def spline(a):ss=a.get_components_by_class(u.SplineComponent);assert len(ss)==1;return ss[0]
A=(-99.,-63.);B=(-36.,-78.);start=world(*A);end=world(*B);L=(end-start).length();assert abs(L-diagnostic['length_cm'])<.01;direction=(end-start)/L;side=V(-direction.y,direction.x,0)
path='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';cls=u.load_class(None,path+'.'+path.rsplit('/',1)[1]+'_C');assert cls
LABEL='C1_Rebuild_WallSegment_01_18m';TAG='C1_Rebuild_Verified_WallSegment01_20261229'
actors=sub.get_all_level_actors();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land
for a in actors:
    n=a.get_actor_label();tags=[str(t) for t in G(a,'tags')]
    assert n!=LABEL and TAG not in tags,'Exact segment already exists; refuse duplicate'
    if n.startswith(('C1_Rebuild_WallHeightPilot','C1_Rebuild_WallSegment_')) or path in a.get_class().get_path_name():
        p=a.get_actor_location();d=p-start;t=max(0.,min(L,d.x*direction.x+d.y*direction.y));q=start+direction*t
        assert math.hypot(p.x-q.x,p.y-q.y)>2500.,('Existing preview or segment closer than 25m',n,local(p))
olds=[a for a in actors if a.get_actor_label()=='W04_Demesne_fortifications'];flags={a:bool(a.is_temporarily_hidden_in_editor()) for a in olds};need_hide=[a for a in olds if not flags[a] and not a.is_hidden_ed()]
# In saved placement mode root must already have resolved old merged wall visual
# overlap in this isolated candidate. Temporary viewport hiding is not persistence.
if save:
    assert not olds or all(a.is_hidden_ed() and not flags[a] and bool(G(a,'hidden')) for a in olds),'Save refused: legacy merged wall still visible or only temporarily hidden in this candidate. Establish independent authorized candidate-only visibility first.'
else:assert not need_hide or os.environ.get('HOE_CHERNOKORYE_WALL_PLACEMENT_TEMP_HIDE_OLD')=='1','Visible legacy wall: explicit candidate-only temporary hide required'
ignore=[a for a in actors if a not in land];terrain=[]
for p in probes:
    pos=world(p['x_m'],p['y_m']);r=hit(pos+V(0,0,35000),pos-V(0,0,45000),ignore);assert r,'candidate terrain absent';z=local(r[5])[2];assert abs(z-p['terrain']['local_m'][2])<.25;terrain.append(z)
print('HOE C1 WALL SEG01 TERRAIN EXACT',len(terrain),min(terrain),max(terrain))
wall=None

def restore_old():
    for a,f in flags.items():a.set_is_temporarily_hidden_in_editor(f);assert bool(a.is_temporarily_hidden_in_editor())==f
try:
    with u.ScopedEditorTransaction('HOE: Chernokorye isolated verified segment01 preview'):
        wall=sub.spawn_actor_from_class(cls,start);assert wall;wall.set_actor_location(start,False,True);wall.set_actor_rotation(u.MathLibrary.find_look_at_rotation(start,end),True);wall.set_actor_label(LABEL);wall.set_folder_path('C1_Rebuild/VerifiedWallSegments');wall.set_editor_property('tags',[TAG,'HOE_C1_Rebuild','FortressSegment01'])
        for n,val in [('ModularTowers',True),('CurvedWallSections',True),('ClosedLoop',False),('GateEnabled',False),('TowerSpacingCm',9000.)]:assert prop(wall,n,val)==val
        s=spline(wall);s.set_spline_points([V(),V(L,0,0)],u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(0,u.SplinePointType.LINEAR,False);s.set_spline_point_type(1,u.SplinePointType.LINEAR,False);s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
        assert prop(wall,'WallHeightCm',1800.)==1800. and abs(spline(wall).get_spline_length()-L)<.1
    for a in need_hide:a.set_is_temporarily_hidden_in_editor(True)
except Exception:
    restore_old()
    if wall:sub.destroy_actor(wall)
    raise

def validate():
    s=spline(wall);assert abs(s.get_spline_length()-L)<.1 and (s.get_location_at_spline_point(0,u.SplineCoordinateSpace.WORLD)-start).length()<.1 and (s.get_location_at_spline_point(1,u.SplineCoordinateSpace.WORLD)-end).length()<.1
    assert prop(wall,'WallHeightCm')==1800. and not prop(wall,'GateEnabled')
    roof=str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(wall,False));assert '9 samples' in roof and '0 redundant tread candidates' in roof,('Unverified roof; refuse save',roof)
    r,t=([c for c in wall.get_components_by_class(u.InstancedStaticMeshComponent) if c.get_name()==n] for n in ('ModularObservationRoofs','ModularTreads'));assert len(r)==len(t)==1 and r[0].get_instance_count()==1 and t[0].get_instance_count()==129
    ignore=[a for a in sub.get_all_level_actors() if a!=wall];stations=list(range(1000,int(L)-1000,200))+[L-1000.]
    def at(d,y,z):return s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+side*y+V(0,0,1640.+z)
    floor_errors=[];contact_errors=[];sweeps=0
    for off in (-200.,0.,200.):
        for d in stations:
            p=at(d,off,0.);h=hit(p+V(0,0,250),p-V(0,0,250),ignore);assert h;floor_errors.append(abs(h[5].z-p.z))
            c=hit(at(d,off,135.),at(d,off,70.),ignore,True);assert c and not c[1] and c[6].z>.9;contact_errors.append(abs(c[4].z-at(d,off,90.).z))
        for x,y in zip(stations,stations[1:]):
            for z in (95.,100.):assert hit(at(x,off,z),at(y,off,z),ignore,True) is None,(x,y,off,z,'Blocked isolated preview deck')
            sweeps+=1
    assert len(floor_errors)==len(contact_errors)==72 and max(floor_errors)<.1 and max(contact_errors)<1. and sweeps==69
    assert hit(at(stations[0],0.,100.),at(stations[-1],0.,100.),ignore,True) is None
    # Saved candidate must also pass in full scene, not just with other actors ignored.
    full=0
    if save:
        for off in (-200.,0.,200.):
            for x,y in zip(stations,stations[1:]):assert hit(at(x,off,100.),at(y,off,100.),[],True) is None,(x,y,off,'Blocked full scene');full+=1
    center,extent=wall.get_actor_bounds(False,True)
    result={'wall':LABEL,'height_cm':1800,'length_cm':L,'roof':roof,'roof_count':1,'treads':129,'floor_count':72,'floor_max_error_cm':max(floor_errors),'capsule_floor_count':72,'capsule_floor_max_error_cm':max(contact_errors),'short_sweep_pairs_at_95_and_100':sweeps,'full_scene_short_sweeps':full,'bounds_z_cm':[center.z-extent.z,center.z+extent.z]}
    print('HOE C1 WALL SEG01 VERIFIED',result);return result

phase=0;when=time.monotonic();handle=None;busy=False;states=[]
u.EditorPythonScripting.set_keep_python_script_alive(True)
def close():
    global handle
    h=handle;handle=None;u.unregister_slate_post_tick_callback(h);u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
    global phase,when,busy,handle
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        states.append(validate()) # refuse any redundant roof state; no manual patch
        if phase<2:assert prop(wall,'WallHeightCm',1800.)==1800.;phase+=1;when=time.monotonic();return
        restore_old();assert w.get_path_name().split('.',1)[0]==expected and not level.is_in_play_in_editor()
        close();report={'map':expected,'survey_sha256':sha(S),'diagnostic_sha256':sha(D),'segment_local_m':[A,B],'states':states,'saved':False}
        if save:
            assert level.save_current_level();report['saved']=True;print('HOE C1 WALL SEG01 SAVED candidate only, separate readback required')
        else:assert sub.destroy_actor(wall);print('HOE C1 WALL SEG01 temporary preview removed, no save')
        OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
    except Exception:
        restore_old();print('HOE C1 WALL SEG01 FAIL NO FURTHER SAVE',traceback.format_exc());sub.destroy_actor(wall)
        if handle is not None:close()
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)