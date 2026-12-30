"""Fresh actual district25 house support/door prefit, after independently verified road save. Whole existing imported families only."""
import json,math,hashlib,os,collections,functools,importlib.util
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-contour-link-quarter-reserve-v1.json';S=D/'link_quarter_actual_survey.json';RP=DOC/'chernokorye-link-quarter-actual-road-profiles-v1.json';RR=D/'link_quarter_roads_v1_saved_readback.json';VR=D/'link_quarter_roads_v1_verified_reload.json';assert sha(P)=='C9B7248F68D89137799148E76BEEE6BE6F3F0769B5CD491B80EB0D0E8778623B'and sha(S)==os.environ['HOE_C1_LINK_QUARTER_ACTUAL_SURVEY_SHA'].upper()and sha(RP)==os.environ['HOE_C1_LINK_QUARTER_ROAD_PLAN_SHA'].upper()and sha(RR)==os.environ['HOE_C1_LINK_QUARTER_ROAD_READBACK_SHA'].upper()and sha(VR)==os.environ['HOE_C1_LINK_QUARTER_ROAD_VERIFIED_SHA'].upper();p,s,rp,rr,vr=map(read,(P,S,RP,RR,VR));assert rr['status']=='LINK_QUARTER_ROADS_SAVED_READBACK_PASS'and vr['status']=='LINK_QUARTER_ROADS_INDEPENDENT_RELOAD_PASS'and vr['source_readback_sha256']==sha(RR)and vr['map_sha256']==rr['map_sha256']and rr['plan_sha256']==sha(RP)and rr['survey_sha256']==sha(S)and rr['source_main_unmodified'];assert len(p['lots'])==25 and len(rr['routes'])==4 and all(z['clear']for z in rr['walking_capsules'])
mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M);frame=p['frame_cm_yaw'];assert frame==s['frame_cm_yaw']
# Actual 1m terrain and occupancy, no extrapolated support or current road overlap. Survey predates only new road actors, which are separately exact.
G={}
for row in s['rows']:
 for z in row['points']:
  k=(round(z['x'],6),round(z['y'],6));assert k not in G or G[k]==z;G[k]=z
@functools.lru_cache(maxsize=90000)
def H(x,y,allow_road=False):
 i,j=math.floor(x),math.floor(y);t,u=x-i,y-j;vs=[]
 for X,Y in((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
  q=G.get((X,Y));
  if not q:return None
  g,gc,tp,tc=q['terrain'],q['terrain_complex'],q['top'],q['top_complex']
  if not all((g,gc,tp,tc))or abs(g['z']-gc['z'])>.035:return None
  for z in(tp,tc):
   if z['label']!=g['label']and abs(z['z']-g['z'])>.025 and not(allow_road and z['label']=='C1RightGarden_ConnectedPedestrianContour'):return None
  vs.append(g['z'])
 return sum(w*z for w,z in zip(((1-t)*(1-u),t*(1-u),t*u,(1-t)*u),vs))
ART=R/'tools/art/w04/house_catalog_candidate';catalog={};
for code,v in p['catalog'].items():
 if not v['existing_whole_asset']:continue
 folder=v['import_folder'];name=v['asset_family'];m=ART/folder/'manifest.json';i=ART/folder/'UE_import_validation.json';source=p['existing_catalog_source_hashes'][folder];assert sha(m)==source['manifest']and sha(i)==source['import'];md=read(m);imp=read(i);q=next(z for k,z in md.items()if k==name or isinstance(z,dict)and z.get('name')==name);parts=[(n,t)for n,t in imp['parts'].items()if n.startswith(name+'_')and 'Collision'not in n];assert len(parts)==7 and [n for n,t in parts if n.endswith('_DoorFront')];door=next(t for n,t in parts if n.endswith('_DoorFront'));bb=door['bounds_cm'];pivot=door['relative_pivot_cm'];door_xy=[(bb[k]+bb[k+3])/200+pivot[k]/100 for k in(0,1)];assert door_xy[1]<0;catalog[code]=dict(folder=folder,family=name,manifest=q,parts=[{'name':n,'record':t}for n,t in parts],door_asset_local_xy=door_xy,floor_levels=q.get('floor_levels_m',q.get('floor_z_m')),stairs=q.get('stairs_reserve_m',q.get('stairs_openings')))
roadpolys=[[v[:2]for v in cell['vertices']]for r in rr['routes']for cell in r['cells']];roadpolys += [s['court_reserve']['polygon'],s['court_reserve']['approach_polygon']];out=[];reject=[]
def edge_info(front,r):
 top=r['actual_top_rows'];best=None
 for j,(A,B)in enumerate(zip(top,top[1:])):
  for k in(0,-1):
   a,b=A[k],B[k];dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
   if den<1e-8:continue
   t=max(0.,min(1.,((front[0]-a[0])*dx+(front[1]-a[1])*dy)/den));e=[x+t*(y-x)for x,y in zip(a,b)];run=math.dist(front,e[:2]);
   if best is None or run<best[0]:best=(run,e,j,k,t)
 return best
for q0 in p['lots']:
 q=dict(q0);code=q['code'];W,L=q['footprint_m'];x,y=q['center_c1'];yaw=q['yaw_c1_deg'];cat=catalog[code];P0=q['roof_polygon'];Y=q['yard_polygon']
 if any(M.intersects(P0,P)or M.intersects(Y,P)for P in roadpolys):reject.append((q['id'],'new actual road overlap'));continue
 vals=[];bad=False
 for u in M.seq(-W/2,W/2,1.):
  for v in M.seq(-L/2,L/2,1.):
   xx,yy=M.pose(x,y,yaw,u,v);z=H(xx,yy)
   if z is None:bad=True;break
   vals.append((u,v,z))
  if bad:break
 if bad or any(H(*pt)is None for pt in P0+Y):reject.append((q['id'],'actual terrain/occupancy'));continue
 root=max(v[2]for v in vals)+.055;relief=root-min(v[2]for v in vals)
 if relief>2.9:reject.append((q['id'],'local support',relief));continue
 # exact imported source front door center, not generic center; logical asset yaw+180 reflects source +Y -> UE -Y.
 front=M.pose(x,y,yaw+180,*cat['door_asset_local_xy']);road=rr['routes'][q['street_index']];run,e,j,k,t=edge_info(front,road);rise=root+.2-e[2]
 if not(1.15<=run<=5.2)or abs(rise)>1.65 or abs(rise)/run>.46:reject.append((q['id'],'actual door reserve',rise,run));continue
 if any(H(front[0]+(e[0]-front[0])*t0,front[1]+(e[1]-front[1])*t0,True)is None for t0 in(.05,.25,.5,.75,.9)):reject.append((q['id'],'actual door throat occupied'));continue
 walls=[];th=.30;left,right=-W/2+.15,W/2-.15;bottom,top=-L/2+.15,L/2-.15
 def bearing(A,B):
  LL=math.dist(A,B);n=math.ceil(LL/1.5)
  for j0 in range(n):
   a,b=[(1-j0/n)*u+j0/n*v for u,v in zip(A,B)],[(1-(j0+1)/n)*u+(j0+1)/n*v for u,v in zip(A,B)];dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);nx,ny=-dy/l*th/2,dx/l*th/2;P1=[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)];z=[H(*M.pose(x,y,yaw,*v))for v in P1]
   if any(v is None for v in z)or root-min(z)>2.9:return False
   walls.append(dict(local_polygon=P1,bottom_screen_z=min(z)-.14,top_z=root-.135))
  return True
 lines=[((left,bottom),(left,top)),((right,bottom),(right,top)),((left,bottom),(right,bottom)),((left,top),(right,top))];n=math.ceil((top-bottom)/2.5);lines += [((left,bottom+(top-bottom)*j0/n),(right,bottom+(top-bottom)*j0/n))for j0 in range(1,n)]
 if not all(bearing(a,b)for a,b in lines):reject.append((q['id'],'actual bearing cells'));continue
 q.update(protected_whole_envelope=Y,catalog=code,asset_key=cat['family'],import_folder=cat['folder'],center_upper_local=[x,y],yaw_upper_local_deg=yaw,asset_world_yaw=frame[3]+yaw+180,root_screen_z=root,root_world_cm=M.world(x,y,root,frame),max_local_basement_m=relief,roof_polygon_upper_local=P0,source_parts=[{'name':v['name'],'record':v['record']}for v in cat['parts']],floor_levels_m=cat['floor_levels'],stairs_reserve_m=cat['stairs'],actual_support_probe_points=vals,wall_cells=walls,slab=dict(local_bounds=[-W/2,-L/2,W/2,L/2],top_z=root-.015,bottom_z=root-.135),whole_unit_scale=True,playable_entries_certified=False,front_reserve={'source_door_center_approx':front,'public_edge_approx':e[:2],'road_edge_datum_approx_z':e[2],'run_m':run,'rise_m':rise,'road_row':j,'road_side':k,'road_alpha':t,'road_route_name':road['name'],'mode':'LEVEL_OR_RAMP_RESERVE'if abs(rise)/run<=.125 else'STAIR_RESERVE_NOT_DESIGNED'});out.append(q)
assert all(not M.intersects(q['yard_polygon'],v['yard_polygon'])for j,q in enumerate(out)for v in out[j+1:]);dest=D/'link_quarter_house_actual_prefit.json';assert not dest.exists();result=dict(status='LINK_QUARTER_HOUSES_FRESH_ACTUAL_PREFIT_NO_PLACEMENT',frame_cm_yaw=frame,source_district_reserve_sha256=sha(P),actual_survey_sha256=sha(S),road_plan_sha256=sha(RP),road_readback_sha256=sha(RR),road_verified_sha256=sha(VR),actual_road_map_sha256=vr['map_sha256'],actual_road_actor_count=vr['actor_count'],source_catalog_hashes=p['existing_catalog_source_hashes'],whole_unit_scale=True,roof_positive_overlap_count=0,groups=[dict(name='LinkQuarterWest',lots=[v for v in out if v['phase']==1]),dict(name='LinkQuarterEast',lots=[v for v in out if v['phase']==2])],selected_count=len(out),catalog_counts=dict(collections.Counter(v['catalog']for v in out)),rejections=reject,protected_road_polygons=roadpolys,scope='Fresh actual surveyed terrain, exact independently saved road datum. Existing imported F7/B3/C4/E6 room-capable shells only; actual fresh support/roof/yard/edge physical preflight mandatory. No playable entries/guard removal.')
dest.write_text(json.dumps(result,indent=2),encoding='utf8');print('LINK QUARTER ACTUAL HOUSES',len(out),result['catalog_counts'],'rejected',reject,sha(dest))
