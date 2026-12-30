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
BANDS=D/'hauliers_tie_bands_v3_actual_preflight.json';assert sha(BANDS)==os.environ['HOE_C1_HAULIERS_BANDS_SHA'].upper();bands=load(BANDS)
assert bands['status']=='HAULIERS_BANDS_V3_READONLY_COMPLETE_NOT_APPROVAL' and bands['diagnostic']['native_carriage_seam_confirmed']
# Must reconcile actual separate-band diagnostic; any failure outside a mathematical boundary defers rather than silently bypassing.
assert not bands['issues'],('Separate band actual proof incomplete',bands['issues'])
oldfile=D/'shifted_hauliers_stage1_actual_preflight.json';assert sha(oldfile)=='4A136A1529FDB2A248EE3BB69A001215B97B732EE78415DF52BC711FD75AA341'
old=load(oldfile);assert old['actual_feasibility']['complete'] and old['actual_route_rail_AABB_gap_m'][0]>=15.
G=lambda a,p:a.get_editor_property(p);A=by['C1WestT_HauliersStub'];F=by['C1WestT_Surface'];C=by['C1WestT_Curbs'];profile=G(A,'profile');assert G(profile,'natural_surface')
half=G(profile,'carriageway_width_cm')/200.;L=G(profile,'left_shoulder_cm')/100.;RSH=G(profile,'right_shoulder_cm')/100.;assert abs(half-2.4)<.001 and abs(L-1.38)<.001 and abs(RSH-L)<.001
clear=G(profile,'natural_clearance_cm')/100.;crown=G(profile,'natural_crown_pct')/100.;rut=G(profile,'natural_rut_depth_cm')/100.;maxgrade=min(.12,G(profile,'max_grade_pct')/100.)
def relief(o):
 U=abs(o)/half
 return 0. if U>=1. else max(0.,half*crown*(1-U*U)-rut*max(0.,min(1.,1-abs(U-2./3.)*5.))**2)
# Match native exact NaturalOffsets. Include curb transition/extra paver offsets only in overlays, not native data.
offs=[-half-L,-half-L*.5]+[half*i/3. for i in range(-3,4)]+[half+RSH*.5,half+RSH]
oldQ=old['route_sections'];assert abs(oldQ[-1]['s']-51.739)<.02
def sample_row(q,o):
 x,y=q['xy'];tx,ty=q['t'];return [x-ty*o,y+tx*o]
seam0=oldQ[0];assert seam0['xy']==[-43.,-7.6] and seam0['t']==[0.,-1.]
only=[a for a in orig if a!=A]
seamz=[ground(*sample_row(seam0,o))+clear+relief(o)for o in offs];z0=seamz[5]
assert abs(z0-opt['actual_west_stub_tie']['existing_route_simple']['xyz'][2])<.025
report.update(status='EXPLICIT_ROWS_V4_INCOMPLETE',bands_sha256=sha(BANDS),native_offsets=offs,native_profile={'natural_clearance_m':clear,'natural_crown':crown,'natural_rut_m':rut,'max_grade_pct':maxgrade*100,'width_m':2*half,'shoulder_m':L},native_terminal_center_z=z0,native_terminal_plane='exact y=-7.6',native_terminal_source_z=seamz,native_seam_verification=[],route_rows=[],issues=[],no_build=True)
# Source-derived exact seam plane (native fitted natural source formula) must match isolated real road just inward at every offset.
for i,o in enumerate(offs):
 inset=max(-half-L+.002,min(half+RSH-.002,o));x=-43+inset;y=-7.575;g=ground(x,y);expected=g+clear+relief(inset);hs=trace(x,y,only);hc=trace(x,y,only,cx=True)
 ok=bool(hs and hc and hs[9]==A and hc[9]==A and all(abs(local(v[5])[2]-expected)<.025 for v in(hs,hc)))
 report['native_seam_verification'].append({'offset':o,'interior_xy':[x,y],'expected_inside_z':expected,'simple':info(hs),'complex':info(hc),'match':ok,'terminal_source_z':seamz[i]})
 if not ok:report['issues'].append({'native_seam_not_confirmed':o})
# Actual endpoint contour for Paver/Curb from RenderData terminal edges; exclude vertical side faces in interpolation.
def edgeheight(name,o):
 x=-43+o;out=[]
 for p in bands['seam_render'][name]['terminal_triangles']:
  if abs(p['planar_area2'])<1e-8:continue
  for a,b in zip(p['terminal_edge'],p['terminal_edge'][1:]):
   if min(a[0],b[0])-1e-6<=x<=max(a[0],b[0])+1e-6 and abs(a[0]-b[0])>1e-8:
    t=(x-a[0])/(b[0]-a[0]);out.append(a[2]+t*(b[2]-a[2]))
 assert out,(name,o);return max(out)
paver_off=[-3.78,-3.32,-2.86,-2.4,2.4,2.86,3.32,3.78];curb_off=[-2.58,-2.4,2.4,2.58]
paver_z=[edgeheight('Paver',o)for o in paver_off];curb_z=[edgeheight('Curb',o)for o in curb_off];report['terminal_overlay_render']={'paver_offsets':paver_off,'paver_z':paver_z,'curb_offsets':curb_off,'curb_z':curb_z}
# Dense actual terrain and occupancy, route unchanged. Old report measured nearby but this binds exact NativeOffsets.
for i,q in enumerate(oldQ):
 row={'s':q['s'],'xy':q['xy'],'t':q['t'],'ground':[],'prior_nominal_center_z':q['nominal_center_z'],'prior_crossfall':q['nominal_crossfall_pct']/100.}
 for o in offs:
  xy=sample_row(q,o);z=ground(*xy);hs=trace(*xy,[]);hc=trace(*xy,[],cx=True)
  if i and any(v is None or(v[9]not in land and abs(local(v[5])[2]-z)>.05)for v in(hs,hc)):report['issues'].append({'obstruction':xy,'s':q['s'],'offset':o,'simple':info(hs),'complex':info(hc)})
  row['ground'].append(z)
 report['route_rows'].append(row)
rows=report['route_rows'];S=[r['s']for r in rows]
def solve(transition,tilt_delta=0.,crown_amount=0.0,capfill=.85):
 limits=[];cross=[];reach=[];steps=[];targets=[];stop=None
 for i,r in enumerate(rows):
  b=min(1.,r['s']/transition);b=b*b*(3-2*b)
  k=max(-.04,min(.04,r['prior_crossfall']+tilt_delta));d=[(1-b)*(seamz[j]-z0)+b*(k*o+crown_amount*(relief(o)-relief(0.)))for j,o in enumerate(offs)];cross.append(d)
  minclear=clear+min(1.,r['s']/5.)*(.035-clear)
  lo=max(g-z+minclear for g,z in zip(r['ground'],d));hi=min(g-z+capfill for g,z in zip(r['ground'],d));limits.append([lo,hi]);targets.append(max(r['prior_nominal_center_z'],lo))
  if not i:limits[0]=[z0,z0];reach.append([z0,z0]);continue
  prev=rows[i-1];bounds=[]
  for j,o in enumerate(offs):
   run=math.dist(sample_row(prev,o),sample_row(r,o));delta=d[j]-cross[i-1][j];bounds.append((-maxgrade*run-delta,maxgrade*run-delta))
  minstep=max(v[0]for v in bounds);maxstep=min(v[1]for v in bounds);steps.append([minstep,maxstep]);L0=max(lo,reach[-1][0]+minstep);U0=min(hi,reach[-1][1]+maxstep)
  if minstep>maxstep or L0>U0:stop={'s':r['s'],'required':[lo,hi],'reach':[L0,U0],'delta_bounds':[minstep,maxstep]};break
  reach.append([L0,U0])
 j=len(reach)-1;Z=[0.]*(j+1);Z[j]=min(reach[j][1],max(reach[j][0],targets[j]))
 for i in range(j-1,-1,-1):
  L0=max(reach[i][0],Z[i+1]-steps[i][1]);U0=min(reach[i][1],Z[i+1]-steps[i][0]);Z[i]=min(U0,max(L0,targets[i]))
 # Candidate profile constrained across every native column. Never claim smoothness without measuring grade changes.
 grades=[];fills=[];crossfalls=[]
 for i,z in enumerate(Z):
  H=[z+h for h in cross[i]];q=rows[i]
  if i:
   grades.append([(H[k]-(Z[i-1]+cross[i-1][k]))/math.dist(sample_row(q,o),sample_row(rows[i-1],o))*100 for k,o in enumerate(offs)])
   fills.extend(h-g for h,g in zip(H,q['ground']))
  crossfalls.extend(abs(H[k+1]-H[k])/(offs[k+1]-offs[k])*100 for k in range(len(offs)-1))
 maxstep=max((abs(a-b) for A,B in zip(grades,grades[1:]) for a,b in zip(A,B)),default=0.)
 return {'transition_m':transition,'tilt_delta':tilt_delta,'crown_fraction':crown_amount,'complete':stop is None,'prefix_m':rows[j]['s'],'failure':stop,'max_grade_pct':max((abs(x)for v in grades for x in v),default=0.),'max_grade_step_pct':maxstep,'max_crossfall_pct':max(crossfalls,default=0.),'max_fill_m':max(fills,default=0.),'min_clearance_m':min(fills,default=0.),'Z':Z,'cross':cross[:len(Z)]}
candidates=[solve(t,k,c)for t in(8.,12.,16.,20.,26.,34.,42.,52.)for k in(-.01,0.,.01)for c in(0.,.5)]
best=min(candidates,key=lambda v:(-v['prefix_m'],v['max_grade_step_pct'],v['max_fill_m']))
report['scenarios']=[{k:v for k,v in x.items()if k not in('Z','cross')}for x in candidates];report['chosen']={k:v for k,v in best.items()if k not in('Z','cross')}
for i,(z,d)in enumerate(zip(best['Z'],best['cross'])):
 q=rows[i];H=[z+h for h in d];q['native_center_z']=z;q['native_top_z']=H;q['native_vertices_xyz']=[[*sample_row(q,o),h]for o,h in zip(offs,H)]
 # Exact overlay seam render, then retain independent raised sidewalks and curb. Blend seam mismatch to lane-following standard.
 def road_at(o):
  for j,(a,b)in enumerate(zip(offs,offs[1:])):
   if a-1e-8<=o<=b+1e-8:return H[j]+(H[j+1]-H[j])*(o-a)/(b-a)
  raise ValueError(o)
 k=min(1.,q['s']/8.);k=k*k*(3-2*k)
 q['paver_vertices_xyz']=[[*sample_row(q,o),(1-k)*(paver_z[j]-z0+z)+k*(road_at(o)+.1125)]for j,o in enumerate(paver_off)]
 q['curb_vertices_xyz']=[[*sample_row(q,o),(1-k)*(curb_z[j]-z0+z)+k*(road_at(o)+.1475)]for j,o in enumerate(curb_off)]
if not best['complete']:report['issues'].append({'full_stage_grade_envelope_infeasible':best['failure'],'prefix_m':best['prefix_m']})
# Terminal geometry is an open provisional cap only; no automatic build until actual closed barrier and safe emergency turn.
report['terminal']={'endpoint':rows[-1]['xy'],'temporary_barrier_required':True,'permanent_connection_not_proven':True}
report['screen']='EXPLICIT_ROW_CANDIDATE_REQUIRES_SMOOTH_NATIVE_SUPPORT_REVIEW'if not report['issues'] else'REPLAN_REQUIRED'
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==mh
report['status']='EXPLICIT_ROWS_V4_READONLY_COMPLETE_NOT_APPROVAL';dest=D/'hauliers_explicit_rows_v4_actual_preflight.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('HAULIERS EXPLICIT ROWS '+report['screen']+' '+str(report['chosen']))