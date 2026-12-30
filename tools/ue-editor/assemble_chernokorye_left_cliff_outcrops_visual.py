"""Candidate-only fractured left-cliff visual rock groups, no landscape edits.
Fresh actual rock catalog/terrain preflight, temporary preview, guarded save, independent reload.
Two authored slope-conforming outcrops and four reused small scree assets. No gameplay collision.
"""
import unreal as u,os,json,math,sys,re,hashlib,random
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
assert os.environ.get('HOE_C1_CLIFF_ROCK_AUTHORIZED')=='1'and os.environ['HOE_C1_CLIFF_ROCK_MAP']==MAP
MODE=os.environ['HOE_C1_CLIFF_ROCK_MODE'];assert MODE in ('PREFLIGHT','PREVIEW','SAVE','READBACK')
old=H(FILE);assert old==os.environ['HOE_C1_CLIFF_ROCK_EXPECTED_SHA256'].upper()
OUT=Path(os.environ['HOE_C1_CLIFF_ROCK_REPORT']);assert OUT.parent==D and not OUT.exists()
def inputfile(k):
 p=Path(os.environ[k]);assert p.parent==D and p.is_file()and H(p)==os.environ[k+'_SHA256'].upper(),k;return p
oldcore=read(inputfile('HOE_C1_CLIFF_ROCK_BASE_CORE'));oldextra=read(inputfile('HOE_C1_CLIFF_ROCK_BASE_EXTRA'));assert len(oldcore)==len(oldextra)and set(oldcore)==set(oldextra)
if MODE in ('PREVIEW','SAVE'):
 pf=read(inputfile('HOE_C1_CLIFF_ROCK_PREFLIGHT'));assert pf['status']=='LEFT_CLIFF_PREFLIGHT_PASS'and pf['old_map_sha256']==old
if MODE=='SAVE':
 assert os.environ.get('HOE_C1_CLIFF_ROCK_SAVE_AUTHORIZED')=='1';prev=read(inputfile('HOE_C1_CLIFF_ROCK_PREVIEW'));assert prev['status']=='LEFT_CLIFF_PREVIEW_TEMP_VISUAL_ONLY'and prev['old_map_sha256']==old
if MODE=='READBACK':
 saved=read(inputfile('HOE_C1_CLIFF_ROCK_SAVED'));assert saved['status']=='LEFT_CLIFF_SAVED_TEMP_VISUAL_ONLY'and saved['saved_map_sha256']==old
 sc=read(inputfile('HOE_C1_CLIFF_ROCK_SAVED_CORE'));se=read(inputfile('HOE_C1_CLIFF_ROCK_SAVED_EXTRA'))
survey=read(inputfile('HOE_C1_CLIFF_ROCK_ACTUAL_SURVEY'));assert survey['map']==MAP and survey['map_sha256']==(saved['old_map_sha256']if MODE=='READBACK'else old)and len(survey['reserves'])==6
S=D/'ActualCliffEstate-20261230_050958.json';assert H(S)=='E894541E1AD68A9364DD8AA343B92B30EDAACFD0E61EF5D5CCC0AD1F70DFBEBD'
ref=read(S);C=survey['frame_cm_yaw'];assert C==ref['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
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
assert dirty()==([],[]);live=allcore();ex=allextra();assert set(live)==set(ex)and len(live)==int(os.environ['HOE_C1_CLIFF_ROCK_EXPECTED_ACTORS'])
for k,v in oldcore.items():assert live.get(k)==v and ex.get(k)==oldextra[k],('prior actor changed',k)
actors=sub.get_all_level_actors();by={a.get_actor_label():a for a in actors}
for n in ('StreetSpline_Test2','C1_Rebuild_WallSegment_01_18m','C1_Rebuild_WallSegment_02_BackWest_18m','C1_Rebuild_WallSegment_03_Northwest_18m','C1_TemporaryManorBlockout_GreatHall','C1Intermediate_PublicPedestrianSpine'):assert n in by
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/LeftCliffVisualV1'
GROUPS={
 'CrestSpur':{'center':[47.5,88.5],'ribs':[('CrestMajor',(43.,83.),3.8,2.9,6.6,21,309),('CrestMajor',(46.4,86.2),2.15,1.8,4.0,33,310),('CrestJoint',(52.,94.),3.4,2.5,5.3,36,311)]},
 'LeftComb':{'center':[78.5,109.5],'ribs':[('LeftCombMajor',(72.,105.),3.9,2.8,5.9,16,331),('LeftCombMajor',(75.4,107.8),2.2,1.7,3.8,29,332),('LeftCombJoint',(85.,114.),3.4,2.4,4.8,31,333)]}
}
# Reuse small neutral artist rocks only within sane uniform scale; no giant scaled boulder.
ART='/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/'
SCREES=[('CrestScree',(58.5,103.3),ART+'SM_RiverBankArt_Boulder',2.45,44),('CrestScree',(61.0,105.0),ART+'SM_RiverBankArt_Shelf',2.3,29),('LeftCombScree',(99.,123.),ART+'SM_RiverBankArt_Boulder',2.7,42),('LeftCombScree',(101.7,125.),ART+'SM_RiverBankArt_Boulder',2.2,51)]
names={'C1_LeftCliff_TEMP_'+k for k in GROUPS};names.update('C1_LeftCliff_TEMP_Scree'+str(i+1)for i in range(len(SCREES)))
packages={BASE+'/SM_W04_LeftCliff_'+k for k in GROUPS}
if MODE=='READBACK':assert live==sc and ex==se and {live[k][0]for k in set(live)-set(oldcore)}==names
else:assert live==oldcore and ex==oldextra and not names.intersection(by)and not any(u.EditorAssetLibrary.does_asset_exist(p)for p in packages)
land=[a for a in actors if 'Landscape'in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land];new=[a for a in actors if a.get_actor_label()in names]
reserve={q['id']:q for q in survey['reserves']};assert all(not q['missing']and q['top_counts']=={'Landscape':q['count']}for q in reserve.values()),'actual reserve blocked'
# Current exact fresh ray; no relying on old raster for geometry.
def hit(x,y,ignore):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
 h=q[1]if isinstance(q,tuple)else q;t=h.to_tuple()if h else None
 if not t or not t[0]:return None
 c=t[10];return ((t[5].z-C[2])/100,c.get_owner().get_actor_label())
def ground(x,y):
 a=hit(x,y,ig);b=hit(x,y,new);assert a and b and a[1].startswith('Landscape')and b[1].startswith('Landscape')and abs(a[0]-b[0])<.02,('occupied rock footprint',x,y,a,b);return a[0]
def checkreserve(id,x,y,extra=0.):
 r=reserve[id];assert math.dist((x,y),r['xy'])+extra<=r['reserve_radius_m']+.001,(id,x,y,extra)
 # Explicit old/future path/shaft/gate reservations, conservative separate margins.
 assert y>=76. and x<=112. and not (x>=90 and y<=88),('protected transfer zone',id,x,y)
 # No rock on future upper arrival, lift alignment, industrial shaft x115..195/Y45..110.
 assert not(35<=x<=56 and 48<=y<=70) and not(115<=x<=195 and 45<=y<=110)
 return ground(x,y)
# Detect prior actual NoCollision actor meshes using component bounds, not only top rays.
# Ignore the known sky dome class/asset and remote system actors without geometry.
for a in actors:
 if a in land or a in new:continue
 comps=[c for c in a.get_components_by_class(u.StaticMeshComponent)if G(c,'static_mesh') and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION]
 if not comps:continue
 if all('/Engine/EngineSky/'in G(c,'static_mesh').get_path_name()for c in comps):continue
 origin,ext=a.get_actor_bounds(False);loc=local(origin);r=math.hypot(ext.x,ext.y)/100
 for q in reserve.values():
  # Conservative circle broad reject only when near and vertically relevant. Known sky/far nonphysical ignored above.
  if math.dist(loc[:2],q['xy'])<r+q['reserve_radius_m'] and loc[2]-ext.z/100<q['terrain_range'][1]+12 and loc[2]+ext.z/100>q['terrain_range'][0]-3:
   raise AssertionError(('possible prior visual actor overlap',a.get_actor_label(),loc,r,q['id']))
# Dense vertex-adapted irregular fracture shells. Lower ring always embedded in
# actual local terrain, top follows terrain + limited protrusion. Rock material
# strata are deterministic, no random world scatter or terrain manipulation.
sys.path.insert(0,str(ROOT/'tools/ue-editor'));import dress_borpassazh_level as base
base.MESH_DIR=BASE
MATERIALS={
 'Granite':'/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Materials/M_RiverBankArt_Granite',
 'Slate':'/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Materials/M_RiverBankArt_Slate',
 'Damp':'/Game/HOE/World/West/Zasevye/M_W04_PortDampStone',
}
mat={k:u.load_asset(p)for k,p in MATERIALS.items()};assert all(isinstance(m,u.MaterialInterface)for m in mat.values())
geom={};support=[]
for key,g in GROUPS.items():
 M=base.Mesh(25);cx,cy=g['center'];zref=ground(cx,cy);spec=[]
 def face(k,p,inside,shade):M.face(k,[(100*(x-cx),100*(y-cy),100*(z-zref))for x,y,z in p],(100*(inside[0]-cx),100*(inside[1]-cy),100*(inside[2]-zref)),shade=shade)
 for zone,(x,y),a,b,h,yaw,seed in g['ribs']:
  R=random.Random(seed);n=13;ry=math.radians(yaw);cr=math.cos(ry);sr=math.sin(ry)
  # Long axis parallels broken contour; lean uphill from measured local gradient.
  gx=(ground(x+1,y)-ground(x-1,y))/2;gy=(ground(x,y+1)-ground(x,y-1))/2;gg=math.hypot(gx,gy);ux=gx/max(gg,.01);uy=gy/max(gg,.01)
  radii=[R.uniform(.84,1.12)for i in range(n)];rings=[];records=[]
  for j,(f,t)in enumerate(((0.,1.0),(.14,1.04),(.29,1.07),(.41,.89),(.56,.98),(.72,.93),(.87,.75),(1.,.51))):
   row=[]
   for i in range(n):
    ang=math.tau*i/n+.055*math.sin(j*1.6+i);rad=radii[i]*t*(1+.045*math.sin(i*2.7+j*3.1))
    u0=a*rad*math.cos(ang);v0=b*rad*math.sin(ang);X=x+ux*.9*f+cr*u0-sr*v0;Y=y+uy*.9*f+sr*u0+cr*v0
    z=checkreserve(zone,X,Y);exposure=-.65 if j==0 else f*h+(.18*a*math.sin(i*.65+j*.9)+.09*h*math.cos(i*1.8+j))*f
    P=(X,Y,z+exposure);row.append(P);records.append([X,Y,z,exposure])
   rings.append(row)
  centerz=ground(x,y);inside=(x,y,centerz+.45*h)
  for j,(a0,b0)in enumerate(zip(rings,rings[1:])):
   for i in range(n):
    # coherent seams along levels, muted wet lower rock, rare dark planar joints.
    k='Damp'if j==0 else 'Slate'if (j in (2,4) and i%3==0)or(i==3 and j==3)else 'Granite'
    shade=.86-.035*j+.025*math.sin(seed+i*.8+j)
    face(k,[a0[i-1],a0[i],b0[i]],inside,shade);face(k,[a0[i-1],b0[i],b0[i-1]],inside,shade)
  # Closed buried bottom and fractured broad top cap; no levitating thin surface.
  low=(x,y,centerz-.75);tx=x+ux*.9;ty=y+uy*.9;tz=checkreserve(zone,tx,ty)+h*1.04;high=(tx,ty,tz)
  for i in range(n):
   face('Damp',[low,rings[0][i],rings[0][i-1]],inside,.72);face('Granite',[high,rings[-1][i-1],rings[-1][i]],inside,.9)
  spec.append({'reserve':zone,'center':[x,y],'height_m':h,'vertex_support':records,'base_embed_m':.65,'top_center':[tx,ty,tz]})
 geom[key]={'M':M,'center':[cx,cy,zref],'spec':spec};support.append({'id':key,'center':[cx,cy,zref],'ribs':spec})
# Reused small scree at two localized ends; exact catalog path/bounds and modest uniform scale.
catalog={q['asset']:q for q in survey['rock_catalog']};stones=[]
for j,(zone,(x,y),path,scale,yaw0)in enumerate(SCREES):
 assert 1.0<=scale<=3.0 and path in catalog
 m=u.load_asset(path);assert isinstance(m,u.StaticMesh);bb=m.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]]
 assert max(abs(a-b)for v,t in zip(bounds,catalog[path]['bounds_cm'])for a,b in zip(v,t))<.01 and m.get_num_triangles(0)==catalog[path]['lod0_triangles']
 r=max(math.hypot(x0,y0)for x0 in (bb.min.x,bb.max.x)for y0 in (bb.min.y,bb.max.y))*scale/100;checkreserve(zone,x,y,r)
 yaw=math.radians(yaw0);c=math.cos(yaw);s=math.sin(yaw);z0=[]
 for u0 in (bb.min.x/100*scale,0.,bb.max.x/100*scale):
  for v0 in (bb.min.y/100*scale,0.,bb.max.y/100*scale):
   X=x+u0*c-v0*s;Y=y+u0*s+v0*c;z0.append(checkreserve(zone,X,Y))
 # Embed lower AABB below downhill ground; require visibly exposed body, no floating.
 base_z=min(z0)-.12;top=base_z+(bb.max.z-bb.min.z)*scale/100
 assert top-min(z0)>.55 and top-max(z0)>.05,('scree buried/steep slope',zone,x,y,z0,top)
 z=base_z-bb.min.z*scale/100;stones.append({'label':'C1_LeftCliff_TEMP_Scree'+str(j+1),'asset':path,'bounds_cm':bounds,'center':[x,y,z],'yaw':C[3]+yaw0,'scale':scale,'ground_range':[min(z0),max(z0)],'base_embed_m':.12,'actual_asset_triangles':m.get_num_triangles(0)})
pre={'groups':support,'scree':stones}
if MODE in ('SAVE','PREVIEW'):assert pre==pf['preflight'],'fresh exact rock support differs'
if MODE=='PREFLIGHT':
 assert allcore()==oldcore and allextra()==oldextra and H(FILE)==old and dirty()==([],[])
 OUT.write_text(json.dumps({'status':'LEFT_CLIFF_PREFLIGHT_PASS','old_map_sha256':old,'baseline_actor_count':len(oldcore),'preflight':pre,'asset_packages':sorted(packages),'actor_labels':sorted(names),'scope':'temporary visual only; no placement'},indent=2),encoding='utf8')
 print('HOE LEFT CLIFF PREFLIGHT PASS',len(geom),len(stones));raise SystemExit(0)

created={};assets={};rows=[];e=u.EditorAssetLibrary
def actor(label,m,xyz,yaw,scale=1.):
 a=sub.spawn_actor_from_class(u.StaticMeshActor,world(*xyz),u.Rotator(yaw=yaw));assert a;created[label]=a;a.set_actor_label(label);a.set_folder_path('C1_Rebuild/TEMP_VISUAL_LEFT_CLIFF');a.set_editor_property('tags',['C1_LeftCliff_TEMP_VISUAL_ONLY','NoGameplayCollision','NoLandscapeEdit']);a.set_actor_scale3d(V(scale,scale,scale));c=a.get_component_by_class(u.StaticMeshComponent);c.set_static_mesh(m);c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);return a
def prove(a,m,xyz,yaw,scale):
 c=a.get_component_by_class(u.StaticMeshComponent);assert G(c,'static_mesh')==m and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and math.dist(local(a.get_actor_location()),xyz)<.001 and abs(((a.get_actor_rotation().yaw-yaw+180)%360)-180)<.001 and (a.get_actor_scale3d()-V(scale,scale,scale)).length()<1e-6
try:
 if MODE!='READBACK':assert e.does_directory_exist(BASE)or e.make_directory(BASE)
 for k,g in sorted(geom.items()):
  M=g['M'];name='SM_W04_LeftCliff_'+k;label='C1_LeftCliff_TEMP_'+k;pts=[v for part in M.parts.values()for v in part[0]];lo=[min(p[i]for p in pts)for i in range(3)];hi=[max(p[i]for p in pts)for i in range(3)];tri=sum(len(part[3])for part in M.parts.values())
  if MODE=='READBACK':m=u.load_asset(BASE+'/'+name);a=by[label]
  else:
   base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(M);m=base.write_static_mesh(name,dyn,mat,slots,'none');assert m;a=actor(label,m,g['center'],C[3]);assets[label]=m
  bb=m.get_bounding_box();actual=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];assert max(abs(x-y)for p,r in zip(actual,[lo,hi])for x,y in zip(p,r))<.1 and m.get_num_triangles(0)==tri and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled')
  assert {str(G(j,'material_slot_name'))for j in G(m,'static_materials')}==set(M.parts);prove(a,m,g['center'],C[3],1.)
  rows.append({'label':label,'asset':m.get_path_name(),'center':g['center'],'yaw':C[3],'bounds_cm':actual,'triangles':tri,'slots':sorted(M.parts),'collision':'NoCollision; TEMP VISUAL ONLY'})
 for q in stones:
  m=u.load_asset(q['asset']);a=by[q['label']]if MODE=='READBACK'else actor(q['label'],m,q['center'],q['yaw'],q['scale']);prove(a,m,q['center'],q['yaw'],q['scale']);rows.append(dict(q,collision='NoCollision; reused artist rock'))
 current=allcore();ex2=allextra();assert set(current)==set(ex2)and all(current.get(k)==v and ex2.get(k)==oldextra[k]for k,v in oldcore.items())and {current[k][0]for k in set(current)-set(oldcore)}==names
 status='LEFT_CLIFF_PREVIEW_TEMP_VISUAL_ONLY';savedsha=None
 if MODE=='READBACK':
  assert current==sc and ex2==se and rows==saved['parts']and pre==saved['preflight']and H(FILE)==old and dirty()==([],[]);status='LEFT_CLIFF_READBACK_PASS';savedsha=old
 elif MODE=='SAVE':
  assert rows==prev['parts']and pre==prev['preflight']and H(FILE)==old and set(dirty()[0])=={MAP}and set(dirty()[1])==packages
  for m in assets.values():assert e.save_loaded_asset(m,False)
  assert level.save_current_level()and allcore()==current and allextra()==ex2 and dirty()==([],[]);status='LEFT_CLIFF_SAVED_TEMP_VISUAL_ONLY';savedsha=H(FILE)
 else:
  for a in created.values():assert sub.destroy_actor(a)
  assert allcore()==oldcore and allextra()==oldextra and H(FILE)==old
 if MODE in ('SAVE','READBACK'):
  for key,val in [('CORE',current),('EXTRA',ex2)]:
   p=Path(os.environ['HOE_C1_CLIFF_ROCK_OUTPUT_'+key]);assert p.parent==D and not p.exists();p.write_text(json.dumps(val,indent=2),encoding='utf8')
 OUT.write_text(json.dumps({'status':status,'old_map_sha256':old,'saved_map_sha256':savedsha,'baseline_actor_count':len(oldcore),'preflight':pre,'parts':rows,'actor_labels':sorted(names),'asset_packages':sorted(packages),'scope':'temporary visual only; no terrain, gameplay, road/lift/estate changes'},indent=2),encoding='utf8');print('HOE LEFT CLIFF',status,len(rows),sum(q.get('triangles',0)for q in rows))
except Exception:
 if MODE!='READBACK'and H(FILE)==old:
  for a in created.values():sub.destroy_actor(a)
 raise


