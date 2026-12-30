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
prior=D/'hauliers_tie_v2_actual_preflight.json';assert sha(prior)=='1F858D2ED78BB2885DAC691871BF03FC66658DF9B74AE092E81EE63384A4A7F4'
A=by['C1WestT_HauliersStub'];F=by['C1WestT_Surface'];C=by['C1WestT_Curbs'];G=lambda a,p:a.get_editor_property(p)
sp=G(A,'path_spline');n=sp.get_number_of_spline_points();assert n==21
pts=[local(sp.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD))for i in range(n)]
end=pts[-1];previous=pts[-2];assert math.dist(end[:2],[-43.,-7.6])<.001 and math.dist(previous[:2],[-43.,-7.1])<.001
tan=sp.get_arrive_tangent_at_spline_point(n-1,u.SplineCoordinateSpace.WORLD);tend=O+tan;tt=local(tend);assert abs(tt[0])<.001 and tt[1]<-.1
profile=G(A,'profile');fields=('carriageway_width_cm','left_shoulder_cm','right_shoulder_cm','crown_crossfall_pct','shoulder_fall_pct','max_shoulder_fit_pct','sample_step_cm','max_grade_pct','min_bend_radius_cm');pv={k:G(profile,k)for k in fields}
assert pv['carriageway_width_cm']==480 and pv['left_shoulder_cm']==138 and pv['right_shoulder_cm']==138
report.update(status='HAULIERS_BANDS_V3_INCOMPLETE',prior_sha256=sha(prior),spline={'points':pts,'endpoint_local':end,'endpoint_arrive_tangent_local':tt,'endpoint_native_authored_grade_pct':100*tt[2]/math.hypot(*tt[:2]),'profile':pv,'terrain_fit':str(G(A,'terrain_fit'))},bands={},seam_render={},issues=[],no_build=True)
# Native geometry is a procedural mesh; do not pretend static RenderData is accessible.
# Static fitted surface and curb exact terminal RENDER_DATA triangles, verified read-only. Independent bands preserve rail/ramp features.
for name,actor in(('Paver',F),('Curb',C)):
 try:
  comp=actor.get_component_by_class(u.StaticMeshComponent);m=G(comp,'static_mesh');dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();opts.set_editor_property('request_tangents',False);req=u.GeometryScriptMeshReadLOD();req.set_editor_property('lod_type',u.GeometryScriptLODType.RENDER_DATA);req.set_editor_property('lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(m,dm,opts,req,False);assert dm.get_triangle_count()==m.get_num_triangles(0);T=comp.get_world_transform();tri=[]
  for i in range(dm.get_triangle_count()):
   p=dm.get_triangle_positions(i);assert len(p)==4 and p[0];v=[local(u.MathLibrary.transform_location(T,z))for z in p[1:]]
   if min(q[1]for q in v)<=-7.59 and max(q[1]for q in v)>=-7.61 and min(q[0]for q in v)<=-39.2 and max(q[0]for q in v)>=-46.8:
    # Preserve exact edge vertices in terminal plane and adjoining triangle; no extrapolated smoothing through curb.
    edge=[q for q in v if abs(q[1]+7.6)<.001];xycross=(v[1][0]-v[0][0])*(v[2][1]-v[0][1])-(v[1][1]-v[0][1])*(v[2][0]-v[0][0])
    if len(edge)>=2:tri.append({'triangle':i,'vertices':v,'terminal_edge':edge,'planar_area2':xycross})
  assert tri;report['seam_render'][name]={'mesh':m.get_path_name(),'lod0':m.get_num_triangles(0),'terminal_triangles':tri}
 except Exception:report['issues'].append({'band':name,'render_error':traceback.format_exc()})
# Independent isolated source + visible world measurements away from intended vertical transition boundaries.
# At carriage/curb/paver transitions, test each side at 2cm inset; never demand equal height across intended curb.
def isolated(actor,x,y):
 ignore=[v for v in orig if v!=actor];a=trace(x,y,ignore);b=trace(x,y,ignore,cx=True)
 ok=bool(a and b and a[9]==actor and b[9]==actor and abs(local(a[5])[2]-local(b[5])[2])<.025)
 return ok,{'simple':info(a),'complex':info(b),'visible':info(trace(x,y,[])),'visible_complex':info(trace(x,y,[],cx=True))}
def band(actor,name,offsets):
 rows=[]
 for o in offsets:
  x=-43+o;rec={'offset_m':o,'probes':[]}
  for d in(-.025,.025,.08,.20,.40,.80):
   y=-7.6+d;ok,p=isolated(actor,x,y);p.update(offset=o,inside_m=d,match=ok,ground_z=ground(x,y));rec['probes'].append(p)
  # Outward face 2.5cm must be empty; just-inside surfaces must hit isolated actor consistently.
  rec['outside_clear']=not rec['probes'][0]['simple'] and not rec['probes'][0]['complex']
  rec['near_inside_match']=all(p['match']for p in rec['probes'][1:3])
  rec['confirmed_boundary_plane']=rec['outside_clear'] and rec['near_inside_match']
  if rec['confirmed_boundary_plane']:
   # Native row slope from two measured interior positions; terminal mesh plane verified by inside/outside.
   a,b=rec['probes'][1:3];rec['near_edge_height_25mm']=a['simple']['xyz'][2];rec['actual_near_edge_longitudinal_grade_pct']=100*(a['simple']['xyz'][2]-b['simple']['xyz'][2])/(.08-.025)
  else:report['issues'].append({'band':name,'offset_m':o,'outside_clear':rec['outside_clear'],'inside_match':rec['near_inside_match']})
  rows.append(rec)
 report['bands'][name]=rows
band(A,'NativeCarriage',[-2.38,-2.2,-1.8,-1.2,-.6,0.,.6,1.2,1.8,2.2,2.38])
band(A,'NativeShoulder',[-3.76,-3.6,-3.2,-2.8,-2.60,-2.42,2.42,2.60,2.8,3.2,3.6,3.76])
band(F,'RaisedPaver',[-3.76,-3.6,-3.2,-2.8,-2.60,2.60,2.8,3.2,3.6,3.76])
band(C,'Curb',[-2.56,-2.49,-2.42,2.42,2.49,2.56])
# Actual paver and curb terminal triangle edge elevations retained regardless of expected road profile jump.
report['diagnostic']={'native_carriage_seam_confirmed':all(q['confirmed_boundary_plane']for q in report['bands']['NativeCarriage']),'native_slope_from_actual_spline':report['spline']['endpoint_native_authored_grade_pct'],'separate_paver_and_curb_required':True,'exact_source_terminal_y':-7.6,'native_extension_requires_runtime_profile_and_smooth_support_proof':True,'temporary_barrier_only':True}
assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==mh
report['status']='HAULIERS_BANDS_V3_READONLY_COMPLETE_NOT_APPROVAL';dest=D/'hauliers_tie_bands_v3_actual_preflight.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('HAULIERS SEPARATE BANDS V3 COMPLETE '+str(report['diagnostic'])+' issues '+str(len(report['issues'])))