"""Read-only fresh actual dense infill windows beside practical uphill spine. No placement/save."""
import unreal as u,json,math,os,hashlib,time
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'and os.environ.get('HOE_C1_WEAVERS_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
Q=DOC/'chernokorye-central-hillside-reserve-v6.json';assert sha(Q)=='0C534F08FBBC2638AE8D356FE186F50E5F420E4AAFE65BED3599A061F6CF4710';q=read(Q);i=q;assert len(q['roads'])==4 and len(q['lots'])==12;RG=D/'intermediate_public_spine_v1_saved_readback.json';BR=D/'spine_branch_streets_v4_saved_readback.json';assert sha(RG)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5' and sha(BR)=='16CA433C30E2EA1B8E748B77CDB9846838B690D6A17EDDECB3F9AA1C6AE9C829'
rb=Path(os.environ['HOE_C1_WEAVERS_REBASELINE_REPORT']);assert rb.parent==D and sha(rb)==os.environ['HOE_C1_WEAVERS_REBASELINE_SHA'].upper();r=read(rb);assert r['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT';mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==r['current_map_sha256']
base=Path(r['current_snapshot_path']);assert sha(base)==r['current_snapshot_sha256'];expected=read(base)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in expected.items()} and len(orig)==r['current_actor_count']
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ignore=[a for a in orig if a not in land]
frame=i['frame_cm_yaw'];V=u.Vector;O=V(*frame[:3]);t=math.radians(frame[3]);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ign,cx=False):
 p=at(x,y);rr=u.SystemLibrary.line_trace_single(w,p+V(0,0,18000),p-V(0,0,18000),u.TraceTypeQuery.ECC_VISIBILITY,cx,ign,u.DrawDebugTrace.NONE,True);h=rr[1]if isinstance(rr,tuple)else rr;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return {'label':h[9].get_actor_label(),'z':local(h[5])[2],'xyz':local(h[5])}if h and h[9]else None
def seq(a,b,p):n=max(1,math.ceil((b-a)/p));return [a+(b-a)*j/n for j in range(n+1)]
windows=[{'id':v['name'],'kind':'CENTRAL_HILLSIDE_FULL_RECON','bounds':[math.floor(v['bounds'][0]),math.ceil(v['bounds'][1]),math.floor(v['bounds'][2]),math.ceil(v['bounds'][3])],'pitch':1.}for v in q['dense_survey_windows']];assert len(windows)==2;cache={}
report={'status':'READONLY_CURRENT_CENTRAL_HILLSIDE_SURVEY_NO_PLACEMENT','map_sha256':sha(mapfile),'snapshot_sha256':sha(base),'actor_count':len(orig),'rebaseline_sha256':sha(rb),'frame_cm_yaw':frame,'source_district_reserve_sha256':sha(Q),'source_intermediate_spine_readback_sha256':sha(RG),'source_branch_readback_sha256':sha(BR),'rows':[],'no_save':True,'no_placement':True}
by={a.get_actor_label():a for a in orig};rail={}
for n in ('W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'):
 a=by[n];p,e=a.get_actor_bounds(False);rail[n]=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y]
for v in windows:
 x0,x1,y0,y1=v['bounds'];pts=[];occupied=[];missing=[];zs=[]
 for x in seq(x0,x1,v['pitch']):
  for y in seq(y0,y1,v['pitch']):
   key=(round(x,6),round(y,6));h=cache.get(key)
   if h is None:h=(trace(x,y,ignore),trace(x,y,ignore,True),trace(x,y,[]),trace(x,y,[],True));cache[key]=h
   g,gc,top,tc=h
   rec={'x':x,'y':y,'terrain':info(g),'terrain_complex':info(gc),'top':info(top),'top_complex':info(tc)};pts.append(rec)
   if not g or not gc or g[9]not in land or gc[9]not in land or abs(local(g[5])[2]-local(gc[5])[2])>.035:missing.append([x,y]);continue
   z=local(g[5])[2];zs.append(z)
   if not top or not tc or any(h[9]not in land and abs(local(h[5])[2]-z)>.025 for h in(top,tc)):occupied.append({'xy':[x,y],'top':info(top),'top_complex':info(tc)})
 W=[at(x,y)for x in(x0,x1)for y in(y0,y1)];bb=[min(x.x for x in W),min(x.y for x in W),max(x.x for x in W),max(x.y for x in W)]
 gap=min((math.hypot(max(bb[0]-b[2],b[0]-bb[2],0),max(bb[1]-b[3],b[1]-bb[3],0))/100,n)for n,b in rail.items())
 report['rows'].append({'name':v['id'],'kind':v['kind'],'bounds':v['bounds'],'points':pts,'terrain_range':[min(zs),max(zs)]if zs else None,'missing_count':len(missing),'occupied_count':len(occupied),'occupied':occupied,'actual_rail_margin_m':gap,'fit_not_certified':True})
# Additional exact road center/cross rows and actual right-contour tie samples, not a road fit or placement.
def unit(A,B):dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy);return dx/L,dy/L,L
def ground_record(x,y):
 h=(trace(x,y,ignore),trace(x,y,ignore,True),trace(x,y,[]),trace(x,y,[],True));return {'xy':[x,y],'terrain':info(h[0]),'terrain_complex':info(h[1]),'top':info(h[2]),'top_complex':info(h[3])}
report['road_exact_reprobe']=[];existing=by['C1Intermediate_PublicPedestrianSpine'];branch=by['C1SpineBranch_02_PedestrianStreet'];assert existing.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_IntermediatePublicSpineV1_GreyStone' and branch.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_SpineBranch_02_PedestrianStreet'
for route in q['roads']:
 pp=route['points'];width=route['width_m'];rr=[];st=0.
 for j,(A,B)in enumerate(zip(pp,pp[1:])):
  tx,ty,L=unit(A,B);nx,ny=-ty,tx
  for d in seq(0,L,1.)[:-1]:
   x,y=A[0]+tx*d,A[1]+ty*d;rr.append({'segment':j,'station_m':st+d,'center_xy':[x,y],'offsets_m':[-width/2,-width/4,0.,width/4,width/2],'cross_records':[ground_record(x+nx*o,y+ny*o)for o in(-width/2,-width/4,0.,width/4,width/2)]})
  st+=L
 A,B=pp[-2:];tx,ty,L=unit(A,B);nx,ny=-ty,tx;rr.append({'segment':len(pp)-2,'station_m':st,'center_xy':B[:2],'offsets_m':[-width/2,-width/4,0.,width/4,width/2],'cross_records':[ground_record(B[0]+nx*o,B[1]+ny*o)for o in(-width/2,-width/4,0.,width/4,width/2)]})
 tie=[]
 if 'source_exact_edge_xyz'in route:
  A,B=pp[:2];tx,ty,L=unit(A,B);nx,ny=-ty,tx
  for off in(-1.,0.,1.):
   for along in(-.12,.12):tie.append(dict(offset_m=off,along_m=along,**ground_record(A[0]+nx*off+tx*along,A[1]+ny*off+ty*along)))
 report['road_exact_reprobe'].append({'id':route['id'],'width_m':width,'rows':rr,'source_tie_probes':tie,'source_route':route.get('source_route'),'road_fit_not_certified':True})
# 6x10m Court and short 2.4m approach to middle lane, source reserve only.
court=q['courtyard_reserve_polygon'];assert court==[[225.0,121.0],[231.0,121.0],[231.0,131.0],[225.0,131.0]];x0,x1,y0,y1=min(v[0]for v in court),max(v[0]for v in court),min(v[1]for v in court),max(v[1]for v in court);approach=[[231.0,125.0],[233.5,125.0],[233.5,127.4],[231.0,127.4]];report['court_reserve']={'polygon':court,'approach_polygon':approach,'court_ground':[ground_record(x,y)for x in seq(x0,x1,1.)for y in seq(y0,y1,1.)],'approach_ground':[ground_record(x,y)for x in seq(231.,233.5,.6)for y in seq(125.,127.4,.6)],'not_placed':True}
# Actual reusable family metadata; no asset edits or imported replacement. Bounds and per-part pivots checked from saved importer records in plan later.
report['asset_families']={}
for code,v in q['catalog'].items():
 if not v['existing_whole_asset']:continue
 manifest=R/'tools/art/w04/house_catalog_candidate'/v['import_folder']/'UE_import_validation.json';imp=read(manifest);rows0=[]
 for n,m in imp['parts'].items():
  if not n.startswith(v['asset_family']+'_')or 'Collision'in n:continue
  mesh=u.load_asset(m['asset']);assert mesh and isinstance(mesh,u.StaticMesh);bb=mesh.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(x-y)for x,y in zip(actual,m['bounds_cm']))<.25 and mesh.get_num_triangles(0)==m['triangles'];rows0.append({'name':n,'asset':m['asset'],'bounds_cm':actual,'triangles':mesh.get_num_triangles(0),'pivot_cm':m.get('relative_pivot_cm',[0,0,0])})
 assert rows0;report['asset_families'][code]=rows0
report['unique_grid_probe_count']=len(cache)
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(mapfile)==report['map_sha256']
out=D/'central_hillside_actual_survey.json';assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');u.log('CENTRAL HILLSIDE ACTUAL READONLY '+str([(v['name'],v['missing_count'],v['occupied_count'])for v in report['rows']]))