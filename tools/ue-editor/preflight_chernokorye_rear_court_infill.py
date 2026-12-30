"""Read-only actual V4 rear courtyard infill preflight. No guard opening, mesh creation, actor placement or save."""
import unreal as u,json,math,os,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');DOC=R/'docs/w04';D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');railD=Path(r'D:/HOEForgeboxBuilds/W04RailSurveyStaging');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-rear-court-infill-v2.json';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';assert sha(P)=='97D3EE939D6383EF30C69B6117744959D9DFBAA3B1EB63F1FBE474E6DA8E25A0';plan=json.load(open(P));assert plan['status']=='REAR_COURT_INFILL_OFFLINE_PLAN_NO_PLACEMENT';assert sha(D/'lower_posad_stage2_candidate_survey.json')==plan['survey_sha256'] and sha(DOC/'chernokorye-rear-court-plan-v4.json')==plan['main_v4_plan_sha256'] and sha(D/'manual_rear_court_saved.json')==plan['saved_main_sha256'] and sha(R/'tools/art/w04/house_catalog_candidate/DenseRowKit/UE_import_validation.json')==plan['threshold_source_sha256'];audit=DOC/'chernokorye-stage4-rail-exclusion.json';assert sha(audit)==plan['rail_source_audit_sha256'];rail=json.load(open(audit));assert rail['status']=='OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_GUARD'
for name,h in rail['source_hashes'].items():p=next((x for x in(railD/name,DOC/name)if x.is_file()),None);assert p and sha(p)==h,name
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();V=u.Vector;G=lambda a,p:a.get_editor_property(p)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig};assert 'C1Pilot_Foundations'in by and 'C1RearCourt_WalkwayAndGuards'in by;F=by['C1Pilot_Foundations'];M=by['C1RearCourt_WalkwayAndGuards'];fm=F.get_component_by_class(u.StaticMeshComponent).static_mesh;mm=M.get_component_by_class(u.StaticMeshComponent).static_mesh;assert fm.get_name()=='SM_W04_ManualPilot_StreetscapeV2'and mm.get_name()=='SM_W04_ManualRearCourtV4_MainOnly'and mm.get_num_triangles(0)==4056;assert not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(mm),'enabled');land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land];assert not any(a.get_actor_label().startswith('C1RearInfill_')for a in orig)
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]),normal=str(h[6]))if h and h[9]else None
def ground(x,y):
 h=trace(x,y,ign);assert h and h[9]in land,('Landscape missing',x,y);return local(h[5])[2]
report=dict(status='INCOMPLETE',map=w.get_path_name(),main_mesh=mm.get_name(),main_triangles=mm.get_num_triangles(0),guard_opening_authorized=False,placement_authorized=False,threshold_scans={},guard_checks=[],terrain_checks=[],props=[],rail={},warnings=[]);failure=None
try:
 # Exact live threshold boundary scan. Old mesh is accepted and can have collision approximation; do not build into its outward footprint.
 for id,q in plan['thresholds'].items():
  x=q['door_center_x'];edge=q['outer_y'];z=q['nominal_top'];lanes=[]
  for off in(-.54,0.,.54):
   rows=[];hitYs=[]
   for i in range(25):
    y=edge-.24+i*.02;hs=trace(x+off,y,[a for a in orig if a!=F],z+.15,z-.15);hc=trace(x+off,y,[a for a in orig if a!=F],z+.15,z-.15,True);rows.append(dict(x=x+off,y=y,simple=info(hs),complex=info(hc)))
    if hs and hc and hs[9]==F and hc[9]==F:hitYs.append(y)
   h=trace(x+off,edge-.035,[a for a in orig if a!=F],z+.15,z-.15);hc=trace(x+off,edge-.035,[a for a in orig if a!=F],z+.15,z-.15,True);rec=dict(offset=off,outermost_confirmed_y=max(hitYs)if hitYs else None,nominal_outer_y=edge,actual_simple_inside=info(h),actual_complex_inside=info(hc),scans=rows);lanes.append(rec);report['threshold_scans'][id]=lanes
   assert hitYs and abs(max(hitYs)-edge)<=.045 and h and hc and abs(local(h[5])[2]-z)<=.05 and abs(local(hc[5])[2]-local(h[5])[2])<.025,('actual existing threshold boundary/top differs; rederive new seam before placement',id,rec)
  top=[r['actual_simple_inside']['xyz'][2]for r in lanes];report['threshold_scans'][id]={'lanes':lanes,'actual_inside_top_z':top,'nominal_z':z,'outer_edge_y':edge,'requested_rebuild_top_from_actual':True};assert max(top)-min(top)<=.045,('threshold across-entry top too uneven',id,top)
 # Main guard must remain closed now. Existing V4 component is not edited, just confirm intended blocking geometry.
 for id,x,z in [('F4',17.8,-4.016011106759317),('F5',25.,-5.010551803736911)]:
  r=u.SystemLibrary.line_trace_single(w,at(x,33.6,z+.5),at(x,32.85,z+.5),u.TraceTypeQuery.ECC_VISIBILITY,True,[a for a in orig if a!=M],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;rec=dict(door=id,guard_hit=info(raw),expected_closed=True);report['guard_checks'].append(rec);assert raw and raw[9]==M,('saved guard not in expected state',rec)
 def interp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
 for i,q in enumerate(plan['cells']):
  A,B=q['A'],q['B'];Z0,Z1=q['z0'],q['z1']
  for a in(.08,.25,.5,.75,.92):
   for b in(.08,.25,.5,.75,.92):
    x,y=interp(interp(A[0],A[1],b),interp(B[0],B[1],b),a);z=(1-a)*((1-b)*Z0[0]+b*Z0[1])+a*((1-b)*Z1[0]+b*Z1[1]);g=ground(x,y);full=trace(x,y,[]);h=trace(x,y,[],z+2.25,-180)if full and local(full[5])[2]>z+2.25 else full;rec=dict(cell=i,owner=q['owner'],kind=q['kind'],xy=[x,y],z=z,ground=g,fill=z-g,first=info(h));report['terrain_checks'].append(rec)
    pending_guard=q['owner']=='F4'and q['kind']=='shared_lower_landing'and 17.2<=x<=18.4 and 33.08-1e-6<=y<=33.2+1e-6 and h and h[9]==M and local(h[5])[2]>z+.08
    if pending_guard:rec['expected_closed_guard_obstruction_pending_same_transaction']=True
    assert -.015<=z-g<=1.1 and h and(h[9]in land or abs(local(h[5])[2]-g)<.05 or pending_guard),('actual courtyard support/interior blocked',rec)
 # Actual tree soil pocket no paving, no roof/clutter intruding into trunk and crown footprint; actual immutable mesh bounds.
 for q in plan['props']:
  asset=u.load_asset(q['asset']);assert asset;bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];rec=dict(kind=q['kind'],asset=q['asset'],bounds_cm=bounds,xy=q['xy']);report['props'].append(rec)
  if q['kind']=='tree':
   assert max(abs(bb.min.x),abs(bb.max.x),abs(bb.min.y),abs(bb.max.y))/100<=.70 and -80<=bb.min.z<=-35 and 300<=bb.max.z<=500;g=ground(*q['xy']);rec['soil_z']=g;assert abs(g-q['ground_z'])<=.06
   for i in range(16):
    a=i*math.tau/16;x,y=q['xy'][0]+.7*math.cos(a),q['xy'][1]+.7*math.sin(a);h=trace(x,y,[]);assert h and h[9]in land,('tree soil/crown reserve not clear',x,y,info(h))
  else:assert .3<=(bb.max.x-bb.min.x)/100<=.70 and 1.5<=(bb.max.y-bb.min.y)/100<=2.4 and -25<=bb.min.z<=10
 # Current actual rail AABB from bound geometry, not only offline frozen proof.
 physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical+['W04_Candidate_Train_Network']);bounds={}
 for n in physical:o,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;bounds[n]=[o.x-e.x,o.y-e.y,o.x+e.x,o.y+e.y]
 def bb(q):P=[at(x+dx,y+dy)for x,y in q for dx in(-.35,.35)for dy in(-.35,.35)];return [min(v.x for v in P),min(v.y for v in P),max(v.x for v in P),max(v.y for v in P)]
 def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
 boxes=[bb(q['A']+q['B'])for q in plan['cells']]+[bb([(plan['props'][0]['xy'][0]+dx,plan['props'][0]['xy'][1]+dy)for dx in(-.7,.7)for dy in(-.7,.7)])];m=min((gap(a,b),i,n)for i,a in enumerate(boxes)for n,b in bounds.items());assert m[0]>=15,m;report['rail']=dict(minimum_world_AABB_gap_m=m,actual_bounds=bounds,rail_source_hashes_exact=True)
 report['status']='ACTUAL_PREFLIGHT_PASS_GUARD_CLOSED_NO_PLACEMENT';report['warnings'].append('Actual thresholds measured only; revise last landings to live outer edge/Z, validated branch and side guard must coexist in one explicit transaction before opening only main ordinal18. F5 guard remains. No actor, asset or map changes.')
except Exception:failure=traceback.format_exc();report['status']='ACTUAL_PREFLIGHT_FAIL_NO_PLACEMENT';report['error']=failure
finally:
 assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names;report['no_save']=True;(D/'rear_court_infill_actual_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('REAR INFILL ACTUAL PREFLIGHT',report['status'])
if failure:raise RuntimeError(failure)
