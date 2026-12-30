"""Actual corridor survey -> 4–6 whole room-capable houses per measured shelf, no map edits, no playable street/entry claim."""
import argparse,json,math,hashlib,pathlib,bisect,itertools,collections
R=pathlib.Path(r'E:\HOE_5\HOE_U');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';CAT=R/'tools/art/w04/house_catalog_candidate/LowerPosadBlockoutCatalog/manifest.json';IMP=CAT.parent/'UE_import_validation.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();catalog={q['catalog_code']:q for q in json.load(open(CAT)).values()};imports=json.load(open(IMP,encoding='utf-8-sig'));assert imports['status'].startswith('IMPORT PASS')and imports['source_to_ue_axis']=={'x':1,'y':-1,'z':1,'meters_to_cm':100};CODES=['E6','K11','H9','F7','G8'];MAX_BASEMENT=3.;PATH_W=3.2;SETBACK=1.4

def poly_area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2

def clip(P,Q):
 Q=Q if poly_area(Q)>0 else Q[::-1];p=P[:]
 for a,b in zip(Q,Q[1:]+Q[:1]):
  if not p:return []
  out=[];cross=lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0])
  for x,y in zip(p,p[1:]+p[:1]):
   X,Y=cross(x),cross(y);ix,iy=X>=-1e-10,Y>=-1e-10
   if ix!=iy:
    t=X/(X-Y);out.append(tuple((1-t)*a+t*b for a,b in zip(x,y)))
   if iy:out.append(y)
  p=out
 return p

def box(P):return(min(v[0]for v in P),min(v[1]for v in P),max(v[0]for v in P),max(v[1]for v in P))
def intersects(A,B):a,b=box(A),box(B);return not(a[2]<=b[0]+1e-8 or b[2]<=a[0]+1e-8 or a[3]<=b[1]+1e-8 or b[3]<=a[1]+1e-8) and abs(poly_area(clip(A,B)))>1e-7

def rect(x,y,W,L,ang):t=math.radians(ang);c,s=math.cos(t),math.sin(t);return[(x+u*c-v*s,y+u*s+v*c)for u,v in((-W/2,-L/2),(W/2,-L/2),(W/2,L/2),(-W/2,L/2))]
def world(x,y,z,C):t=math.radians(C[3]);c,s=math.cos(t),math.sin(t);return[C[0]+100*(x*c-y*s),C[1]+100*(x*s+y*c),C[2]+100*z]
def seq(a,b,pitch):n=max(1,math.ceil((b-a)/pitch));return[a+(b-a)*i/n for i in range(n+1)]
def pose(x,y,yaw,u,v):t=math.radians(yaw);c,s=math.cos(t),math.sin(t);return(x+u*c-v*s,y+u*s+v*c)

def make_grid(row):
 G={(round(p['x'],6),round(p['y'],6)):p for p in row['points']};X=sorted({x for x,y in G});Y=sorted({y for x,y in G});assert len(X)*len(Y)==len(G)
 def interp(x,y,allow_top=False):
  if x<X[0]-1e-6 or x>X[-1]+1e-6 or y<Y[0]-1e-6 or y>Y[-1]+1e-6:return None
  i=max(0,min(len(X)-2,bisect.bisect_right(X,x)-1));j=max(0,min(len(Y)-2,bisect.bisect_right(Y,y)-1));a,b=X[i:i+2];c,d=Y[j:j+2];t=(x-a)/(b-a);u=(y-c)/(d-c);pps=[G[k]for k in((a,c),(b,c),(b,d),(a,d))];weights=((1-t)*(1-u),t*(1-u),t*u,(1-t)*u)
  if not all(q['terrain']and q['top']for q in pps):return None
  # Protect actual occupied objects conservatively across the entire surrounding sampled cell. Never infer ground is clear under an existing roof.
  bad={q['top']['label']for q in pps if q['top']['label']!=q['terrain']['label']and abs(q['top']['z']-q['terrain']['z'])>.025}
  if bad and not allow_top:return None
  return sum(w*q['terrain']['z']for w,q in zip(weights,pps))
 return interp,G

def path_polys(points,width):
 return [rect((a[0]+b[0])/2,(a[1]+b[1])/2,math.dist(a[:2],b[:2])+.05,width,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))for a,b in zip(points,points[1:])if math.dist(a[:2],b[:2])>1e-8]

def roof_bounds(code):
 parts=[imports['parts'][p['name']]for p in catalog[code]['parts']];return [min(p['bounds_cm'][i]+p['relative_pivot_cm'][i]for p in parts)/100 for i in(0,1)]+[max(p['bounds_cm'][i+3]+p['relative_pivot_cm'][i]for p in parts)/100 for i in(0,1)]

def candidate_lot(code,x,y,yaw,H,bounds,protected,existing,frame):
 q=catalog[code];W,L=q['footprint_m'];roof=roof_bounds(code);# source +Y frontage reflected in imported UE -Y; actual yaw +180, roof footprint exact
 P=[pose(x,y,yaw+180,u,v)for u,v in((roof[0],roof[1]),(roof[2],roof[1]),(roof[2],roof[3]),(roof[0],roof[3]))];b=box(P);x0,x1,y0,y1=bounds
 if b[0]<x0+.2 or b[1]<y0+.2 or b[2]>x1-.2 or b[3]>y1-.2 or any(intersects(P,v)for v in protected+existing):return None
 samples=[]
 for u in seq(-W/2,W/2,1.):
  for v in seq(-L/2,L/2,1.):
   xx,yy=pose(x,y,yaw,u,v);z=H(xx,yy)
   if z is None:return None
   samples.append((u,v,z))
 if any(H(*v) is None for v in P):return None
 zs=[v[2]for v in samples];root=max(zs)+.055;relief=root-min(zs)
 if relief>MAX_BASEMENT:return None
 # Full-scale, support confined below shell; later exact UE probes at each bearing cell. Keep fill local, not giant shared platform.
 walls=[];th=.30;left,right=-W/2+.15,W/2-.15;bottom,top=-L/2+.15,L/2-.15
 def bearing(A,B):
  L0=math.dist(A,B);n=math.ceil(L0/1.5)
  for i in range(n):
   a,b=[(1-i/n)*u+i/n*v for u,v in zip(A,B)],[(1-(i+1)/n)*u+(i+1)/n*v for u,v in zip(A,B)];dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);nx,ny=-dy/l*th/2,dx/l*th/2;P0=[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)];z=[H(*pose(x,y,yaw,*v))for v in P0]
   if any(v is None for v in z):return False
   walls.append(dict(local_polygon=P0,bottom_screen_z=min(z)-.14,top_z=root-.135))
  return True
 for a,b in [((left,bottom),(left,top)),((right,bottom),(right,top)),((left,bottom),(right,bottom)),((left,top),(right,top))]:
  if not bearing(a,b):return None
 n=math.ceil((top-bottom)/2.5)
 for i in range(1,n):
  v=bottom+(top-bottom)*i/n
  if not bearing((left,v),(right,v)):return None
 return dict(catalog=code,asset_key=q['name'],footprint_m=[W,L],center_upper_local=[x,y],yaw_upper_local_deg=yaw,asset_world_yaw=frame[3]+yaw+180,root_screen_z=root,root_world_cm=world(x,y,root,frame),max_local_basement_m=relief,roof_polygon_upper_local=P,roof_absolute_screen_z=root+q['expected_roof_top_m'],floor_levels_m=q['floor_levels_m'],source_parts=q['parts'],door_reserve=q['window_and_door_voids'],stairs_reserve_m=q['stairs_reserve_m'],actual_support_probe_points=samples,wall_cells=walls,slab=dict(local_bounds=[-W/2,-L/2,W/2,L/2],top_z=root-.015,bottom_z=root-.135),whole_unit_scale=True,playable_entries_certified=False)

def road_candidate(x,y,L,ang,H,route_centers):
 t=math.radians(ang);c,s=math.cos(t),math.sin(t);P=rect(x,y,L,PATH_W,ang);points=[];zs=[];fills=[]
 for u in seq(-L/2,L/2,1.):
  vals=[]
  for v in(-PATH_W/2,0,PATH_W/2):
   xx,yy=pose(x,y,ang,u,v);z=H(xx,yy)
   if z is None:return None
   vals.append(z)
  z=max(vals[0]-.04*PATH_W/2,vals[1],vals[2]+.04*PATH_W/2)+.04;points.append([x+u*c,y+u*s,z]);zs.append(z);fills.extend([z+.04*PATH_W/2-vals[0],z-vals[1],z-.04*PATH_W/2-vals[2]])
 grade=max(abs(v-u)/math.dist(a[:2],b[:2])*100 for a,b,u,v in zip(points,points[1:],zs,zs[1:]));nearest=min((math.dist(q[:2],v[:2]),q[:2],v[:2])for q in(points[0],points[-1])for v in route_centers)if route_centers else(None,None,None)
 if max(fills)>.95 or grade>28:return None
 return dict(center=[x,y],length=L,angle_deg=ang,width_m=PATH_W,polygon=P,points=points,max_grade_pct=grade,max_fill_m=max(fills),nearest_practical_route_endpoint=nearest,mode='pedestrian_stair_or_terrace_required'if grade>12 else'pedestrian_contour_prefit',traffic_ready=False)

def shelf_fit(row,frame,protected,global_roofs,route_centers,hard_protected=()):
 H,G=make_grid(row);x0,x1,y0,y1=row['bounds'];cx,cy=(x0+x1)/2,(y0+y1)/2;best=None;external=[v for v in protected+global_roofs if not (box(v)[2]<x0 or box(v)[0]>x1 or box(v)[3]<y0 or box(v)[1]>y1)]
 # Deterministic oriented two-sided blocks; 4–6 whole catalog envelopes, room-capable, no random mass. Can choose short/one-sided if real shelf geometry limits.
 for angle in(0,90,45,135):
  t=math.radians(angle);c,s=math.cos(t),math.sin(t)
  for dx,dy in itertools.product((-2.5,0,2.5),repeat=2):
   x,y=cx+dx,cy+dy
   for L in(18.,22.,26.,30.,34.):
    p=road_candidate(x,y,L,angle,H,route_centers)
    if p is None:continue
    if any(v[0]<x0 or v[0]>x1 or v[1]<y0 or v[1]>y1 for v in p['polygon']) or any(intersects(p['polygon'],v)for v in list(hard_protected)+global_roofs):continue
    # Local alley may meet public route but cannot overlap old freight/walls; actual top checks above.
    candidates=[]
    for side in(-1,1):
     for variant in range(4):
      codes=CODES[variant:]+CODES[:variant];lengths=[];u=-L/2+.3;rowlots=[];roofs=external+[p['polygon']]+[q['roof_polygon_upper_local']for q in candidates]
      while u<L/2-6.0 and len(rowlots)<4:
       hit=None
       for code in codes:
        W,D=catalog[code]['footprint_m'];v=side*(PATH_W/2+SETBACK+D/2);center=u+W/2
        if center+W/2>L/2-.2:continue
        xx,yy=pose(x,y,angle,center,v);yaw=angle+(180 if side>0 else 0);q=candidate_lot(code,xx,yy,yaw,H,row['bounds'],roofs,[r['roof_polygon_upper_local']for r in rowlots],frame)
        if q:hit=q;u+=W+.25;codes=codes[1:]+codes[:1];break
       if hit:rowlots.append(hit)
       else:u+=1.
      if side==-1:
       if len(rowlots)>len(candidates):candidates=rowlots
      else:
       # Compare candidate combinations; don't grow duplicated positive-side rows from previous variant.
       group=candidates+rowlots;count=min(len(group),6);group=group[:6];score=(count,sum(1 for q in group if q['max_local_basement_m']<=1.65),-sum(q['max_local_basement_m']for q in group),-p['max_grade_pct'],-(p['nearest_practical_route_endpoint'][0] or 0))
       if best is None or score>best[0]:best=(score,p,group)
 if best is None:return dict(name=row['name'],status='NO_VALID_ACTUAL_SHELF_FOOTPRINT',lots=[])
 _,road,lots=best;return dict(name=row['name'],status='ACTUAL_DATA_CONDITIONAL_TERRACE_MASSING'if len(lots)>=4 else'PARTIAL_SHELF_ONLY',bounds=row['bounds'],actual_survey_terrain_range=row['terrain_range'],road=road,lots=lots,placement_not_approved=True)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--survey',type=pathlib.Path,required=True);ap.add_argument('--sha256',required=True);ap.add_argument('--output',type=pathlib.Path,required=True);args=ap.parse_args();assert args.survey.parent==D and args.output.parent==D and not args.output.exists() and sha(args.survey)==args.sha256.upper();s=json.load(open(args.survey));assert s['scope'].startswith('READONLY_CURRENT_CORRIDOR')and s['actor_count']>=452 and s['map']=='/Game/HOE/Maps/Chernokorye_RebuildCandidate';frame=s['frame_cm_yaw'];assert abs(frame[3]-102.35445404)<1e-6;boxes={q['name']:q for q in s['rows']if 'bounds'in q};route_rows={q['name']:q for q in s['rows']if 'route_kind'in q};practical=[q for name,q in route_rows.items()if name.startswith('Extra_')and 'RECON_ONLY'not in name];assert len(practical)>=3
 route_centers=[];protected=[];hard_protected=[];road_profiles=[]
 for name,q in route_rows.items():
  if name.startswith('Extra_')and 'RECON_ONLY'not in name:
   centers=[p for p in q['points']if p['offset_m']==0 and p['terrain']];pts=[[p['x'],p['y'],p['terrain']['z']]for p in centers];route_centers+=pts;protected+=path_polys(pts,5.0);road_profiles.append(dict(name=name,length_m=q['length_m'],actual_center_max_raw_grade_pct=q['current_center_max_raw_grade_pct'],missing_terrain=q['cross']['missing_terrain'],actual_cross_sections=q['points'],mode='pedestrian_stair_terrace'if(q['current_center_max_raw_grade_pct']or 999)>12 else'conditional_pedestrian_profile',not_traffic_certified=True))
  if name in('Historical_ore','Historical_supply'):
   polys=path_polys(q['control_points'],12.);protected+=polys;hard_protected+=polys
 # Existing lower Market actual tie protected and upper wall/gate excluded by entire current top-grid occupancy evidence.
 names=['LowerMarketUpper_Terrace','MiddleLeftTrade_Terrace','MiddleLeftFreight_Terrace','MiddleRightGarden_Terrace','UpperLeftShelf_Terrace','LowerLinkSouth_Terrace','MidContourLeft','UpperLeftCivic_Terrace','UpperRightTerrace','CentralLink'];global_roofs=[];groups=[]
 for name in names:
  q=boxes[name];group=shelf_fit(q,frame,protected,global_roofs,route_centers,hard_protected);lots=group['lots'];
  for i,v in enumerate(lots):v['id']=name+'_'+str(i+1);global_roofs.append(v['roof_polygon_upper_local'])
  if lots:protected.append(group['road']['polygon']);hard_protected.append(group['road']['polygon'])
  groups.append(group);print(name,len(lots),group['status'],flush=True)
  if sum(len(g['lots'])for g in groups)>=22 and sum(bool(g['lots'])for g in groups)>=5:break
 count=sum(len(g['lots'])for g in groups);out=dict(status='ACTUAL_INTERMEDIATE_TERRACE_PREFIT_NO_PLACEMENT',actual_survey_sha256=sha(args.survey),actual_candidate_map_sha256=s['map_sha256'].upper(),actual_candidate_actor_count=s['actor_count'],frame_cm_yaw=frame,catalog_sha256=sha(CAT),import_manifest_sha256=sha(IMP),groups=groups,fit_house_count=count,whole_unit_scale=True,roof_positive_overlap_count=0,road_profiles=road_profiles,notes=['Actual 2.5m grid conservative occupancy interpolation. All support polygons and roots require exact live 1m re-probe; no playable entries, no traffic or final landscaping claims.','4–6 house target per shelf with local pedestrian aisle, actual safe supports <=3m, full catalog dimensions, source door/stair reservation. Rejected/partial shelf remains honest.','Freight ore/supply and practical approach envelopes held clear. Upper cliff needs actual terrace transfer/lift/stair design, not direct roadway. No placement on accepted streets/walls/houses.']);args.output.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(args.output),'houses',count,'clusters',sum(bool(g['lots'])for g in groups))
if __name__=='__main__':main()




