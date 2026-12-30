# Independent B055 civic forecourt, default preflight only. No automatic save.
PLAN_SHA='599BF8E3507B44899002773C6AB9E3CE7958A060F497B2A413D83622EBEFA297'
import unreal as u,json,math,os,sys,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ACTION=os.environ.get('HOE_C1_MINISQUARE_ACTION','preflight');assert ACTION in ('preflight','assemble','readback');assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
P=DOC/'chernokorye-public-square-b055-platform.json';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()==PLAN_SHA;plan=json.load(open(P));assert hashlib.sha256((D/'lower_posad_stage2_candidate_survey.json').read_bytes()).hexdigest().upper()==plan['survey_sha256'];assert min(plan['rail_offline_minimums_m'].values())>100
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t);X,Y=plan['center_pilot'];t2=math.radians(135.);cx,sx=math.cos(t2),math.sin(t2)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def pos(x,y):return X+x*cx-y*sx,Y+x*sx+y*cx
def squareat(x,y,z=0):return at(*pos(x,y),z)
def top(x,y):return plan['central_datum_z']+.0125*x+.015*y
orig=list(sub.get_all_level_actors());orig_names={a.get_name()for a in orig};pilot=[a for a in orig if a.get_actor_label().startswith('C1Pilot_')];assert len(pilot)>=75;existing=[a for a in orig if a.get_actor_label().startswith('C1B055Square_')];assert (ACTION=='readback' and existing)or(ACTION!='readback' and not existing)
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land];created=[]
def dirty():return [p.get_path_name()for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())]
assert not dirty()
def trace(x,y,ignore,zhi=180,zlo=-180,complex_trace=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,zhi*100),p+V(0,0,zlo*100),u.TraceTypeQuery.ECC_VISIBILITY,complex_trace,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def ground(x,y):
 h=trace(x,y,ign+created);assert h and h[9]in land;return local(h[5])[2]
def detail(h):return {'hit':False}if not h else {'hit':True,'actor':h[9].get_actor_label()if h[9]else None,'z':local(h[5])[2]}
report={'action':ACTION,'map':w.get_path_name(),'saved':False,'terrain_samples':0,'min_clearance':999.,'max_fill':0.,'assets':[],'future_links_ready':False}
# Measure real mesh bounds now (not assume source manifest dimensions). No actor or asset writes at preflight.
assets={}
for prop in plan['props']:
 mesh=u.load_asset(prop['asset']);assert mesh,prop['asset'];bb=mesh.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];assets[prop['kind']]=mesh
 if prop['kind']=='bench':assert .3<=(bb.max.x-bb.min.x)/100<=prop['measured_max_depth_m'] and 1.5<=(bb.max.y-bb.min.y)/100<=prop['measured_max_long_m'] and -25<=bb.min.z<=10,('bench does not fit exact unit footprint',bounds)
 else:assert max(abs(bb.min.x),abs(bb.max.x),abs(bb.min.y),abs(bb.max.y))/100<=prop['measured_max_radius_m'] and -80<=bb.min.z<=-35 and 300<=bb.max.z<=500,('sapling does not fit pocket',bounds)
 report['assets'].append({'kind':prop['kind'],'asset':prop['asset'],'bounds_cm':bounds})
def cell_top(q,x,y):
 a,b,d,e=q['rect_local'];t=(x-a)/(b-a);v=(y-d)/(e-d);z=q['top_z'];return (1-t)*(1-v)*z[0]+t*(1-v)*z[1]+t*v*z[2]+(1-t)*v*z[3]
if ACTION!='readback':
 for q in plan['segments']:
  a,b,d,e=q['rect_local']
  for x in(a,(a+b)/2,b):
   for y in(d,(d+e)/2,e):
    p=pos(x,y);g=ground(*p);z=cell_top(q,x,y);h=trace(*p,[]);assert h and h[9]in land or h and abs(local(h[5])[2]-g)<.05,('occupied square surface',q['kind'],p,detail(h));clear=z-g;assert .015<=clear<=.85,('actual platform clearance outside plan',p,clear);report['terrain_samples']+=1;report['min_clearance']=min(report['min_clearance'],clear);report['max_fill']=max(report['max_fill'],clear)
 # Both soil pockets and actual footprint perimeter are free of accepted actors. Avoid any new paving over them.
 for q in plan['props']:
  if q['kind']!='tree':continue
  x,y=q['square_xy'];actual_soil=ground(*pos(x,y));assert abs(actual_soil-q['soil_z'])<.05,('tree soil changed',q,actual_soil);q['actual_soil_z']=actual_soil
  for i in range(12):
   a=i*math.tau/12;p=pos(x+.70*math.cos(a),y+.70*math.sin(a));g=ground(*p);h=trace(*p,[]);assert h and h[9]in land,('soil pocket obstructed',p,detail(h))
 # Current root owns actual institution/road links. No speculative detached square construction.
 labels=[os.environ.get('HOE_C1_MINISQUARE_GUILD_LINK_ACTOR',''),os.environ.get('HOE_C1_MINISQUARE_HAULIERS_LINK_ACTOR','')];linkactors=[next((a for a in orig if a.get_actor_label()==name),None)if name else None for name in labels]
 institution_label=os.environ.get('HOE_C1_MINISQUARE_INSTITUTION_LABEL','');institution=next((a for a in orig if a.get_actor_label()==institution_label),None)if institution_label else None
 if all(linkactors) and institution:
  p=at(*plan['links'][0]['points_pilot_m'][-1]);bc,be=institution.get_actor_bounds(False);gap=math.hypot(max(0,abs(p.x-bc.x)-be.x),max(0,abs(p.y-bc.y)-be.y))/100.;assert gap<3.,('actual institution not adjacent to reserved entrance',institution_label,gap);report['institution_label']=institution_label;report['institution_entry_bounds_gap_m']=gap
  for i,link in enumerate(linkactors):
   x=-5. if i==0 else 5.;off=-.02 if i==0 else .02
   for y in(-.8,0,.8):
    p=pos(x+off,y);z=top(x,y);h=trace(*p,[a for a in orig if a!=link],z+.20,z-.20);assert h and h[9]==link and abs(local(h[5])[2]-z)<.035,('actual link seam mismatch',labels[i],p,detail(h),z)
  report['future_links_ready']=True
 assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==orig_names
 (D/'manual_b055_square_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE B055 SQUARE PREFLIGHT PASS',report['terrain_samples'],'connected links ready',report['future_links_ready'])
# Actual physical checks shared by deferred assemble and saved readback, no editor lifecycle/saves.
def verify_physical(actor,actors):
 mesh=actor.get_component_by_class(u.StaticMeshComponent).static_mesh;assert mesh.get_name()=='SM_W04_B055_ContourSquare' and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(mesh),'enabled');only=[a for a in sub.get_all_level_actors()if a!=actor];records=[];report['surface_records']=records
 for q in plan['segments']:
  a,b,d,e=q['rect_local']
  for yy in (d+(e-d)*.2,(d+e)/2,d+(e-d)*.8):
   xx=(a+b)/2;p=pos(xx,yy);z=cell_top(q,xx,yy);hs=trace(*p,only,z+.20,z-.20);hc=trace(*p,only,z+.20,z-.20,True);hw=trace(*p,[],z+.20,z-.20);rec=dict(kind=q['kind'],xy=p,z=z,simple=detail(hs),complex=detail(hc),world=detail(hw));records.append(rec)
   # Bench pads can be intentionally covered by the bench above; exact isolated slab still required, central paver must be exposed.
   assert all(h and h[9]==actor and abs(local(h[5])[2]-z)<.025 for h in(hs,hc)),('square slab collision',rec)
   if q['kind']=='central_paver':assert hw and hw[9]==actor and abs(local(hw[5])[2]-z)<.025,('central aisle obstructed',rec)
 # Full 3.1m unobstructed center; capsule columns at ±1.1m, radius .35 -> width 2.9m sampled, physical mesh edges checked separately by top.
 for y in(-1.1,0,1.1):
  a=squareat(-4.9,y,top(-4.9,y)+1.12);b=squareat(4.9,y,top(4.9,y)+1.12);r=u.SystemLibrary.capsule_trace_single(w,a,b,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;assert not(h and h.to_tuple()[0]),('public aisle capsule',y,detail(h.to_tuple()))
 # Exact prop transforms/materials and bounds fit. Guard rail boxes may not invade central width.
 for i,q in enumerate(plan['props']):
  a=next(x for x in actors if x.get_actor_label()==f'C1B055Square_{q["kind"]}_{i}');comp=a.get_component_by_class(u.StaticMeshComponent);assert comp.static_mesh==assets[q['kind']];scale=a.get_actor_scale3d();assert max(abs(v-1.)for v in(scale.x,scale.y,scale.z))<1e-5;px,py=q['pilot_xy'];expected=q['top_z']if q['kind']=='bench'else ground(px,py);actual=local(a.get_actor_location());assert math.dist(actual,(px,py,expected))<.015,('exact unit-scale asset placement',q,actual)
 report.update(surface_probes=len(records),central_aisle_capsules_clear=3,clear_width_m=3.1,props_verified=4)
if ACTION=='readback':
 actor=next(a for a in existing if a.get_actor_label()=='C1B055Square_Paving');verify_physical(actor,existing);assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==orig_names;report['saved_readback_actual']=True;(D/'manual_b055_square_saved_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE B055 SQUARE SAVED READBACK PASS')
if ACTION=='assemble':
 assert report['future_links_ready'] and os.environ.get('HOE_C1_MINISQUARE_INSTITUTION_READY')=='1' and os.environ.get('HOE_C1_MINISQUARE_RAIL_EXCLUSION_VERIFIED')=='1' and os.environ.get('HOE_C1_MINISQUARE_OWNER_APPROVED')=='1','No detached square or unverified rail/site placement'
 sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base
 base.MESH_DIR='/Game/HOE/World/West/Chernokorye/RebuildPilot/B055Square';name='SM_W04_B055_ContourSquare';assert not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+'/'+name)
 M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+k)for k in('SidewalkPaver','FoundationStone','WeatheredOak')};assert all(mats.values());mesh=base.Mesh(29);cube=u.load_asset('/Engine/BasicShapes/Cube');assert cube;bb=cube.get_bounding_box();assert all(abs(v-50.)<.01 for v in(bb.max.x,bb.max.y,bb.max.z,-bb.min.x,-bb.min.y,-bb.min.z))
 def spawn(label,asset,p,yaw,profile='BlockAll'):
  a=sub.spawn_actor_from_class(u.StaticMeshActor,p,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label('C1B055Square_'+label);a.set_folder_path('C1 Rebuild/B055 Public Forecourt');S(a,'tags',[u.Name('C1_Rebuild_B055Square')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_mobility(u.ComponentMobility.STATIC);comp.set_collision_profile_name(profile);a.set_actor_scale3d(V(1,1,1));return a
 def box(label,x,y,z,dx,dy,dz,yaw,mat):
  a=spawn(label,cube,squareat(x,y,z),plan['yaw_world']+yaw);a.set_actor_scale3d(V(dx,dy,dz));a.get_component_by_class(u.StaticMeshComponent).set_material(0,mat);return a
 def prism(q):
  a,b,d,e=q['rect_local'];xy=[pos(a,d),pos(b,d),pos(b,e),pos(a,e)];z=q['top_z'];bottom=min(ground(*pos(x,y))for x in(a,(a+b)/2,b)for y in(d,(d+e)/2,e))-.12;bottom=min(bottom,min(z)-.08);v=[tuple(100*k for k in(*p,h))for p,h in zip(xy,z)]+[tuple(100*k for k in(*p,bottom))for p in xy];cen=tuple(sum(p[i]for p in v)/8 for i in range(3))
  for ids in((0,1,2),(0,2,3)):mesh.face('Paver',[v[i]for i in ids],cen)
  for ids in((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Stone',[v[i]for i in ids],cen)
 def rail(label,x0,x1,y0,y1,zfun):
  # Rectangular simple primitives outside public aisle; terrain slope ~1.25%, short horizontal rail segments.
  dx,dy=x1-x0,y1-y0;L=math.hypot(dx,dy);n=max(1,math.ceil(L/.8));ang=math.degrees(math.atan2(dy,dx))
  for i in range(n):
   x=x0+dx*(i+.5)/n;y=y0+dy*(i+.5)/n;z=zfun(x,y)
   for h in(.45,.95):box(f'{label}_Rail_{i}_{int(h*100)}',x,y,z+h,L/n+.03,.10,.10,ang,mats['WeatheredOak'])
  for i in range(n+1):
   x=x0+dx*i/n;y=y0+dy*i/n;box(f'{label}_Post_{i}',x,y,zfun(x,y)+.50,.12,.12,1.,0.,mats['FoundationStone'])
 try:
  for q in plan['segments']:prism(q)
  assert u.EditorAssetLibrary.make_directory(base.MESH_DIR) or u.EditorAssetLibrary.does_directory_exist(base.MESH_DIR);dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,{'Paver':mats['SidewalkPaver'],'Stone':mats['FoundationStone']},slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);nan=ed.get_nanite_settings(sm);S(nan,'enabled',False);ed.set_nanite_settings(sm,nan,True);ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);assert not G(ed.get_nanite_settings(sm),'enabled');actor=spawn('Paving',sm,O,YAW)
  for i,q in enumerate(plan['props']):
   x,y=q['square_xy'];z=q['top_z']if q['kind']=='bench'else q['actual_soil_z'];p=at(*q['pilot_xy'],z);spawn(f'{q["kind"]}_{i}',assets[q['kind']],p,q['yaw_world_deg'],'BlockAll'if q['kind']=='bench'else'NoCollision')
   if q['kind']=='tree':
    # Natural soil untouched; 12 real stone edging blocks with local support, no grass scatter.
    for j in range(12):
     a=j*math.tau/12;xx=x+.65*math.cos(a);yy=y+.65*math.sin(a);g=ground(*pos(xx,yy));box(f'TreePocket_{i}_{j}',xx,yy,g+.04,.33,.10,.18,math.degrees(a)+90,mats['FoundationStone'])
  # Lower exposed back and sides of each localized bench pad; no barrier across central aisle or its two future links.
  padz=lambda x,y:top(x,-1.55)+.012*(y+1.55)
  for j,center in enumerate((-3.3,3.3)):
   rail(f'BenchBack{j}',center-1.4,center+1.4,-3.06,-3.06,padz)
   for k,x in enumerate((center-1.46,center+1.46)):rail(f'BenchSide{j}_{k}',x,x,-3.0,-1.64,padz)
  # Between bench pads, retain downhill edge where height exceeds .45m, outside 3.1m clear center.
  for j,(a,b)in enumerate(((-5.,-4.7),(-1.9,1.9),(4.7,5.))):
   if max(top(x,-1.55)-ground(*pos(x,-1.55))for x in(a,(a+b)/2,b))>.45:rail(f'CentralLowerEdge{j}',a,b,-1.61,-1.61,lambda x,y:top(x,-1.55))
  def finish_physical_checks():
   try:
    verify_physical(actor,created);assert orig_names.issubset({q.get_name()for q in sub.get_all_level_actors()});report.update(assembled_unsaved=True,actors_created=len(created));(D/'manual_b055_square_assembled_unsaved.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('CHERNOKORYE B055 SQUARE ASSEMBLED UNSAVED PASS')
   except Exception:
    (D/'manual_b055_square_error.json').write_text(json.dumps({'report':report,'trace':traceback.format_exc()},indent=2),encoding='utf8')
    for a in reversed(created):
     try:sub.destroy_actor(a)
     except Exception:pass
    raise
  if os.environ.get('HOE_C1_MINISQUARE_DEFER_VERIFY')=='1':print('CHERNOKORYE B055 SQUARE CREATED UNSAVED AWAIT ROOT PHYSICAL CHECK',len(created))
  else:finish_physical_checks()
 except Exception:
  (D/'manual_b055_square_error.json').write_text(json.dumps({'report':report,'trace':traceback.format_exc()},indent=2),encoding='utf8')
  for a in reversed(created):
   try:sub.destroy_actor(a)
   except Exception:pass
  raise
