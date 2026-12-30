import math,json
from pathlib import Path
from collections import Counter
d=Path(__file__).resolve().parents[2]/'HOE/Saved/Vegetation/W04/live'
def read(name):return json.loads((d/(name+'.json')).read_text(encoding='utf8'))
boxes=[(tag,x,y,z,math.cos(math.radians(t)),math.sin(math.radians(t)),w*100,b*100) for tag,x,y,z,t,w,b in read('applied-mask')]
def hits(p):
    _,X,Y,Z,*_=p
    for tag,x,y,z,c,s,w,b in boxes:
        a=X-x;v=Y-y
        if abs(a)<w+b and abs(v)<w+b and abs(Z-z)<=550 and abs(a*c+v*s)<=w and abs(v*c-a*s)<=b:
            return tag.split('/')[0]
def roots(name):return [r for r in read(name+'-roots') if r[0]=='SM_West_Meadow']
def audit(name):
    old,new=roots('runtime'),roots(name)
    def keys(rows):return {tuple(round(v,2) for v in r[1:4]) for r in rows}
    def summary(rows):return Counter(hits(r) or 'outside' for r in rows)
    a,b=summary(old),summary(new)
    lost=keys(old)-keys(new)
    extra=[r for r in old if tuple(round(v,2) for v in r[1:4]) in lost and not hits(r)]
    print(name,a,b,len(lost),len(extra))
    records=[]
    for h in read('../trial')['plants']:
        x,y,z=h['world_ground_cm']
        radius=(101 if h['asset']=='Grass' else 153)*h['scale']
        gap,dist,scale=min((math.hypot(X-x,Y-y)-73*k-radius,math.hypot(X-x,Y-y),k) for _,X,Y,Z,k,*_ in new)
        elev,actor=read(name+'-hits')[h['id']]
        records.append(dict(id=h['id'],gap_cm=round(gap,2),distance_cm=dist,scale=scale,delta_cm=elev-z,actor=actor))
    print([(r['id'],r['gap_cm']) for r in records])
    (d/(name+'-audit.json')).write_text(json.dumps(dict(before=a,after=b,lost=len(lost),outside_lost=extra,added=len(keys(new)-keys(old)),candidates=records),indent=2))
if __name__=='__main__':audit('final')
