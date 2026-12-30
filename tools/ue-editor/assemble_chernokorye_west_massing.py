"""Five owner-approved temporary room-capable blockouts; no auto save. Exact live fit/parts/physical verification; J10 passage kept bare."""
import unreal as u,json,math,os,sys,hashlib,traceback,re
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ART=R/'tools/art/w04/house_catalog_candidate';P=DOC/'chernokorye-west-massing-v3.json';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ.get('HOE_C1_WEST_MASS_ACTION','preflight');assert ACTION in('preflight','assemble','readback');assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='AAE3C3166F18CF5D2EAC6E5C72C430883B0A3C133082D3996A5D53128CAC8530';plan=json.load(open(P));assert len(plan['lots'])==5
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();assert sha(D/'lower_posad_stage2_candidate_survey.json')==plan['survey_sha256'] and sha(D/'manual_west_t_saved.json')==plan['west_saved_proof_sha256'];west=json.load(open(D/'manual_west_t_saved.json'));assert west['status']=='WEST_T_EXPLICIT_SAVE_PASS';
for folder,expected in plan['source_manifest_hashes'].items():assert sha(ART/folder/'manifest.json')==expected
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());orig_names={a.get_name()for a in orig};labels={a.get_actor_label():a for a in orig};assert all(k in labels for k in ('C1WestT_Market','C1WestT_Surface','C1WestT_Curbs','C1WestT_HauliersStub','C1Pilot_Street','C1Stage2A_EastStreet'));existing=[a for a in orig if a.get_actor_label().startswith('C1WestMass_')];assert (ACTION=='readback' and len(existing)==39)or(ACTION!='readback' and not existing);base_orig=[a for a in orig if a not in existing];land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land];created=[]
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),impact_xyz=local(h[5]),normal=str(h[6]))if h and h[9]else None
cache={}
def ground(x,y):
 k=(round(x,7),round(y,7))
 if k not in cache:
  h=trace(x,y,ign+created);assert h and h[9]in land,('Landscape missing',x,y);cache[k]=local(h[5])[2]
 return cache[k]
TR={}
for q in west['proof']['surface_records']:
 for v in q['union']:
  if v['kind']=='Paver':TR[(v['cell'],v['triangle'])]=v['vertices']
def atx(v,x):
 out=[]
 for p,q in zip(v,v[1:]+v[:1]):
  if min(p[0],q[0])-1e-8<=x<=max(p[0],q[0])+1e-8 and abs(q[0]-p[0])>1e-8:
   t=(x-p[0])/(q[0]-p[0]);out.append((p[1]+t*(q[1]-p[1]),p[2]+t*(q[2]-p[2])))
 return out
def edge(x,side):
 candidates=[(y,z)for v in TR.values()for y,z in atx(v,x)if(y>12.4 if side>0 else y<12.4)];assert candidates,x;y,z=(max if side>0 else min)(candidates,key=lambda p:p[0]);a=labels['C1WestT_Surface'];h=trace(x,y-.025*side,[q for q in orig if q!=a],z+.15,z-.15);assert h and h[9]==a and abs(local(h[5])[2]-z)<.035,('actual existing sidewalk endpoint',x,y,z,info(h));return y,z
# Exact source reviewed and imported assets. No substitute, scale, material or collision edits on original asset.
imports={f:json.load(open(ART/f/'UE_import_validation.json',encoding='utf-8-sig'))for f in ('LowerPosadBlockoutCatalog','VariedPosadKit')};assert imports['LowerPosadBlockoutCatalog']['new_asset_count']==60 and imports['LowerPosadBlockoutCatalog']['map_saved']==False and imports['LowerPosadBlockoutCatalog']['actor_changes']==0;assert all(i['status'].startswith('IMPORT PASS')and i['source_to_ue_axis']=={'x':1,'y':-1,'z':1,'meters_to_cm':100}for i in imports.values());assets={};report={'action':ACTION,'map':w.get_path_name(),'lot_count':5,'placeholder_only':True,'terrain_probes':0,'actual_roots':{},'approaches':{},'mesh_triangles':{},'parts_verified':[]}
for q in plan['lots']:
 im=imports[q['catalog_folder']];parts=im['parts'];
 if q['catalog_folder']=='LowerPosadBlockoutCatalog':
  pm=im['placement_manifest'][q['asset_key']];assert pm['catalog_code']==q['catalog'] and pm['footprint_cm']==[100*x for x in q['footprint_m']] and pm['source_pivot_cm']==[0,0,0] and pm['front_ue_axis']=='-Y' and pm['floor_levels_cm']==[round(100*x,4)for x in q['floor_levels_m']] and pm['stair_reserve_boxes_cm'];
  if q['catalog']=='J10':assert pm['clear_carriage_passage_cm']==[240.,260.,1400.] and pm['source_full_depth_clear_rays']==1200
  for d in q['doors']:
   px,py,pz=d['door_local'];assert any(abs(v['clear_width_cm']-100*d['width_m'])<.01 and abs(v['clear_height_cm']-100*d['height_m'])<.01 and v['source_side']==1 for v in pm['portal_clear_envelopes']),d
 for ps in q['source_parts']:
  n=ps['name'];v=parts[n];m=u.load_asset(v['asset']);assert m and m.get_num_triangles(0)==v['triangles'];bb=m.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(actual,v['bounds_cm']))<.25;assert not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled');
  if 'collision_proxy'in v:assert G(m,'complex_collision_mesh').get_path_name()==v['collision_proxy']
  assets[n]=(m,v);report['parts_verified'].append(n)
assert len(report['parts_verified'])==34
# Exact current terrain, whole source boxes and rear court + approach; no resizing/rotating to dodge obstacle.
def fr(a,b,step=1.):n=max(1,math.ceil((b-a)/step));return [a+(b-a)*i/n for i in range(n+1)]
def pose(q,x,y):
 X,Y,Z=q['root_local_xyz'];side=1 if q['yaw_world_deg']<180 else -1;return X+side*x,Y+side*y
prepared=[]
for q in plan['lots']:
 W,L=q['footprint_m'];X,Y,oldz=q['root_local_xyz'];side=1 if q['yaw_world_deg']<180 else -1;front=q['front_y'];samples=[]
 for a in fr(-W/2,W/2):
  for b in sorted(set(fr(-L/2,L/2)+fr(L/2,L/2+3.5))):
   x,y=pose(q,a,b);g=ground(x,y);report['terrain_probes']+=1
   if b<=L/2+1e-8:samples.append(g)
   if ACTION!='readback':
    h=trace(x,y,[]);assert h and (h[9]in land or abs(local(h[5])[2]-g)<.05),('whole parcel or rear court occupied',q['id'],x,y,info(h))
 z=max(samples)+.055;assert abs(z-oldz)<=.10 and max(samples)-min(samples)<=1.53,('actual whole parcel fit',q['id'],z,oldz,max(samples)-min(samples));report['actual_roots'][q['id']]=[X,Y,z];prepared.append((q,z,side))
# Cells use physical exact triangulation. No generic slab under J10 through-lane; supports entirely outside [-3.49,-1.09].
cells={q['id']:[]for q,z,side in prepared}
def add(q,kind,A,B,Z0,Z1):
 rec=dict(kind=kind,A=A,B=B,z0=Z0,z1=Z1);cells[q['id']].append(rec)
def rect(q,kind,x0,x1,y0,y1,z):add(q,kind,[[x0,y0],[x1,y0]],[[x0,y1],[x1,y1]],[z,z],[z,z])
def split_rect(q,kind,x0,x1,y0,y1,z):
 for x,X in zip(fr(x0,x1),fr(x0,x1)[1:]):
  for y,Y in zip(fr(y0,y1),fr(y0,y1)[1:]):rect(q,kind,x,X,y,Y,z)
def normrect(q,kind,a0,a1,b0,b1,z):
 A=[pose(q,a,b0)for a in(a0,a1)];B=[pose(q,a,b1)for a in(a0,a1)];add(q,kind,A,B,[z,z],[z,z])
def ramp_to_edge(q,x0,x1,yend,zend,side,kind):
 # Subdivide exact actual paver edge and fitted terrain. End line fixed; no overlap into accepted pavers.
 xs=fr(x0,x1,.45)
 for x,X in zip(xs,xs[1:]):
  ey,ez=edge(x,side);EY,EZ=edge(X,side);assert side*(yend-ey)>=.15 and side*(yend-EY)>=.15
  for i in range(4):
   a,b=i/4,(i+1)/4;A=[[x,ey+(yend-ey)*a],[X,EY+(yend-EY)*a]];B=[[x,ey+(yend-ey)*b],[X,EY+(yend-EY)*b]];Z0=[ez+(zend-ez)*a,EZ+(zend-EZ)*a];Z1=[ez+(zend-ez)*b,EZ+(zend-EZ)*b];add(q,kind,A,B,Z0,Z1)
 return max(abs(zend-edge(x,side)[1])/abs(yend-edge(x,side)[0])*100 for x in xs)
for q,z,side in prepared:
 W,L=q['footprint_m'];X,Y,_=q['root_local_xyz'];front=q['front_y'];threshold=z+.2;ranges=[(-W/2,W/2)]if q['catalog']!='J10'else[(-W/2,-3.49),(-1.09,W/2)]
 for a0,a1 in ranges:
  for a,A in zip(fr(a0,a1),fr(a0,a1)[1:]):
   for b,B in zip(fr(-L/2,L/2),fr(-L/2,L/2)[1:]):normrect(q,'Bearing',a,A,b,B,z-.015)
 appr=[]
 for door in q['doors']:
  dx,dy,_=door['door_local'];kind=door['kind'];
  if kind=='carriage through passage':continue
  if q['catalog']=='D5':
   half=door['width_m']/2+.08;grade=ramp_to_edge(q,dx-half,dx+half,front,threshold,side,'CargoRamp');assert grade<=12.5,('cargo ramp too steep',q['id'],grade);appr.append(dict(kind='cargo_ramp',x=dx,grade=grade,threshold=threshold));continue
  if q['id']=='WT_S1_E6':
   p=q['parallel_stair_reserve'];N=p['stairs_steps'];x0,x1=p['landing_lower_x'];u0,u1=p['landing_upper_x'];y0,y1=front,front+1.38;base=max(ground(x,y)for x in(x0,x1)for y in(y0,y1))+.055;rise=(threshold-base)/N;assert .07<=rise<=.17;rect(q,'Landing',x0,x1,y0,y1,base)
   for i in range(N):rect(q,'Tread',x1+i*.26,x1+(i+1)*.26,y0,y1,base+(i+1)*rise)
   rect(q,'Landing',u0,u1,y0,y1,threshold);grade=ramp_to_edge(q,x0,x1,y1,base,side,'Approach');assert grade<=12.5,('E6 parallel approach exceeds fit',grade);appr.append(dict(kind='parallel',steps=N,riser=rise,tread=.26,lower_grade=grade,threshold=threshold));continue
  # North pedestrian stair: exact live ground-dependent step count; landings ≥1.2m, no narrowing existing sidewalk.
  width=1.38;xx=(dx-width/2,dx+width/2);upper=front-side*1.2;choice=None
  for N in range(1,11):
   start=upper-side*N*.26;es=[edge(x,side)for x in xx]
   if min(side*(start-y)for y,z0 in es)<.35:continue
   base=max(max(ground(x,start)for x in xx)+.055,max(z0 for y,z0 in es));rise=(threshold-base)/N;grade=max(abs(base-z0)/abs(start-y)*100 for y,z0 in es)
   if .065<=rise<=.17 and grade<=12.5:choice=(N,start,base,rise,grade);break
  assert choice,('north exact stairs/ramp unsuitable',q['id'],dx);N,start,base,rise,grade=choice;ramp_to_edge(q,*xx,start,base,side,'Approach')
  for i in range(N):rect(q,'Tread',*xx,*sorted((start+side*i*.26,start+side*(i+1)*.26)),base+(i+1)*rise)
  rect(q,'Landing',*xx,*sorted((upper,front)),threshold);appr.append(dict(kind='straight',steps=N,riser=rise,tread=.26,grade=grade,threshold=threshold))
 report['approaches'][q['id']]=appr
# Preflight exact actual support every cell incl approach center and edges; no collision overlap with old supports except exact terminal seam.
def lerp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
def sample_cell(q,a,b):
 A,B=q['A'],q['B'];z0,z1=q['z0'],q['z1'];weights=(1-a,a-b,b,0)if a>=b else(1-b,0,a,b-a);pts=[A[0],B[0],B[1],A[1]];z=[z0[0],z1[0],z1[1],z0[1]];return [sum(w*p[i]for w,p in zip(weights,pts))for i in(0,1)],sum(w*h for w,h in zip(weights,z))
for id,qs in cells.items():
 for q in qs:
  for a,b in((.15,.15),(.5,.3),(.75,.85)):
   p,z=sample_cell(q,a,b);g=ground(*p);assert z-g>=-.02 and z-g<=1.65,('actual support cell underground or excessive',id,q['kind'],p,z,g)
   if ACTION!='readback':
    h=trace(*p,[]);assert h and (h[9]in land or abs(local(h[5])[2]-g)<.05),('support overlaps existing actor',id,q['kind'],p,info(h))
if ACTION!='readback':assert dirty()==([],[])and {a.get_name()for a in sub.get_all_level_actors()}==orig_names;(D/'west_massing_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST MASSING PREFLIGHT PASS',report['terrain_probes'])
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_WEST_MASS_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_WEST_MASS_RAIL_VERIFIED')=='1'and os.environ.get('HOE_C1_WEST_MASS_DEFER_VERIFY')=='1'
 sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR='/Game/HOE/World/West/Chernokorye/RebuildPilot/WestMassing';mat=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_FoundationStone');paver=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_SidewalkPaver');assert mat and paver
 tag=u.Name('C1_Rebuild_Temporary_WestMassing_20261230')
 def spawn(label,asset,loc,yaw,profile,mobility):
  a=sub.spawn_actor_from_class(u.StaticMeshActor,loc,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label('C1WestMass_'+label);a.set_folder_path('C1 Rebuild/04 Temporary West Massing');S(a,'tags',[tag]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_mobility(u.ComponentMobility.MOVABLE if mobility=='MOVABLE'else u.ComponentMobility.STATIC);comp.set_collision_profile_name(profile);a.set_actor_scale3d(V(1,1,1));return a
 def supports(q):
  id=q['id'];mesh=base.Mesh(29);name='SM_W04_WestMassing_'+id+'_Fit';assert not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+'/'+name)
  for x in cells[id]:
   xy=[x['A'][0],x['B'][0],x['B'][1],x['A'][1]];z=[x['z0'][0],x['z1'][0],x['z1'][1],x['z0'][1]];bottom=min(min(ground(*p)for p in xy)-.10,min(z)-.08);v=[tuple(100*k for k in(*p,vz))for p,vz in zip(xy,z)]+[tuple(100*k for k in(*p,bottom))for p in xy];cen=tuple(sum(p[i]for p in v)/8 for i in (0,1,2));kind='Stone'if x['kind']=='Bearing'else 'Paver'
   for tri in((0,1,2),(0,2,3)):mesh.face(kind,[v[i]for i in tri],cen)
   for tri in((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Stone',[v[i]for i in tri],cen)
  assert u.EditorAssetLibrary.make_directory(base.MESH_DIR)or u.EditorAssetLibrary.does_directory_exist(base.MESH_DIR);report['mesh_triangles'][id]=sum(len(p[3])for p in mesh.parts.values());base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,{'Stone':mat,'Paver':paver},slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);n=ed.get_nanite_settings(sm);S(n,'enabled',False);ed.set_nanite_settings(sm,n,True);ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);return spawn(id+'_Foundation',sm,O,YAW,'BlockAll','STATIC')
 try:
  for q,z,side in prepared:
   supports(q);yaw=q['yaw_world_deg'];
   for ps in q['source_parts']:
    n=ps['name'];mesh,rec=assets[n];px,py,pz=rec['relative_pivot_cm'];x,y=pose(q,px/100,py/100);adj=90 if n.endswith('_DoorFront')else -90 if n.endswith('_DoorRear')else 0;spawn(q['id']+'_'+n.split('_')[-1],mesh,at(x,y,z+pz/100),yaw+adj,rec['component_profile'],rec['mobility'])
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise
# Delayed real physical proof, independent saved readback, no auto save or UE lifecycle.
def verify():
 current={a.get_actor_label():a for a in sub.get_all_level_actors()};records=[];caps=[];counts={};expected=report['mesh_triangles']if ACTION=='assemble'else json.load(open(D/'west_massing_saved.json'))['proof']['mesh_triangles']
 def capsule(A,B,label):
  rr=u.SystemLibrary.capsule_trace_single(w,at(*A),at(*B),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=rr[1]if isinstance(rr,tuple)else rr;raw=h.to_tuple()if h and h.to_tuple()[0]else None;rec=dict(label=label,clear=not bool(raw),hit=info(raw));caps.append(rec);report['capsules']=caps;assert not raw,('actual portal or lane capsule blocked',rec)
 for q,z,side in prepared:
  id=q['id'];f=current['C1WestMass_'+id+'_Foundation'];sm=f.get_component_by_class(u.StaticMeshComponent).static_mesh;counts[id]=sm.get_num_triangles(0);assert counts[id]==expected[id],('foundation LOD0 triangle mismatch',id,counts[id],expected[id]);only=[a for a in sub.get_all_level_actors()if a!=f]
  for i,b in enumerate(cells[id]):
   p,h=sample_cell(b,.7,.25);hs=trace(*p,only,h+.2,h-.2);hc=trace(*p,only,h+.2,h-.2,True);rec=dict(id=id,cell=i,kind=b['kind'],xy=p,expected=h,simple=info(hs),complex=info(hc));records.append(rec);report['surface_records']=records;assert all(v and v[9]==f and abs(local(v[5])[2]-h)<.035 for v in(hs,hc)),('actual support top mismatch',rec)
   if b['kind']!='Bearing':top=trace(*p,[],h+.20,h-.20);assert top and top[9]==f and abs(local(top[5])[2]-h)<.035,('entrance surface occupied',id,i,info(top))
  for ps in q['source_parts']:
   n=ps['name'];mesh,rec=assets[n];a=current['C1WestMass_'+id+'_'+n.split('_')[-1]];comp=a.get_component_by_class(u.StaticMeshComponent);px,py,pz=rec['relative_pivot_cm'];x,y=pose(q,px/100,py/100);expect=(x,y,z+pz/100);assert comp.static_mesh==mesh and math.dist(local(a.get_actor_location()),expect)<.01 and math.dist((a.get_actor_scale3d().x,a.get_actor_scale3d().y,a.get_actor_scale3d().z),(1,1,1))<1e-7
  for d in q['doors']:
   if d['kind']=='carriage through passage':continue
   x,y,_=d['door_local'];h=z+.2;capsule((x,y-side*.55,h+1.12),(x,y+side*.65,h+1.12),(id,d['kind'],'front'))
  if q['catalog']=='J10':
   # Ground-level real lane, no foundation under its full cross-section, no floor slab under portal.
   lane=q['lane'];X,Y,_=q['root_local_xyz'];L=q['footprint_m'][1];xx=X-2.29
   for off in (-.7,0.,.7):
    pts=[]
    for y in fr(Y-L/2-.6,Y+L/2+.6,.75):
     x=xx+off;g=ground(x,y);assert not trace(x,y,only,g+2.6,g-.20),('J10 bearing in open lane',x,y);pts.append((x,y,g+1.12))
    for A,B in zip(pts,pts[1:]):capsule(A,B,(id,'J10 actual open ground passage',off))
   report['J10_open_lane_actual']=True
 report.update(actual_lod0_triangles=counts,physical_surface_probes=len(records),portal_and_lane_capsules=len(caps),all_parts_unit_scale=True,all_five_blockouts_certified=True)
if ACTION=='readback':verify();assert dirty()==([],[])and {a.get_name()for a in sub.get_all_level_actors()}==orig_names;(D/'west_massing_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST MASSING SAVED READBACK PASS')
if ACTION=='assemble':
 def finish_physical_checks():
  try:verify();assert orig_names.issubset({a.get_name()for a in sub.get_all_level_actors()}) and len(created)==39;report['assembled_unsaved']=True;(D/'west_massing_assembled_unsaved.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST MASSING ASSEMBLED UNSAVED PASS',len(created))
  except Exception:
   (D/'west_massing_error.json').write_text(json.dumps(dict(report=report,trace=traceback.format_exc()),indent=2),encoding='utf8')
   for a in reversed(created):sub.destroy_actor(a)
   raise
 print('WEST MASSING CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL CHECK',len(created))
