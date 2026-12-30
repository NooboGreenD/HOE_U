"""Provisional public square and pedestrian stair to B055 feeder; future institution/trees/benches not placed. Exact surveyed ground screen, no map edits."""
import json,pathlib,math,hashlib,itertools
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=R/'chernokorye-public-square-b055-platform.json';F=R/'chernokorye-B055-feeder-exact-seam-v1.json';S=R/'chernokorye-lower-street-skeleton-cells-v3.json';assert sha(F)=='DDA3E9F5AC6954E5A7D934EC087BC29366DC8F7433845BDA473CC98A87438441'and sha(S)=='739FFB070A03C3A62A3AC738A59C2DB9184E73DE212576B7CC9CEA49B2324A1B';p=json.load(open(P));f=json.load(open(F));s=json.load(open(S));e={};exec((R/'chernokorye-rear-court-infill-v2.py').read_text(encoding='utf-8-sig').split('thresholds={}')[0],e);H=e['H'];clip=e['clip'];area=e['area'];a=math.radians(135);c,si=math.cos(a),math.sin(a);Z=p['central_datum_z'];cells=[]
def local(u,v):return[-34+u*c-v*si,-39.3+u*si+v*c,Z+.0125*u+.015*v]
def lerp(A,B,t):return [(1-t)*x+t*y for x,y in zip(A,B)]
def cell(id,P):
 Q=[q[:2]for q in P];assert abs(area(Q))>1e-8;gs=[];fill=[]
 for u in(0,.25,.5,.75,1):
  for v in(0,.25,.5,.75,1):
   x,y,z=lerp(lerp(P[0],P[1],u),lerp(P[3],P[2],u),v);g=H(x,y);gs.append(g);fill.append(z-g)
 assert min(fill)>=-.015 and max(fill)<=1.1,(id,min(fill),max(fill),P);cells.append(dict(kind=id,vertices=P,ground_min=min(gs),max_fill_m=max(fill),min_fill_m=min(fill)))
# Future lower feeder start fixed x=-29, 1.8m width exact row. Rotate approach to interior central paver edge, not bench/tree pockets. Five rises.
lo=f['rows'][0];u0,u1=-3.2,-1.4;fractions=sorted(set([0.,1.]+[(y-lo['ys'][0])/(lo['ys'][-1]-lo['ys'][0])for y in lo['ys']]+[(u-u0)/(u1-u0)for u in(-3.,-2.5,-2.,-1.5)]));assert all(-1e-8<=v<=1+1e-8 for v in fractions);A=[[lo['x'],lo['ys'][0]+(lo['ys'][-1]-lo['ys'][0])*t,lo['z'][0]+(lo['z'][-1]-lo['z'][0])*t]for t in fractions];B=[local(u0+(u1-u0)*t,-1.55)for t in fractions];N=5;rises=[(b[2]-a[2])/N for a,b in zip(A,B)];assert .10<min(rises)<=max(rises)<.17
for i in range(N):
 for k in range(len(fractions)-1):
  P=[lerp(A[k],B[k],i/N),lerp(A[k],B[k],(i+1)/N),lerp(A[k+1],B[k+1],(i+1)/N),lerp(A[k+1],B[k+1],i/N)];zz=[A[k][2]+(i+1)*rises[k],A[k][2]+(i+1)*rises[k],A[k+1][2]+(i+1)*rises[k+1],A[k+1][2]+(i+1)*rises[k+1]];cell('feeder_stair',[[v[0],v[1],z]for v,z in zip(P,zz)])
Stair=[q['vertices']for q in cells];Qst=[[v[:2]for v in q]for q in Stair]
# Preserve original 3.1m-wide central paver, exact split at stair seam. Existing proposed bench pads intersect stair wing -> omit only those planned pads, no old actor change/no props.
kept=[];omitted=[]
for q in p['segments']:
 x0,x1,y0,y1=q['rect_local'];P=q['corners_pilot'];hit=sum(abs(area(clip(P,Q)))for Q in Qst)
 if q['kind']=='bench_pad' and hit>1e-8:omitted.append(q);continue
 assert hit<1e-7,(q['kind'],hit,q['rect_local']);
 if q['kind']=='central_paver':
  us=sorted(set([x0,x1]+[u0+(u1-u0)*t for t in fractions if x0<u0+(u1-u0)*t<x1]));
  for a,b in zip(us,us[1:]):cell('central_paver',[local(a,y0),local(b,y0),local(b,y1),local(a,y1)])
 else:cell('bench_pad_reserve',[local(x0,y0),local(x1,y0),local(x1,y1),local(x0,y1)]);kept.append(q)
# No positive area overlaps against skeleton, new square cells. Stair first riser at feeder start is intentional step, upper joins exact paver edge.
Q=[[v[:2]for v in q['vertices']]for q in cells];over=[]
for i,Aq in enumerate(Q):
 for j,Bq in enumerate(Q[i+1:]):
  v=abs(area(clip(Aq,Bq)))
  if v>1e-7:over.append((i,j+i+1,v))
assert not over,over
for q in s['cells']:
 if q['id']!='B055_Feeder':continue
 for z in Q:assert abs(area(clip(z,[v[:2]for v in q['vertices']])))<1e-7
# True stair row projection across main center travel. Preserve 1.0m after two potential .08 rails.
centerA=lerp(A[0],A[-1],.5);centerB=lerp(B[0],B[-1],.5);dx,dy=centerB[0]-centerA[0],centerB[1]-centerA[1];L=math.hypot(dx,dy);W=min(abs((b[0]-a[0])*dy-(b[1]-a[1])*dx)/L for a,b in ((A[0],A[-1]),(B[0],B[-1])));assert W-.16>=1.;run=min(math.dist(a[:2],b[:2]) for a,b in zip(A,B))/N;assert run>=.26
out=dict(status='B055_OPEN_FORECOURT_WITH_EXACT_FEEDER_STAIR_OFFLINE_NOT_PLACEMENT',source_square_sha256=sha(R/'chernokorye-public-square-b055-platform.json'),source_feeder_sha256=sha(F),source_skeleton_sha256=sha(S),cells=cells,center=p['center_pilot'],institution_not_built=True,central_clear_width_m=3.1,stair_clear_width_after_guards_m=W-.16,stair_risers_m=rises,stair_min_tread_run_m=run,lower_feeder_edge=A,upper_square_edge=B,omitted_unbuilt_bench_pad_count=len(omitted),kept_bench_pad_count=len(kept),reserved_tree_pockets=p['props'],actual_prop_placement=False,max_fill_m=max(q['max_fill_m']for q in cells),note='Visible public open paver forecourt connected to pedestrian feeder by five local steps; no institution, bench, tree or fake road placed. Preserve central 3.1m clear area and untouched soil pockets. Actual live terrain/occupied surfaces, exact feeder source edge collision, stair capsule and side guard where drop>45cm required before save.')
p=R/'chernokorye-B055-open-forecourt-v2.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),'cells',len(cells),'min tread',run,'clear',W-.16,'max fill',out['max_fill_m'],'pad omitted',len(omitted),'risers',min(rises),max(rises))

