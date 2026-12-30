"""Candidate-only exact V3 courtyard assembly; requires actual preflight PASS. No automatic save. Root defers physical checks, and owns snapshot/dirtiness/save."""
import unreal as u,json,math,os,sys,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-rear-court-infill-v5.json';assert sha(P)=='4EFA5E0ADB0A6EED0A1D77BD370DBD34ABF2888CC5869319E8FB2F1BC241DF1A';plan=json.load(open(P));assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ.get('HOE_C1_REAR_INFILL_ACTION','readback');assert ACTION in ('assemble','readback');proofpath=D/'rear_court_infill_v5_actual_preflight.json';pre=json.load(open(proofpath));assert pre['status']=='ACTUAL_PREFLIGHT_PASS_GUARD_CLOSED_NO_PLACEMENT' and pre['guard_exact_identity']['matching_source_triangles']==36 and pre['guard_exact_identity']['remaining']==4020 and pre['rail']['minimum_world_AABB_gap_m'][0]>=15 and pre['no_save'];assert sha(proofpath)==os.environ['HOE_C1_REAR_INFILL_PREFLIGHT_SHA256'].upper()
assert sha(D/'WestMassing_SavedBeforeNext.umap')=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and sha(D/'west_massing_saved_snapshot.json')=='64470CAF2C49ADA2A84EE90DB281ECC6CDF2C33E3E4D76561ECCF49F2F03E513';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor();sub=u.get_editor_subsystem(u.EditorActorSubsystem);V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;import chernokorye_rear_infill_guard_v4 as guard;assert sha(R/'tools/ue-editor/chernokorye_rear_infill_guard_v4.py')=='EC2C3D299F0ADF10C3B300E6387E3113597AF58418EBE8113ACDBA2D1E9AB7F2'
orig=list(sub.get_all_level_actors());by={a.get_actor_label():a for a in orig};M=by['C1RearCourt_WalkwayAndGuards'];mc=M.get_component_by_class(u.StaticMeshComponent);F=by['C1Pilot_Foundations'];old=u.load_asset(guard.OLD);assert old;land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];saved=False
DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/RearCourt';NAME='SM_W04_RearInfillV5_FittedCourtyard';PKG=DEST+'/'+NAME;LABEL='C1RearInfill_FittedCourtyard';PROPS={'tree':'C1RearInfill_Tree','bench':'C1RearInfill_Bench'};cells=plan['cells'];new_mesh=None
if ACTION=='assemble':assert len(orig)==297 and mc.static_mesh==old and not any(a.get_actor_label().startswith('C1RearInfill_')for a in orig)and not any(u.EditorAssetLibrary.does_asset_exist(p)for p in(PKG,guard.NEW))and os.environ.get('HOE_C1_REAR_INFILL_OWNER_APPROVED')=='1'
else:assert len(orig)==300 and set(a.get_actor_label()for a in orig if a.get_actor_label().startswith('C1RearInfill_'))=={LABEL,*PROPS.values()}and mc.static_mesh.get_path_name().split('.')[0]==guard.NEW

def trace(x,y,ignore,zhi,zlo,complex=False):
 r=u.SystemLibrary.line_trace_single(w,at(x,y,zhi),at(x,y,zlo),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def ground(x,y):
 h=trace(x,y,[a for a in sub.get_all_level_actors()if a not in land],180,-180);assert h and h[9]in land;return local(h[5])[2]
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def lerp(A,B,t):return [(1-t)*a+t*b for a,b in zip(A,B)]
def polygon(q):return [(*q['A'][0],q['z0'][0]),(*q['B'][0],q['z1'][0]),(*q['B'][1],q['z1'][1]),(*q['A'][1],q['z0'][1])]
def xyz(q,u,v):
 # Exact authored triangulation. Bilinear XY parameter mapped to each triangle and height is barycentric.
 P=polygon(q);x,y=lerp(lerp(q['A'][0],q['A'][1],v),lerp(q['B'][0],q['B'][1],v),u)
 for i,j,k in((0,1,2),(0,2,3)):
  A,B,C=[P[n]for n in(i,j,k)];den=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1]);a=((B[1]-C[1])*(x-C[0])+(C[0]-B[0])*(y-C[1]))/den;b=((C[1]-A[1])*(x-C[0])+(A[0]-C[0])*(y-C[1]))/den;cc=1-a-b
  if min(a,b,cc)>-1e-8:return(x,y,a*A[2]+b*B[2]+cc*C[2])
 raise AssertionError((q,u,v))
# Exterior interval clipping: no guard across shared cell edges, exact old-main entry, or skewed doors. Only exposed edges with drop >45cm.
def guards():
 polys=[polygon(q)for q in cells];seams=[[(17.2,33.2,-4.016011106759317),(18.4,33.2,-4.016011106759317)]]+[q['actual_seam_1p2m']for q in plan['thresholds'].values()];all_edges=[(i,a,b)for i,p in enumerate(polys)for a,b in zip(p,p[1:]+p[:1])];out=[]
 for i,a,b in all_edges:
  dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);assert L>.005;cover=[]
  for j,A,B in all_edges+[(-1,*v)for v in seams]:
   if j==i:continue
   d=lambda v:((v[0]-a[0])*dy-(v[1]-a[1])*dx)/L
   if max(abs(d(A)),abs(d(B)))>1e-6:continue
   t=lambda v:((v[0]-a[0])*dx+(v[1]-a[1])*dy)/(L*L);lo=max(0,min(t(A),t(B)));hi=min(1,max(t(A),t(B)))
   if hi-lo>1e-7:cover.append((lo,hi))
  cursor=0.;gaps=[]
  for lo,hi in sorted(cover):
   if lo>cursor+1e-7:gaps.append((cursor,lo))
   cursor=max(cursor,hi)
  if cursor<1-1e-7:gaps.append((cursor,1.))
  cx=sum(v[0]for v in polys[i])/4;cy=sum(v[1]for v in polys[i])/4;mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2;nx,ny=-dy/L,dx/L
  if (cx-mx)*nx+(cy-my)*ny<0:nx,ny=-nx,-ny
  for lo,hi in gaps:
   A,B=lerp(a,b,lo),lerp(a,b,hi)
   if L*(hi-lo)<.08:continue
   # Actual external terrain; rail wholly INSIDE owned surface by 0.02..0.08m, not adjacent preserved actor geometry.
   drop=max(v[2]-ground(v[0]-.05*nx,v[1]-.05*ny)for v in(A,lerp(A,B,.5),B))
   if drop>.45:out.append(dict(cell=i,A=A,B=B,inward=[nx,ny],drop=drop))
 return out

def mesh_create():
 base.MESH_DIR=DEST;base.NO_NANITE=tuple(base.NO_NANITE)+(NAME,);m=base.Mesh(29);matpath='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(matpath+'M_W04_Pilot_'+v)for k,v in [('Paver','SidewalkPaver'),('Stone','FoundationStone'),('Oak','WeatheredOak')]};assert all(mats.values())
 def prism(P,bottom,topmat='Paver',side='Stone'):
  v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in (p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom
  for ids in ((0,1,2),(0,2,3)):m.face(topmat,[v[i]for i in ids],cen)
  for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):m.face(side,[v[i]for i in ids],cen)
 for q in cells:
  P=polygon(q);lo=min(ground(*xyz(q,t,v)[:2])for t in(0,.25,.5,.75,1)for v in(0,.5,1));prism(P,min(lo,min(p[2]for p in P))-.14)
 gs=guards();assert gs
 for g in gs:
  A,B=g['A'],g['B'];nx,ny=g['inward'];L=math.dist(A[:2],B[:2]);dx,dy=(B[0]-A[0])/L,(B[1]-A[1])/L
  def v(p,t,h):return(p[0]+nx*t,p[1]+ny*t,p[2]+h)
  for h in(.42,.93):prism([v(A,.02,h+.08),v(B,.02,h+.08),v(B,.08,h+.08),v(A,.08,h+.08)],min(A[2],B[2])+h,'Oak','Oak')
  for t in (0.,max(0,L-.08)):
   t=min(t,max(0,L-.08));a=lerp(A,B,t/L);b=lerp(A,B,min(1,(t+.08)/L));prism([v(a,.02,1.02),v(b,.02,1.02),v(b,.08,1.02),v(a,.08,1.02)],min(a[2],b[2]),'Oak','Oak')
 dyn,slots=base.to_dynamic(m);count=sum(len(p[3])for p in m.parts.values());sm=base.write_static_mesh(NAME,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);return sm,count,gs

def spawn(label,asset,loc,yaw,scale=1.):
 a=sub.spawn_actor_from_class(u.StaticMeshActor,loc,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label(label);a.set_folder_path('C1 Rebuild/02 Rear Courtyard');S(a,'tags',[u.Name('C1_Rebuild_RearInfillV5')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_collision_profile_name('BlockAll');a.set_actor_scale3d(V(scale,scale,scale));return a
report={'status':'INCOMPLETE','action':ACTION,'no_auto_save':True,'preflight_sha256':sha(proofpath),'cells':len(cells),'physical_surface_probes':[],'walking_capsules':[],'seams':[]};A=None

def cleanup():
 if ACTION=='assemble':
  mc.set_static_mesh(old)
  for a in reversed(created):sub.destroy_actor(a)

def finish_physical_checks():
 try:
  assert A and mc.static_mesh.get_path_name().split('.')[0]==guard.NEW;report['guard_revision']=guard.verify_revision(old,mc.static_mesh);assert A.get_component_by_class(u.StaticMeshComponent).static_mesh.get_num_triangles(0)==report['authored_triangles'];only=[a for a in sub.get_all_level_actors()if a!=A]
  def cap(P,Q,label,expected_blocker=None):
   r=u.SystemLibrary.capsule_trace_single(w,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;hit=info(raw);rec=dict(label=label,hit=hit,clear=not bool(raw),expected_blocker=expected_blocker,passed=(not bool(raw))if expected_blocker is None else bool(hit and hit['actor']==expected_blocker));report['walking_capsules'].append(rec)
  for i,q in enumerate(cells):
   for uv in((.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25)):
    x,y,z=xyz(q,*uv);hs=trace(x,y,only,z+.15,z-.15);hc=trace(x,y,only,z+.15,z-.15,True);world=trace(x,y,[],z+.15,z-.15);rec=dict(cell=i,xy=[x,y],z=z,simple=info(hs),complex=info(hc),world=info(world));report['physical_surface_probes'].append(rec);assert all(h and h[9]==A and abs(local(h[5])[2]-z)<.025 for h in(hs,hc,world)),rec
   # Center clearance; cross cells use explicit connected route below.
   if q['owner']=='F4' and q['kind']=='elbow_landing':
    # The elbow has only east entry and south exit; no north destination. Generic 25–75% across Y moved the capsule to y32.76, within .32m of retained old guard face y33.08. Actual centerline y32.46 is .62m from guard and .60m from planned edge, then turns south. The full capsule remains unchanged.
    P=xyz(q,.5,.5);Q=xyz(q,.25,.5);assert abs(P[1]-32.46)<1e-8 and abs(Q[1]-32.16)<1e-8 and 33.08-max(P[1],Q[1])>=.62-1e-8;cap(P,Q,('cell',i,'actual_center_to_south_turn'));report['F4_elbow_geometric_clearance_m']={'center_to_old_guard':.62,'capsule_radius':.35,'center_margin_old_guard':.27,'turn_landing_clear_width_after_8cm_side_guard':1.12,'actual_center_y':32.46}
   elif q['owner']=='F5' and q['kind']=='corner_landing':
    # West entry, south exit; the north edge is intentionally guarded. Old arbitrary sweep into north guard becomes a negative test.
    P,Q=xyz(q,.5,.5),xyz(q,.25,.5);assert abs(P[1]-32.35)<1e-8 and abs(Q[1]-32.05)<1e-8;cap(P,Q,('cell',i,'center_to_south_turn'));cap(xyz(q,.25,.5),xyz(q,.75,.5),('negative_guard',i,'F5_north_edge'),LABEL)
   elif q['owner']=='BenchAccess':
    # These cells are rows along Y; actual walking direction is X (v), not u across the side rail.
    cap(xyz(q,.5,.25),xyz(q,.5,.75),('cell',i,'longitudinal_bench_stair'))
    if i in (24,25,26,27):cap(xyz(q,.25,.5),xyz(q,.75,.5),('negative_guard',i,'intentional_south_side_rail'),LABEL)
   elif q['owner']=='BenchCourt':
    # Exact measured bench collision footprint y31.315..31.92; south guard inner face y30.015. 1.30m unobstructed aisle, no walking through seat.
    bench_min_y=31.62+pre['props'][1]['bounds_cm'][0][0]/100;guard_inner_y=29.935+.08;aisle=bench_min_y-guard_inner_y;assert abs(bench_min_y-31.315)<1e-6 and aisle>=1.29;ay=(bench_min_y+guard_inner_y)/2;z=q['z0'][0];cap((27.95,ay,z),(29.6,ay,z),('cell',i,'actual_clear_bench_aisle'));cap(xyz(cells[i-1],.5,.5),(27.95,ay,z),('bench_aisle','connected_from_stair'));cap(xyz(q,.25,.5),xyz(q,.75,.5),('negative_bench',i,'intentional_occupied_seat'),PROPS['bench']);report['bench_actual_aisle']={'clear_width_m':aisle,'center_y':ay,'bench_front_y':bench_min_y,'guard_inner_y':guard_inner_y,'capsule_diameter_m':.7,'clear_margin_each_side_m':(aisle-.7)/2}
   else:cap(xyz(q,.25,.5),xyz(q,.75,.5),('cell',i))
  # Actual connected centerline transitions across all branch steps, shared ramp, work pad and bench access.
  for route,indices in plan['route_indices'].items():
   for i,j in zip(indices,indices[1:]):
    p0,p1=xyz(cells[i],.5,.5),xyz(cells[j],.5,.5)
    if route=='F4' and (i,j)==(0,1):
     # Actual 1.06m opening at x17.2, central y32.53; avoid artificial diagonal cutting the inside corner.
     seam=(17.2,32.53,(p0[2]+p1[2])/2);cap(p0,seam,(route,i,j,'centered_opening_in'));cap(seam,p1,(route,i,j,'centered_opening_out'))
    else:cap(p0,p1,(route,i,j))
  # Physical side guard probes: actual top beam ray hits courtyard, away from exposed tread surface.
  report['physical_guard_probes']=[]
  for g in report['side_guard_intervals']:
   x,y,z=lerp(g['A'],g['B'],.5);nx,ny=g['inward'];x+=.05*nx;y+=.05*ny;h=trace(x,y,only,z+1.12,z+.70,True);rec=dict(x=x,y=y,z=z,hit=info(h));report['physical_guard_probes'].append(rec);assert h and h[9]==A and abs(local(h[5])[2]-(z+1.01))<.035,rec
  # Actual prop scale, bounds and support; no generic scatter or floating props.
  report['prop_checks']=[];live={a.get_actor_label():a for a in sub.get_all_level_actors()}
  for q in plan['props']:
   a=live[PROPS[q['kind']]];comp=a.get_component_by_class(u.StaticMeshComponent);bb=comp.static_mesh.get_bounding_box();s=a.get_actor_scale3d();scale=q['uniform_scale'];x,y,z=local(a.get_actor_location());assert max(abs(v-scale)for v in(s.x,s.y,s.z))<1e-5 and math.dist((x,y),q['xy'])<.001 and comp.static_mesh.get_path_name().split('.')[0]==q['asset'];rec=dict(kind=q['kind'],xy=[x,y],z=z,scale=scale,bottom=z+bb.min.z*scale/100)
   if q['kind']=='tree':assert abs(z-(ground(x,y)-q['pivot_sink_m']))<.015 and ground(x,y)-rec['bottom']>.05
   else:
    assert abs(rec['bottom']-q['top_z'])<.015;h=trace(x,y,only,q['top_z']+.12,q['top_z']-.12,True);assert h and h[9]==A and abs(local(h[5])[2]-q['top_z'])<.025;rec['support']=info(h)
   report['prop_checks'].append(rec)
  # Verify full old V4 surfaces and unchanged paths using exact saved proof, not merely asset count.
  saved=json.load(open(D/'manual_rear_court_saved.json'))['proof'];assert saved['physical_surface_probes']==225 and saved['walking_capsules']==151;forbid=[a for a in sub.get_all_level_actors()if a!=M]
  for q in saved['surface_records']:
   x,y=q['xy'];z=q['expected_z'];h=trace(x,y,forbid,z+.2,z-.2,True);hworld=trace(x,y,[],z+.2,z-.2,True);assert h and hworld and h[9]==M and hworld[9]==M and abs(local(h[5])[2]-z)<.025 and abs(local(hworld[5])[2]-z)<.025,('retained V4 surface',q,info(h),info(hworld))
  report['retained_main_surface_probes']=225
  # New branch from old main opening, F4/F5 actual thresholds, plus retained closed F5 guard.
  cap((17.8,34.,-4.016011106759317),(17.8,32.6,-4.016011106759317),'actual_opened_F4_main_to_branch')
  for id,q in plan['thresholds'].items():
   a,b=q['actual_seam_1p2m'];x,y,z=lerp(a,b,.5);hs=trace(x,y-.025,[a for a in sub.get_all_level_actors()if a!=F],z+.15,z-.15,True);hn=trace(x,y+.025,only,z+.15,z-.15,True);rec=dict(id=id,old=info(hs),new=info(hn),exact=[x,y,z]);report['seams'].append(rec);assert hs and hs[9]==F and hn and hn[9]==A and abs(local(hs[5])[2]-z)<.025 and abs(local(hn[5])[2]-z)<.025,rec;cap((x,y+.6,z),(x,y-.55,z+.12),('actual_door',id))
  r=u.SystemLibrary.line_trace_single(w,at(25,33.6,-4.5105518),at(25,32.85,-4.5105518),u.TraceTypeQuery.ECC_VISIBILITY,True,forbid,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;assert raw and raw[9]==M,'F5 retained closed guard';report['F5_guard_closed_actual']=True
  failed=[r for r in report['walking_capsules']if not r['passed']];report['walking_capsule_failure_count']=len(failed);report['walking_capsule_failures']=failed;report['positive_capsules_clear']=sum(r['expected_blocker']is None and r['passed']for r in report['walking_capsules']);report['negative_capsules_blocked_as_expected']=sum(r['expected_blocker']is not None and r['passed']for r in report['walking_capsules']);assert report['negative_capsules_blocked_as_expected']==6 and not failed,('actual route obstruction or expected guard/bench failed to block; no save',failed)
  report['status']='REAR_INFILL_V5_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'REAR_INFILL_V5_SAVED_READBACK_PASS';out=D/('rear_infill_v5c_assembled_unsaved.json'if ACTION=='assemble'else'rear_infill_v5c_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(report['physical_surface_probes']),len(report['walking_capsules']))
 except Exception:
  (D/'rear_infill_v5c_physical_error.json').write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8');cleanup();raise
if ACTION=='assemble':
 try:
  sm,count,gs=mesh_create();report.update(authored_triangles=count,side_guard_intervals=gs);A=spawn(LABEL,sm,O,YAW)
  for q in plan['props']:
   asset=u.load_asset(q['asset']);assert asset;bb=asset.get_bounding_box();x,y=q['xy'];scale=q['uniform_scale'];z=ground(x,y)-q['pivot_sink_m'] if q['kind']=='tree'else q['top_z']-bb.min.z/100;spawn(PROPS[q['kind']],asset,at(x,y,z),YAW+q.get('yaw_local_deg',0),scale)
  # Prepare exact new revision LAST, after entire branch, guards and props exist. Swap only this one existing component, no other attribute mutation.
  revision,result=guard.create_revision(old);report['guard_revision']=result;mc.set_static_mesh(revision);assert mc.get_collision_profile_name()=='BlockAll';assert os.environ.get('HOE_C1_REAR_INFILL_DEFER_VERIFY')=='1','root must defer then physically verify before any save';print('REAR INFILL V5 CREATED UNSAVED AWAIT ROOT PHYSICAL CHECK',len(created),count)
 except Exception:
  (D/'rear_infill_v5c_assemble_error.json').write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8');cleanup();raise
else:
 A=by[LABEL];sr=json.load(open(D/'rear_infill_v5c_assembled_unsaved.json'));report.update(authored_triangles=sr['authored_triangles'],side_guard_intervals=sr['side_guard_intervals']);finish_physical_checks()







