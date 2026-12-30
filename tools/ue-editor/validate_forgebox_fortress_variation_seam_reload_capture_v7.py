"""Independent readback and fresh spawn proof. No save; exact seam QA only."""
import unreal as u, os, re, time, json, traceback, math
from pathlib import Path
from collections import Counter
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1'
BASE='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall';VAR=BASE+'/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';TEST='/Game/HOE/Maps/Forgebox_FortressVariationSeamQA'
OUT=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationSeamQA_ReloadProof.json');assert not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
variant=u.load_asset(VAR);gate=u.load_asset(BASE+'/StairStoneSeamCandidate/Meshes/SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate');assert variant and gate
A=u.HOEForgeboxFortressGateSeamAuthoring;R=u.HOEForgeboxFortressRoofPrune;V=u.Vector

def checked(r):assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r;return r
print('HOE SEAM RELOAD REFS',checked(A.inspect_gate_seam_variant(variant,gate,True)))
a,=[a for a in sub.get_all_level_actors() if a.get_actor_label()=='VariationQA_DetailedWall'];assert VAR in a.get_class().get_path_name()

def component(a,n):
    c,=[x for x in a.get_components_by_class(u.InstancedStaticMeshComponent) if x.get_name()==n];return c

def prop(a,n,v=None):
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:a.set_editor_property(key,v,notify_mode=u.PropertyAccessChangeNotifyMode.ALWAYS)
            return a.get_editor_property(key)
        except Exception as e:last=e
    raise last

def spline(a):ss=a.get_components_by_class(u.SplineComponent);assert len(ss)==1;return ss[0]
def signature(a):
    # Relative transforms so the fresh, geographically separate test stays collision independent.
    loc=a.get_actor_location();out=Counter()
    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
        m=c.get_editor_property('static_mesh')
        if m is None:continue
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True);p=t.translation-loc
            out[(c.get_name(),m.get_path_name(),*(round(float(x),3) for x in (p.x,p.y,p.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w,t.scale3d.x,t.scale3d.y,t.scale3d.z)))]+=1
    return out

def prove(a):
    assert component(a,'ModularTreads').get_instance_count()==2132 and component(a,'ModularObservationRoofs').get_instance_count()==8
    report=checked(R.prune_verified_roof_treads(a,False));assert '0 redundant tread candidates' in str(report),report
    return str(report)

fresh=None;handle=None;phase=0;when=time.monotonic();busy=False;data={};baseline=None;views=[]
u.EditorPythonScripting.set_keep_python_script_alive(True)
def close():
    global handle,fresh
    if fresh:
        sub.destroy_actor(fresh);fresh=None
    if handle is not None:h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
    u.EditorPythonScripting.set_keep_python_script_alive(False)
def tick(dt):
    global fresh,phase,when,busy,baseline
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        if phase==0:
            data['saved_reload']=prove(a);baseline=signature(a)
            loc=a.get_actor_location()+V(0,60000,0);fresh=sub.spawn_actor_from_class(a.get_class(),loc);assert fresh;fresh.set_actor_location(loc,False,True);fresh.set_actor_label('VariationSeamQA_TransientFreshSpawn')
            for n in ('WallHeightCm','ModularTowers','CurvedWallSections','ClosedLoop','GateEnabled','GateDistanceCm','FixedGateModule','AdditionalGatePointIndices','TowerSpacingCm'):
                v=prop(a,n);prop(fresh,n,v)
            s=spline(fresh);original=spline(a);points=[original.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL) for i in range(original.get_number_of_spline_points())]
            s.set_spline_points(points,u.SplineCoordinateSpace.LOCAL,False)
            for i in range(len(points)):s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
            s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert prop(fresh,'WallHeightCm',2500.)==2500.;phase=1;when=time.monotonic()
        elif phase==1:
            data['fresh_spawn']=prove(fresh);actual=signature(fresh);assert baseline==actual,('fresh relative transform multiset difference',sum((baseline-actual).values()),sum((actual-baseline).values()))
            assert abs(spline(fresh).get_spline_length()-spline(a).get_spline_length())<.05
            data['instance_signature_count']=sum(baseline.values());data['treads']=2132;data['roof_count']=8;assert sub.destroy_actor(fresh);fresh=None;OUT.write_text(json.dumps(data,indent=2));print('HOE SEAM SAVED RELOAD AND FRESH SPAWN PASS',data,'transient actor removed; no saves')
            # Capture only the actual corrected candidate, no visibility changes.
            roof=component(a,'ModularObservationRoofs');rt=roof.get_instance_transform(0,True);ang=math.radians(-16.);q=rt.transform_location(V(535*math.cos(ang),535*math.sin(ang),0));d=q-rt.translation;d.z=0;d=d/max(d.length(),.001);right=V(-d.y,d.x,0)
            gates=[c for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_editor_property('static_mesh') and 'GatehouseFinalLanding_StairStoneSeamCandidate' in c.get_editor_property('static_mesh').get_name()];assert len(gates)==1
            c=gates[0];gt=c.get_instance_transform(0,True) if isinstance(c,u.InstancedStaticMeshComponent) else c.get_world_transform()
            gp=lambda x,y,z:gt.transform_location(V(x/3.,y/(3500/1880),z/(2500/1200)))
            views.extend([('RoofExit_Fixed',rt.translation+V(0,0,145)+right*120,q+right*70+V(0,0,12)),('GateSeam_Fixed',gp(0,-1640,2530),gp(-350,-1870,2450))]);sub.set_selected_level_actors([]);phase=2;when=time.monotonic()
        elif phase==2:
            label,pos,aim=views[0];u.EditorLevelLibrary.set_level_viewport_camera_info(pos,u.MathLibrary.find_look_at_rotation(pos,aim));phase=3;when=time.monotonic()
        elif phase==3:
            label,pos,aim=views.pop(0);print('HOE SEAM ACTUAL FIXED SHOT',label);u.SystemLibrary.execute_console_command(w,'HighResShot 1');phase=4;when=time.monotonic()
        elif phase==4:
            if views:phase=2;when=time.monotonic()
            else:print('HOE SEAM FIXED CAPTURE COMPLETE 2 no save');close()
    except Exception:print('HOE SEAM SAVED RELOAD FAIL NO SAVE',traceback.format_exc());close()
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)