"""Future explicit isolated C1 wall height pilot. NEVER run on Province_West,
Chernokorye_CityBuilding or accepted Forgebox maps. No map save, no terrain edit,
no replacement of old actor. One temporary preview in exact surveyed section.
Only root may run after new map/copy and explicit editor coordination.
"""
import unreal as u, os, math, time, json, traceback, hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_WALL_PILOT_AUTHORIZED')=='1'
expected=os.environ.get('HOE_CHERNOKORYE_WALL_PILOT_MAP','')
assert expected.startswith('/Game/HOE/Maps/Chernokorye') and ('Rebuild' in expected or 'Candidate' in expected) and expected not in ('/Game/HOE/Maps/Chernokorye','/Game/HOE/Maps/Chernokorye_CityBuilding')
OUT=Path(os.environ['HOE_CHERNOKORYE_WALL_PILOT_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
S=Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229\wall_live_survey_v2.json');source=json.loads(S.read_text());assert source['map']=='/Game/HOE/Maps/Province_West' and source['missing_terrain_samples']==0
seg=[r for r in source['route_cross_sections'] if r['segment']==1];probes=[p for r in seg for p in r['cross']];assert len(probes)==65 and all(p['terrain'] and p['top'] and p['top']['actor'].startswith('Landscape') for p in probes)
assert min(p['terrain']['local_m'][2] for p in probes)>-1.
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==expected and not level.is_in_play_in_editor()
V=u.Vector;R=u.Rotator;G=lambda a,p:a.get_editor_property(p)
C=source['historical_frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));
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
actors=sub.get_all_level_actors();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;assert not any(a.get_actor_label()=='C1_Rebuild_WallHeightPilot' for a in actors)
# Existing old mesh may visually overlap this centerline even when top traces hit terrain.
# User/root must first choose isolated copy and voluntarily hide the old wall there.
olds=[a for a in actors if a.get_actor_label()=='W04_Demesne_fortifications']
old_flags={a:bool(a.is_temporarily_hidden_in_editor()) for a in olds}
need_hide=[a for a in olds if not old_flags[a] and not a.is_hidden_ed()]
assert not need_hide or os.environ.get('HOE_CHERNOKORYE_WALL_PILOT_TEMP_HIDE_OLD')=='1','Visible legacy wall: explicit temporary hide on separate candidate required'
def restore_old():
    for a,flag in old_flags.items():
        a.set_is_temporarily_hidden_in_editor(flag)
        assert bool(a.is_temporarily_hidden_in_editor())==flag,'Legacy viewport visibility restoration failed'
ignore=[a for a in actors if a not in land];terrain=[]
for p in probes:
    v=world(p['x_m'],p['y_m']);h=hit(v+V(0,0,35000),v-V(0,0,45000),ignore);assert h,'Candidate landscape missing at surveyed point';z=local(h[5])[2];err=abs(z-p['terrain']['local_m'][2]);assert err<.25,('Candidate terrain differs from actual survey by >=0.25m',p['x_m'],p['y_m'],err);terrain.append(z)
print('HOE C1 WALL PILOT TERRAIN MATCH',len(terrain),min(terrain),max(terrain))
A=(-99.,-63.);B=(-36.,-78.);start=world(*A);end=world(*B);L=(end-start).length();assert 6475<L<6477
path='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';cls=u.load_class(None,path+'.'+path.rsplit('/',1)[1]+'_C');assert cls
wall=sub.spawn_actor_from_class(cls,start);assert wall;wall.set_actor_location(start,False,True);wall.set_actor_rotation(u.MathLibrary.find_look_at_rotation(start,end),True);wall.set_actor_label('C1_Rebuild_WallHeightPilot');wall.set_folder_path('C1_Rebuild_HeightPilot');wall.set_editor_property('tags',['C1_Rebuild_WallHeightPilot_20261229','HOE_FortressHeightQA'])
for n,v in [('ModularTowers',True),('CurvedWallSections',True),('ClosedLoop',False),('GateEnabled',False),('TowerSpacingCm',9000.)]:assert prop(wall,n,v)==v
s=spline(wall);s.set_spline_points([V(),V(L,0,0)],u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(0,u.SplinePointType.LINEAR,False);s.set_spline_point_type(1,u.SplinePointType.LINEAR,False);s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
HEIGHTS=[2500.,1800.,1400.];reports=[];idx=0;repeat=0;phase=0;when=time.monotonic();handle=None;busy=False

def apply(h):assert prop(wall,'WallHeightCm',h)==h;assert abs(spline(wall).get_spline_length()-L)<.1

def hit_info(h):
    if h is None:return {'blocked':False}
    comp=h[10];owner=comp.get_owner() if comp and hasattr(comp,'get_owner') else None
    mesh=G(comp,'static_mesh') if comp and isinstance(comp,u.StaticMeshComponent) else None
    vv=lambda v:[float(v.x),float(v.y),float(v.z)]
    return {'blocked':True,'initial_overlap':bool(h[1]),'time':float(h[2]),'distance_cm':float(h[3]),'location_local_m':local(h[4]),'impact_local_m':local(h[5]),'normal':vv(h[6]),'impact_normal':vv(h[7]),'actor':owner.get_actor_label() if owner else None,'component':comp.get_name() if comp else None,'mesh':mesh.get_path_name() if mesh else None,'item':int(h[13])}

def overview(h):
    roof_report=u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(wall,False)
    roofs=[c for c in wall.get_components_by_class(u.InstancedStaticMeshComponent) if c.get_name()=='ModularObservationRoofs'];treads=[c for c in wall.get_components_by_class(u.InstancedStaticMeshComponent) if c.get_name()=='ModularTreads']
    assert len(roofs)==len(treads)==1
    ro,tr=roofs[0],treads[0];rows=[];ts=[tr.get_instance_transform(i,True) for i in range(tr.get_instance_count())]
    for i in range(ro.get_instance_count()):
        x=ro.get_instance_transform(i,True);ids=[j for j,t in enumerate(ts) if (t.translation-x.translation).length()<.05]
        rows.append({'roof_local_m':local(x.translation),'coincident_tread_indices':ids})
    return {'height_cm':h,'roof_report':str(roof_report),'roof_count':ro.get_instance_count(),'tread_count':tr.get_instance_count(),'roof_instances':rows,'resolved_tower_stations_cm':list(prop(wall,'ResolvedTowerStationsCm'))}

def measure(h,stage):
    ignore=[a for a in sub.get_all_level_actors() if a!=wall];s=spline(wall);samples=[];direction=(end-start)/L;side=V(-direction.y,direction.x,0)
    stations=list(range(1000,int(L)-1000,200));stations.append(L-1000.)
    def at(d,off,above):return s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+side*off+V(0,0,h-160.+above)
    for i in stations:
        for off in (-200.,0.,200.):
            v=at(i,off,0.);r=hit(v+V(0,0,300),v-V(0,0,300),ignore);samples.append({'station_cm':i,'offset_cm':off,'floor_cm':r[5].z-(v.z-(h-160.)) if r else None,'expected_cm':h-160.,'hit':hit_info(r)})
    valid=[r for r in samples if r['floor_cm'] is not None];errs=[abs(r['floor_cm']-r['expected_cm']) for r in valid]
    full={}
    for z in (90.,90.1,95.,100.,105.,110.):
        x,y=at(stations[0],0.,z),at(stations[-1],0.,z);full[str(z)]=hit_info(hit(x,y,ignore,True))
    result=overview(h);result.update({'stage':stage,'deck_samples':len(samples),'deck_hits':len(valid),'deck_max_error_cm':max(errs) if errs else None,'center_full_sweeps':full,'floor_samples':samples})
    if stage=='stable_rebuild_2':
        contacts=[];sweeps=[]
        for off in (-200.,0.,200.):
            for i in stations:
                x,y=at(i,off,135.),at(i,off,70.);r=hit(x,y,ignore,True);row=hit_info(r);row.update({'station_cm':i,'offset_cm':off,'center_z_error_cm':abs(r[4].z-at(i,off,90.).z) if r else None});contacts.append(row)
            for x,y in zip(stations,stations[1:]):
                for z in (95.,100.):
                    row=hit_info(hit(at(x,off,z),at(y,off,z),ignore,True));row.update({'from_cm':x,'to_cm':y,'offset_cm':off,'above_deck_cm':z});sweeps.append(row)
        floor_pass=all(r['blocked'] and not r['initial_overlap'] and r['normal'][2]>.9 and r['center_z_error_cm']<1. for r in contacts)
        clear=[r for r in sweeps if r['above_deck_cm']==100.];result.update({'capsule_floor_contacts':contacts,'short_sweeps':sweeps,'capsule_floor_support_pass':floor_pass,'clear_all_100cm_sweeps':all(not r['blocked'] for r in clear),'clear_100cm_sweep_count':sum(not r['blocked'] for r in clear),'total_100cm_sweep_count':len(clear)})
    center,extent=wall.get_actor_bounds(False,True);result['bounds_z_cm']=[center.z-extent.z,center.z+extent.z]
    print('HOE C1 WALL DIAGNOSTIC',h,stage,'roof',result['roof_report'],'tower stations',result['resolved_tower_stations_cm'],'full',full,'stable support/sweeps',result.get('capsule_floor_support_pass'),result.get('clear_100cm_sweep_count'),result.get('total_100cm_sweep_count'))
    return result
def finish():
    global handle
    h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
    assert OUT.exists() is False;OUT.write_text(json.dumps({'map':expected,'survey_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'segment_local_m':[A,B],'length_cm':L,'terrain_range_m':[min(terrain),max(terrain)],'heights':reports,'scope':'diagnostic; straight, no gate; 3 construction states per height, floor contact and 0.1/5/10/15/20cm separation; candidate-only temporary preview; no saved map or terrain changes'},indent=2))
    # Preserve optional unsaved preview only if root explicitly controls interactive editor.
    restore_old()
    if os.environ.get('HOE_CHERNOKORYE_WALL_PILOT_KEEP_UNSAVED')=='1' and not need_hide:
        apply(1800.);print('HOE C1 WALL PILOT UNSAVED 18m PREVIEW; inspect only, no save')
    else:assert sub.destroy_actor(wall);print('HOE C1 WALL PILOT removed, no save')
    u.EditorPythonScripting.set_keep_python_script_alive(False)

try:
    apply(HEIGHTS[0])
    for a in need_hide:a.set_is_temporarily_hidden_in_editor(True)
    assert all(a.is_temporarily_hidden_in_editor() for a in need_hide)
    u.EditorPythonScripting.set_keep_python_script_alive(True)
except Exception:
    restore_old();sub.destroy_actor(wall);raise

def tick(dt):
    global idx,repeat,phase,when,handle,busy
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        if phase==0:
            reports.append(measure(HEIGHTS[idx],('first_build','normal_rebuild_1','stable_rebuild_2')[repeat]));phase=1;when=time.monotonic()
            if repeat==2 and os.environ.get('HOE_CHERNOKORYE_WALL_PILOT_CAPTURE')=='1':
                u.EditorLevelLibrary.set_level_viewport_camera_info(world(-65,-116,30),u.MathLibrary.find_look_at_rotation(world(-65,-116,30),world(-65,-71,9)));phase=2
        elif phase==2:
            print('HOE C1 WALL PILOT ACTUAL SHOT',HEIGHTS[idx]);u.SystemLibrary.execute_console_command(w,'HighResShot 1');phase=1;when=time.monotonic()
        else:
            repeat+=1
            if repeat==3:repeat=0;idx+=1
            if idx==len(HEIGHTS):finish()
            else:apply(HEIGHTS[idx]);phase=0;when=time.monotonic()
    except Exception:
        print('HOE C1 WALL PILOT FAIL NO SAVE',traceback.format_exc());restore_old();sub.destroy_actor(wall)
        if handle is not None:h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
        u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)