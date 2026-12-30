"""VEG-B02. Offline only, two small exclusion rectangles in stair axes."""
from pathlib import Path
import math,json,hashlib
home=Path(__file__).resolve().parents[2]/'HOE/Saved'
src=home/'Zasevye'
veg=home/'Vegetation/W04'
out=veg/'B02'
out.mkdir(exist_ok=True)
sha={}
def read(path):
    raw=path.read_bytes()
    sha[path.relative_to(home).as_posix()]=hashlib.sha256(raw).hexdigest()
    return json.loads(raw)
def check(test,msg):
    if not test:raise ValueError(msg)
def rot(x,y,t):
    c,s=math.cos(math.radians(t)),math.sin(math.radians(t))
    return x*c-y*s,y*c+x*s
X,Y,Z,T=read(src/'castle_grid.json')[0]
_,(a,b,h),t,k,run,landing,*_=read(src/'blocks.json')[9]
folder=src/'C1Review/B02'
data=read(folder/'B02-009.json')
cams=read(folder/'B02-steps-cameras.json')
live=veg/'B01/live'
roots=read(live/'verify-roots.json')
graph=read(live/'saved.json')
check(graph['points']==454 and graph['digest']==read(live/'verify-ok.json')['digest'],'Graph')
L,R,F,G=data['local009']
def c1(u,v):
    x,y=rot(u,v,t)
    return x+a,y+b
def world(u,v,z):
    x,y=rot(*c1(u,v),T)
    return X+x*100,Y+y*100,Z+100*z
check(abs(G-F-run)<.02 and h==data['base'] and landing==data['landing'],'Stairs')
check(max(math.dist(c1(*p),q) for p,q in zip([(L,F),(R,F),(R,G),(L,G)],data['C1metres']['009steps']))<.001,'Corner mismatch')
def local(r):
    x,y=rot((r[1]-X)/100,(r[2]-Y)/100,-T)
    return (*rot(x-a,y-b,-t),(r[3]-Z)/100)
def gap(p,box):
    x,y,_=p;l,b,r,u=box
    return max(0,l-x,x-r),max(0,b-y,y-u)
xy=list(map(local,roots))
check(all(r[0]=='SM_West_Meadow' for r in roots),'Unexpected species')
target=[i for i,p in enumerate(xy) if max(gap(p,(L,F,R,G)))==0]
check(target==data['verifyRootsCandidates']==[69,70,81,82],'Re-evaluate targets')
# One box per pair, avoiding the upper left verge near root 60.
delta=[];boxes=[]
for pair in [(69,81),(70,82)]:
    xx,yy,zz=zip(*(xy[i] for i in pair))
    l,b0,r,u=min(xx)-.05,min(yy)-.05,max(xx)+.05,max(yy)+.05
    check(L<l<r<R and F<b0<u<G,'Escaped stair footprint')
    boxes.append([l,b0,r,u])
    delta.append(['B02/009/'+str(len(delta)),*world((l+r)/2,(b0+u)/2,sum(zz)/2),T+t,(r-l)/2,(u-b0)/2])
near=[]
for i,p in enumerate(xy):
    gap_box=min(max(gap(p,box)) for box in boxes)
    gap_stair=math.hypot(*gap(p,(L,F,R,G)))
    check((gap_box==0)==(i in target),'Unexpected hit')
    if gap_stair<2:
        near.append(dict(index=i,local_xy_c1_z=p,c1=[*c1(*p[:2]),p[2]],box_linf=gap_box,stair_gap=gap_stair,
                         radius=.724645767932303*abs(roots[i][4]),top=p[2]+.77927948*abs(roots[i][4])))
clearance=min((min(max(gap(p,box)) for box in boxes),i) for i,p in enumerate(xy) if i not in target)
check(clearance[0]>1.08,'Review neighbours')
raw=json.dumps(delta,indent=2).encode()
(out/'009-delta.json').write_bytes(raw)
plan=dict(enabled=False,graph=graph,frame=[X,Y,Z,T],sha256=sha,delta_sha256=hashlib.sha256(raw).hexdigest(),
          targets={i:roots[i] for i in target},boxes_local009=boxes,nearest_external_linf_index=clearance,
          nearby=near,cameras=cams,expected_points=456,expected_meadow=1735)
(out/'009-check.json').write_text(json.dumps(plan,indent=2),encoding='utf8')
print(clearance,boxes,[(p['index'],round(p['stair_gap'],3),round(p['top'],3)) for p in near])

