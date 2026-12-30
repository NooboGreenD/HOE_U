from h07_mask import road,fit,world,T,atan2,degrees,fromworld,covered,lip,street,inside,joint,out,local,gap,boxes,old,classify,Counter,json,hashlib
d=out/'live'
def read(n):return json.loads((d/(n+'.json')).read_bytes())
def rows(n):
    return {tuple(round(v,3) for v in r[1:4]):local(*r[1:3]) for r in read(n+'-roots') if r[0]=='SM_West_Meadow'}
def summary(data):
    return dict(total=len(data),surface=Counter(classify(p) for p in data.values() if classify(p)),
        masks=sum(any(gap(p,b)==0 for b in boxes) for p in data.values()),
        porters={i:sum(inside(p,street[i]) for p in data.values()) for i in joint})
joint=list(range(136,144))
boxes.pop()
for j in joint:
    x,y=road[j][:2];u,v=road[j+1][:2]
    fit('road/porters/'+str(j),street[j],degrees(atan2(v-y,u-x)),(road[j][5]+road[j+1][5])/2,0)
assert len(boxes)==20 and covered(lip,boxes)
roadrows=[[tag,*world(x,y,z),T+t,w,h] for tag,x,y,z,t,w,h in boxes[-8:]]
assert all(covered(street[j],list(map(fromworld,roadrows))) for j in joint)
a=rows('before')
assert all(summary(a)['porters'].values())
if not (d/'frontage.json').exists():
    (d/'frontage.json').write_text(json.dumps(roadrows,indent=2))
assert read('frontage')==roadrows
if not (d/'front-roots.json').exists():
    print(summary(a))
    raise SystemExit
assert read('applied-mask')==json.loads((out/'delta.json').read_bytes())[:-1]+roadrows
b=rows('front')
lost=[min(gap(a[k],q) for q in boxes) for k in a.keys()-b.keys()]
report=dict(before=summary(a),after=summary(b),outside=sum(v>0 for v in lost),max_outside_m=max(lost,default=0),added=len(b.keys()-a.keys()))
print(report)
assert not any(report['after']['porters'].values()) and not report['after']['surface'] and not report['after']['masks'] and not report['added']
if (d/'verify-info.json').exists():
    assert rows('verify')==b
    assert read('verify-info')['prior']==read('inspect-info')['prior']
    assert read('verify-info')['sha']==read('saved')['sha']
    assert read('verify-info')['dirty']==read('inspect-info')['dirty']
    report['verified']=True
(d/'audit.json').write_text(json.dumps(report,indent=2))
