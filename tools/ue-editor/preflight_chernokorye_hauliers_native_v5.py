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
P5=DOC/'chernokorye-hauliers-explicit-rows-v5.json';assert sha(P5)==os.environ['HOE_C1_HAULIERS_V5_SHA'].upper()=='3E388F3D9EBAD7C9B8D432885007D7D735CA789489D1A7328018CAA9067F68A1';sol=load(P5);assert sol['status']=='OFFLINE_EXPLICIT_NATIVE_ROW_SOLUTION_NOT_BUILT'
assert sol['solver']['complete'] and sol['solver']['max_lane_grade_pct']<=11.80001 and sol['solver']['max_fill_m']<=.85 and sol['solver']['min_clearance_m']>=0.
assert sha(D/'hauliers_explicit_rows_v4_actual_preflight.json')==sol['source_actual_v4_sha256'] and sha(D/'hauliers_tie_bands_v3_actual_preflight.json')==sol['source_actual_bands_sha256']
assert hasattr(u.HOERoadTerrainFit,'EXPLICIT_AUTHORED_CROSS_SECTIONS') and hasattr(u,'HOERoadAuthoredCrossSection'),'New native mode not compiled/reflected'
rows=sol['rows'];assert len(rows)==70 and all(len(q['native_vertices_xyz'])==11 and len(q['paver_vertices_xyz'])==8 and len(q['curb_vertices_xyz'])==4 for q in rows)
report.update(status='NATIVE_HAULIERS_V5_PREFLIGHT_INCOMPLETE',source_solution_sha256=sha(P5),native_explicit_mode_reflected=True,current_umap_sha256=mh,current_actor_count=len(orig),rows=len(rows),seam_checks=[],cells=[],issues=[],no_build=True)
# Revalidate exact existing terminal from real separate band source, including all current native old components.
old=by['C1WestT_HauliersStub'];fit=by['C1WestT_Surface'];curb=by['C1WestT_Curbs'];G=lambda a,p:a.get_editor_property(p)
p=G(old,'profile');assert G(p,'natural_surface') and G(p,'carriageway_width_cm')==480. and G(p,'left_shoulder_cm')==G(p,'right_shoulder_cm')==138.
sp=G(old,'path_spline');n=sp.get_number_of_spline_points();assert n==21 and math.dist(local(sp.get_location_at_spline_point(n-1,u.SplineCoordinateSpace.WORLD))[:2],[-43.,-7.6])<.001
# Existing source exact fitted-natural formula verified on isolated actual geometry slightly inside terminal plane.
clear=G(p,'natural_clearance_cm')/100.;crown=G(p,'natural_crown_pct')/100.;rut=G(p,'natural_rut_depth_cm')/100.
def relief(o):
 U=abs(o)/2.4
 return 0. if U>=1. else max(0.,2.4*crown*(1-U*U)-rut*max(0.,min(1.,1-abs(U-2./3.)*5.))**2)
oldonly=[a for a in orig if a!=old]
for j,o in enumerate(sol['native_offsets_m']):
 x,y,z=rows[0]['native_vertices_xyz'][j];want=ground(x,y)+clear+relief(o);assert abs(want-z)<.002
 off=max(-3.778,min(3.778,o));X=-43.+off;Y=-7.575;expected=ground(X,Y)+clear+relief(off);hs=trace(X,Y,oldonly);hc=trace(X,Y,oldonly,cx=True)
 ok=bool(hs and hc and hs[9]==old and hc[9]==old and all(abs(local(v[5])[2]-expected)<.025 for v in(hs,hc)))
 report['seam_checks'].append({'band':'native','offset':o,'source_terminal_xyz':[x,y,z],'expected_inside_z':expected,'simple':info(hs),'complex':info(hc),'match':ok})
 if not ok:report['issues'].append({'native_seam_mismatch':o})
for key,actor,off in (('paver_vertices_xyz',fit,(-3.6,-2.8,2.8,3.6)),('curb_vertices_xyz',curb,(-2.49,2.49))):
 only=[a for a in orig if a!=actor]
 for o in off:
  X=-43.+o;Y=-7.575;hs=trace(X,Y,only);hc=trace(X,Y,only,cx=True);expected=ground(X,Y)+(.12 if actor==fit else .155)
  ok=bool(hs and hc and hs[9]==actor and hc[9]==actor and all(abs(local(v[5])[2]-expected)<.025 for v in(hs,hc)))
  report['seam_checks'].append({'band':key,'offset':o,'expected_inside_z':expected,'simple':info(hs),'complex':info(hc),'match':ok})
  if not ok:report['issues'].append({'overlay_seam_mismatch':key,'offset':o})
# Exact UE native triangulation: {A,B,D,D,B,E}, with A=row0/left and B=row0/right; same topology for overlays.
def tris(rowskey,jranges):
 for i,(a,b)in enumerate(zip(rows,rows[1:])):
  for j0,j1 in jranges:
   for j in range(j0,j1):
    A,B=a[rowskey][j:j+2];D,E=b[rowskey][j:j+2]
    yield i,j,(A,B,D);yield i,j,(D,B,E)
def sample(tri,weights):return [sum(w*p[i]for w,p in zip(weights,tri))for i in range(3)]
for kind,key,jranges in (('Native','native_vertices_xyz',[(0,10)]),('Paver','paver_vertices_xyz',[(0,3),(4,7)]),('Curb','curb_vertices_xyz',[(0,1),(2,3)])):
 for i,j,tri in tris(key,jranges):
  xyz=sample(tri,(1/3,1/3,1/3));x,y,z=xyz;g=ground(x,y);hs=trace(x,y,[]);hc=trace(x,y,[],cx=True)
  visible_clear=bool(hs and hc and all(v[9]in land or abs(local(v[5])[2]-g)<.05 for v in(hs,hc)))
  maxfill=.85 if kind=='Native' else 1.05
  ok=visible_clear and -.003<=z-g<=maxfill
  rec={'kind':kind,'row':i,'column':j,'triangle':tri,'xyz':xyz,'actual_ground_z':g,'actual_surface_clearance_m':z-g,'pass':ok};report['cells'].append(rec)
  if not ok:report['issues'].append({'cell':len(report['cells'])-1,'kind':kind,'xyz':xyz,'ground_z':g,'simple':info(hs),'complex':info(hc)})
# Verify original exact ground at all 770 native vertices against V4 measured source, requiring same support envelope.
for i,q in enumerate(rows):
 for j,(x,y,z)in enumerate(q['native_vertices_xyz']):
  g=ground(x,y)
  if abs(g-q['ground_z'][j])>.015 or z-g<-.003 or z-g>.85001:report['issues'].append({'native_vertex':(i,j),'ground_now':g,'ground_pinned':q['ground_z'][j],'native_z':z})
# Rail protection from all shifted row boundary strips, actual current actor bounds; no overlap of existing structures.
boxes=[]
for a,b in zip(rows,rows[1:]):
 av,bv=a['native_vertices_xyz'],b['native_vertices_xyz'];boxes.append(worldbox([av[0][:2],av[-1][:2],bv[-1][:2],bv[0][:2]]))
report['actual_rail_AABB_gap_m']=min((gap(a,b),i,n)for i,a in enumerate(boxes)for n,b in rail.items())
assert report['actual_rail_AABB_gap_m'][0]>=15.
# Closed temporary endpoint: deterministic barrier row −3; physical proof after build, not a permanent turning head.
q=rows[-3];width=7.56;caps=max(v[2]for v in q['paver_vertices_xyz']+q['curb_vertices_xyz']+q['native_vertices_xyz'])
report['temporary_endpoint']={'barrier_row':len(rows)-3,'center_xy':q['xy'],'t':q['t'],'cross_axis':[-q['t'][1],q['t'][0]],'width_m':width,'crossbar_center_z':caps+.85,'closed_temporary_only':True,'permanent_turn_not_proven':True}
report['future_R1_node']=sol['residential_R1_nearest_row'];report['future_R1_connection_not_built']=True;report['future_R2_not_reached']=True
report['screen']='ACTUAL_NATIVE_V5_SUPPORT_PREFLIGHT_PASS_NOT_BUILT' if not report['issues'] else 'REPLAN_REQUIRED'
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==mh
report['status']='NATIVE_HAULIERS_V5_READONLY_COMPLETE_NOT_APPROVAL';dest=D/'hauliers_native_v5_actual_preflight.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('HAULIERS NATIVE V5 '+report['screen']+' cells '+str(len(report['cells']))+' issues '+str(len(report['issues'])))