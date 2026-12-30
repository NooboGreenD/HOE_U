"""Bounded real market-court candidate reserves, historical actual terrain + current accepted protected plans. No placement."""
import json,math,hashlib,importlib.util,bisect,collections,functools
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'ActualCorridor-20261230_042927.json';A=DOC/'chernokorye-intermediate-public-spine-v1.json';AR=D/'intermediate_public_spine_v1_saved_readback.json';F=D/'spine_infill_dense_actual_prefit.json';B=D/'spine_branch_houses_actual_prefit_v2.json';assert sha(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC'and sha(A)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B'and sha(AR)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5'and sha(F)=='FAA6AD10ED81084C967CE4C2BC7728B8695D4F16AF04A79EA581CFB6F929D4AD'and sha(B)=='540E71ED9A739AD46F6A8D20A97BD7C18DFCF973EF53EE51E0FE80516CD95DB1';s,a,ar,f,b=map(read,(S,A,AR,F,B));frame=s['frame_cm_yaw'];assert frame==a['frame_cm_yaw']==f['frame_cm_yaw']==b['frame_cm_yaw']
mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
protected=b['protected_road_polygons']+[z['protected_whole_envelope']for g in b['groups']for z in g['lots']]
# Historic full square and alternate route reserved; actual main path remains protected by exact existing surface and margin. Do not pave the roads themselves.
for row in s['rows']:
 if row['name'] in ('Historical_ore','Historical_supply'):
  protected+=M.path_polys(row['control_points'],12.)
# Full protection list is retained for every candidate (no geographic cutoff).
all_protected=protected[:]
# Most precise available actual window wins. A blocked dense sample cannot fall through to broad.
grids=[]
for row in s['rows']:
 if 'bounds'not in row:continue
 B=row['bounds'];pitch=(B[1]-B[0])*(B[3]-B[2])/max(1,len(row['points']));grids.append((pitch,B,M.make_grid(row)[0],row['name']))
grids.sort(key=lambda q:q[0])
@functools.lru_cache(maxsize=100000)
def H(x,y,allow_top=False):
 for pitch,B,h,n in grids:
  if B[0]<=x<=B[1]and B[2]<=y<=B[3]:return h(x,y,allow_top),n,pitch
 return None,None,None
rows=a['rows'];ss=[q['station_m']for q in rows];tops=ar['actual_top_rows'];assert len(tops)==len(rows)
def route(st,side):
 j=min(len(ss)-2,max(0,bisect.bisect_right(ss,st)-1));t=(st-ss[j])/(ss[j+1]-ss[j]);k=0 if side>0 else 2;A,B=tops[j][k],tops[j+1][k];C,E=tops[j][1],tops[j+1][1];p=[x+t*(y-x)for x,y in zip(A,B)];c=[x+t*(y-x)for x,y in zip(C,E)];ang=math.degrees(math.atan2(E[1]-C[1],E[0]-C[0]));return p,c,ang,j
# Terrace public usable center 12m width ×10m depth minimum, with small vendor band. Width/depth corridor screened as exact polygon.
opts=[];fails=collections.Counter()
for st in range(3,151,2):
 for side in(-1,1):
  edge,c,ang,j=route(st,side);before=route(max(.01,st-6),side);after=route(st+6,side)
  if abs((after[2]-before[2]+180)%360-180)>30:fails['bend']+=1;continue
  ux,uy=edge[0]-c[0],edge[1]-c[1];L0=math.hypot(ux,uy);nx,ny=ux/L0,uy/L0
  for W,L in((18.,14.),(16.,13.),(14.,12.),(12.,11.),(12.,10.)):
   for gap in(.75,1.25,2.,2.8,3.8):
    cx,cy=edge[0]+nx*(gap+L/2),edge[1]+ny*(gap+L/2);poly=M.rect(cx,cy,W,L,ang);yard=M.rect(cx,cy,W+.6,L+.6,ang)
    if any(M.intersects(yard,P)for P in protected):fails['protected']+=1;continue
    # Plaza frontage along actual road side, 2.4m clear approach and no guard in this interval.
    start=(edge[0],edge[1]);goal=(edge[0]+nx*gap,edge[1]+ny*gap);approach=M.rect((start[0]+goal[0])/2,(start[1]+goal[1])/2,math.dist(start,goal),2.4,math.degrees(math.atan2(ny,nx)))
    if any(math.dist(edge[:2],[(g['A'][k]+g['B'][k])/2 for k in(0,1)])<2.0 for g in ar['guard_intervals']):fails['guard']+=1;continue
    shifts=[];okay=True
    for u in M.seq(-W/2,W/2,1.5):
     for v in M.seq(-L/2,L/2,1.5):
      x,y=M.pose(cx,cy,ang,u,v);z,name,pitch=H(x,y)
      if z is None:okay=False;break
      shifts.append((u,v,z,name,pitch))
     if not okay:break
    if not okay:fails['occupied_or_missing']+=1;continue
    # Plan plane anchored by nearest actual side edge. Allow only 5% longitudinal and 4% depth; no landscape cut assumed.
    center_z=edge[2]+.025;best=None
    for su in(-.05,-.03,-.01,0.,.01,.03,.05):
     for sv in(-.04,-.02,0.,.02,.04):
      # Foundation screen from terrain, not a single extrapolated flat yard on hillside.
      base=max(z-su*u-sv*v for u,v,z,n,p in shifts)+.025;fill=max(base+su*u+sv*v-z for u,v,z,n,p in shifts);outward=nx*(-math.sin(math.radians(ang)))+ny*math.cos(math.radians(ang));front_v=-L/2 if outward>0 else L/2;front_z=base+sv*front_v;rise=front_z-edge[2];grade=abs(rise)/gap
      if fill>1.2 or abs(rise)>.65 or grade>.25:continue
      score=(fill+abs(rise)*.5+math.hypot(su,sv)*.5,base,su,sv,front_z,rise)
      if best is None or score<best:best=score
    if best is None:fails['support_or_tie']+=1;continue
    if any(H(edge[0]+nx*gap*t,edge[1]+ny*gap*t,True)[0]is None for t in(.25,.5,.75,1.)):fails['approach_ground']+=1;continue
    _,base,su,sv,front_z,rise=best;actual_range=[min(z[2]for z in shifts),max(z[2]for z in shifts)];bb=M.box(yard+[start,goal]);window=[bb[0]-1.5,bb[2]+1.5,bb[1]-1.5,bb[3]+1.5];opts.append(dict(station_m=st,side=side,center_c1=[cx,cy],yaw_c1_deg=ang,usable_frontage_m=W,depth_m=L,total_area_m2=W*L,market_court_polygon=poly,buffer_polygon=yard,existing_spine_edge_xyz=edge,approach_polygon=approach,approach_run_m=gap,approach_rise_m=rise,source_plane={'center_z':base,'longitudinal_slope':su,'cross_slope':sv,'front_z':front_z},max_local_fill_screen_m=max(base+su*u+sv*v-z for u,v,z,n,p in shifts),terrain_range=actual_range,source_windows=sorted({n for u,v,z,n,p in shifts}),coarsest_source_grid_area_m2=max(p for u,v,z,n,p in shifts),current_dense_window=window,terrain_grid_pitch_m=.75,scope='Historical actual terrain screen; current occupancy/edge and physical proof required. No relocation of old roofs, houses or street.'))
# Adjacent market is higher value than disconnected open area. Choose distinct nearby courts with at least 30m separation.
opts.sort(key=lambda z:(-z['total_area_m2'],z['coarsest_source_grid_area_m2'],z['max_local_fill_screen_m'],z['station_m']));chosen=[]
for q in opts:
 if abs(q['station_m']-0)>150:continue
 if any(abs(q['station_m']-x['station_m'])<30 or M.intersects(q['buffer_polygon'],x['buffer_polygon'])for x in chosen):continue
 chosen.append(q)
 if len(chosen)==2:break
assert all(not M.intersects(q['buffer_polygon'],P)for q in chosen for P in all_protected)
for i,q in enumerate(chosen,1):q['id']='MarketCourtRecon_'+str(i).zfill(2);q['status']='HISTORIC_ACTUAL_SCREEN_ONLY_NO_PLACEMENT'
out=dict(status='MARKET_COURT_BOUNDED_RECON_NO_PLACEMENT',frame_cm_yaw=frame,source_actual_corridor_sha256=sha(S),source_spine_sha256=sha(A),source_spine_readback_sha256=sha(AR),source_dense_protected_sha256=sha(F),source_branch_house_sha256=sha(D/'spine_branch_houses_actual_prefit_v2.json'),source_actor_count=s['actor_count'],source_map_sha256=s['map_sha256'],candidate_count=len(opts),reject_counts=dict(fails),courts=chosen,scope='Historic actual terrain and protected accepted/reserved house polygons only; new current dense survey mandatory. Small trading court/vendor band, clear circulation, no B055 park or road overlap.')
dest=DOC/'chernokorye-market-court-recon-v3.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('MARKET COURT',len(opts),[(q['id'],q['station_m'],q['total_area_m2'],q['max_local_fill_screen_m'],q['source_windows'])for q in chosen],fails,sha(dest))
