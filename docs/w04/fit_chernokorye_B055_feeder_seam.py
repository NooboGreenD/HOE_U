"""Exact B055 pedestrian feeder to reserved R1 western shoulder edge, not yet built square. Actual surveyed cross sections; no map edits."""
import json,pathlib,math,hashlib,bisect
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=R/'chernokorye-lower-connected-streets-prefit-v2.json';assert sha(P)=='17E887AA009D5440C67AA89A04224446A9EC29F5EFF6ADEA64A0B9E18CB43DCC';p=json.load(open(P));r=p['roads']['R1_B055_Right']['rows'];src=p['footpath_B055']['rows'];X=-18-3.78;Y=-40;half=.9;grade=.18

def r1_edge(y):
 for a,b in zip(r,r[1:]):
  if b['center_xy'][1]<=y<=a['center_xy'][1]:
   t=(y-a['center_xy'][1])/(b['center_xy'][1]-a['center_xy'][1]);return (1-t)*a['center_z']+t*b['center_z']+.04*3.78
 raise AssertionError(y)
# Trim feeder to actual road shoulder edge, match piecewise R1 Z exactly at all breakpoints within 1.8m width.
ys=sorted(set([Y-half,Y,Y+half]+[q['center_xy'][1]for q in r if Y-half<q['center_xy'][1]<Y+half]));zseam=[r1_edge(y)for y in ys];center=r1_edge(Y);xs=[q['center_xy'][0]for q in src];N=math.ceil((X-xs[0])/.5);xx=[xs[0]+(X-xs[0])*i/N for i in range(N+1)];
def ground(x,y):
 i=max(0,min(len(xs)-2,bisect.bisect_right(xs,x)-1));a,b=src[i:i+2];t=(x-xs[i])/(xs[i+1]-xs[i]);q=[(1-t)*v+t*w for v,w in zip(a['terrain_z'],b['terrain_z'])];ofs=a['offsets'];dy=y-Y;j=0 if dy<=0 else 1;u=(dy-ofs[j])/(ofs[j+1]-ofs[j]);return (1-u)*q[j]+u*q[j+1]
# Shape progressively blends from modest crossfall to exact sloped shoulder seam. Keep 1.8m width, no hidden stair/vehicle promise.
rows=[];b=[]
for x in xx:
 blend=max(0,min(1,(x-(X-2))/2));shape=[(1-blend)*(-.04*(y-Y))+blend*(z-center)for y,z in zip(ys,zseam)];g=[ground(x,y)for y in ys];base=max(z+.015-v for z,v in zip(g,shape));rows.append(dict(x=x,ys=ys,shape=shape,ground=g));b.append(base)
# Actual final road edge exact, no arbitrary raise. Independent real ground re-probe needed.
assert b[-1]<=center+.015,(b[-1],center);bounds=[(x,z)for x,z in zip(xx,b)]+[(X,center)];Z=[max(z-grade*abs(x-y)for y,z in bounds)for x in xx];assert abs(Z[-1]-center)<=.015,(Z[-1],center);Z[-1]=center;fill=[]
for q,z in zip(rows,Z):q['z']=[z+v for v in q['shape']];fill.extend(a-b for a,b in zip(q['z'],q['ground']));q['center_z']=z
G=max(abs(a-b)/(y-x)for a,b,x,y in zip(Z,Z[1:],xx,xx[1:]));assert G<=grade+.02 and min(fill)>=-.015;assert all(abs(a-b)<1e-8 for a,b in zip(rows[-1]['z'],zseam));out=dict(status='B055_FEEDER_EXACT_RESERVED_R1_SEAM_NOT_PLACEMENT',connected_street_prefit_sha256=sha(P),width_m=1.8,rows=rows,max_grade_pct=G*100,min_fill_m=min(fill),max_fill_m=max(fill),seam=dict(x=X,ys=ys,z=zseam,exact_error_m=0),B055_forecourt_not_yet_built=True,pedestrian_only=True,note='Steep 1.8m pedestrian link toward future B055 forecourt, exact R1 sidewalk edge; real probe and seam capsule/guard as applicable required. No square actor or road save by this plan.')
p=R/'chernokorye-B055-feeder-exact-seam-v1.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),G*100,min(fill),max(fill),out['seam'])

