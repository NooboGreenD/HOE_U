"""Refinement from actual East preflight. Existing fitted paver source classification + exact new probe requests; no UE."""
import pathlib,json,math,hashlib,sys
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
AP=D/'next_east_massing_actual_preflight.json';assert sha(AP)=='10FCBA4569616D7964B99B642BA0292CD525BBCA5AA444E8341CB518189ADDE5';actual=load(AP)
P=DOC/'chernokorye-lower-massing-next-reserves-v1.json';p=load(P);assert sha(P)==actual['plan_sha256']
source=R/'tools/ue-editor/assemble_chernokorye_manual_posad_stage2a.py';curvefile=R/'tools/ue-editor/chernokorye_stage2a_road_curve.py'
sys.path.insert(0,str(curvefile.parent));import chernokorye_stage2a_road_curve as curve
east=load(D/'manual_posad_stage2a_saved.json');Q=curve.stations(.65);rp=east['proof']['road']['points'];assert len(Q)==len(rp) and max(math.dist(q['p'],v[:2])for q,v in zip(Q,rp))<1e-8
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def norm(a):L=math.hypot(*a);return(-a[1]/L,a[0]/L)
def edges(a):return list(zip(a,a[1:]+a[:1]))
def inside(q,A):return all(cross(sub(b,a),sub(q,a))>=-1e-8 for a,b in edges(A))or all(cross(sub(b,a),sub(q,a))<=1e-8 for a,b in edges(A))
def ptseg(p,a,b):
 d=sub(b,a);L=dot(d,d);t=max(0,min(1,dot(sub(p,a),d)/L))if L else 0;return math.dist(p,add(a,mul(d,t)))
def segdist(a,b,c,d):
 u=sub(b,a);v=sub(d,c);q=sub(c,a);k=cross(u,v)
 if abs(k)>1e-10 and 0<=cross(q,v)/k<=1 and 0<=cross(q,u)/k<=1:return 0.
 return min(ptseg(a,c,d),ptseg(b,c,d),ptseg(c,a,b),ptseg(d,a,b))
def pd(A,B):return 0. if inside(A[0],B)or inside(B[0],A)else min(segdist(a,b,c,d)for a,b in edges(A)for c,d in edges(B))
def pt(i,off):return add(Q[i]['p'],mul(norm(Q[i]['leave']),off))
def outer(j,side,oldedge):
 x,y=rp[j][:2];taper=3.6+(oldedge-3.6)*max(0.,1.-(x-33.)/3.)
 shift=(x-36)*(-curve.U[1])+(y-11.8)*curve.U[0] if x<=47. else 0.
 return max(taper,3.6+max(0.,shift) if side==-1 else 3.6)
# Rebuild exact original PAVER XY only, no source changes or estimated new surface ownership.
strips=[]
for i in range(len(rp)-1):
 for side,oldedge in((-1,5.3),(1,6.0)):
  A=[pt(i,side*2.4),pt(i+1,side*2.4),pt(i+1,side*outer(i+1,side,oldedge)),pt(i,side*outer(i,side,oldedge))]
  strips.append({'i':i,'side':side,'poly':A,'outer_edge':[A[3],A[2]]})
def intersection(A,d,a,b):
 e=sub(b,a);q=sub(a,A);k=cross(d,e)
 if abs(k)<1e-9:return None
 t=cross(q,e)/k;u=cross(q,d)/k
 return (t,add(A,mul(d,t)))if 0<=t<=20 and -1e-8<=u<=1+1e-8 else None
def paver_edge(A,d):
 hits=[]
 for s in strips:
  v=intersection(A,d,*s['outer_edge'])
  if v and any(inside(add(v[1],mul(d,.03)),s2['poly'])for s2 in strips if s2['side']==s['side'] and abs(s2['i']-s['i'])<=1):hits.append((v[0],v[1],s['i'],s['side']))
 assert hits,(A,d);return min(hits)
# Actual report includes all three lots. Preserve exact actor root measured on same D3E3 baseline.
G={(v['x'],v['y']):v for v in load(D/'lower_posad_stage2_candidate_survey.json')['coarse_2m_targeted_1m']}
def H(x,y):
 for pitch in(1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;w=[(1-t)*(1-u),t*(1-u),t*u,(1-t)*u]
   return sum(a*G[k]['terrain']['z']for a,k in zip(w,keys))
 raise ValueError((x,y))
def pos(q,u,v):
 angle=math.radians(q['yaw_world_deg']-74.61460876464841);x,y=q['root_local_xyz'][:2];return x+u*math.cos(angle)-v*math.sin(angle),y+u*math.sin(angle)+v*math.cos(angle)
def poly_local(q,x0,x1,y0,y1):return [pos(q,x,y)for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
lots={}
for q in p['lots']:
 if q['road']!='Current_East':continue
 id=q['id'];r=actual['lots'][id];assert r['status']=='ACTUAL_READONLY_PREFLIGHT_REPLAN_REQUIRED'
 angle=math.radians(q['yaw_world_deg']-74.61460876464841);d=(math.sin(angle),-math.cos(angle));l=(math.cos(angle),math.sin(angle))
 root=r['actual_root_local_xyz'];requests=[];summ=[]
 for port in r['road_and_threshold']:
  A=port['door_threshold_local'][:2];Z=port['door_threshold_local'][2];cargo=port['portal']=='work_bay'
  out=[]
  for lane in port['lanes']:
   offset=lane['offset_m'];pt=add(A,mul(l,offset));run,xy,i,side=paver_edge(pt,d)
   old=lane['edge'];visible=old['visible_top'];native=old['road_simple'];known=visible['actor']=='C1Stage2A_FittedStone'
   lift=visible['xyz'][2]-native['xyz'][2] if known else None
   assert not known or abs(lift-.1125)<.004
   sep=math.dist(xy,old['xyz'][:2])
   estimated=H(*xy)+.12
   # Only old point's actually visible high surface is measured, not analytic new paver edge.
   prior=visible['xyz'][2] if known and sep<.035 else None
   target=estimated if prior is None else prior
   req={'portal':port['portal'],'offset_m':offset,'door_threshold_local':[pt[0],pt[1],Z],'source_paver_outer_xy':xy,'source_paver_quad_id':[i,side],'source_paver_quad':next(s['poly']for s in strips if s['i']==i and s['side']==side),'source_run_m':run,'previous_native_hit':native,'previous_visible_top':visible,'previous_visible_paver_lift_m':lift,'previous_hit_to_analytic_edge_distance_m':sep,'estimated_paver_top_m':target,'estimated_grade_pct':100*(Z-target)/max(.001,run),'actual_new_boundary_probe_required':True}
   out.append(req);requests.append(req)
  summ.append({'portal':port['portal'],'estimated_max_grade_pct_using_source_paver_edge':max(abs(q['estimated_grade_pct'])for q in out),'estimated_min_run':min(q['source_run_m']for q in out),'no_actual_new_grade_claim':True})
 item={'id':id,'root_local_xyz_actual':root,'keep_root_xy':True,'yaw_world_deg':q['yaw_world_deg'],'actual_ground_relief_m':r['ground_relief_m'],'actual_root_delta_m':r['root_delta_m'],'source_paver_boundary_requests':requests,'estimated_seams':summ,'status':'REVISED_FITTED_PAVER_EDGE_PROBE_ONLY'}
 if id.startswith('NEXT_01'):
  maxg=max(v['estimated_max_grade_pct_using_source_paver_edge']for v in summ)
  item['approach']='Retain actual root, two separately fitted cargo ramps if all actual visible paver lanes prove grade <=12.5%. If not, reserve extra setback only after new whole lot/approach survey (not move now).'
 elif id.startswith('NEXT_02'):
  item['approach']='Retain actual root; narrow 1.38m gentle pedestrian approach (long frontage setback) to real visible paver outer seam, grade/crossfall and both threshold sides verified after construction.'
 else:
  W,L=q['footprint_m'];port=r['road_and_threshold'][0];doorA=port['door_threshold_local'];N=8;tread=.26;width=1.38
  # E6 door explicit source x=-.27W, front UE y=-D/2, outward -Y. Stair from +X to -X.
  dx=-.27*W;hi=[dx-.6,dx+.6];steps=[hi[1],hi[1]+N*tread];low=[steps[1],steps[1]+1.2]
  strip=poly_local(q,hi[0],low[1],-L/2-width,-L/2)
  near=min((pd(strip,poly),k)for k,poly in {**p['protected'],**p['reserves']}.items())
  loport=pos(q,(low[0]+low[1])/2,-L/2-width);rr,xy,ii,side=paver_edge(loport,d)
  dz=H(*xy)+.12;lower_ground=[H(*pos(q,x,y))for x in low for y in(-L/2-width,-L/2)]
  base=max(dz,max(lower_ground)+.055);Z=doorA[2];riser=(Z-base)/N;grade=100*(base-dz)/rr
  strip_clear=near[0]>.25 and low[1]<=W/2-.2 and abs(grade)<=12.5 and .07<=riser<=.17 and rr>.12
  item.update(approach='Retain lot as CONDITIONAL. Parallel stair along facade only if exact new lower landing and seam probe validates both levels and future merge exclusion. No direct stair in 1.9m deep strip.',parallel_stair_nominal={'width_m':width,'upper_landing_x':hi,'treads_x':steps,'lower_landing_x':low,'front_strip_y':[-L/2-width,-L/2],'strip_polygon':strip,'nearest_protected':[near[0],near[1]],'lower_approach_origin':loport,'lower_paver_outer_prediction':xy,'probe_quad':[ii,side],'estimated_lower_ground':lower_ground,'estimated_base_z':base,'estimated_riser_m':riser,'estimated_lower_ramp_grade_pct':grade,'estimated_lower_ramp_run_m':rr,'nominal_source_screen_pass':strip_clear,'steps':N,'tread_m':tread,'source_grid_estimates_only':True})
  if not strip_clear:item['status']='DEFER_REPLAN_PARCEL_OR_WIDEN_CONNECTION'
 lots[id]=item
out={'status':'ACTUAL_REPORT_REFINED_SOURCE_PAVER_CLASSIFICATION_NEW_LIVE_PROBES_REQUIRED','actual_east_report_sha256':sha(AP),'baseline_plan_sha256':sha(P),'fitted_stone_original_source_sha256':sha(source),'east_curve_sha256':sha(curvefile),'source_paver_actor':'C1Stage2A_FittedStone','source_paver_classification':'Actual Stage2A Paver polygons reconstructed from exact accepted curve stations and original side-row formula; on measured original native-edge points visible fitted top is +.1125m, matching paver overlay. Need new fitted-only/visible/simple/complex boundary probes at source outer seam; do not blanket accept any FittedStone geometry.','lots':lots}
path=DOC/'chernokorye-next-east-approach-v2.json';path.write_text(json.dumps(out,indent=2),encoding='utf-8')
for id,v in lots.items():print(id,v['estimated_seams'],v.get('parallel_stair_nominal',{}),v['status'])
print('SHA',sha(path))
