"""Independent saved-level readback of one C1 18m verified wall segment.
Read-only except roof preview briefly disables/restores tread collision internally.
Do not launch until root coordinates, never save or regenerate.
"""
import unreal as u, os, math, time, json, traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_WALL_PLACEMENT_AUTHORIZED')=='1'
TEST='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ.get('HOE_CHERNOKORYE_WALL_PLACEMENT_MAP')==TEST
OUT=Path(os.environ['HOE_CHERNOKORYE_WALL_PLACEMENT_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==TEST and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
C=(-2314473.0435799686,-905127.9978263649,11962.567521171895,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));wpos=lambda x,y:V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]);start,end=wpos(-99.,-63.),wpos(-36.,-78.);L=(end-start).length();direction=(end-start)/L;side=V(-direction.y,direction.x,0)
TAG='C1_Rebuild_Verified_WallSegment01_20261229';actors=sub.get_all_level_actors();a,=[a for a in actors if TAG in [str(tag) for tag in G(a,'tags')]];assert a.get_actor_label()=='C1_Rebuild_WallSegment_01_18m' and 'StairStoneSeamCandidate_C' in a.get_class().get_path_name()
assert abs(float(G(a,'WallHeightCm'))-1800.)<.01 and not G(a,'GateEnabled');s,=a.get_components_by_class(u.SplineComponent);assert abs(s.get_spline_length()-L)<.1 and (s.get_location_at_spline_point(0,u.SplineCoordinateSpace.WORLD)-start).length()<.1 and (s.get_location_at_spline_point(1,u.SplineCoordinateSpace.WORLD)-end).length()<.1

def hit(p,q,ignore,capsule=False):
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;return t if t and t[0] else None

def finish():
    roof=str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(a,False));assert '9 samples' in roof and '0 redundant tread candidates' in roof
    r,t=([c for c in a.get_components_by_class(u.InstancedStaticMeshComponent) if c.get_name()==n] for n in ('ModularObservationRoofs','ModularTreads'));assert len(r)==len(t)==1 and r[0].get_instance_count()==1 and t[0].get_instance_count()==129
    ignore=[v for v in actors if v!=a];stations=list(range(1000,int(L)-1000,200))+[L-1000.];fe=[];ce=[];n=0;world_clear=0
    def at(d,y,z):return s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+side*y+V(0,0,1640.+z)
    for off in (-200.,0.,200.):
        for d in stations:
            h=hit(at(d,off,250.),at(d,off,-250.),ignore);assert h;fe.append(abs(h[5].z-at(d,off,0.).z));c=hit(at(d,off,135.),at(d,off,70.),ignore,True);assert c and not c[1] and c[6].z>.9;ce.append(abs(c[4].z-at(d,off,90.).z))
        for x,y in zip(stations,stations[1:]):
            for z in (95.,100.):assert hit(at(x,off,z),at(y,off,z),ignore,True) is None
            assert hit(at(x,off,100.),at(y,off,100.),[],True) is None;n+=1;world_clear+=1
    assert len(fe)==len(ce)==72 and max(fe)<.1 and max(ce)<1. and n==world_clear==69 and hit(at(stations[0],0.,100.),at(stations[-1],0.,100.),ignore,True) is None
    assert len(sub.get_all_level_actors())==len(actors)
    data={'map':TEST,'actor':a.get_actor_label(),'height_cm':1800,'length_cm':L,'roof':roof,'roof_count':1,'treads':129,'capsule_floor_count':72,'capsule_floor_max_error_cm':max(ce),'deck_count':72,'deck_max_error_cm':max(fe),'isolated_sweep_pairs':n,'full_scene_sweeps':world_clear,'saved_readback':True,'no_save':True};OUT.write_text(json.dumps(data,indent=2));print('HOE C1 WALL SEG01 SAVED RELOAD PASS',data)

u.EditorPythonScripting.set_keep_python_script_alive(True);when=time.monotonic();handle=None
def tick(dt):
    global handle
    if handle is None or time.monotonic()-when<3.:return
    h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
    try:finish()
    except Exception:print('HOE C1 WALL SEG01 RELOAD FAIL NO SAVE',traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)