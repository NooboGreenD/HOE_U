"""Staged East quartet manual assembly, defaults to read-only actual preflight.
Requires explicit root coordination and owner-approved visual benchmark. Not a city generator.
Actions: preflight (default, no actor/asset/save); assemble (explicit candidate only, validate but DO NOT save); save separate reviewed session manually.
"""
import unreal as u,math,json,os,sys,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';SRC=R/'tools/art/w04/house_catalog_candidate/DenseRowKit'
ACTION=os.environ.get('HOE_C1_STAGE2A_ACTION','preflight');assert ACTION in ('preflight','assemble');assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;theta=math.radians(YAW);c,s=math.cos(theta),math.sin(theta)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());orig_names={a.get_name() for a in orig};pilot=[a for a in orig if a.get_actor_label().startswith('C1Pilot_')];assert len(pilot)>=75 and not any(a.get_actor_label().startswith('C1Stage2A_') for a in orig)
oldroad=next(a for a in pilot if a.get_actor_label()=='C1Pilot_Street');assert G(oldroad,'last_build_valid');oldsp=G(oldroad,'path_spline');end=local(oldsp.get_location_at_spline_point(oldsp.get_number_of_spline_points()-1,u.SplineCoordinateSpace.WORLD));assert math.hypot(end[0]-33.,end[1]-12.4)<.02,end
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land]
def dirty():return [p.get_path_name() for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())]
assert not dirty(),'Preflight requires a saved clean candidate, never overlap user/agent work.'
assert hashlib.sha256((DOC/'chernokorye-lower-posad-stage2-porch-options.json').read_bytes()).hexdigest().upper()=='C86F5CC1A8D9CF3C341CE34222EF905029A7B31C6C92AD16FC49A0548C4B4939'
plan=json.load(open(DOC/'chernokorye-lower-posad-stage2-porch-options.json',encoding='utf8'));rep=json.load(open(SRC/'UE_import_validation.json',encoding='utf8'));manifest=json.load(open(SRC/'manifest.json',encoding='utf8'));assert len(plan)==4 and rep['source_to_ue_axis']['y']==-1
parts=rep['parts'];fam={'A':'SM_W04_DenseResidence_A','B':'SM_W04_DenseCraftHome_B'};report={'action':ACTION,'map':w.get_path_name(),'houses':[],'road':{},'saved':False};created=[]
def trace(x,y,ignore,zhi=180,zlo=-180,complex_trace=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,zhi*100),p+V(0,0,zlo*100),u.TraceTypeQuery.ECC_VISIBILITY,complex_trace,ignore,u.DrawDebugTrace.NONE,True);h=r[1] if isinstance(r,tuple) else r;return h.to_tuple() if h and h.to_tuple()[0] else None
def ground(x,y):
 h=trace(x,y,ign+created);assert h and h[9] in land;return local(h[5])[2]
def frame(q):
 X,Y,Z=q['root_local_xyz'];t=math.radians(q['yaw_world_deg']-YAW);a,b=math.cos(t),math.sin(t)
 return lambda x,y:(X+x*a-y*b,Y+x*b+y*a)
def clear_ground(x,y):
 z=ground(x,y);top=trace(x,y,[]);assert top;topz=local(top[5])[2];assert top[9] in land or topz-z<.08,('actual top blocker',x,y,top[9].get_actor_label(),topz-z);return z
# Exact source scales and candidate roof/door art only. C4/D5 deliberately not substituted here.
# Analytically smooth authored custom tangents, no linear kink or native limit weakening.
sys.path.insert(0,str(R/'tools/ue-editor'));import chernokorye_stage2a_road_curve as east_curve
curve_proof=east_curve.check();assert curve_proof['min_analytic_radius_m']>14 and curve_proof['resampled_min_radius_m']>14
curve_data=east_curve.stations(.65);roadpts=[]
for Q in curve_data:
 x,y=Q['p'];dx,dy=Q['leave'];L=math.hypot(dx,dy);ux,uy=dx/L,dy/L;heights=[ground(x-uy*off,y+ux*off)for off in(-3.6,0,3.6)];assert abs(heights[-1]-heights[0])/7.2<=.10;roadpts.append((x,y,heights[1]))
assert all(abs(b[2]-a[2])/math.hypot(b[0]-a[0],b[1]-a[1])<=.125 for a,b in zip(roadpts,roadpts[1:]));assert abs(roadpts[0][2]-end[2])<.025,(roadpts[0],end)
# Actual Z-grade estimates are tangent direction only; native terrain fit still surveys center/edges.
roadgrades=[]
for i in range(len(roadpts)):
 A=roadpts[max(0,i-1)];B=roadpts[min(len(roadpts)-1,i+1)];roadgrades.append((B[2]-A[2])/math.hypot(B[0]-A[0],B[1]-A[1]))
def tangent_world(d,grade):dx,dy=d;return V(100*(dx*c-dy*s),100*(dx*s+dy*c),100*math.hypot(dx,dy)*grade)
report['road']={'points':roadpts,'curve_proof':curve_proof,'width_m':4.8,'shoulder_m':1.2,'old_endpoint':end,'max_grade_pct':max(abs(b[2]-a[2])/math.hypot(b[0]-a[0],b[1]-a[1])*100 for a,b in zip(roadpts,roadpts[1:]))}
prepared=[]
for q in plan:
 key=q['id'][-1];W,L=map(float,q['whole_dimensions_m']);assert manifest[fam[key]]['footprint_m']==[W,L] and q['scale']==[1,1,1];pos=frame(q);nx,ny=math.ceil(W),math.ceil(L)
 vals=[clear_ground(*pos(-W/2+W*i/nx,-L/2+L*j/ny))for i in range(nx+1)for j in range(ny+1)]
 court=[clear_ground(*pos(-W/2+W*i/nx,L/2+3.5*j/4))for i in range(nx+1)for j in range(5)]
 z=max(vals)+.055;assert abs(z-q['root_local_xyz'][2])<.09 and max(vals)-min(vals)<1.8,(q['id'],z,max(vals)-min(vals));threshold=z+.20;d=2.38 if key=='A' else 2.66;front=-L/2;steps=q['steps'];isnear='_N' in q['id'];pocket=1.7 if isnear else 2.4+q['shift_back_m'];tread=.26
 if isnear:
  ax=d-.6-steps*tread;ay=front-.70;base=ground(*pos(ax,ay));approach=ground(*pos(ax-1.2,front-pocket))+.12;assert abs(base-approach)/1.2<=.10,('base wedge grade',q['id'],base,approach)
  for xx in (ax-1.2,ax,d):
   for yy in (front,front-pocket):clear_ground(*pos(xx,yy))
  assert ax-1.2>=-W/2+.03 and d+.6<=W/2-.03
 else:
  ax=d;ay=front-pocket;base=ground(*pos(ax,ay))+.12;approach=base;assert steps*tread+1.2<=pocket+.001
  for xx in (d-.69,d+.69):
   for yy in (front,front-pocket):clear_ground(*pos(xx,yy))
 rise=threshold-base;assert rise>0 and rise/steps<=.17,('actual riser exceeds authored bound',q['id'],rise/steps)
 prepared.append((q,pos,z,min(vals),threshold,d,front,steps,base,approach,ax,ay,pocket));report['houses'].append(dict(id=q['id'],actual_root_z=z,terrain_relief=max(vals)-min(vals),court_relief=max(court)-min(court),steps=steps,riser=rise/steps,tread=tread,front_pocket=pocket,method=q['method']))
assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==orig_names
(D/'manual_posad_stage2a_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE STAGE2A ACTUAL PREFLIGHT PASS',len(prepared),report['road']['max_grade_pct'])
if ACTION=='assemble':
 # No asset or level saves from this script. Only explicit approved assemble may write unsaved candidate objects.
 assert os.environ.get('HOE_C1_STAGE2A_OWNER_VISUAL_APPROVED')=='1' and os.environ.get('HOE_C1_STAGE2A_RAIL_EXCLUSION_VERIFIED')=='1'
 sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as meshbase
 meshbase.MESH_DIR='/Game/HOE/World/West/Chernokorye/RebuildPilot/Stage2A';name='SM_W04_Stage2A_FittedStone';assert not u.EditorAssetLibrary.does_asset_exist(meshbase.MESH_DIR+'/'+name)
 MATPATH='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/'
 mats={k:u.load_asset(MATPATH+'M_W04_Pilot_'+k)for k in ('RoadCobble','SidewalkPaver','FoundationStone','WarmPlaster','WeatheredOak')};assert all(mats.values());STONE=mats['FoundationStone']
 support=meshbase.Mesh(29);checks=[];threshold_regions=[];threshold_actors={};FOLDER='C1 Rebuild/02A East Manual Quartet'
 def spawn(label,asset,p,yaw,profile='BlockAll',movable=False):
  m=u.load_asset(asset) if isinstance(asset,str) else asset;assert m;a=sub.spawn_actor_from_class(u.StaticMeshActor,p,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label('C1Stage2A_'+label);a.set_folder_path(FOLDER);S(a,'tags',[u.Name('C1_Rebuild_Stage2A_20261229')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(m);comp.set_mobility(u.ComponentMobility.MOVABLE if movable else u.ComponentMobility.STATIC);comp.set_collision_profile_name(profile);a.set_actor_scale3d(V(1,1,1))
  if label!='FittedStone':
   for i,slot in enumerate(G(m,'static_materials')):
    k=str(G(slot,'material_slot_name'))
    if 'Lime' in k:comp.set_material(i,mats['WarmPlaster'])
    elif 'OakDark' in k or k=='Beam':comp.set_material(i,mats['WeatheredOak'])
  return a
 def prism(pos,x0,x1,y0,y1,top,bottom):
  # top is four seam-matched corner elevations; bottom below actual min terrain.
  xy=[pos(x0,y0),pos(x1,y0),pos(x1,y1),pos(x0,y1)];P=[tuple(100*q for q in (*p,z))for p,z in zip(xy,top)]+[tuple(100*q for q in (*p,bottom))for p in xy];ctr=tuple(sum(v[i]for v in P)/8 for i in range(3))
  assert min(top)>bottom
  for ids in ((0,1,2),(0,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):support.face('Stone',[P[i]for i in ids],ctr)
 def platform(pos,x0,x1,y0,y1,top,kind,owner):
  low=min(ground(*pos(x,y))for x in (x0,(x0+x1)/2,x1)for y in (y0,(y0+y1)/2,y1))-.14;prism(pos,x0,x1,y0,y1,[top]*4,min(low,top-.10));checks.append(dict(xy=pos((x0+x1)/2,(y0+y1)/2),z=top,kind=kind,owner=owner))
 def buildhouse(P):
  q,pos,z,low,threshold,d,front,steps,base,approach,ax,ay,pocket=P;X,Y,_=q['root_local_xyz'];key=q['id'][-1];W,L=q['whole_dimensions_m'];yaw=q['yaw_world_deg'];isnear='_N' in q['id'];nx,ny=math.ceil(W),math.ceil(L)
  # Fit independent stone bearing grid, same top datum, bottom contact every cell. No Landscape edits.
  for i in range(nx):
   for j in range(ny):platform(pos,-W/2+W*i/nx,-W/2+W*(i+1)/nx,-L/2+L*j/ny,-L/2+L*(j+1)/ny,z-.015,"bearing",q["id"])
  for part in manifest[fam[key]]['parts']:
   r=parts[part['name']];px,py,pz=r['relative_pivot_cm'];x,y=pos(px/100,py/100);adj=90 if part['name'].endswith('DoorFront') else -90 if part['name'].endswith('DoorRear') else 0;spawn(q['id']+'_'+part['name'].split('_')[-1],r['asset'],at(x,y,z+pz/100),yaw+adj,r['component_profile'],r['mobility']=='MOVABLE')
  for ti,b in enumerate(rep['threshold_simple_collision_boxes'][fam[key]]):
   cx,cy,cz=b['center_cm'];ex,ey,ez=b['extent_cm'];top=z+(cz+ez)/100;x0,x1=(cx-ex)/100,(cx+ex)/100;y0,y1=(cy-ey)/100,(cy+ey)/100;px,py=pos(cx/100,cy/100)
   # Exact source threshold boxes as independent Engine cube primitives; do not cook tiny faces in the combined terrain mesh.
   cube=u.load_asset('/Engine/BasicShapes/Cube');assert cube;bb=cube.get_bounding_box();assert all(abs(v-50.)<.01 for v in (bb.max.x,bb.max.y,bb.max.z,-bb.min.x,-bb.min.y,-bb.min.z))
   tid=q['id']+('_ThresholdRear' if cy>0 else '_ThresholdFront')+'_%02d'%ti;assert tid not in threshold_actors
   th=spawn(tid,cube,at(px,py,z+cz/100),yaw,'BlockAll');tc=th.get_component_by_class(u.StaticMeshComponent);tc.set_material(0,STONE);th.set_actor_scale3d(V(ex/50.,ey/50.,ez/50.));threshold_actors[tid]=th
   threshold_regions.append(dict(owner=q['id'],id=tid,corners=[pos(x0,y0),pos(x1,y0),pos(x1,y1),pos(x0,y1)],z=top,center_cm=[cx,cy,cz],extent_cm=[ex,ey,ez],yaw=yaw,expected_world_center=[at(px,py,z+cz/100).x,at(px,py,z+cz/100).y,at(px,py,z+cz/100).z]));checks.append(dict(xy=(px,py),z=top,kind='threshold',owner=q['id'],threshold_id=tid))
  rise=threshold-base
  if isnear:
   # Whole setback-width approach pad, longitudinal ≤10% ramp, then stairs parallel to facade.
   ly0=front-pocket;ly1=front;prism(pos,ax-1.2,ax,ly0,ly1,[approach,base,base,approach],min(approach,base,ground(*pos(ax-1.2,ly0)),ground(*pos(ax,ly1)))-.15);checks.append(dict(xy=pos(ax-.6,(ly0+ly1)/2),z=(approach+base)/2,kind="approach_ramp",owner=q["id"]))
   for i in range(steps):platform(pos,ax+i*.26,ax+(i+1)*.26,front-1.39,front-.01,base+rise*(i+1)/steps,"tread",q["id"])
   platform(pos,d-.6,d+.6,front-1.39,front-.01,threshold,"landing",q["id"])
  else:
   for i in range(steps):platform(pos,d-.69,d+.69,front-pocket+i*.26,front-pocket+(i+1)*.26,base+rise*(i+1)/steps,"tread",q["id"])
   platform(pos,d-.69,d+.69,front-pocket+steps*.26,front,threshold,"landing",q["id"])
 try:
  res=u.HOEForgeboxRoadSectionAuthoring.create_road_profile(u.HOERoadProfileKind.COBBLED_INTERCITY,at(*roadpts[0]));road=res[0] if isinstance(res,tuple) else res;assert road;created.append(road);road.set_actor_label('C1Stage2A_EastStreet');road.set_folder_path(FOLDER);S(road,'tags',[u.Name('C1_Rebuild_Stage2A_20261229')]);S(road,'rebuild_on_construction',False);sp=G(road,'path_spline');sp.clear_spline_points(False)
  for i,P in enumerate(roadpts):sp.add_spline_point(at(*P),u.SplineCoordinateSpace.WORLD,False);sp.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False);sp.set_tangents_at_spline_point(i,tangent_world(curve_data[i]["arrive"],roadgrades[i]),tangent_world(curve_data[i]["leave"],roadgrades[i]),u.SplineCoordinateSpace.WORLD,False)
  sp.update_spline();profile=G(oldroad,'profile');S(profile,'left_fence',False);S(profile,'right_fence',False);S(profile,'road_lamps',False);S(road,'profile',profile);S(road,'terrain_fit',G(oldroad,'terrain_fit'))
  for k in ('carriageway_material','left_shoulder_material','right_shoulder_material'):
   assert G(oldroad,k)==mats['RoadCobble'];S(road,k,mats['RoadCobble'])
  road.rebuild_road();assert G(road,'last_build_valid'),G(road,'generation_status');assert G(road.survey_road(False),'valid');assert G(road,'road_mesh').get_num_sections()==3
  for q in prepared:buildhouse(q)
  # Match V2 dark pavers across the exact x33 seam. Preserve 1.2m clear shoulder, wider first entry strip tapers outside carriageway; no overlay on porch stairs.
  def side_row(i):
   x,y,z=roadpts[i]
   dx,dy=curve_data[i]['leave'];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L
   def pt(d):return x+nx*d,y+ny*d
   return pt
  for i in range(len(roadpts)-1):
   A,B=side_row(i),side_row(i+1)
   for side,oldedge in ((-1,5.3),(1,6.0)):
    def outer(j):
     x,y,_=roadpts[j];taper=3.6+(oldedge-3.6)*max(0.,1.-(x-33.)/3.)
     # Curve bends away from near row by at most .701m: bridge to original porch shoulder without moving any home.
     shift=(x-36)*(-east_curve.U[1])+(y-11.8)*east_curve.U[0] if x<=47. else 0.
     return max(taper,3.6+max(0.,shift) if side==-1 else 3.6)
    p=[A(side*2.4),B(side*2.4),B(side*outer(i+1)),A(side*outer(i))]
    v=[(100*x,100*y,100*(ground(x,y)+.12))for x,y in p]
    for tri in ((0,1,2),(0,2,3)):support.face('Paver',[v[k]for k in tri],(sum(q[0]for q in v)/4,sum(q[1]for q in v)/4,min(q[2]for q in v)-100))
  assert u.EditorAssetLibrary.make_directory(meshbase.MESH_DIR) or u.EditorAssetLibrary.does_directory_exist(meshbase.MESH_DIR);dyn,slots=meshbase.to_dynamic(support);sm=meshbase.write_static_mesh(name,dyn,{'Stone':STONE,'Paver':mats['SidewalkPaver']},slots,'complex');assert sm
  meshed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);nanite=meshed.get_nanite_settings(sm);S(nanite,'enabled',False);meshed.set_nanite_settings(sm,nanite,True);assert not G(meshed.get_nanite_settings(sm),'enabled');meshed.remove_collisions(sm);S(sm,'lod_for_collision',0);body=G(sm,'body_setup');S(body,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);assert G(body,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE;report['support_collision_settings']=dict(nanite=False,lod_for_collision=G(sm,'lod_for_collision'),collision_trace_flag=str(G(body,'collision_trace_flag')));f=spawn('FittedStone',sm,O,YAW)
  # All support-only checks tagged by physical purpose; caller may defer until collision has initialized.
  others=[a for a in sub.get_all_level_actors() if a!=f]
  def detail(h):
   if not h:return {'hit':False}
   return {'hit':True,'actor':h[9].get_actor_label() if h[9] else None,'z':local(h[5])[2]}
  def inside(p,R):
   Q=R['corners'];sign=[]
   for A,B in zip(Q,Q[1:]+Q[:1]):sign.append((B[0]-A[0])*(p[1]-A[1])-(B[1]-A[1])*(p[0]-A[0]))
   return min(sign)>=-1e-8 or max(sign)<=1e-8
  # Independent exact vertical ray over authored triangles (local mesh positions already in cm).
  # This is diagnostic only; it never waives actual game-channel collision or exposed top probes.
  def authored_tops(x,y,z):
   X,Y=x*100.,y*100.;hits=[]
   for slot,payload in support.parts.items():
    verts,_,_,tris=payload
    for i,tri in enumerate(tris):
     A,B,C=(verts[k]for k in tri);den=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1])
     if abs(den)<1e-8:continue
     a=((B[1]-C[1])*(X-C[0])+(C[0]-B[0])*(Y-C[1]))/den;b=((C[1]-A[1])*(X-C[0])+(A[0]-C[0])*(Y-C[1]))/den;cc=1-a-b
     if min(a,b,cc)<-1e-6:continue
     Z=(a*A[2]+b*B[2]+cc*C[2])/100.
     if z-.30<=Z<=z+.30:hits.append(dict(slot=slot,triangle=i,z=Z,vertex_z=[A[2]/100.,B[2]/100.,C[2]/100.]))
   return sorted(hits,key=lambda h:h['z'],reverse=True)[:8]
  def check_support():
   counts={};results=[];hidden=0;allactors=list(sub.get_all_level_actors());support_only=[a for a in allactors if a!=f]
   def same(A,B,tol):return bool(A and A[9]==B and abs(local(A[5])[2]-tol[0])<tol[1])
   # Exact cube bounds and transform, before testing each cube top. No source asset modifications.
   threshold_checks=[]
   for T in threshold_regions:
    th=threshold_actors[T['id']];ex,ey,ez=T['extent_cm'];yaw=math.radians(T['yaw']);cx,cy,cz=T['expected_world_center'];origin,extent=th.get_actor_bounds(False);e=(abs(math.cos(yaw))*ex+abs(math.sin(yaw))*ey,abs(math.sin(yaw))*ex+abs(math.cos(yaw))*ey,ez)
    center_err=math.dist((origin.x,origin.y,origin.z),(cx,cy,cz));extent_err=max(abs(a-b)for a,b in zip((extent.x,extent.y,extent.z),e));scale=th.get_actor_scale3d();scale_err=max(abs(a-b)for a,b in zip((scale.x,scale.y,scale.z),(ex/50.,ey/50.,ez/50.)));rec=dict(id=T['id'],center_error_cm=center_err,extent_error_cm=extent_err,scale_error=scale_err);threshold_checks.append(rec);report['threshold_cube_bounds']=threshold_checks
    assert center_err<.05 and extent_err<.05 and scale_err<1e-5,('exact threshold cube bounds',rec)
   for C in checks:
    x,y=C['xy'];expected=C['z'];kind=C['kind'];classification=kind;record=dict(C,expected_visible_z=expected,classification=classification);results.append(record);report['support_probe_records']=results
    if kind=='threshold':
     th=threshold_actors[C['threshold_id']];ignore=[a for a in allactors if a!=th];h=trace(x,y,ignore,expected+.25,expected-.25);hc=trace(x,y,ignore,expected+.25,expected-.25,True);record['threshold_simple_hit']=detail(h);record['threshold_complex_hit']=detail(hc)
     assert same(h,th,(expected,.025)) and same(hc,th,(expected,.025)),('exact threshold cube collision',record)
     # Front threshold may be deliberately covered by the higher declared landing. Compare only exact geometric union, never waive.
     union=authored_tops(x,y,expected);record['authored_support_union']=union;top=expected;who=th
     if union and union[0]['z']>expected+.001:top=union[0]['z'];who=f;record['classification']='threshold_under_declared_porch_or_paver'
     topactors=[a for a in allactors if a not in (th,f)];h0=trace(x,y,topactors,top+.25,top-.25);h1=trace(x,y,topactors,top+.25,top-.25,True);record['expected_visible_z']=top;record['union_simple_hit']=detail(h0);record['union_complex_hit']=detail(h1)
     assert same(h0,who,(top,.025)) and same(h1,who,(top,.025)),('actual threshold/porch visible union',record)
    else:
     h=trace(x,y,support_only,expected+.25,expected-.25);hc=trace(x,y,support_only,expected+.25,expected-.25,True);record['support_hit']=detail(h);record['complex_hit']=detail(hc);ok=same(h,f,(expected,.025)) and same(hc,f,(expected,.025))
     if kind!='bearing' or not ok:
      union=authored_tops(x,y,expected);record['authored_triangle_union']=union;assert union and abs(union[0]['z']-expected)<.001,('authored overlapping face or missing exact surface',record)
     assert ok,('support collision',record)
     if kind=='bearing':
      covering=[q for q in threshold_regions if q['owner']==C['owner'] and inside((x,y),q) and q['z']>expected+.025]
      if covering:
       T=max(covering,key=lambda q:q['z']);th=threshold_actors[T['id']];hidden+=1;record['classification']='bearing_hidden_by_declared_threshold';record['expected_visible_z']=T['z'];ign=[a for a in allactors if a not in (f,th)];top=trace(x,y,ign,T['z']+.25,T['z']-.25);record['union_hit']=detail(top);assert same(top,th,(T['z'],.025)),('bearing threshold overlap union',record)
     if kind in ('tread','landing','approach_ramp'):
      top=trace(x,y,[],expected+.25,expected-.25);record['world_top_hit']=detail(top);assert same(top,f,(expected,.025)),('exposed walking collision',record)
    classification=record['classification'];counts[classification]=counts.get(classification,0)+1
   report['support_probe_counts']=counts;report['hidden_bearings_declared']=hidden
  def finish_physical_checks():
   """Zero-argument callable: root wrapper may run after 5-8 seconds of Slate ticks; no internal editor lifecycle."""
   try:
    assert not report.get('assembled_unsaved'),'already verified';report['support_collision_settings_after_delay']=dict(collision_trace_flag=str(G(G(sm,'body_setup'),'collision_trace_flag')),lod_for_collision=G(sm,'lod_for_collision'),nanite=G(meshed.get_nanite_settings(sm),'enabled'));assert G(G(sm,'body_setup'),'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    sentinel=checks[0];sx,sy=sentinel['xy'];sz=sentinel['z'];report['first_bearing_sentinel']=detail(trace(sx,sy,others,sz+.25,sz-.25));check_support()
    for P in prepared:
     q,pos,z,_,threshold,d,front,*_=P;a=at(*pos(d,front-.65),threshold+1.12);b=at(*pos(d,front+1.5),threshold+1.12);rr=u.SystemLibrary.capsule_trace_single(w,a,b,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);hh=rr[1]if isinstance(rr,tuple)else rr;assert not(hh and hh.to_tuple()[0]),('door capsule',q['id'])
    for lateral in (-2.4,0,2.4):
     h0=trace(32.9,12.4+lateral,[a for a in sub.get_all_level_actors()if a!=oldroad]);h1=trace(33.1,12.4+lateral,[a for a in sub.get_all_level_actors()if a!=road]);assert h0 and h1 and abs(local(h0[5])[2]-local(h1[5])[2])<.06,('road seam',lateral)
    # Existing and new sidewalk at the exact x33 seam must match top elevation and material, not overlap along road.
    oldsupport=next(a for a in pilot if a.get_actor_label()=='C1Pilot_Foundations');other0=[a for a in sub.get_all_level_actors()if a!=oldsupport];other1=[a for a in sub.get_all_level_actors()if a!=f]
    for lateral in (-4.2,-3.0,3.0,4.2):
     h0=trace(32.99,12.4+lateral,other0);h1=trace(33.01,12.4+lateral,other1);assert h0 and h1 and abs(local(h0[5])[2]-local(h1[5])[2])<.025,('sidewalk seam',lateral)
    report['sidewalk_seam_probes_clear']=4;report['public_shoulder_clear_width_m']=1.2
    assert orig_names.issubset({a.get_name() for a in sub.get_all_level_actors()});report['actors_created']=len(created);report['support_probes']=len(checks);report['door_capsules_clear']=4;report['road_seam_probes_clear']=3;report['assembled_unsaved']=True
    (D/'manual_posad_stage2a_assembled_unsaved.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE STAGE2A ASSEMBLED UNSAVED PASS',len(created));print('REVIEW ACTUAL VISUAL/COLLISION, NO AUTO SAVE')
   except Exception:
    (D/'manual_posad_stage2a_error.json').write_text(json.dumps({'report':report,'trace':traceback.format_exc()},indent=2),encoding='utf8')
    print('CHERNOKORYE STAGE2A PHYSICAL VALIDATION FAIL',traceback.format_exc())
    for a in reversed(created):
     try:sub.destroy_actor(a)
     except Exception:pass
    raise
  if os.environ.get('HOE_C1_STAGE2A_DEFER_VERIFY')=='1':print('CHERNOKORYE STAGE2A CREATED UNSAVED AWAIT ROOT PHYSICAL CHECK',len(created))
  else:finish_physical_checks()
 except Exception:
  (D/'manual_posad_stage2a_error.json').write_text(json.dumps({'report':report,'trace':traceback.format_exc()},indent=2),encoding='utf8')
  for a in reversed(created):
   try:sub.destroy_actor(a)
   except Exception:pass
  raise
 



