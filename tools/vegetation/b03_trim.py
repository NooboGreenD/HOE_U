import json,math
from pathlib import Path
p=Path(__file__).resolve().parents[2]/'HOE/Saved/Vegetation/W04/B03';d=p/'live'
plan=json.loads((p/'fresh.json').read_bytes())
lost=json.loads((d/'probe2-audit.json').read_bytes())['external_losses']
X,Y,Z,T=plan['expected'].get('frame',json.loads((p/'baseline.json').read_bytes())['frame'])
def inside(x,y,q):
    return sum((b>y)!=(e>y) and x<a+(c-a)*(y-b)/(e-b) for (a,b),(c,e) in zip(q,q[1:]+q[:1]))%2==1
def rot(x,y,t):
    c,s=math.cos(math.radians(t)),math.sin(math.radians(t))
    return x*c-y*s,x*s+y*c
targets={tuple(r['root']) for r in plan['targets'].values()}
outside=[r for r in json.loads((d/'before-roots.json').read_bytes()) if r[0]=='SM_West_Meadow' and tuple(r) not in targets]
arr=plan['boxes']
limits={14:48,234:48}
for i,(q,a) in enumerate(zip(arr,plan['audit'])):
    if min(math.dist(r[1:3],q[1:3]) for r in lost)>110:continue
    assert len(a['ids'])==1
    r=plan['targets'][str(a['ids'][0])]['root']
    near=[b for b in outside if math.dist(b[1:3],r[1:3])<220]
    poly=plan['surfaces'][a['group'].split('/')[0]]
    def score(u,v):
        x,y=r[1]+u,r[2]+v
        for h,k in [(-4,-4),(4,-4),(4,4),(-4,4)]:
            if not inside(*rot((x+h-X)/100,(y+k-Y)/100,-T),poly):return -1
        return min(max(abs(b[1]-x),abs(b[2]-y))/b[4] for b in near)
    limit=limits.get(i,min(48,40*r[4]))
    s,u,v=max((score(u,v),u,v) for u in range(-60,61,3) for v in range(-60,61,3) if max(abs(u),abs(v))<=limit)
    if i==14:u,v=57,-57; s=score(u,v)
    assert s>0
    q[1:]=[r[1]+u,r[2]+v,r[3],0,.04,.04]
    if i==14:q[-2:]=[.01,.01]
(d/'candidate.json').write_text(json.dumps(arr,indent=2))






