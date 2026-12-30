"""Conditional V2 broad terrain-following cliff surface, candidate only.
PREFLIGHT (fresh actual), PREVIEW (visible same RockSlope camera, old V1 hidden temporarily),
SAVE only explicit visual approval and exact preview hash, READBACK. No terrain edits,
no gameplay collision, no mutation of old V1 asset packages. Six V1 actors removed ONLY on SAVE.
"""
import unreal as u,os,json,math,sys,re,hashlib,time,traceback,collections
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
assert os.environ.get('HOE_C1_CLIFF_V2_AUTHORIZED')=='1'and os.environ['HOE_C1_CLIFF_V2_MAP']==MAP
MODE=os.environ['HOE_C1_CLIFF_V2_MODE'];assert MODE in ('PREFLIGHT','PREVIEW','SAVE','READBACK')
old=H(FILE);assert old==os.environ['HOE_C1_CLIFF_V2_EXPECTED_SHA256'].upper()
OUT=Path(os.environ['HOE_C1_CLIFF_V2_REPORT']);assert OUT.parent==D and not OUT.exists()
def inputfile(k):
 p=Path(os.environ[k]);assert p.parent==D and p.is_file()and H(p)==os.environ[k+'_SHA256'].upper(),k;return p
oldcore=read(inputfile('HOE_C1_CLIFF_V2_BASE_CORE'));oldextra=read(inputfile('HOE_C1_CLIFF_V2_BASE_EXTRA'));assert len(oldcore)==len(oldextra)and set(oldcore)==set(oldextra)
if MODE in ('PREVIEW','SAVE'):
 pf=read(inputfile('HOE_C1_CLIFF_V2_PREFLIGHT'));assert pf['status']=='CLIFF_V2_PREFLIGHT_PASS'and pf['old_map_sha256']==old
if MODE=='SAVE':
 assert os.environ.get('HOE_C1_CLIFF_V2_SAVE_AUTHORIZED')=='1'and os.environ.get('HOE_C1_CLIFF_V2_VISUAL_APPROVED')=='1'
 prev=read(inputfile('HOE_C1_CLIFF_V2_PREVIEW'));assert prev['status']=='CLIFF_V2_RENDERED_PREVIEW_PASS'and prev['old_map_sha256']==old and prev['preview_restored_old_actors']
 for q in prev['screenshots']:
  p=Path(q['path']);assert p.parent==D and H(p)==q['sha256']
if MODE=='READBACK':
 saved=read(inputfile('HOE_C1_CLIFF_V2_SAVED'));assert saved['status']=='CLIFF_V2_SAVED_VISUAL_REPLACEMENT'and saved['saved_map_sha256']==old
 sc=read(inputfile('HOE_C1_CLIFF_V2_SAVED_CORE'));se=read(inputfile('HOE_C1_CLIFF_V2_SAVED_EXTRA'))
survey=read(inputfile('HOE_C1_CLIFF_V2_ACTUAL_SURVEY'));assert survey['map']==MAP and survey['map_sha256']==(saved['old_map_sha256']if MODE=='READBACK'else old)and survey['pitch_m']==1.
C=survey['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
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
assert dirty()==([],[]);live=allcore();ex=allextra();assert set(live)==set(ex)and len(live)==int(os.environ['HOE_C1_CLIFF_V2_EXPECTED_ACTORS'])
V1={'C1_LeftCliff_TEMP_'+k for k in ('CrestSpur','LeftComb','Scree1','Scree2','Scree3','Scree4')};assert {q['label']for q in survey['old_v1_exact_actors']}==V1
oldkeys={k for k,v in oldcore.items()if v[0]in V1};assert len(oldkeys)==6
keep=set(oldcore)-oldkeys;assert all(live.get(k)==oldcore[k]and ex.get(k)==oldextra[k]for k in keep)
LABEL='C1_LeftCliff_TEMP_SurfaceV2';BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/LeftCliffSurfaceVisualV2';PACKAGE=BASE+'/SM_W04_LeftCliffFracturedSurfaceV2';e=u.EditorAssetLibrary
actors=sub.get_all_level_actors();by={a.get_actor_label():a for a in actors}
if MODE=='READBACK':
 assert live==sc and ex==se and not(V1&set(by))and {live[k][0]for k in set(live)-keep}=={LABEL}
else:
 assert live==oldcore and ex==oldextra and V1.issubset(by)and LABEL not in by and not e.does_asset_exist(PACKAGE)
 for q in survey['old_v1_exact_actors']:
  a=by[q['label']];c=a.get_component_by_class(u.StaticMeshComponent);m=G(c,'static_mesh')
  assert a.get_name()==q['actor_name']and m.get_path_name()==q['asset']and math.dist(local(a.get_actor_location()),q['center_c1'])<.001 and abs(a.get_actor_rotation().yaw-q['yaw'])<.001 and list((a.get_actor_scale3d().x,a.get_actor_scale3d().y,a.get_actor_scale3d().z))==q['scale']and str(c.get_collision_enabled())==q['collision']
land=[a for a in actors if 'Landscape'in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land];visuals=[a for a in actors if a.get_actor_label()in V1|{LABEL}]
def hit(x,y,ignore):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
 h=q[1]if isinstance(q,tuple)else q;t=h.to_tuple()if h else None
 if not t or not t[0]:return None
 c=t[10];return ((t[5].z-C[2])/100,c.get_owner().get_actor_label())
def ground(x,y):
 assert x>=34 and y>=73 and x<=85 and y<=110,('protected cliff limits',x,y)
 a=hit(x,y,ig);b=hit(x,y,visuals);assert a and b and a[1].startswith('Landscape')and b[1].startswith('Landscape')and abs(a[0]-b[0])<.02,('occupied surface',x,y,a,b);return a[0]
# Conditional single connected patch: actual measured steep points + narrow
# immediate shoulder. No disconnected lower pins. Build cell connected domain,
# discard isolated cells and reject dimensions that cannot form broad mass.
pts={(int(q['x']),int(q['y'])):q for q in survey['points']};steep=set(tuple(p)for p in survey['connected_steep_components'][0]['cells']);assert len(steep)>=160,'insufficient actual steep area'
def good(p):
 q=pts.get(p);return q and p[0]>=34 and p[1]>=73 and q['terrain']and q['top']and q['top']['label']=='Landscape'and q.get('grade',0)>=.27
eligible=set(steep)
for x,y in list(steep):
 for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
  if good((x+dx,y+dy)):eligible.add((x+dx,y+dy))
cells={(x,y)for x,y in eligible if all(q in eligible for q in((x,y),(x+1,y),(x,y+1),(x+1,y+1)))and sum(q in steep for q in((x,y),(x+1,y),(x,y+1),(x+1,y+1)))>=2}
def largest(cells):
 left=set(cells);groups=[]
 while left:
  q=min(left);left.remove(q);todo=[q];g={q}
  while todo:
   x,y=todo.pop()
   for k in((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
    if k in left:left.remove(k);g.add(k);todo.append(k)
  groups.append(g)
 return max(groups,key=len)if groups else set()
cells=largest(cells);assert len(cells)>=110,'cliff skin cannot form meaningful contiguous mass'
# Irregular edge from terrain gradient mask; no straight rendered rectangle.
corners={(x+dx,y+dy)for x,y in cells for dx,dy in((0,0),(1,0),(1,1),(0,1))}
edges=collections.Counter()
for x,y in cells:
 for a,b in (((x,y),(x+1,y)),((x+1,y),(x+1,y+1)),((x+1,y+1),(x,y+1)),((x,y+1),(x,y))):edges[tuple(sorted((a,b)))]+=1
boundary={p for e,n in edges.items()if n==1 for p in e};assert boundary and all(n in(1,2)for n in edges.values())
valence=collections.Counter(p for e,n in edges.items()if n==1 for p in e);assert all(v==2 for v in valence.values()),'nonmanifold pinched cliff boundary; do not generate'
bbox=[min(x for x,y in corners),max(x for x,y in corners),min(y for x,y in corners),max(y for x,y in corners)]
assert max(bbox[1]-bbox[0],bbox[3]-bbox[2])>=25 and min(bbox[1]-bbox[0],bbox[3]-bbox[2])>=10,('cliff patch too narrow',bbox)
# Deterministic interior relief: broad correlated stone beds, no pin-shaped
# protrusions. Ridges follow the measured height contour through connected face.
datum={p:ground(*p)for p in sorted(corners)}
zlo,zhi=min(datum.values()),max(datum.values());assert zhi-zlo>=9.,('not significant rocky face',zlo,zhi)
cx=(bbox[0]+bbox[1])/2;cy=(bbox[2]+bbox[3])/2;cz=(zlo+zhi)/2
ridge_targets=[zlo+(zhi-zlo)*t for t in(.27,.49,.70)]
def relief(x,y,z):
 d=min(math.hypot(x-a,y-b)for a,b in boundary);weight=max(0.,min(1.,d/2.2));strata=z+.12*(x-cx)-.08*(y-cy)+.53*math.sin(.19*x+.12*y)
 base=.30+.34*(.5+.5*math.sin(x*.77+y*.32+math.sin(y*.21)))+.17*(.5+.5*math.cos(x*.31-y*.62))
 ridge=0.
 for i,target in enumerate(ridge_targets):
  amp=(1.20,1.65,1.05)[i];width=(1.45,1.65,1.35)[i];long=.55+.45*(.5+.5*math.sin(.11*x+.15*y+i*1.7));ridge+=amp*math.exp(-((strata-target)/width)**2)*long
 return -.16*(1-weight)+min(2.85,base+ridge)*weight
top={p:(p[0],p[1],datum[p]+relief(p[0],p[1],datum[p]))for p in corners};bottom={p:(p[0],p[1],datum[p]-1.05)for p in corners}
# Real centre rays certify visible interior triangles do not float near-coplanar
# or cross protected geometry. Tapered boundary only may intersect ground.
tris=[];checks=[];maxgap=0.
for x,y in sorted(cells):
 a,b,c,d=(x,y),(x+1,y),(x+1,y+1),(x,y+1)
 # alternate diagonal creates irregular fractured facets instead of a uniform grid direction.
 pair=((a,b,c),(a,c,d))if (x*17+y*11)%3 else((a,b,d),(b,c,d))
 for T in pair:
  P=[top[p]for p in T];X=sum(q[0]for q in P)/3;Y=sum(q[1]for q in P)/3;Z=sum(q[2]for q in P)/3;gz=ground(X,Y);gap=Z-gz;edge=any(p in boundary for p in T)
  assert edge or gap>.07,('visible interior skin too near/intersects terrain',X,Y,gap)
  assert gap<3.0,('unreasonable floating thick skin',X,Y,gap)
  checks.append([X,Y,gz,gap,edge]);maxgap=max(maxgap,gap)
  stratum=gz+.12*(X-cx)-.08*(Y-cy);phase=(stratum/3.5)%1
  mat='Damp'if gz<zlo+(zhi-zlo)*.18 or edge else 'Slate'if phase<.13 else 'Granite'
  shade=.88+.045*math.sin(.31*X+.18*Y)+.03*math.sin(stratum*.55)
  tris.append((T,mat,shade))
# Protected current visual-only bodies, actual top points prove collision
# ownership. Conservative NoCollision AABB intersection with surface range
# blocks even if downward rays cannot see. Ignore exactly old V1 only.
for q in survey['near_protected_components']:
 if q['old_temp_replaceable_only_after_approval']or 'NO_COLLISION'not in q['collision'].upper():continue
 center=q['center_c1'];e0=q['world_aabb_extent_cm'];r=q['conservative_xy_radius_m']
 if center[2]+e0[2]/100<zlo-1.1 or center[2]-e0[2]/100>zhi+3.:continue
 # narrow per-cell conservative disk, no broad rectangular false approval.
 assert all(math.dist(center[:2],(x+.5,y+.5))>r+.75 for x,y in cells),('protected visual possible overlap',q['label'],q['component'])
# Full old map geometry/root state unaffected. Terrain field, exact support and
# generated plan digest independent of preview/save camera.
proof={'cell_count':len(cells),'corner_count':len(corners),'boundary_count':len(boundary),'bounds_c1_m':bbox,'terrain_range_m':[zlo,zhi],'top_clearance_max_m':maxgap,'interior_triangle_count':sum(not q[4]for q in checks),'triangle_support_probes':checks,'vertex_support':[list(p)+[datum[p],top[p][2]]for p in sorted(corners)],'scope':'one connected slope-following skin with integrated low horizontal strata ribs'}
if MODE in ('PREVIEW','SAVE'):assert pf['preflight']==proof,'fresh actual cliff support changed'
if MODE=='PREFLIGHT':
 assert allcore()==oldcore and allextra()==oldextra and H(FILE)==old and dirty()==([],[])
 OUT.write_text(json.dumps({'status':'CLIFF_V2_PREFLIGHT_PASS','old_map_sha256':old,'baseline_actor_count':len(oldcore),'preflight':proof,'removed_v1_labels':sorted(V1),'new_actor_labels':[LABEL],'new_asset_packages':[PACKAGE]},indent=2),encoding='utf8')
 print('HOE CLIFF V2 PREFLIGHT PASS',len(cells),len(corners),len(checks));raise SystemExit(0)

sys.path.insert(0,str(ROOT/'tools/ue-editor'));import dress_borpassazh_level as base
base.MESH_DIR=BASE;M=base.Mesh(29)
MATS={'Granite':'/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Materials/M_RiverBankArt_Granite','Slate':'/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Materials/M_RiverBankArt_Slate','Damp':'/Game/HOE/World/West/Zasevye/M_W04_PortDampStone'}
materials={k:u.load_asset(v)for k,v in MATS.items()};assert all(isinstance(m,u.MaterialInterface)for m in materials.values())
def face(mat,ps,inside,shade):M.face(mat,[(100*(x-cx),100*(y-cy),100*(z-cz))for x,y,z in ps],(100*(inside[0]-cx),100*(inside[1]-cy),100*(inside[2]-cz)),shade=shade)
for T,mat,shade in tris:
 P=[top[p]for p in T];Q=[bottom[p]for p in T];inside=tuple(sum(q[i]for q in Q)/3 for i in range(3));face(mat,P,inside,shade)
 # closed buried bottom, exact same cell topology and side protection; not a terrain edit.
 face('Damp',Q,tuple(sum(q[i]for q in P)/3 for i in range(3)),.70)
for (a,b),n in sorted(edges.items()):
 if n!=1:continue
 P=[top[a],top[b],bottom[b],bottom[a]]
 # use incident cell centroid as interior orientation reference.
 cc=next((x,y)for x,y in cells if a in((x,y),(x+1,y),(x+1,y+1),(x,y+1))and b in((x,y),(x+1,y),(x+1,y+1),(x,y+1)))
 X,Y=cc[0]+.5,cc[1]+.5;Z=sum(q[2]for q in P)/4
 face('Damp',[P[0],P[1],P[2]],(X,Y,Z),.73);face('Damp',[P[0],P[2],P[3]],(X,Y,Z),.73)
pts0=[v for part in M.parts.values()for v in part[0]];lo=[min(p[i]for p in pts0)for i in range(3)];hi=[max(p[i]for p in pts0)for i in range(3)];N=sum(len(part[3])for part in M.parts.values());center=[cx,cy,cz];name='SM_W04_LeftCliffFracturedSurfaceV2';created=None;hidden={}
def prove(a,m):
 c=a.get_component_by_class(u.StaticMeshComponent);bb=m.get_bounding_box();actual=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]]
 assert max(abs(x-y)for p,r in zip(actual,[lo,hi])for x,y in zip(p,r))<.1 and m.get_num_triangles(0)==N and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled')
 assert {str(G(j,'material_slot_name'))for j in G(m,'static_materials')}==set(M.parts)and G(c,'static_mesh')==m and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
 assert math.dist(local(a.get_actor_location()),center)<.001 and abs(((a.get_actor_rotation().yaw-C[3]+180)%360)-180)<.001 and (a.get_actor_scale3d()-V(1,1,1)).length()<1e-6
 return {'label':LABEL,'asset':m.get_path_name(),'center':center,'yaw':C[3],'bounds_cm':actual,'triangles':N,'slots':sorted(M.parts),'collision':'NoCollision; TEMP VISUAL ONLY'}
def restore_preview():
 global created
 for a,was in hidden.items():a.set_is_temporarily_hidden_in_editor(was)
 hidden.clear()
 if created:assert sub.destroy_actor(created);created=None
 assert allcore()==oldcore and allextra()==oldextra and H(FILE)==old
def report(status,row,saved_sha=None,shots=None):
 return {'status':status,'old_map_sha256':old,'saved_map_sha256':saved_sha,'baseline_actor_count':len(oldcore),'preflight':proof,'part':row,'removed_v1_labels':sorted(V1),'new_actor_labels':[LABEL],'new_asset_packages':[PACKAGE],'screenshots':shots or [],'scope':'visual only broad terrain skin; no gameplay or terrain edits'}
try:
 if MODE=='READBACK':
  a=by[LABEL];m=u.load_asset(PACKAGE);row=prove(a,m);assert row==saved['part']and proof==saved['preflight']and H(FILE)==old and dirty()==([],[])
  for k,val in [('CORE',live),('EXTRA',ex)]:
   p=Path(os.environ['HOE_C1_CLIFF_V2_OUTPUT_'+k]);assert p.parent==D and not p.exists();p.write_text(json.dumps(val,indent=2),encoding='utf8')
  OUT.write_text(json.dumps(report('CLIFF_V2_READBACK_PASS',row,old),indent=2),encoding='utf8');print('HOE CLIFF V2 READBACK PASS',N)
 else:
  assert e.does_directory_exist(BASE)or e.make_directory(BASE)
  base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(M);m=base.write_static_mesh(name,dyn,materials,slots,'none');assert m
  a=sub.spawn_actor_from_class(u.StaticMeshActor,world(*center),u.Rotator(yaw=C[3]));assert a;created=a;a.set_actor_label(LABEL);a.set_folder_path('C1_Rebuild/TEMP_VISUAL_LEFT_CLIFF_V2');a.set_editor_property('tags',['C1_LeftCliff_TEMP_SURFACE_V2','NoGameplayCollision','NoLandscapeEdit']);a.set_actor_scale3d(V(1,1,1));c=a.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(m);c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);row=prove(a,m)
  cur=allcore();ex2=allextra();assert all(cur.get(k)==v and ex2.get(k)==oldextra[k]for k,v in oldcore.items())and {cur[k][0]for k in set(cur)-set(oldcore)}=={LABEL}
  if MODE=='SAVE':
   assert row==prev['part']and proof==prev['preflight']and H(FILE)==old
   # Only now remove exact old temporary visuals, not old assets or other city actors.
   for n in sorted(V1):assert sub.destroy_actor(by[n])
   cur=allcore();ex2=allextra();assert all(cur.get(k)==oldcore[k]and ex2.get(k)==oldextra[k]for k in keep)and {cur[k][0]for k in set(cur)-keep}=={LABEL}and not oldkeys&set(cur)and set(cur)==set(ex2)
   assert set(dirty()[0])=={MAP}and set(dirty()[1])=={PACKAGE};assert e.save_loaded_asset(m,False)and level.save_current_level()and allcore()==cur and allextra()==ex2 and dirty()==([],[])
   saved_sha=H(FILE)
   for k,val in [('CORE',cur),('EXTRA',ex2)]:
    p=Path(os.environ['HOE_C1_CLIFF_V2_OUTPUT_'+k]);assert p.parent==D and not p.exists();p.write_text(json.dumps(val,indent=2),encoding='utf8')
   OUT.write_text(json.dumps(report('CLIFF_V2_SAVED_VISUAL_REPLACEMENT',row,saved_sha,prev['screenshots']),indent=2),encoding='utf8');print('HOE CLIFF V2 SAVED VISUAL REPLACEMENT',N)
  else:
   # Visible preview only, old V1 temporarily hidden, no map save; same exact
   # RockSlope camera and additional near shot, then full restoration.
   assert MODE=='PREVIEW'and os.environ.get('HOE_C1_CLIFF_V2_VISIBLE_PREVIEW')=='1'
   for n in sorted(V1):
    a=by[n];hidden[a]=bool(a.is_temporarily_hidden_in_editor());a.set_is_temporarily_hidden_in_editor(True);assert a.is_temporarily_hidden_in_editor()
   views=[('RockSlope',world(185,172,78),world(65,99,-12)),('NearStrata',world(105,135,25),world(48,85,-20))]
   stamp=os.environ['HOE_C1_CLIFF_V2_STAMP'];shots=[];state={'h':None,'i':0,'phase':0,'t':time.monotonic(),'retry':0,'busy':False,'terminated':False}
   level.editor_set_viewport_realtime(True);level.editor_set_game_view(True);level.editor_invalidate_viewports()
   u.EditorPythonScripting.set_keep_python_script_alive(True)
   def finish(err=None):
    if state['terminated']:return
    state['terminated']=True
    if state['h']is not None:u.unregister_slate_post_tick_callback(state['h']);state['h']=None
    restored=False
    try:
     restore_preview();level.editor_invalidate_viewports();restored=True
    except Exception:err=(err or '')+' restoration error: '+traceback.format_exc()
    finally:
     rr=report('CLIFF_V2_RENDERED_PREVIEW_PASS'if not err and restored and len(shots)==len(views)else'CLIFF_V2_RENDERED_PREVIEW_FAIL',row,None,shots);rr['preview_restored_old_actors']=restored;rr['error']=err
     OUT.write_text(json.dumps(rr,indent=2),encoding='utf8');print('HOE CLIFF V2 PREVIEW',rr['status'],len(shots));u.EditorPythonScripting.set_keep_python_script_alive(False)
   def tick(dt):
    if state['busy']or state['terminated']:return
    state['busy']=True
    try:
     now=time.monotonic();n,cam,aim=views[state['i']];path=D/('CliffV2Preview_'+stamp+'_'+n+'.png')
     if state['phase']==0 and now-state['t']>5.:
      assert not path.exists();ue.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));level.editor_invalidate_viewports();state['phase']=1;state['t']=now
     elif state['phase']==1 and now-state['t']>6.:
      level.editor_invalidate_viewports();u.SystemLibrary.execute_console_command(w,'HighResShot 1 filename='+str(path).replace(chr(92),'/'));state['phase']=2;state['t']=now
     elif state['phase']==2:
      if path.is_file()and path.stat().st_size>10000 and now-state['t']>3.:
       shots.append({'name':n,'path':str(path),'sha256':H(path),'bytes':path.stat().st_size});state['i']+=1;state['phase']=0;state['t']=now;state['retry']=0
       if state['i']==len(views):finish()
      elif now-state['t']>12.:
       if state['retry']==0:state['retry']=1;state['phase']=1;state['t']=now-5.
       else:finish('actual screenshot did not render')
      else:level.editor_invalidate_viewports()
    except Exception:finish(traceback.format_exc())
    finally:state['busy']=False
   state['h']=u.register_slate_post_tick_callback(tick)
except Exception:
 if MODE=='PREVIEW':restore_preview()
 elif MODE=='SAVE'and H(FILE)==old and created:sub.destroy_actor(created)
 raise

