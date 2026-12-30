"""Bounded market court beside actual WestT paver edge. Current dense survey required."""
import json,math,hashlib,collections,importlib.util
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
# Reuse screened upper C1 terrain and accepted/reserved protection; source-only definitions before candidate loop.
base=DOC/'plan_chernokorye_market_court_recon_v2.py';assert sha(base)=='9ABA8AE04B081B2157613437770DC3044609419CAFE832E0CE10691784D63E63';ns={};exec(base.read_text(encoding='utf-8-sig').split('opts=[];fails=')[0],ns);s=ns['s'];M=ns['M'];H=ns['H'];protected=ns['protected'];frame=s['frame_cm_yaw'];offset=s['lower_anchor_c1_m'];t=math.radians(s['lower_anchor_cm_yaw'][3]-frame[3]);c0,s0=math.cos(t),math.sin(t)
W=D/'manual_west_t_saved_readback.json';U=D/'curb_continuous_westt_reload.json';assert sha(W)=='C3854698B22E1BDBAEE1B51765EDB367892D654AFD3E6B39079FE14FC941A9A7'and sha(U)=='8C6AB9F20826238ABCC54FA2EBA432AF860E5757404B8FA771EAE29895B0DE91';w,u=read(W),read(U);assert u['road_paver_unchanged'] and u['prior_actors_exact']
def conv(p):return(offset[0]+p[0]*c0-p[1]*s0,offset[1]+p[0]*s0+p[1]*c0,offset[2]+p[2])
# Exact actual WestT source triangles; dedup and find paver boundary from shared vertex count.
tri={};pv={}
for q in w['surface_records']:
 for z in q['union']:
  if 'vertices'not in z:continue
  pp=tuple(tuple(round(v,6)for v in x)for x in z['vertices']);key=tuple(sorted(pp));tri[key]=pp
  if z['kind']=='Paver':pv[key]=pp
edges=collections.Counter();orig={}
for pp in pv.values():
 for A,B in zip(pp,pp[1:]+pp[:1]):
  k=tuple(sorted((A,B)));edges[k]+=1;orig[k]=(A,B)
roadpolys=[[conv(v)[:2]for v in P]for P in tri.values()];roadboxes=[(M.box(P),P)for P in roadpolys];print('paver triangles',len(pv),'boundaries',sum(v==1 for v in edges.values()),flush=True)
def overlaps(P):
 box=M.box(P);return any(not(bb[2]<=box[0]or bb[0]>=box[2]or bb[3]<=box[1]or bb[1]>=box[3])and M.intersects(P,z)for bb,z in roadboxes)
opts=[];reasons=collections.Counter();used=set()
for key,n in edges.items():
 if n!=1:continue
 A,B=[conv(v)for v in orig[key]];length=math.dist(A[:2],B[:2]);
 if length<.1:continue
 x,y,z=[(p+q)/2 for p,q in zip(A,B)];dx,dy=(B[0]-A[0])/length,(B[1]-A[1])/length;ang=math.degrees(math.atan2(dy,dx));tag=(round(x/2),round(y/2),round((ang%180)/15));
 if tag in used:continue
 used.add(tag)
 # Market west arm near lower actual spine start, not rear Hauliers or B055 garden.
 if not(460<=x<=510 and 125<=y<=170):continue
 for side in(-1,1):
  nx,ny=-dy*side,dx*side
  for W,L in((16.,12.),(14.,12.),(12.,10.),(12.,9.)):
   for gap in(1.0,2.0,3.0,4.0):
    cx,cy=x+nx*(gap+L/2),y+ny*(gap+L/2);poly=M.rect(cx,cy,W,L,ang);buffer=M.rect(cx,cy,W+.4,L+.4,ang)
    if overlaps(buffer)or any(M.intersects(buffer,P)for P in protected):reasons['known_road_or_roof']+=1;continue
    vals=[];okay=True
    for a in M.seq(-W/2,W/2,1.5):
     for b in M.seq(-L/2,L/2,1.5):
      xx,yy=M.pose(cx,cy,ang,a,b);h,name,pitch=H(xx,yy)
      if h is None:okay=False;break
      vals.append((a,b,h,name,pitch))
     if not okay:break
    if not okay:reasons['occupied_or_missing']+=1;continue
    best=None
    for su in(-.05,-.03,0.,.03,.05):
     for sv in(-.04,-.02,0.,.02,.04):
      zz=max(h-su*a-sv*b for a,b,h,_,_ in vals)+.025;fill=max(zz+su*a+sv*b-h for a,b,h,_,_ in vals);front=zz+sv*(-side*L/2);rise=front-z;grade=abs(rise)/gap
      if fill>1.3 or abs(rise)>.65 or grade>.25:continue
      score=fill+abs(rise)*.5
      if best is None or score<best[0]:best=(score,zz,su,sv,front,fill,rise)
    if best is None:reasons['support']+=1;continue
    if any(H(x+nx*gap*t,y+ny*gap*t,True)[0]is None for t in(.3,.6,1.)):reasons['approach']+=1;continue
    _,zz,su,sv,front,fill,rise=best;bb=M.box(buffer+[(x,y)]);opts.append(dict(center_c1=[cx,cy],yaw_c1_deg=ang,usable_frontage_m=W,depth_m=L,total_area_m2=W*L,market_court_polygon=poly,buffer_polygon=buffer,source_actual_westt_paver_edge_ab_xyz=[A,B],existing_paver_edge_xyz=[x,y,z],approach_run_m=gap,approach_rise_m=rise,source_plane={'center_z':zz,'longitudinal_slope':su,'cross_slope':sv,'front_z':front},max_local_fill_screen_m=fill,source_windows=sorted({n for a,b,h,n,p in vals}),coarsest_source_grid_area_m2=max(p for a,b,h,n,p in vals),current_dense_window=[bb[0]-1.5,bb[2]+1.5,bb[1]-1.5,bb[3]+1.5],terrain_grid_pitch_m=.75,status='HISTORIC_ACTUAL_SCREEN_ONLY_NO_PLACEMENT'))
opts.sort(key=lambda q:(-q['total_area_m2'],q['max_local_fill_screen_m'],q['coarsest_source_grid_area_m2']));chosen=opts[:1]
for q in chosen:q['id']='WestTMarketCourtRecon_01'
out=dict(status='WESTT_MARKET_COURT_BOUNDED_RECON_NO_PLACEMENT',frame_cm_yaw=frame,source_westt_sha256=sha(D/'manual_west_t_saved_readback.json'),source_curb_readback_sha256=sha(U),source_market_screen_sha256=sha(base),candidate_count=len(opts),reject_counts=dict(reasons),courts=chosen,scope='Actual historic WestT paver triangles and old terrain/occupancy screen plus current accepted/reserved protection. No current clearance or actual new surface proven.')
dest=DOC/'chernokorye-westt-market-court-recon-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('WESTT MARKET',len(opts),[(q['id'],q['center_c1'],q['total_area_m2'],q['max_local_fill_screen_m'])for q in chosen],reasons,sha(dest))
