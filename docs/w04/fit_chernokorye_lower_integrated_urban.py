"""Offline actual-survey-to-city-prefit; no Unreal or map modifications. Explicit report input SHA, no unseen terrain inference."""
import argparse,json,math,hashlib,pathlib,bisect,itertools,statistics
from collections import Counter
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=DOC/'chernokorye-lower-integrated-urban-reserve-v1.json';PLAN_SHA='08EEB300F33A171B2F1AEFA0FB612D550F57D765CC89641387FFCF2E7FC051A8';MAX_SUPPORT=3.0;MAX_ROAD_FILL=.85

def road_fit(rows,offsets,limit):
 if not rows:return None
 assert all(len(q['cross'])==len(offsets)for q in rows);stations=[q['station']for q in rows];assert all(b>a for a,b in zip(stations,stations[1:]));G=[[p['terrain']['xyz'][2]if p['terrain']else None for p in q['cross']]for q in rows]
 if any(v is None for q in G for v in q):return dict(status='MISSING_ACTUAL_TERRAIN_PROHIBITS_BUILD')
 # Favor constant transverse grade; choose slope up to ±4% from actual data minimizing fill, then minimal Lipschitz majorant for longitudinal grade.
 best=None
 for slope in [i*.005 for i in range(-8,9)]:
  base=[max(z-slope*x for x,z in zip(offsets,g))+.04 for g in G];centers=[max(v-limit*abs(s-t)for v,t in zip(base,stations))for s in stations];fill=[[c+slope*x-z for x,z in zip(offsets,g)]for c,g in zip(centers,G)];assert min(itertools.chain.from_iterable(fill))>=.039999;peak=max(itertools.chain.from_iterable(fill));score=(peak,sum(map(sum,fill)),abs(slope))
  if best is None or score<best[0]:best=(score,slope,centers,fill)
 score,slope,centers,fill=best;grade=max((abs(a-b)/(t-s)for a,b,s,t in zip(centers,centers[1:],stations,stations[1:])),default=0);assert grade<=limit+1e-8
 data=[dict(station=s,center_xy=q['center'],center_z=c,transverse_slope=slope,offsets=offsets,surface_z=[c+slope*v for v in offsets],terrain_z=g,fill_m=f,obstructions=sorted({p['top_simple']['actor']for p in q['cross']if p['top_simple']and p['terrain']and p['top_simple']['actor']!=p['terrain']['actor']}))for s,q,c,g,f in zip(stations,rows,centers,G,fill)];return dict(status='PROFILE_PREFIT_CONDITIONAL'if score[0]<=MAX_ROAD_FILL else 'EXCESS_FILL_REQUIRES_ENGINEERED_TERRACE_OR_PEDESTRIAN_ONLY',max_fill_m=score[0],grade_pct=grade*100,transverse_grade_pct=slope*100,rows=data,not_final_junction=True)

def local_grid(q,live):
 x,y=q['center_xy'];t=math.radians(q['yaw_local_deg']);c,s=math.cos(t),math.sin(t);grid={};hits=[]
 for p in live['probes']:
  dx,dy=p['x']-x,p['y']-y;uv=(round(dx*c+dy*s,5),round(-dx*s+dy*c,5));assert uv not in grid;grid[uv]=p['terrain']['xyz'][2]if p['terrain']else None
  if p['top_simple']and p['terrain']and p['top_simple']['actor']!=p['terrain']['actor']:hits.append((uv,p['top_simple']['actor']))
 U=sorted({u for u,v in grid});V=sorted({v for u,v in grid});assert len(U)*len(V)==len(grid)
 def interp(u,v):
  i=max(0,min(len(U)-2,bisect.bisect_right(U,u)-1));j=max(0,min(len(V)-2,bisect.bisect_right(V,v)-1));a,b=U[i:i+2];c,d=V[j:j+2];assert a-1e-5<=u<=b+1e-5 and c-1e-5<=v<=d+1e-5;z=[grid[k]for k in((a,c),(b,c),(b,d),(a,d))];assert all(v is not None for v in z);t=(u-a)/(b-a);s=(v-c)/(d-c);return sum(w*v for w,v in zip(((1-t)*(1-s),t*(1-s),t*s,(1-t)*s),z))
 return interp,grid,hits

def support_plan(q,live,cat):
 W,L=q['footprint_m'];assert W>5 and L>5 and live['catalog']==q['catalog'] and live['footprint_m']==q['footprint_m'];assert q['center_xy']==live['xy'] and q['yaw_local_deg']==live['yaw'];f,grid,hits=local_grid(q,live)
 inside=[(uv,z)for uv,z in grid.items()if abs(uv[0])<=W/2+1e-5 and abs(uv[1])<=L/2+1e-5];occupied=[(uv,name)for uv,name in hits if abs(uv[0])<=W/2+.5 and abs(uv[1])<=L/2+.5];r=dict(id=q['id'],catalog=q['catalog'],xy=q['center_xy'],yaw_local_deg=q['yaw_local_deg'],footprint_m=[W,L],roof_top_relative_m=cat['expected_roof_top_m'],floor_levels_m=cat['floor_levels_m'],no_scaling=True,source_manifest_parts=cat['parts'],occupied_actor_records=occupied,placement_not_approved=True)
 if any(z is None for z in grid.values())or not inside:r.update(status='MISSING_ACTUAL_TERRAIN_PROHIBITS_BUILD');return r
 if occupied:r.update(status='EXISTING_GEOMETRY_PROHIBITS_BUILD');return r
 # Exact terrain data interpolated at authored boundary, root above measured highest point. Live support grid confirmation remains required.
 N=math.ceil(W/.75);M=math.ceil(L/.75);U=[-W/2+W*i/N for i in range(N+1)];V=[-L/2+L*j/M for j in range(M+1)];zlist=[f(u,v)for u in U for v in V]+[z for uv,z in inside];root=max(zlist)+.055;relief=root-min(zlist);r.update(root_z=root,max_support_height_m=relief,terrain_z_min=min(zlist),terrain_z_max=max(zlist),future_roof_absolute_z=root+cat['expected_roof_top_m'])
 if relief>MAX_SUPPORT:r.update(status='MAX_LOCAL_BASEMENT_3M_EXCEEDED_REPOSITION_OR_DESIGNED_TERRACE');return r
 # 30cm stone perimeter enclosure only and interior bearing lines <=2.5m; no solid prism under entire slope. Thin slab under house only; basement NOT certified playable, actual ground untouched.
 # Through-passage J10 cannot be bridged/capped by foundation: reserve source x[-3.49,-1.09] entirely, and reject unless natural lane has measured usable grade and headroom.
 lane=(-3.49,-1.09)if q['catalog']=='J10'else None;walls=[];slabs=[]
 def wall(A,B,th=.3):
  L0=math.dist(A,B);n=math.ceil(L0/1.5)
  for i in range(n):
   a,b=[(1-i/n)*x+i/n*y for x,y in zip(A,B)],[(1-(i+1)/n)*x+(i+1)/n*y for x,y in zip(A,B)];dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);nx,ny=-dy/l*th/2,dx/l*th/2;P=[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)];z=[f(*v)for v in P];bottom=min(z)-.14;assert root-bottom<=MAX_SUPPORT+.14+.001;walls.append(dict(polygon=P,bottom_z=bottom,top_z=root,wall_thickness_m=th,actual_probe_required=True))
 # Separate side boxes split around J10 lane, no perimeter/floor crossing passage.
 ranges=[(-W/2,W/2)]if lane is None else[(-W/2,lane[0]),(lane[1],W/2)]
 for x0,x1 in ranges:
  if x1-x0<.31:continue
  left,right=x0+.15,x1-.15;bottom,top=-L/2+.15,L/2-.15
  for a,b in [((left,bottom),(left,top)),((right,bottom),(right,top)),((left,bottom),(right,bottom)),((left,top),(right,top))]:wall(a,b)
  n=math.ceil((top-bottom)/2.5)
  for i in range(1,n):v=bottom+(top-bottom)*i/n;wall((left,v),(right,v))
  slabs.append(dict(bounds=[x0,-L/2,x1,L/2],top_z=root,bottom_z=root-.12,excluded_lane=lane))
 if lane:
  lanevals=[(v,f(sum(lane)/2,v))for v in V];lanegrade=max(abs(b[1]-a[1])/(b[0]-a[0])for a,b in zip(lanevals,lanevals[1:]));r.update(lane_exclusion_local_x=lane,lane_grade_pct=lanegrade*100,lane_unobstructed_support_contract=True)
  if lanegrade>.12:r.update(status='J10_REAL_LANE_TOO_STEEP_REQUIRES_LOCAL_ROUTE_DESIGN');return r
 r.update(status='SUPPORTED_COARSE_MASSING_PREFIT_CONDITIONAL',support_kind='localized masonry perimeter+interior bearing strips, no full giant fill/no cut',wall_cells=walls,slabs=slabs,entry_datum_m=cat['entry_datum_m'],door_reserve=cat['window_and_door_voids'],stairs_reserve_m=cat['stairs_reserve_m'],actual_support_probe_points=[(u,v,f(u,v))for u in U for v in V],actual_road_and_entry_not_certified=True);return r

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--survey',type=pathlib.Path,required=True);ap.add_argument('--sha256',required=True);ap.add_argument('--output',type=pathlib.Path,required=True);a=ap.parse_args();assert a.survey.parent==D and a.output.parent==D and not a.output.exists() and sha(a.survey)==a.sha256.upper() and sha(PLAN)==PLAN_SHA;p=json.load(open(PLAN));s=json.load(open(a.survey));assert s['status']=='ACTUAL_SURVEY_COMPLETE_CONDITIONAL_NO_PLACEMENT' and s['stage']=='ALL'and s['plan_sha256']==PLAN_SHA and s['no_save'] and s['rail']['minimum_world_AABB_gap_m'][0]>=15 and s['missing_terrain']==s['missing_top']==0;catpath=R/'tools/art/w04/house_catalog_candidate/LowerPosadBlockoutCatalog/manifest.json';assert sha(catpath)==p['source_hashes']['catalog'];catalog={q['catalog_code']:q for q in json.load(open(catpath)).values()};roads={}
 for q in p['roads']:
  rr=s['roads'][q['id']];offsets=q['rows'][0]['offsets'];roads[q['id']]={'grade12':road_fit(rr,offsets,.12),'grade18_hard':road_fit(rr,offsets,.18)}
 lots=[support_plan(q,s['lots'][q['id']],catalog[q['catalog']])for q in p['lots']];out=dict(status='ACTUAL_DATA_OFFLINE_PREFIT_NOT_PLACEMENT',survey_sha256=sha(a.survey),actual_candidate_map_sha256=s['map_sha256'],actual_actor_count=s['actor_count'],plan_sha256=PLAN_SHA,roads=roads,lots=lots,lot_status_counts=dict(Counter(q['status']for q in lots)),note='Coarse massing only; exact roof/dimensions, localized foundations capped at 3m, no full fill, no landscape edits. Actual road junctions/entry doors/side guards/terrain and support collision must be verified before save. No extrapolation or mass placement.');a.output.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(a.output),out['lot_status_counts']);print([(n,v['grade12'].get('max_fill_m'),v['grade18_hard'].get('max_fill_m'))for n,v in roads.items()])
if __name__=='__main__':main()
