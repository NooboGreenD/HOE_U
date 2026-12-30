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
P2=DOC/'chernokorye-hauliers-stage2-r2-reserve.json';assert sha(P2)==os.environ['HOE_C1_HAULIERS_STAGE2_SHA'].upper()=='5518DA25EE0FCE5878B76959401D7404ABD2EC3B02AA49A06E542DA53C403206';plan2=load(P2);assert plan2['status']=='OFFLINE_R2_RESERVE_HISTORIC_TERRAIN_INTERPOLATION_NOT_BUILT'
assert sha(D/'hauliers_native_v5_saved_readback.json')==plan2['stage1_readback_sha256']
old=by['C1HauliersStage1_NativeSource'];paver=by['C1HauliersStage1_Pavers'];curb=by['C1HauliersStage1_Curbs'];barrier=by['C1HauliersStage1_TemporaryBarrier'];G=lambda a,p:a.get_editor_property(p)
assert G(old,'last_build_valid') and G(old,'terrain_fit')==u.HOERoadTerrainFit.EXPLICIT_AUTHORED_CROSS_SECTIONS
off=plan2['native_offsets_m'];rows=plan2['rows'];start=rows[0];sp=G(old,'path_spline');n=sp.get_number_of_spline_points();assert n==70
assert math.dist(local(sp.get_location_at_spline_point(n-1,u.SplineCoordinateSpace.WORLD)),[ *start['xy'],start['native_center_z']])<.001
assert max(abs(v-100*z)for v,z in zip(G(G(old,'authored_cross_sections')[-1],'top_z_cm'),start['native_top_z_m']))<.002
report.update(status='STAGE2_R2_ACTUAL_SURVEY_INCOMPLETE',stage2_source_sha256=sha(P2),current_umap_sha256=mh,current_actor_count=len(orig),seam_checks=[],rows=[],issues=[],no_build=True)
# Existing exact endpoint native/profile seam, independent paver and curb, both isolations and actual visible top.
tx,ty=start['t'];N=(-ty,tx);X,Y=start['xy']
def interp(o,offsets,vals):
 for j,(a,b)in enumerate(zip(offsets,offsets[1:])):
  if a-1e-8<=o<=b+1e-8:return vals[j]+(vals[j+1]-vals[j])*(o-a)/(b-a)
 raise ValueError(o)
for k,actor,oo,band in [('native',old,(-3.76,-3.09,-2.38,-1.6,-.8,0.,.8,1.6,2.38,3.09,3.76),None),('paver',paver,(-3.76,-3.32,-2.86,2.86,3.32,3.76),'paver'),('curb',curb,(-2.56,-2.49,-2.42,2.42,2.49,2.56),'curb')]:
 only=[a for a in orig if a!=actor]
 for o in oo:
  zz=interp(o,off,start['native_top_z_m'])+(.1125 if band=='paver'else .1475 if band=='curb'else 0.)
  vals=[]
  for inward in(.025,.08,-.025):
   x,y=X+N[0]*o-tx*inward,Y+N[1]*o-ty*inward;hs=trace(x,y,only);hc=trace(x,y,only,cx=True)
   valid=all(h and h[9]==actor and abs(local(h[5])[2]-zz)<.035 for h in(hs,hc))if inward>0 else not hs and not hc
   vals.append({'inward':inward,'xy':[x,y],'simple':info(hs),'complex':info(hc),'match':bool(valid)})
  report['seam_checks'].append({'band':k,'offset':o,'expected_terminal_z':zz,'actual_probes':vals})
  if not all(q['match']for q in vals):report['issues'].append({'seam_mismatch':k,'offset':o})
for i,q in enumerate(rows):
 tx,ty=q['t'];x,y=q['xy'];records=[]
 for o in sorted(set(off+[-4.3,4.3])):
  a,b=x-ty*o,y+tx*o;g=ground(a,b);hs=trace(a,b,[]);hc=trace(a,b,[],cx=True)
  visible=bool(hs and hc and all(v[9]in land or abs(local(v[5])[2]-g)<.05 for v in(hs,hc)))
  if i and not visible:report['issues'].append({'actual_occupancy':True,'station':q['s'],'offset':o,'simple':info(hs),'complex':info(hc)})
  records.append({'offset':o,'xy':[a,b],'ground_z':g,'actual_simple':info(hs),'actual_complex':info(hc)})
 report['rows'].append({'s':q['s'],'xy':q['xy'],'t':q['t'],'samples':records})
# Actual protected corridor width and rail AABB. Separate future R2 node reservation, not junction geometry.
boxes=[]
for a,b in zip(report['rows'],report['rows'][1:]):av,bv=a['samples'],b['samples'];boxes.append(worldbox([av[0]['xy'],av[-1]['xy'],bv[-1]['xy'],bv[0]['xy']]))
report['actual_rail_AABB_gap_m']=min((gap(a,b),i,n)for i,a in enumerate(boxes)for n,b in rail.items())
assert report['actual_rail_AABB_gap_m'][0]>=15.
q=rows[-1];tx,ty=q['t'];x,y=q['xy'];end=[]
for f in(0.,1.,2.,3.,4.,5.):
 for o in(-4.3,-2.4,0.,2.4,4.3):
  a,b=x+tx*f-ty*o,y+ty*f+tx*o;g=ground(a,b);h=trace(a,b,[]);hc=trace(a,b,[],cx=True);end.append({'xy':[a,b],'forward':f,'offset':o,'ground':g,'simple':info(h),'complex':info(hc),'clear':bool(h and hc and all(v[9]in land or abs(local(v[5])[2]-g)<=.05 for v in(h,hc)))})
report['end_zone']=end;report['R2_node']=plan2['R2_node'];report['old_barrier_label']=barrier.get_actor_label();report['temporary_barrier_replacement_required']=True;report['east_merge_not_approved']=True
if not all(v['clear']for v in end if v['forward']>0):report['issues'].append({'terminal_extension_zone_occupied':[v for v in end if v['forward']>0 and not v['clear']]})
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in actors()}==orig_names and sha(R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')==mh
report['status']='STAGE2_R2_ACTUAL_SURVEY_COMPLETE_NOT_APPROVAL';report['screen']='ACTUAL_SEAM_AND_CORRIDOR_CLEAR_SOLVE_CURRENT_ROWS'if not report['issues'] else'REPLAN_REQUIRED'
dest=D/'hauliers_stage2_r2_actual_survey.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2),encoding='utf-8');u.log('STAGE2 R2 ACTUAL '+report['screen']+' issues '+str(len(report['issues'])))