from h06_mask import out,local,gap,boxes,old,classify,Counter,json,hashlib
d=out/'live'
def read(n):return json.loads((d/(n+'.json')).read_bytes())
def rows(n):
    return {tuple(round(v,3) for v in r[1:4]):local(*r[1:3]) for r in read(n+'-roots') if r[0]=='SM_West_Meadow'}
def summary(data):
    return dict(total=len(data),surface=Counter(classify(p) for p in data.values() if classify(p)),
        masks=sum(any(gap(p,b)==0 for b in boxes) for p in data.values()),
        porters=sum(any(gap(p,b)==0 for b in old if b[0]=='porters') for p in data.values()))
a,b=rows('before'),rows('after')
lost=[min(gap(a[k],q) for q in boxes) for k in a.keys()-b.keys()]
report=dict(before=summary(a),after=summary(b),outside=sum(v>0 for v in lost),max_outside_m=max(lost),added=len(b.keys()-a.keys()))
print(report)
assert not report['after']['surface'] and not report['after']['masks'] and not report['added']
if (d/'verify-info.json').exists():
    assert rows('verify')==b
    assert read('verify-info')['prior']==read('inspect-info')['prior']
    assert read('verify-info')['sha']==read('saved')['sha']
    assert read('verify-info')['dirty']==read('inspect-info')['dirty']
    report['verified']=True
(d/'audit.json').write_text(json.dumps(report,indent=2))
