"""Read-only East refinement: actual public Paver edge, NOT underlying shoulder. No placement/save."""
import unreal as u,json,math,os,hashlib,traceback,sys
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1' and os.environ.get('HOE_C1_NEXT_MASS_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-next-east-approach-v2.json';assert sha(P)==os.environ.get('HOE_C1_NEXT_EAST_V2_SHA','').upper();plan=load(P)
BASE=DOC/'chernokorye-lower-massing-next-reserves-v1.json';base=load(BASE);assert sha(BASE)==plan['baseline_plan_sha256']
assert sha(D/'next_east_massing_actual_preflight.json')==plan['actual_east_report_sha256']
assert sha(R/'tools/ue-editor/assemble_chernokorye_manual_posad_stage2a.py')==plan['fitted_stone_original_source_sha256']
assert sha(R/'tools/ue-editor/chernokorye_stage2a_road_curve.py')==plan['east_curve_sha256']
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);actor_subsystem=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(actor_subsystem.get_all_level_actors());orig_names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig}
maphash=sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')
# Exact D3E3 baseline by default. An explicitly hash-approved controlled rebaseline is required if courtyard save changes map.
if maphash==base['baseline_map_sha256']:
 assert len(orig_names)==297 and set(v[0]for v in load(D/'west_massing_saved_snapshot.json').values())<=set(by)
 rebaseline=None
else:
 rp=Path(os.environ['HOE_C1_NEXT_REBASELINE_REPORT']);assert sha(rp)==os.environ['HOE_C1_NEXT_REBASELINE_SHA'].upper()
 rebaseline=load(rp);assert rebaseline['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and rebaseline['old_map_sha256']==base['baseline_map_sha256'] and rebaseline['current_map_sha256']==maphash
 assert sha(Path(rebaseline['current_snapshot_path']))==rebaseline['current_snapshot_sha256'] and rebaseline['current_actor_count']==len(orig_names)
 assert set(v[0]for v in load(Path(rebaseline['current_snapshot_path'])).values())==set(by)
assert all(n in by for n in ('C1Stage2A_EastStreet','C1Stage2A_FittedStone','C1Stage2A_CurbStoneContinuous','C1RearCourt_WalkwayAndGuards'))
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land
road=by['C1Stage2A_EastStreet'];fitted=by['C1Stage2A_FittedStone'];curb=by['C1Stage2A_CurbStoneContinuous']
ign=[a for a in orig if a not in land];onlyp=[a for a in orig if a!=fitted];onlyr=[a for a in orig if a!=road]
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,cx=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,18000),p-V(0,0,18000),u.TraceTypeQuery.ECC_VISIBILITY,cx,ignore,u.DrawDebugTrace.NONE,True)
 hh=r[1]if isinstance(r,tuple)else r;return hh.to_tuple()if hh and hh.to_tuple()[0]else None
def info(h):return {'actor':h[9].get_actor_label(),'component':h[10].get_name()if h[10]else None,'xyz':local(h[5]),'normal':str(h[6])} if h and h[9]else None
def ground(x,y):
 a=trace(x,y,ign);b=trace(x,y,ign,True);assert a and b and a[9]in land and b[9]in land
 z=local(a[5])[2];assert abs(z-local(b[5])[2])<.035;return z
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def norm(a):L=math.hypot(*a);return(-a[1]/L,a[0]/L)
def inside(q,A):
 d=[cross(sub(b,a),sub(q,a))for a,b in zip(A,A[1:]+A[:1])]
 return min(d)>=-1e-8 or max(d)<=1e-8
sys.path.insert(0,str(R/'tools/ue-editor'));import chernokorye_stage2a_road_curve as curve
Q=curve.stations(.65);rp=load(D/'manual_posad_stage2a_saved.json')['proof']['road']['points'];assert len(Q)==len(rp) and max(math.dist(q['p'],v[:2])for q,v in zip(Q,rp))<1e-8
def pt(i,off):return add(Q[i]['p'],mul(norm(Q[i]['leave']),off))
def outer(j,side,oldedge):
 x,y=rp[j][:2];taper=3.6+(oldedge-3.6)*max(0.,1.-(x-33.)/3.)
 shift=(x-36)*(-curve.U[1])+(y-11.8)*curve.U[0] if x<=47. else 0.
 return max(taper,3.6+max(0.,shift) if side==-1 else 3.6)
strips=[]
for i in range(len(rp)-1):
 for side,oldedge in((-1,5.3),(1,6.0)):
  A=[pt(i,side*2.4),pt(i+1,side*2.4),pt(i+1,side*outer(i+1,side,oldedge)),pt(i,side*outer(i,side,oldedge))]
  strips.append({'i':i,'side':side,'poly':A,'outer_edge':[A[3],A[2]]})
def paver_edge(A,d):
 hits=[]
 for s in strips:
  a,b=s['outer_edge'];e=sub(b,a);q=sub(a,A);k=cross(d,e)
  if abs(k)<1e-9:continue
  t=cross(q,e)/k;v=cross(q,d)/k
  if 0<=t<=20 and -1e-8<=v<=1+1e-8:
   pt=add(A,mul(d,t))
   if any(inside(add(pt,mul(d,.03)),j['poly'])for j in strips if j['side']==s['side'] and abs(j['i']-s['i'])<=1):hits.append((t,pt,s))
 assert hits,(A,d);return min(hits,key=lambda v:v[0])
def probe(A,d,threshold):
 run,source,s=paver_edge(A,d);rs=[]
 # Search actual fitted-only collision, validated public-paver source polygon and full visible hit.
 # Never classify a generic FittedStone hit outside the exact source strip as public sidewalk.
 def sample(t):
  x,y=add(A,mul(d,t));p=trace(x,y,onlyp);pc=trace(x,y,onlyp,True);full=trace(x,y,[]);fullc=trace(x,y,[],True)
  valid=p and pc and p[9]==fitted and pc[9]==fitted and abs(local(p[5])[2]-local(pc[5])[2])<=.025 and any(inside((x,y),j['poly'])for j in strips if j['side']==s['side'] and abs(j['i']-s['i'])<=1)
  valid=valid and full and fullc and full[9]==fitted and fullc[9]==fitted and abs(local(full[5])[2]-local(p[5])[2])<=.025 and abs(local(fullc[5])[2]-local(pc[5])[2])<=.025
  g=ground(x,y)
  valid=valid and abs(local(p[5])[2]-(g+.12))<=.035
  return bool(valid),x,y,p,pc,full,fullc,g
 # fixed 20 cm scan window around authored boundary; exact new paver hits must be within 5cm of the source edge.
 found=None;last=run-.20
 for j in range(41):
  t=run-.20+j*.01;a=sample(t)
  rs.append({'distance_m':t,'source_fitted_visible_match':a[0],'simple':info(a[3]),'complex':info(a[4]),'top':info(a[5]),'ground':a[7]})
  if a[0]:
   lo=last;hi=t
   for _ in range(6):
    mid=(lo+hi)/2
    if sample(mid)[0]:hi=mid
    else:lo=mid
   a=sample(hi);found=(hi,a);break
  last=t
 out={'source_outer_edge_xy':source,'source_quad_id':[s['i'],s['side']],'source_run_m':run,'scan':rs,'status':'PAVER_BOUNDARY_MISSING_OR_AMBIGUOUS'}
 if found:
  t,a=found;_,x,y,p,pc,full,fullc,g=a;z=local(p[5])[2]
  native=trace(x,y,onlyr);nativec=trace(x,y,onlyr,True)
  out.update(actual_edge_xyz=[x,y,z],actual_run_m=t,actual_rise_m=threshold-z,actual_grade_pct=100*(threshold-z)/max(.001,t),source_position_delta_m=abs(t-run),actual_paver_simple=info(p),actual_paver_complex=info(pc),actual_visible_top=info(full),actual_visible_top_complex=info(fullc),native_underlay=info(native),native_underlay_complex=info(nativec),ground_z=g)
  if abs(t-run)<=.05:out['status']='ACTUAL_VISIBLE_PAVER_EDGE_MATCH'
 return out
report={'status':'READONLY_CURRENT_EAST_PAVER_REPROBE','plan_sha256':sha(P),'maphash':maphash,'controlled_rebaseline_used':bool(rebaseline),'lots':{},'no_save':True,'no_placement':True}
for id,q in plan['lots'].items():
 r={'status':'INCOMPLETE','portals':[]};report['lots'][id]=r
 try:
  angle=math.radians(q['yaw_world_deg']-YAW);direction=(math.sin(angle),-math.cos(angle));lateral=(math.cos(angle),math.sin(angle))
  for req in q['source_paver_boundary_requests']:
   xy=req['door_threshold_local'][:2];z=req['door_threshold_local'][2];item=probe(xy,direction,z);item.update(portal=req['portal'],offset_m=req['offset_m']);r['portals'].append(item)
  if all(v['status']=='ACTUAL_VISIBLE_PAVER_EDGE_MATCH'for v in r['portals']):
   if id.startswith('NEXT_01'):
    gm=max(abs(v['actual_grade_pct'])for v in r['portals']);r['actual_max_cargo_grade_pct']=gm;r['status']='ACTUAL_PAVER_SEAM_PASS_CARGO_NOMINAL_GRADE_PASS'if gm<=12.5 else'REPLAN_CARGO_RAMP'
   elif id.startswith('NEXT_02'):
    gm=max(abs(v['actual_grade_pct'])for v in r['portals']);r['actual_max_approach_grade_pct']=gm;r['status']='ACTUAL_PAVER_SEAM_PASS_PEDESTRIAN_APPROACH_REQUIRES_SUPPORT'
   else:r['status']='PARALLEL_STAIR_REPLAN_PENDING'
  else:r['status']='ACTUAL_PAVER_SEAM_REPLAN_REQUIRED'
  if id.startswith('NEXT_03'):
   st=q['parallel_stair_nominal'];x0,x1=st['lower_landing_x'];y0,y1=st['front_strip_y'];X,Y,Z=q['root_local_xyz']
   def loc(x,y):return X+x*math.cos(angle)-y*math.sin(angle),Y+x*math.sin(angle)+y*math.cos(angle)
   G=[];obstacles=[]
   for i in range(7):
    for j in range(7):
     x,y=loc(x0+(x1-x0)*i/6,y0+(y1-y0)*j/6);g=ground(x,y);G.append(g);a=trace(x,y,[]);b=trace(x,y,[],True)
     if not a or not b or ((a[9]not in land or b[9]not in land)and max(abs(local(a[5])[2]-g),abs(local(b[5])[2]-g))>.05):obstacles.append({'xy':[x,y],'simple':info(a),'complex':info(b)})
   # Full stair strip current ground/obstacle screening, not invented treads.
   for i in range(18):
    for j in range(6):
     x,y=loc(st['upper_landing_x'][0]+(x1-st['upper_landing_x'][0])*i/17,y0+(y1-y0)*j/5);g=ground(x,y);a=trace(x,y,[])
     if not a or(a[9]not in land and abs(local(a[5])[2]-g)>.05):obstacles.append({'xy':[x,y],'simple':info(a)})
   preliminary=max(G)+.055;edges=[]
   for xx in(x0+.12,(x0+x1)/2,x1-.12):edges.append(probe(loc(xx,y0),direction,preliminary))
   if all(v['status']=='ACTUAL_VISIBLE_PAVER_EDGE_MATCH'for v in edges):
    basez=max(preliminary,max(v['actual_edge_xyz'][2]for v in edges));rise=(Z+.20-basez)/st['steps'];grade=max(abs(basez-v['actual_edge_xyz'][2])/max(.001,v['actual_run_m'])*100 for v in edges)
    pp=(st['nearest_protected'][0]>.25 and not obstacles and .07<=rise<=.17 and grade<=12.5)
    r['parallel_stair_actual']={'lower_landing_soil_max':max(G),'base_z':basez,'actual_riser_m':rise,'max_lower_ramp_grade_pct':grade,'edges':edges,'obstacles':obstacles,'source_merge_clearance_m':st['nearest_protected'][0],'nominal_fit':pp}
    r['status']='ACTUAL_PARALLEL_STAIR_PORTAL_FIT_SUPPORT_QA_PENDING'if pp else'DEFER_REPLAN_PARCEL_OR_WIDEN_CONNECTION'
   else:r['parallel_stair_actual']={'edges':edges,'obstacles':obstacles};r['status']='DEFER_MISSING_LOWER_PAVER_EDGE'
 except Exception:r['error']=traceback.format_exc();r['status']='ACTUAL_REPROBE_FAILED'
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in actor_subsystem.get_all_level_actors()}==orig_names
report['status']='READONLY_COMPLETE_NOT_PLACEMENT'
(D/'next_east_paver_v2b_actual_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('NEXT EAST PAVER V2B READONLY '+str([(id,v['status'])for id,v in report['lots'].items()]))
