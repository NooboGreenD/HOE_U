"""Read-only first two whole house fit; freeze exact support cell triangulation and access. No placement/save."""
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
actual2=D/'next_east_paver_v2b_actual_preflight.json';assert sha(actual2)=='83D65F732AC0F5D204C56B47627272CB0FEF4ED813AF34FCD8E0F4BB371888C6'
old=load(actual2);assert old['status']=='READONLY_COMPLETE_NOT_PLACEMENT' and old['lots']['NEXT_01_D5']['status']=='ACTUAL_PAVER_SEAM_PASS_CARGO_NOMINAL_GRADE_PASS' and old['lots']['NEXT_02_E6']['status']=='ACTUAL_PAVER_SEAM_PASS_PEDESTRIAN_APPROACH_REQUIRES_SUPPORT'
ART=R/'tools/art/w04/house_catalog_candidate'
report={'status':'INCOMPLETE','current_map_sha256':maphash,'current_label_count':len(orig),'controlled_rebaseline_used':bool(rebaseline),'source_plan_sha256':sha(BASE),'actual_v2b_sha256':sha(actual2),'lots':{},'no_save':True,'no_placement':True}
def fr(a,b,p=.65):
 n=max(1,math.ceil((b-a)/p));return [a+(b-a)*i/n for i in range(n+1)]
def blend(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def cell(poly,z,kind):return {'vertices_xyz':[[*p,h]for p,h in zip(poly,z)],'kind':kind,'top_triangles':[[0,1,2],[0,2,3]]}
def sample(c,tx,ty):
 pts=c['vertices_xyz'];weights=(1-tx,tx-ty,ty,0)if tx>=ty else(1-ty,0,tx,ty-tx)
 return tuple(sum(w*p[j]for w,p in zip(weights,pts))for j in range(3))
physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical)
rail={}
for n in physical:
 o,e=by[n].get_actor_bounds(False);rail[n]=[o.x-e.x,o.y-e.y,o.x+e.x,o.y+e.y]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
def worldbox(poly):
 v=[at(x+dx,y+dy)for x,y in poly for dx in(-.35,.35)for dy in(-.35,.35)]
 return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
for q in base['lots'][:2]:
 id=q['id'];r={'status':'INCOMPLETE','cells':[],'approaches':[],'preexisting_clearance_capsules':[],'issues':[]};report['lots'][id]=r
 try:
  assert id in ('NEXT_01_D5','NEXT_02_E6') and q['unit_scale']==[1,1,1]
  approved=plan['lots'][id];X,Y,Z0=approved['root_local_xyz_actual'];angle=math.radians(q['yaw_world_deg']-YAW);cc,ss=math.cos(angle),math.sin(angle);forward=(ss,-cc);lat=(cc,ss)
  def pose(x,y):return X+x*cc-y*ss,Y+x*ss+y*cc
  W,L=q['footprint_m'];soil=[]
  for x in fr(-W/2,W/2):
   for y in fr(-L/2,L/2+3.5):
    p=pose(x,y);g=ground(*p);hs=trace(*p,[]);hc=trace(*p,[],True)
    if y<=L/2+1e-8:soil.append(g)
    if not hs or not hc or any(h[9]not in land and abs(local(h[5])[2]-g)>.05 for h in(hs,hc)):r['issues'].append({'parcel_occupied':p,'simple':info(hs),'complex':info(hc)})
  # Exact floor datum: do not shrink roof or scale; remeasure and reconcile original accepted threshold.
  Z=max(soil)+.055;r.update(root_local_xyz=[X,Y,Z],yaw=q['yaw_world_deg'],unit_scale=[1,1,1],ground_relief_m=max(soil)-min(soil),source_parts=q['source_parts'])
  assert abs(Z-Z0)<=.035 and r['ground_relief_m']<=1.53
  # Exact imported source and complex collision proxy; no asset substitution or edits.
  fh=q['catalog_folder'];assert sha(ART/fh/'manifest.json')==base['source_manifest_sha256'][fh];imp=load(ART/fh/'UE_import_validation.json');assert imp['status'].startswith('IMPORT PASS') and imp['source_to_ue_axis']=={'x':1,'y':-1,'z':1,'meters_to_cm':100}
  r['assets']={}
  for p in q['source_parts']:
   name=p['name'];v=imp['parts'][name];m=u.load_asset(v['asset']);assert m and m.get_num_triangles(0)==v['triangles'];bb=m.get_bounding_box();bounds=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(bounds,v['bounds_cm']))<.25
   if 'collision_proxy'in v:assert m.get_editor_property('complex_collision_mesh').get_path_name()==v['collision_proxy']
   r['assets'][name]=v
  # Full rectangular bearing mesh; top under original floor (same convention as verified WestMass).
  for x,xx in zip(fr(-W/2,W/2),fr(-W/2,W/2)[1:]):
   for y,yy in zip(fr(-L/2,L/2),fr(-L/2,L/2)[1:]):
    r['cells'].append(cell([pose(x,y),pose(xx,y),pose(xx,yy),pose(x,yy)],[Z-.015]*4,'Bearing'))
  threshold=Z+.20
  for d in q['doors']:
   dxy=d['door_local'][:2];width=d['door_clear_m'][0];half=width/2+.08 if id.endswith('D5') else .69;edges=[]
   for off in fr(-half,half,.25):
    a=add(dxy,mul(lat,off));v=probe(a,forward,threshold);assert v['status']=='ACTUAL_VISIBLE_PAVER_EDGE_MATCH',(id,off,v['status']);e=v['actual_edge_xyz'];edges.append({'off':off,'threshold':[*a,threshold],'edge':e,'run':v['actual_run_m'],'grade_pct':v['actual_grade_pct']})
   assert max(abs(e['grade_pct'])for e in edges)<=12.5
   r['approaches'].append({'kind':d['kind'],'width_m':2*half,'edges':edges,'max_grade_pct':max(abs(e['grade_pct'])for e in edges)})
   # Subdivide ramps from exact separate observed sidewalk strip boundary to full door width; no generic road encroachment.
   for a,b in zip(edges,edges[1:]):
    n=max(1,math.ceil(max(a['run'],b['run'])/.55))
    for j in range(n):
     t0,t1=j/n,(j+1)/n;aa=blend(a['threshold'],a['edge'],t0);bb=blend(b['threshold'],b['edge'],t0);cc1=blend(b['threshold'],b['edge'],t1);dd=blend(a['threshold'],a['edge'],t1)
     r['cells'].append(cell([aa[:2],bb[:2],cc1[:2],dd[:2]],[aa[2],bb[2],cc1[2],dd[2]],'CargoRamp'if id.endswith('D5')else'PedestrianApproach'))
   # Current map obstruction-only capsule proof along future surface, not evidence of built support or final shell access.
   for e in [edges[len(edges)//2]]:
    p0=e['threshold'];p1=e['edge'];rr=u.SystemLibrary.capsule_trace_single(w,at(p0[0],p0[1],p0[2]+1.12),at(p1[0],p1[1],p1[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
    h=rr[1]if isinstance(rr,tuple)else rr;raw=h.to_tuple()if h and h.to_tuple()[0]else None;r['preexisting_clearance_capsules'].append({'clear':not bool(raw),'hit':info(raw)});assert not raw
  # Every exact authored cell: center and quarter probes from actual landscape & visible top including margins.
  for i,b in enumerate(r['cells']):
   b['ground_checks']=[]
   for tx,ty in((.15,.15),(.5,.3),(.75,.85)):
    x,y,z=sample(b,tx,ty);g=ground(x,y);hs=trace(x,y,[]);hc=trace(x,y,[],True);ok=hs and hc and all(h[9]in land or abs(local(h[5])[2]-g)<.05 for h in(hs,hc)) and -.02<=z-g<=1.65
    b['ground_checks'].append({'xyz':[x,y,z],'ground':g,'pass':bool(ok)})
    if not ok:r['issues'].append({'cell':i,'kind':b['kind'],'xyz':[x,y,z],'ground':g,'simple':info(hs),'complex':info(hc)})
   b['bottom_z']=min(min(ground(*v[:2])for v in b['vertices_xyz'])-.10,min(v[2]for v in b['vertices_xyz'])-.08)
  r['actual_rail_AABB_gap_m']=min((gap(worldbox(poly),bb),n)for poly in(q['whole_source_roof_polygon'],q['rear_court_polygon'],*[ [v[:2]for v in c['vertices_xyz']] for c in r['cells'] if c['kind']!='Bearing'])for n,bb in rail.items())
  assert r['actual_rail_AABB_gap_m'][0]>=15.
  r['status']='ACTUAL_EXACT_SUPPORT_PREFLIGHT_PASS_NOT_PLACED' if not r['issues'] else 'REPLAN_REQUIRED'
 except Exception:r['error']=traceback.format_exc();r['status']='REPLAN_REQUIRED'
assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in actor_subsystem.get_all_level_actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==maphash
report['status']='READONLY_COMPLETE_NOT_PLACEMENT';out=D/'next_east_two_fit_v3_actual_preflight.json';assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('EAST TWO FIT V3 READONLY '+str([(id,v['status'])for id,v in report['lots'].items()]))