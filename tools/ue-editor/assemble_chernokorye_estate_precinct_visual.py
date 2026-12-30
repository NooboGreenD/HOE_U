"""Opt-in temporary upper estate precinct dressing. Candidate only, no terrain edits.
PREFLIGHT, PREVIEW, SAVE (explicit owner authorization + exact preflight), READBACK.
Fresh actual full footprint support and old collision; prior four manor blocks stay
unchanged; no finished gameplay claim. All new assets and actors separately named.
"""
import unreal as u,os,json,math,sys,re,hashlib
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
assert os.environ.get('HOE_C1_ESTATE_AUTHORIZED')=='1' and os.environ['HOE_C1_ESTATE_MAP']==MAP
MODE=os.environ['HOE_C1_ESTATE_MODE'];assert MODE in ('PREFLIGHT','PREVIEW','SAVE','READBACK')
old=H(FILE);assert old==os.environ['HOE_C1_ESTATE_EXPECTED_SHA256'].upper()
OUT=Path(os.environ['HOE_C1_ESTATE_REPORT']);assert OUT.parent==D and not OUT.exists()
def inputfile(k):
 p=Path(os.environ[k]);assert p.parent==D and p.is_file() and H(p)==os.environ[k+'_SHA256'].upper(),k;return p
oldcore=read(inputfile('HOE_C1_ESTATE_BASE_CORE'));oldextra=read(inputfile('HOE_C1_ESTATE_BASE_EXTRA'))
assert len(oldcore)==len(oldextra) and set(oldcore)==set(oldextra)
if MODE=='SAVE':
 assert os.environ.get('HOE_C1_ESTATE_SAVE_AUTHORIZED')=='1'
 prev=read(inputfile('HOE_C1_ESTATE_PREVIEW'));assert prev['status']=='ESTATE_PREVIEW_TEMP_VISUAL_ONLY' and prev['old_map_sha256']==old
Fset=set(os.environ.get('HOE_C1_ESTATE_FEATURES','Forecourt,ServiceYard,Guardhouse,TrainingCourt,PrivateGarden').split(','));assert Fset and Fset.issubset({'Forecourt','ServiceYard','Guardhouse','TrainingCourt','PrivateGarden'})
if MODE in ('SAVE','PREVIEW'):
 pf=read(inputfile('HOE_C1_ESTATE_PREFLIGHT'));assert pf['status']=='ESTATE_PREFLIGHT_PASS' and pf['map_sha256']==old and set(pf['features'])==Fset
if MODE=='READBACK':
 saved=read(inputfile('HOE_C1_ESTATE_SAVED'));assert saved['status']=='ESTATE_SAVED_TEMP_VISUAL_ONLY' and saved['saved_map_sha256']==old and set(saved['features'])==Fset
 saved_core=read(inputfile('HOE_C1_ESTATE_SAVED_CORE'));saved_extra=read(inputfile('HOE_C1_ESTATE_SAVED_EXTRA'))
S=D/'ActualCorridor-20261230_042927.json';A=D/'Upper-survey-20261230_034003.json';B=D/'ManorActual-SAVE-20261230_043138.json'
assert H(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC' and H(A)=='450F62502ED53387C56CE579A3AE486A6FC5191D7EBE3C37A8B61A835E6EE5ED' and H(B)=='5622D6AC3B238ADFAA89A4CBC429A2FA2F730DC6A0B8A0F76BED7D579CE667AC'
# Actual current detailed read-only estate survey is required, not the earlier archive alone.
Q=inputfile('HOE_C1_ESTATE_ACTUAL_SURVEY');survey=read(Q);assert survey['map']==MAP and survey['map_sha256']==(saved['old_map_sha256'] if MODE=='READBACK' else old) and len(survey['boxes'])>=19 and len(survey['manor_actor_reservations'])==4
C=read(S)['frame_cm_yaw'];manor=read(B);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
normalize=lambda v:re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v))
# Identical core and extra schema to existing verified PUBLIC v4 chain.
def snap(a):
 rows=[]
 for c in a.get_components_by_class(u.SceneComponent):
  row=[c.get_name(),c.get_class().get_path_name(),normalize(c.get_world_transform())]
  if isinstance(c,u.StaticMeshComponent):
   m=G(c,'static_mesh');row += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]]
   if isinstance(c,u.InstancedStaticMeshComponent):
    n=c.get_instance_count();row += [n,[normalize(c.get_instance_transform(i,False)) for i in range(n)]]
  if isinstance(c,u.LightComponent):
   props={}
   for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
    try:props[k]=normalize(G(c,k))
    except Exception:pass
   row += [props]
  rows.append(row)
 return [a.get_actor_label(),a.get_class().get_path_name(),normalize(a.get_actor_transform()),sorted(rows,key=lambda x:x[0])]
def extra(a):
 props={};rows=[]
 for k in ('tags','hidden','is_editor_only_actor','actor_enable_collision'):
  try:props[k]=normalize(G(a,k))
  except Exception:pass
 for k in ('get_actor_enable_collision','is_hidden'):
  try:props[k]=normalize(getattr(a,k)())
  except Exception:pass
 for c in a.get_components_by_class(u.SceneComponent):
  v={}
  for k in ('mobility','visible','hidden_in_game','cast_shadow','collision_profile_name','collision_enabled'):
   try:v[k]=normalize(G(c,k))
   except Exception:pass
  for k in ('is_visible','get_collision_enabled','get_collision_profile_name','get_num_sections'):
   try:v[k]=normalize(getattr(c,k)())
   except Exception:pass
  if isinstance(c,u.MeshComponent):v['materials']=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
  if isinstance(c,u.SplineComponent):
   n=c.get_number_of_spline_points();v['spline_points']=[normalize(c.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)];v['spline_tangents']=[normalize(c.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)]
  rows.append([c.get_name(),c.get_class().get_path_name(),v])
 if isinstance(a,u.HOERoadProfileActor):
  for k in ('profile','terrain_fit','rebuild_on_construction','last_build_valid','road_collision'):
   try:props[k]=normalize(G(a,k))
   except Exception:pass
 if a.get_actor_label()=='C1HauliersStage1_NativeSource':
  props['explicit_authored_cross_sections']=[list(G(q,'top_z_cm'))for q in G(a,'authored_cross_sections')];props['uv_origin_cm']=G(a,'uv_origin_cm')
 return [props,sorted(rows,key=lambda x:x[0])]
def allcore():return {a.get_name():snap(a) for a in sub.get_all_level_actors()}
def allextra():return {a.get_name():extra(a) for a in sub.get_all_level_actors()}
def dirty():return ([p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
 x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
assert dirty()==([],[]);live=allcore();ex=allextra();assert set(live)==set(ex) and len(live)==int(os.environ['HOE_C1_ESTATE_EXPECTED_ACTORS'])
for k,v in oldcore.items():assert live.get(k)==v and ex.get(k)==oldextra[k],('prior actor changed',k)
actors=sub.get_all_level_actors();by={a.get_actor_label():a for a in actors};assert len(by)==len(actors) and 'StreetSpline_Test2' in by
manor_names={'C1_TemporaryManorBlockout_'+q['id'] for q in manor['plan']};assert manor_names.issubset(by)
for q in manor['parts']:
 a=by[q['label']];c=a.get_component_by_class(u.StaticMeshComponent);assert G(c,'static_mesh').get_path_name()==q['asset'] and math.dist(local(a.get_actor_location()),q['center'])<.001 and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
PLAN={
 'Forecourt':dict(b=[-53.90,14.,-12.,12.],center=[-20.,0.],kind='paver axial open court and small porch tie; no furniture in central way'),
 'ServiceYard':dict(b=[-47.4,6.,25.,56.],center=[-21.,40.],kind='left-wing service apron and two independent low hipped shelters'),
 'Guardhouse':dict(b=[9.4,23.6,23.,33.6],center=[16.5,28.3],kind='modest separate ashlar guard pavilion'),
 'TrainingCourt':dict(b=[-8.,14.,-31.,-15.],center=[3.,-23.],kind='perimeter walkway and low training props; open natural ground interior'),
 'PrivateGarden':dict(b=[-42.,-18.,-61.,-34.],center=[-30.,-47.5],kind='cross paths and low stone planters, four real existing saplings')}
names={'C1_EstatePrecinct_TEMP_'+k for k in Fset}
TREE=[(-36.,-54.,.78),(-24.,-54.,.84),(-36.,-41.,.85),(-24.,-41.,.78)] if 'PrivateGarden' in Fset else []
tree_names=['C1_EstatePrecinct_TEMP_GardenTree'+str(i+1) for i in range(len(TREE))];names.update(tree_names)
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/EstatePrecinctVisualV1';packages={BASE+'/SM_W04_EstatePrecinct_'+k for k in Fset}
if MODE=='READBACK':assert live==saved_core and ex==saved_extra and {live[k][0] for k in set(live)-set(oldcore)}==names
else:assert live==oldcore and ex==oldextra and not names.intersection(by) and not any(u.EditorAssetLibrary.does_asset_exist(p) for p in packages)
land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land];new=[a for a in actors if a.get_actor_label() in names]
# Exact current footprint rays, including NoCollision manor independently through saved C1 true bounds.
def trace(x,y,ignore):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
 h=q[1] if isinstance(q,tuple) else q;t=h.to_tuple() if h else None
 if not t or not t[0]:return None
 c=t[10];return ((t[5].z-C[2])/100,c.get_owner().get_actor_label())
def steps(a,b,s):
 n=max(1,math.ceil((b-a)/s));return [a+(b-a)*i/n for i in range(n+1)]
def overlap(p,q):return p[0]<q[1] and p[1]>q[0] and p[2]<q[3] and p[3]>q[2]
pre=[]
for k in sorted(Fset):
 b=PLAN[k]['b']
 for q in manor['parts']:
  c=q['center'];bounds=q['bounds_cm'];en=[c[0]+bounds[0][0]/100,c[0]+bounds[1][0]/100,c[1]+bounds[0][1]/100,c[1]+bounds[1][1]/100];assert not overlap(b,en),('manor actual envelope',k,q['label'],en)
 for k2 in sorted(Fset):
  if k2!=k:assert not overlap(b,PLAN[k2]['b']),('precinct envelopes',k,k2)
 rr=[]
 for x in steps(b[0],b[1],1.):
  for y in steps(b[2],b[3],1.):
   t=trace(x,y,ig);q=trace(x,y,new);assert t and q and t[1].startswith('Landscape') and q[1].startswith('Landscape') and abs(t[0]-q[0])<.02 and abs(t[0])<.05,('occupied/terrain',k,x,y,t,q);rr.append(t[0])
 pre.append({'id':k,'bounds':b,'probes':len(rr),'terrain_range':[min(rr),max(rr)]})
# Optional existing tree geometry strictly from verified B055 source; no new material or tree asset modification.
tree_asset=u.load_asset('/Game/HOE/World/West/Ashwood/SM_W05_Sapling') if TREE else None
tree_specs=[]
if TREE:
 assert isinstance(tree_asset,u.StaticMesh);bb=tree_asset.get_bounding_box();expected=[[-82.19742584228516,-75.50316619873047,-23.463050842285156],[84.78746032714844,71.98068237304688,527.00732421875]]
 actual=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];assert max(abs(x-y) for a,b in zip(actual,expected) for x,y in zip(a,b))<.01
 for i,(x,y,scale) in enumerate(TREE):
  q=trace(x,y,ig);assert q and q[1].startswith('Landscape');z=q[0]-.02
  rad=max(abs(bb.min.x),abs(bb.max.x),abs(bb.min.y),abs(bb.max.y))*scale/100+.2
  for j in range(16):
   X=x+rad*math.cos(j*math.tau/16);Y=y+rad*math.sin(j*math.tau/16);t=trace(X,Y,new);assert t and t[1].startswith('Landscape'),('tree clearance',i,X,Y,t)
  tree_specs.append({'label':tree_names[i],'center':[x,y,z],'scale':scale,'yaw':C[3]+i*47,'radius_m':rad})
if MODE in ('SAVE','PREVIEW'):assert pf['preflight']==pre and pf['tree_specs']==tree_specs,('fresh actual preflight differs',pre)
if MODE=='PREFLIGHT':
 assert allcore()==oldcore and allextra()==oldextra and H(FILE)==old and dirty()==([],[])
 OUT.write_text(json.dumps({'status':'ESTATE_PREFLIGHT_PASS','map_sha256':old,'baseline_actor_count':len(oldcore),'features':sorted(Fset),'preflight':pre,'tree_specs':tree_specs,'actor_labels':sorted(names),'asset_packages':sorted(packages),'scope':'temporary visual only; no placement'},indent=2),encoding='utf8')
 print('HOE ESTATE PREFLIGHT PASS',len(pre),sum(q['probes']for q in pre),len(tree_specs));raise SystemExit(0)

sys.path.insert(0,str(ROOT/'tools/ue-editor'));import dress_borpassazh_level as base
base.MESH_DIR=BASE;MBASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/'
mat={k:u.load_asset(p)for k,p in {
 'Paver':MBASE+'StreetLookdev/Materials/M_W04_Pilot_SidewalkPaver','Cobble':MBASE+'StreetLookdev/Materials/M_W04_Pilot_RoadCobble','Trim':MBASE+'StreetLookdev/Materials/M_W04_Pilot_FoundationStone',
 'Stone':MBASE+'UpperCivicHall/Materials/M_W04_CivicAshlar','Lime':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_LimeWarm','Roof':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_Slate',
 'Glass':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_Glass','Wood':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_OakDark','Iron':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_Iron'}.items()};assert all(isinstance(m,u.MaterialInterface)for m in mat.values())
def geometry(k):
 cx,cy=PLAN[k]['center'];M=base.Mesh(37)
 def box(m,c,s):M.box(m,(100*(c[0]-cx),100*(c[1]-cy),100*c[2]),tuple(100*v for v in s))
 def face(m,p,out):M.face(m,[(100*(x-cx),100*(y-cy),100*z)for x,y,z in p],(100*(out[0]-cx),100*(out[1]-cy),100*out[2]),shade=.85)
 def slab(m,x0,x1,y0,y1,top=.075,depth=.15):box(m,((x0+x1)/2,(y0+y1)/2,top-depth/2),(x1-x0,y1-y0,depth))
 def rail_strip(x0,x1,y0,y1,top=.35):slab('Trim',x0,x1,y0,y1,top,.4)
 def hipped(x0,x1,y0,y1,h,r,m='Stone',open_south=False):
  # Separate visual pavilion walls; central front opening; no finished interior.
  x=(x0+x1)/2;y=(y0+y1)/2;W=x1-x0;B=y1-y0;t=.40
  slab('Trim',x0,x1,y0,y1,.15,.25)
  box(m,(x0+t/2,y,h/2),(t,B,h));box(m,(x1-t/2,y,h/2),(t,B,h));box(m,(x,y1-t/2,h/2),(W-2*t,t,h))
  yy=y0+t/2;door=2.2 if open_south else 1.65;box(m,((x0+t+x-door/2)/2,yy,h/2),(x-door/2-x0-t,t,h));box(m,((x+door/2+x1-t)/2,yy,h/2),(x1-t-x-door/2,t,h));box(m,(x,yy,(h+2.55)/2),(door,t,h-2.55))
  # Recessed visual windows and bright carved stone bands on side walls.
  for xx in (x-W*.27,x+W*.27):
   box('Trim',(xx,y0-.035,2.1),(1.05,.14,1.5));box('Glass',(xx,y0-.12,2.1),(.78,.04,1.18))
  box('Trim',(x,y0-.08,2.68),(door+.35,.18,.23))
  for xx in (x-door/2-.08,x+door/2+.08):box('Trim',(xx,y0-.07,1.34),(.18,.18,2.7))
  e=.34;A=(x0-e,y0-e,h);B1=(x1+e,y0-e,h);C1=(x1+e,y1+e,h);D1=(x0-e,y1+e,h);span=max(.4,(W-B)*.5);R0=(x-span,y,r);R1=(x+span,y,r)
  for p in ((A,B1,R1,R0),(B1,C1,R1),(C1,D1,R0,R1),(D1,A,R0),(D1,C1,B1,A)):face('Roof',p,(x,y,h-1))
  box('Trim',(x,y,h-.05),(W+.56,B+.56,.22));box('Stone',(x+W*.30,y+B*.18,h+.65),(.70,.76,2.5));box('Trim',(x+W*.30,y+B*.18,h+1.93),(.9,.95,.18))
 if k=='Forecourt':
  slab('Paver',-52.,14.,-12.,12.);slab('Paver',-53.90,-52.,-3.,3.)
  # Central axis uses two contrasting ribbons; flush, no trip-edge claim.
  for a in (-4.2,4.2):slab('Cobble',-51.5,13.4,a-.22,a+.22,.085,.025)
  for a in (-11.6,11.6):slab('Trim',-51.5,13.4,a-.18,a+.18,.115,.15)
  # Four low plinths at distant edges; leave all 8m central axis and doorway clear.
  for x in (-44.,6.):
   for y in (-10.,10.):box('Trim',(x,y,.42),(.76,.76,.70));box('Stone',(x,y,.84),(.55,.55,.16))
  # Tiny independent stair-like visual tie, ends ahead of actual porch envelope.
  slab('Trim',-53.90,-53.52,-2.8,2.8,.29,.27);slab('Trim',-53.52,-53.11,-2.8,2.8,.20,.18);slab('Trim',-53.11,-52.7,-2.8,2.8,.13,.11)
 elif k=='ServiceYard':
  slab('Cobble',-42.,6.,25.,41.);slab('Paver',-47.4,-42.,30.,36.)
  hipped(-38.,-22.,44.,52.,3.8,5.9,'Lime',True);hipped(-14.,-1.,46.,54.,3.6,5.6,'Stone',True)
  for x,y in ((-19.,46.),(-17.,49.),(2.,49.)):
   box('Wood',(x,y,.55),(1.1,1.0,1.0));box('Trim',(x,y,.08),(1.25,1.15,.16))
 elif k=='Guardhouse':
  slab('Paver',9.4,23.6,23.,33.6);hipped(10.2,22.8,24.3,32.8,4.9,8.0,'Stone',True)
  slab('Trim',14.7,18.3,23.4,24.3,.24,.25)
 elif k=='TrainingCourt':
  # Keep the inner grass/sand-like native terrain, skirt with actual pavers.
  slab('Paver',-8.,14.,-31.,-30.);slab('Paver',-8.,14.,-16.,-15.)
  slab('Paver',-8.,-7.,-30.,-16.);slab('Paver',13.,14.,-30.,-16.)
  for x in (-4.,1.,6.):
   box('Wood',(x,-27.5,1.05),(.24,.24,2.0));box('Wood',(x,-27.5,1.47),(1.35,.20,.20));box('Wood',(x,-27.5,1.00),(.66,.34,.68));box('Trim',(x,-27.5,.075),(.75,.75,.15))
  for x in (-5.5,11.5):
   box('Wood',(x,-18.,.65),(.18,.18,1.20))
 elif k=='PrivateGarden':
  slab('Paver',-42.,-18.,-48.5,-46.5);slab('Paver',-31.,-29.,-61.,-48.5);slab('Paver',-31.,-29.,-46.5,-34.)
  # Four low cut-stone planters reserve planted bed soil, not artificial fill.
  for x0,x1,y0,y1 in ((-40,-33,-59,-50),(-27,-20,-59,-50),(-40,-33,-45,-36),(-27,-20,-45,-36)):
   rail_strip(x0,x1,y0,y0+.30,.33);rail_strip(x0,x1,y1-.30,y1,.33);rail_strip(x0,x0+.30,y0+.30,y1-.30,.33);rail_strip(x1-.30,x1,y0+.30,y1-.30,.33)
 return M
created={};assets={};rows=[];e=u.EditorAssetLibrary
def newactor(label,asset,center,yaw,scale=1.):
 a=sub.spawn_actor_from_class(u.StaticMeshActor,world(*center),u.Rotator(yaw=yaw));assert a;created[label]=a;a.set_actor_label(label);a.set_folder_path('C1_Rebuild/TEMP_VISUAL_ESTATE_PRECINCT');a.set_editor_property('tags',['C1_EstatePrecinct_TEMP_VISUAL_ONLY','NoGameplayCollision','ReplaceOrPolishLater']);a.set_actor_scale3d(V(scale,scale,scale));c=a.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(asset);c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);return a
def prove_actor(a,m,center,yaw,scale):
 c=a.get_component_by_class(u.StaticMeshComponent);assert G(c,'static_mesh')==m and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and math.dist(local(a.get_actor_location()),center)<.001 and abs(((a.get_actor_rotation().yaw-yaw+180)%360)-180)<.001 and (a.get_actor_scale3d()-V(scale,scale,scale)).length()<1e-6
try:
 if MODE!='READBACK':assert e.does_directory_exist(BASE) or e.make_directory(BASE)
 for k in sorted(Fset):
  q=PLAN[k];center=q['center']+[0.];M=geometry(k);name='SM_W04_EstatePrecinct_'+k;label='C1_EstatePrecinct_TEMP_'+k;pts=[v for part in M.parts.values()for v in part[0]];lo=[min(p[i]for p in pts)for i in range(3)];hi=[max(p[i]for p in pts)for i in range(3)];tri=sum(len(part[3])for part in M.parts.values())
  # Exact source extents stay within declared conservative envelope.
  assert center[0]+lo[0]/100>=q['b'][0]-.001 and center[0]+hi[0]/100<=q['b'][1]+.001 and center[1]+lo[1]/100>=q['b'][2]-.001 and center[1]+hi[1]/100<=q['b'][3]+.001,('source exceeded envelope',k,lo,hi,q['b'])
  if MODE=='READBACK':m=u.load_asset(BASE+'/'+name);a=by[label]
  else:
   base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(M);m=base.write_static_mesh(name,dyn,mat,slots,'none');assert m;a=newactor(label,m,center,C[3]);assets[label]=m
  assert isinstance(m,u.StaticMesh);bb=m.get_bounding_box();actual=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]]
  assert max(abs(x-y)for p,r in zip(actual,[lo,hi])for x,y in zip(p,r))<.1 and m.get_num_triangles(0)==tri and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled')
  assert {str(G(j,'material_slot_name'))for j in G(m,'static_materials')}==set(M.parts);prove_actor(a,m,center,C[3],1.)
  rows.append({'label':label,'asset':m.get_path_name(),'center':center,'yaw':C[3],'bounds_cm':actual,'triangles':tri,'slots':sorted(M.parts),'collision':'NoCollision; TEMP VISUAL ONLY'})
 for q in tree_specs:
  a=by[q['label']]if MODE=='READBACK'else newactor(q['label'],tree_asset,q['center'],q['yaw'],q['scale']);prove_actor(a,tree_asset,q['center'],q['yaw'],q['scale']);rows.append(dict(q,asset=tree_asset.get_path_name(),collision='NoCollision; existing tree mesh reused'))
 current=allcore();ex2=allextra();assert set(current)==set(ex2) and all(current.get(k)==v and ex2.get(k)==oldextra[k]for k,v in oldcore.items()) and {current[k][0]for k in set(current)-set(oldcore)}==names
 saved_sha=None;status='ESTATE_PREVIEW_TEMP_VISUAL_ONLY'
 if MODE=='READBACK':assert rows==saved['parts']and pre==saved['preflight']and H(FILE)==old and dirty()==([],[]);saved_sha=old;status='ESTATE_READBACK_PASS'
 elif MODE=='SAVE':
  assert rows==prev['parts'] and pre==prev['preflight'] and set(prev['features'])==Fset
  assert H(FILE)==old and set(dirty()[0])=={MAP} and set(dirty()[1])==packages
  for m in assets.values():assert e.save_loaded_asset(m,False)
  assert level.save_current_level() and allcore()==current and allextra()==ex2 and dirty()==([],[])
  saved_sha=H(FILE);status='ESTATE_SAVED_TEMP_VISUAL_ONLY'
 else:
  for a in created.values():assert sub.destroy_actor(a)
  assert allcore()==oldcore and allextra()==oldextra and H(FILE)==old
 if MODE in ('SAVE','READBACK'):
  # Root-compatible schemas for subsequent city stages. New output names only.
  for key,val in [('CORE',current),('EXTRA',ex2)]:
   p=Path(os.environ['HOE_C1_ESTATE_OUTPUT_'+key]);assert p.parent==D and not p.exists();p.write_text(json.dumps(val,indent=2),encoding='utf8')
 OUT.write_text(json.dumps({'status':status,'old_map_sha256':old,'saved_map_sha256':saved_sha,'baseline_actor_count':len(oldcore),'features':sorted(Fset),'preflight':pre,'tree_specs':tree_specs,'parts':rows,'actor_labels':sorted(names),'asset_packages':sorted(packages),'scope':'temporary visual only, no gameplay or interiors; no terrain, old road, wall or manor modifications'},indent=2),encoding='utf8');print('HOE ESTATE',status,len(rows),sum(q.get('triangles',0)for q in rows))
except Exception:
 if MODE!='READBACK' and H(FILE)==old:
  for a in created.values():sub.destroy_actor(a)
 raise

