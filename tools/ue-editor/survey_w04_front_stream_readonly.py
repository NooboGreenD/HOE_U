"""Read-only actual Province_West stream/river/bridge reconnaissance. Separate front/downstream/confluence slots; no edits/save."""
import unreal as u,json,math,os,time,traceback,hashlib
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/W04RailSurveyStaging');P=R/'docs/w04/chernokorye-front-stream-audit.json';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='F87F72CB96CA3C05EB28A67267726F931AD96D5C0DABF776F81D661EBC35529F';plan=json.load(open(P));assert plan['status']=='OFFLINE_ACTUAL_WATERSHED_PROBE_CONTRACT_NO_ROUTE_APPROVAL'
for path,h in plan['source_hashes'].items():
 p=Path(path);p=p if p.is_absolute()else R/p;assert p.is_file()and hashlib.sha256(p.read_bytes()).hexdigest().upper()==h,path
mode=os.environ.get('HOE_W04_STREAM_SURVEY_STAGE','front');assert mode in ('front','downstream','confluence','all');stages=('front','downstream','confluence')if mode=='all'else(mode,);out=D/('ProvinceWest_FrontStream_'+mode+'_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);wp=u.WorldPartitionBlueprintLibrary;w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West'and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);O=plan['historical_gate_frame'];t=math.radians(O[3]);c,s=math.cos(t),math.sin(t)
def world(x,y,z=0):return O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c),O[2]+100*z
def local(x,y,z):X,Y=(x-O[0])/100,(y-O[1])/100;return X*c+Y*s,Y*c-X*s,(z-O[2])/100
def xyz(p):return [float(p.x),float(p.y),float(p.z)]
def dirty():return sorted({p.get_path_name()for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())})
before_dirty=dirty();assert not before_dirty;before={a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()};requested=[];report={'status':'INCOMPLETE','world':w.get_path_name(),'mode':mode,'before_dirty':before_dirty,'source_hashes_exact':True,'audit_sha256':hashlib.sha256(P.read_bytes()).hexdigest().upper(),'sources':[],'grids':{},'fine_profiles':{},'water_sections':[]}
zones=[(st,i,z)for st in stages for i,z in enumerate(plan['live_probe_zones'][st])]
# Live current terrain, exact limited footprint. All descriptors in area recorded; force-load bounded subset only.
def bounds_local(a,b):
 p=[local(x,y,z)for x in(a[0],b[0])for y in(a[1],b[1])for z in(a[2],b[2])];return [[min(x[i]for x in p)for i in(0,1,2)],[max(x[i]for x in p)for i in(0,1,2)]]
def trace(x,y,ignore):
 X,Y,_=world(x,y);r=u.SystemLibrary.line_trace_single(w,V(X,Y,32000),V(X,Y,-25000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,False);h=r[1]if isinstance(r,tuple)else r
 if not h:return None,None
 t=h.to_tuple();
 if not t[0]:return None,None
 owner=next((v for v in t if isinstance(v,u.Actor)),None);comp=next((v for v in t if isinstance(v,u.PrimitiveComponent)),None);owner=comp.get_owner()if comp else owner
 if not owner:return None,None
 return owner,dict(actor=owner.get_actor_label(),class_=owner.get_class().get_name(),component=comp.get_name()if comp else '',world_cm=xyz(t[5]),local_m=local(*xyz(t[5])))
cache={}
def sample(x,y):
 k=(round(x,4),round(y,4));
 if k in cache:return cache[k]
 ig=[];other=[];land=None
 for i in range(32):
  a,h=trace(x,y,ig)
  if not a:break
  if isinstance(a,u.LandscapeProxy):land=h;break
  other.append(h);ig.append(a)
 q=dict(xy_local_m=k,xy_world_cm=world(x,y)[:2],landscape=land,first_surface=other[0]if other else land,nonland_above=other,blocker_limit=len(other)==32);cache[k]=q;return q

def grid(z):
 x0,x1,y0,y1,step=z;return [(x0+i*step,y0+j*step)for i in range(math.floor((x1-x0)/step+1e-8)+1)for j in range(math.floor((y1-y0)/step+1e-8)+1)]
def water_triangles(a,windows):
 comp=a.get_component_by_class(u.StaticMeshComponent);m=G(comp,'static_mesh');dm=u.DynamicMesh();u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(m,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());n=dm.get_triangle_count();T=comp.get_world_transform();tri=[];valid=0
 for i in range(n):
  h=dm.get_triangle_positions(i);assert len(h)==4 and h[0],i;valid+=1;v=[local(*xyz(u.MathLibrary.transform_location(T,p)))for p in h[1:]];b=[min(q[0]for q in v),min(q[1]for q in v),max(q[0]for q in v),max(q[1]for q in v)]
  if any(b[0]<=x1 and b[2]>=x0 and b[1]<=y1 and b[3]>=y0 for x0,x1,y0,y1,_ in windows):tri.append((i,v,b))
 assert valid==n and tri;return n,tri

def water_at(P,tri):
 x,y=P;hits=[]
 for i,v,b in tri:
  if not(b[0]-1e-8<=x<=b[2]+1e-8 and b[1]-1e-8<=y<=b[3]+1e-8):continue
  a,b,c=v;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
  if abs(den)<1e-12:continue
  U=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;V=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;W=1-U-V
  if min(U,V,W)>=-1e-7:hits.append(dict(triangle=i,z_local_m=U*a[2]+V*b[2]+W*c[2]))
 return max(hits,key=lambda h:h['z_local_m'])if hits else None
failure=None
try:
 raw=wp.get_actor_descs();ds=raw[1]if isinstance(raw,tuple)else raw;land=[];essential=[];optional=[];explicit={'West_River_41','West_River_42','W04_DuesBridge','C1_StoneGate_01','W04_Burgess_102','W04_Burgess_103'};terms=('road','bridge','rail','wall','gate','burgess','estate','quarry','hoist','water','river','stream','path','terrace','depot')
 for q in ds:
  label=str(G(q,'label'));name=str(G(q,'name'));cl=G(q,'native_class');klass=cl.get_name()if cl else '';B=G(q,'bounds');b=bounds_local(xyz(G(B,'min')),xyz(G(B,'max')));matched=[f'{st}_{i}'for st,i,(x0,x1,y0,y1,_)in zones if b[0][0]<=x1+15 and b[1][0]>=x0-15 and b[0][1]<=y1+15 and b[1][1]>=y0-15];
  if not matched and label not in explicit:continue
  rec=dict(label=label,name=name,class_=klass,package=str(G(q,'actor_package')),bounds_local_m=b,zones=matched,loaded_before=name in before);report['sources'].append(rec)
  if klass in ('Landscape','LandscapeStreamingProxy')and matched:land.append((q,rec))
  elif label in explicit:essential.append((q,rec))
  elif matched and any(k in label.lower()for k in terms)and 'pcg' not in label.lower() and 'partition' not in klass.lower() and 'instancedfoliage' not in klass.lower():optional.append((q,rec))
 optional.sort(key=lambda x:((x[1]['bounds_local_m'][1][0]-x[1]['bounds_local_m'][0][0])*(x[1]['bounds_local_m'][1][1]-x[1]['bounds_local_m'][0][1]),x[1]['label']));assert len(land)<=12,('too many Landscape descriptors',len(land));chosen=land+essential+optional[:100];report['land_count']=len(land);report['essential_count']=len(essential);report['optional_total']=len(optional);report['optional_cap']=100;requested=[G(q,'guid')for q,r in chosen if not r['loaded_before']];report['requested_names']=[r['name']for q,r in chosen if not r['loaded_before']]
 if requested:wp.load_actors(requested)
 loaded={a.get_name():a for a in sub.get_all_level_actors()};report['missing_requested']=[r['name']for q,r in chosen if r['name']not in loaded];assert not report['missing_requested'];by={a.get_actor_label():a for a in loaded.values()};
 for rr in report['sources']:rr['loaded_for_survey']=rr['name']in loaded
 # Verify actual actor/source mesh identity independent of collision. Water is NoCollision by authored design.
 source=by['West_River_41'];comp=source.get_component_by_class(u.StaticMeshComponent);m=G(comp,'static_mesh');src=plan['water_meshes']['West_River_41'];assert m.get_path_name()==src['actor']['meshes'][0]['asset'];assert math.dist(xyz(source.get_actor_location()),src['source_center_cm'])<.5;assert comp.get_material(0).get_name()=='M_WestFlow';report['actual_main_water']=dict(actor=source.get_actor_label(),package=source.get_package().get_path_name(),mesh=m.get_path_name(),location_cm=xyz(source.get_actor_location()),material=comp.get_material(0).get_path_name(),collision=str(comp.get_collision_enabled()),authored_triangles=src['triangles'],actual_render_lod0_triangles=m.get_num_triangles(0))
 assert source.get_package().get_path_name()==src['actor']['package']
 for st,i,z in zones:
  rows=[sample(x,y)for x,y in grid(z)];report['grids'][f'{st}_{i}']=dict(count=len(rows),landscape_hits=sum(q['landscape']is not None for q in rows),nonland_hits=sum(bool(q['nonland_above'])for q in rows),samples=rows);print('W04 STREAM GRID',st,i,len(rows))
 if 'front'in stages:
  for f in plan['live_fine_cross_profiles']:
   rows=[sample(x,y)for x,y in f['axis_probe_xy']];report['fine_profiles'][f['id']]=dict(center=f['center'],samples=rows,landscape_hits=sum(q['landscape']is not None for q in rows))
 if 'confluence'in stages:
  windows=plan['live_probe_zones']['confluence'];n,tris=water_triangles(source,windows);report['actual_main_water']['actual_dynamic_lod0_triangles']=n;report['actual_main_water']['triangles_within_outlet_windows']=len(tris)
  for q in plan['confluence_recon']:
   rows=[]
   for xy in q['cross_section_points_local_m']:
    h=sample(*xy);water=water_at(xy,tris);rows.append(dict(xy_local_m=xy,landscape=h['landscape'],other=h['nonland_above'],actual_water_triangle=water,water_depth_m=water['z_local_m']-h['landscape']['local_m'][2]if water and h['landscape']else None))
   center=water_at(q['center'][:2],tris);assert center and abs(center['z_local_m']-q['source_water_level_local_m'])<.05,('actual water LOD0 level mismatch',q['id'],center,q['source_water_level_local_m']);report['water_sections'].append(dict(id=q['id'],center_water=center,expected_source_z=q['source_water_level_local_m'],rows=rows))
 report['missing_terrain_count']=sum(q['landscape']is None for q in cache.values());report['status']='ACTUAL_SURVEY_COMPLETE_ROUTE_NOT_APPROVED'if not report['missing_terrain_count']else'ACTUAL_SURVEY_MISSING_TERRAIN_ROUTE_REJECTED';report['route_approved']=False
except Exception:
 failure=traceback.format_exc();report['error']=failure;report['status']='FAIL_ACTUAL_SURVEY';print(failure)
finally:
 if requested:
  try:wp.unload_actors(requested)
  except Exception as e:report['restore_load_error']=repr(e)
 after={a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()};report['after_dirty']=dirty();report['actor_load_diff']={'new_remaining':sorted(set(after)-set(before)),'preexisting_missing':sorted(set(before)-set(after))};report['dirty_changed']=report['after_dirty']!=before_dirty;report['no_save']=True
 if report['dirty_changed']or any(report['actor_load_diff'].values())or report.get('restore_load_error'):report['status']='FAIL_DIRTY_OR_LOAD_RESTORE'
 out.write_text(json.dumps(report,indent=2),encoding='utf8');print('W04 FRONT STREAM ACTUAL SURVEY',str(out),report['status'])
if failure or report['status']!='ACTUAL_SURVEY_COMPLETE_ROUTE_NOT_APPROVED':raise RuntimeError(report['status'])
