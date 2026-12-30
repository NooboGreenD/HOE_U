"""Read-only registration of original local W04 rock meshes against original actual actor top samples. Current candidate only; never loads original Province_West or actor packages, no asset/map edits. Optional registered component current terrain support screen, conditional landscape material ownership audit."""
import unreal as u,json,math,os,hashlib,time,traceback,collections,statistics
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=R/'docs/w04/chernokorye-original-basalt-cliff-registration-v1.json';assert sha(PLAN)=='B3CCE6A4F583ACA3B0835A417980B70278324D715C28CAB2CAE431A2BC38D248';plan=json.load(open(PLAN));assert len(plan['historical_original_actor_tops']['W04_Blackroot_basalt'])==179;MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start=sha(MP);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'and start==os.environ['HOE_C1_CLIFFREG_BASELINE_MAP_SHA256'].upper();base=Path(os.environ['HOE_C1_CLIFFREG_BASELINE_PATH']);assert base.parent==D and sha(base)==os.environ['HOE_C1_CLIFFREG_BASELINE_SHA256'].upper();baseline=json.load(open(base));MODE=os.environ.get('HOE_C1_CLIFFREG_MODE','BASALT');assert MODE in('BASALT','BASALT_AND_SCARP');ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();actors=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in actors};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in actors};land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert land;ignore_land=[a for a in actors if a not in land];landlabels={a.get_actor_label()for a in land};V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
def frame(o,yaw):
 c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw));ox,oy,oz=o
 def at(x,y,z=0):return V(ox+100*(x*c-y*s),oy+100*(x*s+y*c),oz+100*z)
 def local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return [X*c+Y*s,Y*c-X*s,(v.z-oz)/100]
 return at,local
at,local=frame(plan['frame_cm_yaw'][:3],plan['frame_cm_yaw'][3]);lower_at,_=frame(plan['lower_frame_cm_yaw'][:3],plan['lower_frame_cm_yaw'][3]);assert math.dist(local(at(2.1,-3.4,5.6)),[2.1,-3.4,5.6])<1e-8

def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',plan_sha256=sha(PLAN),map_sha256=start,baseline_sha256=sha(base),actor_count=len(actors),mode=MODE,asset_catalog={},registrations=[],actual_registered_components=[],near_protected_components=[],material_ownership={},no_save=True,no_placement=True,no_terrain_change=True,original_map_loaded=False,not_build_approval=True);cache={}
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(world,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(actor=raw[9].get_actor_label(),xyz=local(raw[5]))if raw and raw[9]else None

def probe(x,y):
 key=(round(x,6),round(y,6));r=cache.get(key)
 if r is None:
  g=trace(x,y,ignore_land);gc=trace(x,y,ignore_land,complex=True);t=trace(x,y,[]);tc=trace(x,y,[],complex=True);r=dict(xy=[x,y],terrain=g,terrain_complex=gc,top=t,top_complex=tc,terrain_valid=bool(g and gc and g['actor']in landlabels and gc['actor']in landlabels and abs(g['xyz'][2]-gc['xyz'][2])<.01),old_collision_clear=bool(t and tc and t['actor']in landlabels and tc['actor']in landlabels));cache[key]=r
 return r

def bbox(P):return [min(v[i]for v in P)for i in range(3)]+[max(v[i]for v in P)for i in range(3)]
def xy_overlap(a,b,margin=0.):return min(a[3]+margin,b[3])-max(a[0]-margin,b[0])>0 and min(a[4]+margin,b[4])-max(a[1]-margin,b[1])>0
# Exact current old component bounds including no-collision rock/wall/route. Conservative overlap is reported, not silently waived. Long path broad boxes may later need explicit render narrowphase.
target=plan['source_only_target_region']['bounds_upper_local_m'];tb=[target[0],target[2],-200,target[1],target[3],200];mesh_types=tuple(v for v in(getattr(u,'StaticMeshComponent',None),getattr(u,'ProceduralMeshComponent',None),getattr(u,'DynamicMeshComponent',None),getattr(u,'SkeletalMeshComponent',None))if v is not None)
for actor in actors:
 if actor in land:continue
 label=actor.get_actor_label();n=label.lower()
 if any(k in n for k in('skysphere','skyatmosphere','skydome','volumetriccloud','exponentialheightfog')):continue
 for comp in actor.get_components_by_class(u.PrimitiveComponent):
  if not isinstance(comp,mesh_types):continue
  try:
   p,e,_=u.SystemLibrary.get_component_bounds(comp);bb=bbox([local(p+V(dx*e.x,dy*e.y,dz*e.z))for dx in(-1,1)for dy in(-1,1)for dz in(-1,1)]);asset=None
   if isinstance(comp,u.StaticMeshComponent):sm=G(comp,'static_mesh');asset=sm.get_path_name()if sm else None
   if xy_overlap(bb,tb,3.):report['near_protected_components'].append(dict(actor=label,component=comp.get_name(),asset=asset,bounds_upper_local_m=bb,replaceable_v1_visual_only=label.startswith('C1_LeftCliff_TEMP_'),current_collision=str(G(comp,'collision_enabled'))))
  except Exception:report.setdefault('unresolved_components',[]).append(dict(actor=label,component=comp.get_name(),error=traceback.format_exc()))
# Local registration hypotheses only, no fitted arbitrary translations. All asset geometry converted from cm.
# Pure numeric transform after exact frame agreement. Avoid millions of reflected Vector calls on large original render meshes.
fx,fy,fz,fyaw=plan['frame_cm_yaw'];lx,ly,lz,lyaw=plan['lower_frame_cm_yaw'];uc,us=math.cos(math.radians(fyaw)),math.sin(math.radians(fyaw));rc,rs=math.cos(math.radians(lyaw-fyaw)),math.sin(math.radians(lyaw-fyaw));L0=local(V(lx,ly,lz));
def transform(v,mode):
 x,y,z=v
 if mode=='UPPER_LOCAL_IDENTITY':return [x/100,y/100,z/100]
 if mode=='UPPER_WORLD_AXES':return [(x*uc+y*us)/100,(y*uc-x*us)/100,z/100]
 if mode=='LOWER_LOCAL_FRAME':return [L0[0]+(x*rc-y*rs)/100,L0[1]+(x*rs+y*rc)/100,L0[2]+z/100]
 if mode=='ABSOLUTE_WORLD':X,Y=(x-fx)/100,(y-fy)/100;return [X*uc+Y*us,Y*uc-X*us,(z-fz)/100]
 raise ValueError(mode)
assert math.dist(transform([210,-340,560],'LOWER_LOCAL_FRAME'),local(lower_at(2.1,-3.4,5.6)))<1e-8
assert math.dist(transform([210,-340,560],'UPPER_WORLD_AXES'),local(V(fx+210,fy-340,fz+560)))<1e-8
HYP=('UPPER_LOCAL_IDENTITY','UPPER_WORLD_AXES','LOWER_LOCAL_FRAME','ABSOLUTE_WORLD')

def index(T,step=8.):
 out=collections.defaultdict(list)
 for i,P in enumerate(T):
  x0,y0=min(p[0]for p in P),min(p[1]for p in P);x1,y1=max(p[0]for p in P),max(p[1]for p in P)
  for X in range(math.floor(x0/step),math.floor(x1/step)+1):
   for Y in range(math.floor(y0/step),math.floor(y1/step)+1):out[X,Y].append(i)
 return out

def zhits(x,y,T,I,step=8.):
 z=[]
 for i in I.get((math.floor(x/step),math.floor(y/step)),[]):
  A,B,C=T[i];ux,uy=B[0]-A[0],B[1]-A[1];vx,vy=C[0]-A[0],C[1]-A[1];wx,wy=x-A[0],y-A[1];den=ux*vy-uy*vx
  if abs(den)<1e-10:continue
  b=(wx*vy-wy*vx)/den;c=(ux*wy-uy*wx)/den;a=1-b-c
  if min(a,b,c)>=-1e-7:z.append(a*A[2]+b*B[2]+c*C[2])
 return z

def percentile(v,q):
 v=sorted(v);return v[min(len(v)-1,math.ceil(q*len(v))-1)]
def registration(raw,refs,name):
 results=[];best=None
 for mode in HYP:
  T=[[transform(v,mode)for v in P]for P in raw];B=bbox([v for P in T for v in P]);HB=bbox([p['upper_xyz_m']for p in refs]);I=index(T)if xy_overlap(B,HB,.1)else {};rec=[];err=[]
  for p in refs:
   x,y,z=p['upper_xyz_m'];hits=zhits(x,y,T,I);actual=max(hits)if hits else None;rec.append(dict(historical_xyz=[x,y,z],render_top_z=actual,delta_m=(actual-z)if actual is not None else None))
   if hits:err.append(abs(actual-z))
  fraction=len(err)/len(refs);median=statistics.median(err)if err else None;p90=percentile(err,.90)if err else None;threshold=.80 if 'basalt'in name else .75;passed=fraction>=threshold and median is not None and median<=.25 and p90<=.60;res=dict(hypothesis=mode,asset_upper_bounds=B,hits=len(err),historical_count=len(refs),hit_fraction=fraction,median_abs_top_error_m=median,p90_abs_top_error_m=p90,passed=passed,records=rec);results.append(res)
  if passed and (best is None or (fraction,-median,-p90)>(best[0]['hit_fraction'],-best[0]['median_abs_top_error_m'],-best[0]['p90_abs_top_error_m'])):best=(res,T)
 return results,best

# Connected components through welded actual positions (0.05cm), not vertex-index connectivity across normals/material islands. Exact render triangles retained by ID, no mesh write.
def components(raw,T):
 N=len(raw);parent=list(range(N));rank=[0]*N;seen={};keys=[]
 def find(x):
  while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
  return x
 def union(a,b):
  a,b=find(a),find(b)
  if a==b:return
  if rank[a]<rank[b]:a,b=b,a
  parent[b]=a
  if rank[a]==rank[b]:rank[a]+=1
 for i,P in enumerate(raw):
  K=[tuple(round(v/.05)for v in p)for p in P];keys.append(K)
  for k in K:
   if k in seen:union(i,seen[k])
   else:seen[k]=i
 groups=collections.defaultdict(list)
 for i in range(N):groups[find(i)].append(i)
 out=[]
 for ids in groups.values():
  B=bbox([v for i in ids for v in T[i]]);edges=collections.Counter(tuple(sorted((a,b)))for i in ids for a,b in zip(keys[i],keys[i][1:]+keys[i][:1]));open_edges=sum(v==1 for v in edges.values());nonmanifold=sum(v>2 for v in edges.values());out.append(dict(first_triangle=min(ids),triangle_count=len(ids),bounds_upper_local_m=B,weld_open_edges=open_edges,weld_nonmanifold_edges=nonmanifold,closed_manifold=open_edges==0 and nonmanifold==0,triangle_ids=ids))
 return out

def support_screen(asset,comp,T):
 B=comp['bounds_upper_local_m'];ids=comp['triangle_ids'];tri=[T[i]for i in ids];I=index(tri);X0,Y0,Z0,X1,Y1,Z1=B;step=1.0 if (X1-X0)*(Y1-Y0)<=900 else 1.5;records=[]
 nx=max(1,math.ceil((X1-X0)/step));ny=max(1,math.ceil((Y1-Y0)/step));
 for i in range(nx+1):
  for j in range(ny+1):
   x=X0+(X1-X0)*i/nx;y=Y0+(Y1-Y0)*j/ny;hits=zhits(x,y,tri,I)
   if not hits:continue
   low,high=min(hits),max(hits);p=probe(x,y);g=p['terrain_complex']['xyz'][2]if p['terrain_valid']else None;records.append(dict(xy=[x,y],mesh_bottom_z=low,mesh_top_z=high,ground_z=g,actual_terrain_valid=p['terrain_valid'],actual_old_collision_clear=p['old_collision_clear'],current_top=p['top'],intersects_terrain=bool(g is not None and low-.20<=g<=high+.05),visible_relief_m=high-g if g is not None else None,unembedded_gap_m=max(0.,low-g)if g is not None else None))
 N=len(records);supported=sum(q['intersects_terrain']for q in records);visible=sum(q['visible_relief_m'] is not None and q['visible_relief_m']>=.5 for q in records);floating=max((q['unembedded_gap_m']for q in records if q['unembedded_gap_m'] is not None),default=999.);valid=all(q['actual_terrain_valid']and q['actual_old_collision_clear']for q in records);overlap=[q for q in report['near_protected_components']if xy_overlap(B,q['bounds_upper_local_m'],2.)];blocked=[q for q in overlap if not q['replaceable_v1_visual_only']];reserves=[r for r in plan['source_only_target_region']['avoid_future_access_boxes']if xy_overlap(B,[r['bounds'][0],r['bounds'][2],-200,r['bounds'][1],r['bounds'][3],200],2.)];passed=bool(N>=16 and supported/N>=.60 and visible/N>=.25 and floating<=.20 and valid and not blocked and not reserves and comp['closed_manifold']);return dict(asset=asset,first_triangle=comp['first_triangle'],triangle_ids=ids,triangle_count=len(ids),bounds_upper_local_m=B,closed_manifold=comp['closed_manifold'],sample_count=N,supported_fraction=supported/N if N else 0.,visible_fraction=visible/N if N else 0.,max_unembedded_gap_m=floating,actual_terrain_collision_clear=valid,protected_overlaps=blocked,old_v1_visual_overlap=[q for q in overlap if q['replaceable_v1_visual_only']],future_reserve_conflicts=reserves,passed_support_screen=passed,not_build_approval=True,records=records)
# Existing local asset catalogue all names, no original map/actor load. Render data only for requested original variants.
for name,d in plan['original_assets'].items():
 rec=dict(asset=d['asset'],source_sha256=d['sha256']);report['asset_catalog'][name]=rec
 try:
  asset=u.load_asset(d['asset']);assert isinstance(asset,u.StaticMesh);file=R/'HOE/Content'/(d['asset'].removeprefix('/Game/')+'.uasset');assert sha(file)==d['sha256'];bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];rec.update(bounds_cm=bounds,actual_lod0_triangles=asset.get_num_triangles(0),materials=[dict(slot=str(G(q,'material_slot_name')),path=G(q,'material_interface').get_path_name())for q in G(asset,'static_materials')]);
  if not d['registration_candidate'] or (MODE=='BASALT'and 'scarp'in name):continue
  dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();S(opts,'request_tangents',False);req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(asset,dm,opts,req,False);N=dm.get_triangle_count();assert N==asset.get_num_triangles(0)and 0<N<=200000,('bounded read-only mesh catalogue',name,N);raw=[]
  for i in range(N):
   ok,A,B,C=dm.get_triangle_positions(i);assert ok;raw.append([[v.x,v.y,v.z]for v in(A,B,C)])
  del dm;refs=plan['historical_original_actor_tops'][d['historical_actor']];res,best=registration(raw,refs,name);entry=dict(asset=name,actual_render_triangles=N,historical_actor=d['historical_actor'],hypotheses=res,registration_pass=bool(best));report['registrations'].append(entry)
  if not best:continue
  match,T=best;entry['best_hypothesis']=match['hypothesis'];cc=components(raw,T);entry['connected_component_count']=len(cc);entry['closed_manifold_count']=sum(q['closed_manifold']for q in cc);entry['component_summary']=[{k:v for k,v in q.items()if k!='triangle_ids'}for q in cc]
  # Entire connected natural volume only, no arbitrary clipping. Target and old protected reserve bounds strict; no large whole city band.
  for q in cc:
   B=q['bounds_upper_local_m'];X0,Y0,Z0,X1,Y1,Z1=B
   if not(X0>=target[0] and X1<=target[1] and Y0>=target[2]and Y1<=target[3]and Z1-Z0>=2 and q['triangle_count']>=100):continue
   rec2=support_screen(name,q,T);rec2['registration_hypothesis']=match['hypothesis'];report['actual_registered_components'].append(rec2)
 except Exception:rec['error']=traceback.format_exc()
# Conditional material fallback ownership audit, strictly reads candidate only. No layer painting/material assignments. Original map file hash for provenance, never load it.
mat=plan['material_fallback'];mpath=mat['source_asset'];mf=R/'HOE/Content'/(mpath.removeprefix('/Game/')+'.uasset');assert sha(mf)==mat['source_sha256'];main=R/'HOE/Content/HOE/Maps/Province_West.umap';MI=u.load_asset(mpath);assert isinstance(MI,u.Material);mreport=dict(original_material_path=MI.get_path_name(),original_material_sha256=sha(mf),original_main_map_sha256=sha(main)if main.is_file()else None,properties={},landscapes=[],textures=[],functions=[],candidate_assignment_ownership_proven=False,no_height_or_weightmap_changes=True)
for name in('MP_BASE_COLOR','MP_NORMAL','MP_ROUGHNESS','MP_SPECULAR','MP_METALLIC','MP_WORLD_POSITION_OFFSET','MP_AMBIENT_OCCLUSION'):
 try:
  prop=getattr(u.MaterialProperty,name);node=u.MaterialEditingLibrary.get_material_property_input_node(MI,prop);output=u.MaterialEditingLibrary.get_material_property_input_node_output_name(MI,prop)if hasattr(u.MaterialEditingLibrary,'get_material_property_input_node_output_name')else None;mreport['properties'][name]=dict(node_class=node.get_class().get_name()if node else None,node_path=node.get_path_name()if node else None,output_name=str(output)if output is not None else None)
 except Exception:mreport['properties'][name]=dict(error=traceback.format_exc())

def assetpath(v):return v.get_path_name()if v else None
for actor in land:
 row=dict(label=actor.get_actor_label(),actor_path=actor.get_path_name(),landscape_material=None,components=[])
 try:row['landscape_material']=assetpath(G(actor,'landscape_material'))
 except Exception:row['landscape_material_unreadable']=True
 for comp in actor.get_components_by_class(getattr(u,'LandscapeComponent',u.PrimitiveComponent)):
  if 'LandscapeComponent'not in comp.get_class().get_name():continue
  q=dict(name=comp.get_name(),component_path=comp.get_path_name(),actual_material=assetpath(comp.get_material(0)),optional_properties={})
  for prop in('override_material','material_instances','material_instances_dynamic','heightmap_texture','weightmap_textures'):
   try:
    v=G(comp,prop);q['optional_properties'][prop]=[assetpath(x)for x in v]if isinstance(v,(list,tuple,u.Array))else assetpath(v)
   except Exception:q['optional_properties'][prop]={'unreadable':True}
  row['components'].append(q)
 mreport['landscapes'].append(row)
# Candidate-owned actor/components and generated material instances must be explicit, not inferred from an unreadable heightmap. Shared source original material itself is read-only.
map_prefix='/Game/HOE/Maps/Chernokorye_RebuildCandidate';mreport['candidate_assignment_ownership_proven']=bool(mreport['landscapes'] and all(row['actor_path'].startswith(map_prefix) and row['components'] and all(q['component_path'].startswith(map_prefix)and(q['actual_material'] or '').startswith((map_prefix,'/Engine/Transient','/Temp/'))for q in row['components'])for row in mreport['landscapes']))
for k,v in mat['texture_contract'].items():
 file=R/'HOE/Content'/(v['asset'].removeprefix('/Game/')+'.uasset');assert sha(file)==v['sha256'];tex=u.load_asset(v['asset']);assert tex;mreport['textures'].append(dict(name=k,path=tex.get_path_name(),sha256=sha(file),srgb=str(G(tex,'srgb')),compression=str(G(tex,'compression_settings'))))
for name in('WorldAlignedTexture','WorldAlignedNormal'):
 path='/Engine/Functions/Engine_MaterialFunctions01/Texturing/'+name;f=u.load_asset(path);fr=dict(name=name,path=assetpath(f),available=bool(f));
 if f:
  for prop in('function_expressions','material_function_expressions'):
   try:expr=G(f,prop);fr[prop]=[dict(class_name=v.get_class().get_name(),name=v.get_name())for v in expr if v.get_class().get_name()in('MaterialExpressionFunctionInput','MaterialExpressionFunctionOutput')]
   except Exception:fr[prop]={'unreadable':True}
 mreport['functions'].append(fr)
# Fresh actual mask terrain and old top coverage; historical grid only guides this conditional material change.
def smooth(a,b,x):t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
maskrows=[]
for q in mat['historical_mask_samples']:
 x,y=q['xy'];p=probe(x,y);neighbors=[probe(x+dx,y+dy)for dx,dy in((1,0),(-1,0),(0,1),(0,-1))];alpha=None
 if p['terrain_valid']and all(v['terrain_valid']for v in neighbors):
  z=p['terrain_complex']['xyz'][2];gx=(neighbors[0]['terrain_complex']['xyz'][2]-neighbors[1]['terrain_complex']['xyz'][2])/2.;gy=(neighbors[2]['terrain_complex']['xyz'][2]-neighbors[3]['terrain_complex']['xyz'][2])/2.;steep=1-1/math.sqrt(1+gx*gx+gy*gy);alpha=smooth(32,38,x)*smooth(88,82,x)*smooth(73,78,y)*smooth(112,106,y)*smooth(.10,.30,steep)*smooth(-43,-38,z)*smooth(-.5,-5,z)
 maskrows.append(dict(xy=[x,y],terrain_valid=p['terrain_valid'],current_top=p['top'],current_terrain=p['terrain_complex'],current_mask_alpha=alpha,historical_mask_alpha=q['screen_visual_mask']))
mreport['current_mask_screen']=dict(points=maskrows,valid_count=sum(v['current_mask_alpha']is not None for v in maskrows),weighted_area_m2=sum(v['current_mask_alpha']or 0 for v in maskrows),active_points_over_old_nonlandscape=sum(bool(v['current_mask_alpha']and v['current_mask_alpha']>.01 and v['current_top']and v['current_top']['actor']not in landlabels)for v in maskrows));report['material_ownership']=mreport;assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(MP)==start and sha(mf)==mat['source_sha256'] and (not main.is_file()or sha(main)==mreport['original_main_map_sha256']);report['status']='ORIGINAL_BASALT_REGISTRATION_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT';report['actual_ground_probe_count']=len(cache);report['registered_asset_count']=sum(v['registration_pass']for v in report['registrations']);report['supported_component_count']=sum(v['passed_support_screen']for v in report['actual_registered_components']);out=D/('original_basalt_registration_actual_v2_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['registered_asset_count'],report['supported_component_count'],mreport['candidate_assignment_ownership_proven'],out)
