"""Read-only shifted Hauliers stage 1 live re-probe; never placement or route approval."""
import unreal as u,json,math,os,hashlib,traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1' and os.environ.get('HOE_C1_NEXT_MASS_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ART=R/'tools/art/w04/house_catalog_candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-lower-massing-next-reserves-v1.json';assert sha(P)==os.environ.get('HOE_C1_NEXT_PLAN_SHA','').upper();plan=load(P)
assert plan['baseline_map_sha256']=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and plan['baseline_actor_count']==297
assert sha(D/'west_massing_saved_snapshot.json')==plan['baseline_snapshot_sha256'] and sha(DOC/'chernokorye-rear-court-infill-v3.json')==plan['rear_infill_v3_sha256']
assert sha(D/'lower_posad_stage2_candidate_survey.json')==plan['survey_sha256']
for folder,h in plan['source_manifest_sha256'].items():assert sha(ART/folder/'manifest.json')==h
lots=[q for q in plan['lots']if q['road']=='Future_Hauliers'];assert len(lots)==5
net=load(DOC/'chernokorye-lower-street-network-v3.json');rows=net['roads']['Hauliers']['rows'];assert len(rows)>100
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def actors():return list(sub.get_all_level_actors())
orig=actors();orig_names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig}
assert set(v[0]for v in load(D/'west_massing_saved_snapshot.json').values())<=set(by)
assert all(n in by for n in ('C1WestT_HauliersStub','C1WestT_Surface','C1Stage2A_EastStreet','C1WestT_Market','C1RearCourt_WalkwayAndGuards'))
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land]
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,high=180.,low=-180.,cx=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,cx,ignore,u.DrawDebugTrace.NONE,True)
 hh=r[1]if isinstance(r,tuple)else r;return hh.to_tuple()if hh and hh.to_tuple()[0]else None
def info(h):return {'actor':h[9].get_actor_label(),'component':h[10].get_name()if h[10]else None,'xyz':local(h[5]),'normal':str(h[6])} if h and h[9]else None
def ground(x,y):
 h=trace(x,y,ign);hc=trace(x,y,ign,cx=True)
 assert h and hc and h[9]in land and hc[9]in land,('Landscape missing',x,y)
 a=local(h[5])[2];b=local(hc[5])[2];assert abs(a-b)<.035,('Landscape disagreement',x,y,a,b);return a
def pos(q,a,b):
 angle=math.radians(q['yaw_world_deg']-YAW);x,y=q['root_local_xyz'][:2];return x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle)
def grid(q,W,L,pitch=1.,dy=0):
 nx,ny=math.ceil(W/pitch),math.ceil(L/pitch);return [pos(q,-W/2+W*i/nx,dy-L/2+L*j/ny)for i in range(nx+1)for j in range(ny+1)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
def worldbox(poly):
 v=[at(x+dx,y+dy)for x,y in poly for dx in(-.35,.35)for dy in(-.35,.35)]
 return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical+['W04_Candidate_Train_Network'])
rail={}
for n in physical:
 o,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rail[n]=[o.x-e.x,o.y-e.y,o.x+e.x,o.y+e.y]
report={'status':'READONLY_FUTURE_ROUTE_AND_CONDITIONAL_PARCELS','plan_sha256':sha(P),'actual_actor_count':len(orig),'network_sha256':sha(DOC/'chernokorye-lower-street-network-v3.json'),'current_umap_sha256':sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap'),'route_not_built':True,'no_placement':True,'no_save':True,'route_sections':[],'junctions':{},'lots':{},'issues':[]}
OPT=DOC/'chernokorye-hauliers-route-optimization-v1.json'
assert sha(OPT)==os.environ.get('HOE_C1_SHIFTED_HAULIERS_SHA','').upper();opt=load(OPT)
assert opt['baseline_plan_sha256']==sha(P) and opt['actual_survey_sha256']==sha(D/'next_hauliers_actual_route_survey.json')
assert opt['analytic_fillet_radius_m']>=14.
# Require explicitly validated latest baseline, not a version number.
mh=report['current_umap_sha256']
if mh==plan['baseline_map_sha256']:
 assert len(orig)==297 and set(v[0]for v in load(D/'west_massing_saved_snapshot.json').values())==set(by)
else:
 rp=Path(os.environ['HOE_C1_NEXT_REBASELINE_REPORT'])
 assert sha(rp)==os.environ['HOE_C1_NEXT_REBASELINE_SHA'].upper()
 rb=load(rp);assert rb['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT' and rb['old_map_sha256']==plan['baseline_map_sha256'] and rb['current_map_sha256']==mh
 assert sha(Path(rb['current_snapshot_path']))==rb['current_snapshot_sha256'] and rb['current_actor_count']==len(orig)
 assert set(v[0]for v in load(Path(rb['current_snapshot_path'])).values())==set(by)
oldfile=D/'shifted_hauliers_stage1_actual_preflight.json';assert sha(oldfile)=='4A136A1529FDB2A248EE3BB69A001215B97B732EE78415DF52BC711FD75AA341'
old=load(oldfile);assert old['status']=='SHIFTED_STAGE1_READONLY_COMPLETE_NOT_APPROVAL' and old['actual_feasibility']['complete'] and old['actual_route_rail_AABB_gap_m'][0]>=15.
q0=old['route_sections'][0];assert q0['xy']==[-43.,-7.6] and q0['t']==[0.,-1.]
stub=['C1WestT_HauliersStub','C1WestT_Surface'];only=[a for a in orig if a.get_actor_label()not in stub];edges=[];issues=[]
def valid(x,y):
 a=trace(x,y,only);b=trace(x,y,only,cx=True);h=trace(x,y,[]);hc=trace(x,y,[],cx=True)
 ok=all(v and v[9].get_actor_label() in stub for v in(a,b,h,hc))
 if ok:
  zz=[local(v[5])[2]for v in(a,b,h,hc)];ok=max(zz)-min(zz)<.025
 return bool(ok),dict(xy=[x,y],simple=info(a),complex=info(b),visible=info(h),visible_complex=info(hc))
# Isolate actual existing terminal surface. Exact edge points may hit or miss due boundary precision;
# find stable interior at each lateral station and bisect from genuinely outside, no false arbitrary plane.
offsets=sorted(set([-3.78,-3.6,-2.4,-1.2,0.,1.2,2.4,3.6,3.78]+[i*.20 for i in range(-18,19)]))
for o in offsets:
 x=-43+o;scan=[];found=None;previous=-8.
 for i in range(91):
  y=-8.+i*.01;ok,rec=valid(x,y);scan.append(rec)
  if ok:
   lo=previous;hi=y
   if i==0:issues.append({'offset':o,'reason':'outside search origin already occupied'})
   else:
    for _ in range(8):
     mid=(lo+hi)/2
     if valid(x,mid)[0]:hi=mid
     else:lo=mid
    _,found=valid(x,hi);found['outside_boundary_y']=lo;found['inside_boundary_y']=hi
   break
  previous=y
 if found:
  yi=found['inside_boundary_y'];p=valid(x,yi+.035);z=found['simple']['xyz'][2]
  edges.append({'offset_m':o,'actual_edge':found,'inward_35mm':p[1],'stable_inside':p[0],'z':z,'delta_from_nominal_m':yi+7.6,'ground_z':ground(x,yi)})
  if not p[0] or abs(yi+7.6)>.20:issues.append({'offset':o,'reason':'edge outside accepted tolerance or unstable'})
 else:issues.append({'offset':o,'reason':'no bounded actual surface','scan':scan})
report.update(status='HAULIERS_TIE_V2_READONLY_COMPLETE_NOT_APPROVAL',old_shifted_sha256=sha(oldfile),current_umap_sha256=mh,actual_seam_edges=edges,seam_issues=issues,no_build=True)
# Source-only numerical smoothing diagnostic, anchored measured center and actual incoming grade.
center=next((v for v in edges if abs(v['offset_m'])<1e-8),None)
if center:
 y=center['actual_edge']['inside_boundary_y'];a=valid(-43,y+.08);b=valid(-43,y+.80)
 if a[0]and b[0] and all(any(abs(v['offset_m']-o)<1e-8 for v in edges)for o in(-3.6,-2.4,-1.2,0.,1.2,2.4,3.6)):
  z0=center['z'];g0=(a[1]['simple']['xyz'][2]-b[1]['simple']['xyz'][2])/.72
  seq=old['route_sections'];off=(-3.6,-2.4,-1.2,0.,1.2,2.4,3.6)
  seam={round(v['offset_m'],4):v['z'] for v in edges};assert all(round(o,4) in seam for o in off)
  # Blend exact measured uneven cross-section (not one fitted crossfall) into targeted 4% slope.
  # Each station min/max support interval from actual terrain; iterate bounded grade/grade-change smoothing.
  lim=[];cross=[];Z=[]
  for i,q in enumerate(seq):
   zz=[next(p['ground_z']for p in q['cross_section'] if abs(p['offset']-o)<1e-8)for o in off];raw=max(-.04,min(.04,(zz[-1]-zz[0])/7.2))
   t=min(1.,q['s']/10.);t=t*t*(3-2*t);d=[(1-t)*(seam[round(o,4)]-z0)+t*raw*o for o in off];cross.append(d)
   lo=max(g-h+.035 for g,h in zip(zz,d));hi=min(g-h+.85 for g,h in zip(zz,d));lim.append([lo,hi]);Z.append(min(hi,max(lo,q['nominal_center_z'])))
  lim[0]=[z0,z0];Z[0]=z0;S=[q['s']for q in seq]
  # Projection onto fill intervals, adjacent slope bound and second-difference bound; candidate checked after iterations.
  # Smooth grade step target 2 percentage points per metre, not permanent design approval.
  stepcap=.02
  def clip(x,l,h):return max(l,min(h,x))
  def constrain(i,j,k):
   da=S[j]-S[i];db=S[k]-S[j];dv=(Z[k]-Z[j])/db-(Z[j]-Z[i])/da;cap=stepcap*(da+db)/2
   if abs(dv)<=cap:return
   coeff=[1/da,-1/da-1/db,1/db];err=dv-math.copysign(cap,dv);den=sum(c*c for c in coeff);ix=(i,j,k)
   for p,c in zip(ix,coeff):Z[p]=clip(Z[p]-err*c/den,*lim[p])
  for n in range(600):
   for j in range(1,len(Z)):
    ds=S[j]-S[j-1];Z[j]=clip(Z[j],max(lim[j][0],Z[j-1]-.12*ds),min(lim[j][1],Z[j-1]+.12*ds))
   for j in range(len(Z)-2,-1,-1):
    ds=S[j+1]-S[j];Z[j]=clip(Z[j],max(lim[j][0],Z[j+1]-.12*ds),min(lim[j][1],Z[j+1]+.12*ds))
   for i in range(len(Z)-2):constrain(i,i+1,i+2)
  grades=[(b-a)/(S[i+1]-S[i])for i,(a,b)in enumerate(zip(Z,Z[1:]))];step=max(abs(grades[i+1]-grades[i])/((S[i+2]-S[i])/2)for i in range(len(grades)-1))
  range_violation=max(max(l-z,z-h,0.)for z,(l,h)in zip(Z,lim));grade=max(map(abs,grades))
  report['smoothing_diagnostic']={'measured_incoming_grade_pct':100*g0,'first_authored_grade_pct':100*grades[0],'max_grade_pct':100*grade,'max_grade_change_pct_per_m':100*step,'range_violation_m':range_violation,'candidate_feasible_only':bool(not issues and range_violation<=.001 and grade<=.12001 and step<=.02001 and abs(grades[0]-g0)<=.025),'samples':[{'s':s,'center_z':z,'cross_offsets':dr}for s,z,dr in zip(S,Z,cross)],'native_spline_surface_actual_support_required':True}
 else:report['smoothing_diagnostic']={'status':'missing inward grade probe'}
else:report['smoothing_diagnostic']={'status':'missing central seam'}
assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==mh
dest=D/'hauliers_tie_v2_actual_preflight.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('HAULIERS TIE V2 READONLY COMPLETE edge_count '+str(len(edges))+' issues '+str(len(issues)))