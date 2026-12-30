import math as m,json,hashlib
from pathlib import Path
home=Path(__file__).resolve().parents[2]/'HOE/Saved'
veg=home/'Vegetation/W04';d=veg/'B03/live';out=veg/'B04'
out.mkdir(exist_ok=True)
sha={}
def read(p):
 raw=p.read_bytes();sha[str(p.relative_to(home))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
plan=read(home/'Zasevye/C1Review/B04/B04-plan.json')
base=read(d.parent/'baseline.json');X,Y,Z,T=base['frame']
state=read(d/'saved.json');ok=read(d/'verify-ok.json');audit=read(d/'verify-audit.json')
assert all(state[k]==v for k,v in ok.items()) and audit['prior']==base['graph']['digest']
def rot(x,y,t):
 c,s=m.cos(m.radians(t)),m.sin(m.radians(t))
 return x*c-y*s,y*c+x*s
def local(x,y,z):return (*rot((x-X)/100,(y-Y)/100,-T),(z-Z)/100)
boxes=base['masks']+[['B03',tag,*local(x,y,z),t-T,w,h] for tag,x,y,z,t,w,h in read(d/'applied-mask.json')]
assert len(boxes)==state['points']==738
roots=[(i,*local(*r[1:4]),r[4]) for i,r in enumerate(read(d/'verify-roots.json')) if r[0]=='SM_West_Meadow']
assert len(roots)==audit['after']==9569
result={}
for k in ['134','135']:
 e=plan['existing'][k];a,b,z=e['base'];t=e['yaw'];w,h=e['wallHalf'];start,length,*_=e['outerSteps']
 db={r[1]:r for r in boxes if r[1] in ('house/'+k,'steps/'+k)}
 assert abs(db['house/'+k][5]-t)<.001 and m.dist(db['house/'+k][2:4],[a,b])<.001
 def uv(x,y):return rot(x-a,y-b,-t)
 def xy(u,v):
    x,y=rot(u,v,t);return [x+a,y+b]
 assert all(abs(abs(uv(x,y)[0])-w)<.001 and abs(abs(uv(x,y)[1])-h)<.001 for x,y in e['body'])
 rr=[dict(index=i,uv=uv(x,y),c1=[x,y,g],r=.724645768*s,top=g+.77927948*s) for i,x,y,g,s in roots if m.dist((x,y),(a,b))<14]
 def area(l,r,f,g):
    def gap(p):
        x,y=p['uv'];return m.hypot(max(0,l-x,x-r),max(0,f-y,y-g))
    hits=[p for p in rr if gap(p)==0];edges=[p for p in rr if 0<gap(p)<=p['r']]
    return dict(inside=len(hits),edge=len(edges),min_margin=min(gap(p)-p['r'] for p in rr),hits=hits,edges=edges)
 y=[uv(*p) for p in e['yardCandidate']]
 assert all(abs(abs(u)-2)<.001 and min(abs(v+8.1),abs(v+5.1))<.001 for u,v in y)
 door=plan['proposal'][k][0]['doors'][0]
 rear=db['house/'+k][-1]-h
 res=dict(body=area(-w,w,-h,h),front=area(-door[2]/2,door[2]/2,h,start),stairs=area(-1.436,1.436,start,start+length),yard=area(-2,2,-8.1,-5.1),rear_margin=rear,step_margin=db['steps/'+k][-1]-length/2)
 if k=='134':
    x,v,width,_=plan['proposal'][k][0]['doors'][1]
    res.update(rear_c1=xy(x,v),rear_line=area(x-width/2,x+width/2,v,v),to_yard=area(x-width/2,x+width/2,-5.1,v),axis_yard=area(x-width/2,x+width/2,-8.1,-5.1))
 result[k]=res
 print(k,[(n,v['inside'],v['edge'],round(v['min_margin'],3)) if isinstance(v,dict) else (n,v) for n,v in res.items()])
 print([(p['index'],*[round(v,2) for v in p['uv']]) for p in res['yard']['hits']])
(out/'check.json').write_text(json.dumps(dict(graph=state,sources=sha,results=result),indent=2),encoding='utf8')
