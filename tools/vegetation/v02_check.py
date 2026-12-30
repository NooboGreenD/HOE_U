import json,math,hashlib
from pathlib import Path
from collections import Counter
base=Path(__file__).resolve().parents[2]/'HOE'
d=base/'Saved/Vegetation/W04/V02/live'
def read(n):return json.loads((d/(n+'.json')).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
saved=read('saved')
rows=saved['actors']
assert rows==read('made') and len(rows)==len(set(a['label'] for a in rows))==27
assert read('origin')['dirty']==saved['dirty']==read('verify-info')['dirty']
assert read('origin')['sha']==read('verify-info')['sha']==sha(base/'Content/HOE/World/West/Zasevye/PCG_W04_CrownLand.uasset')
for a in rows:
    n=a['package']
    file=base/'Content'/(n[6:]+'.uasset')
    assert sha(file)==saved['sha256'][n] and a['id'].encode() in file.read_bytes()
    assert a['collision']=='NoCollision'
roots=read('verify-roots')
assert sorted(roots)==sorted(read('before-roots'))==sorted(read('after-roots'))
assert sorted(read('after-actors'))==sorted(read('verify-actors'))
assert len(read('verify-actors'))==27
radii=read('crop-radii')
plan=read('plan')
for a,h in zip(rows,plan):
    assert a['label']==h['label'] and math.dist(a['world'],h['pos'])<.01
gaps={k:min(h['gaps'][k] for h in plan) for k in plan[0]['gaps']}
gaps['crop']=min(math.dist(h['pos'][:2],r[1:3])-h['radius']-radii[r[0]]*r[4] for h in plan for r in roots)
assert min(gaps.values())>20
out=dict(clearance_cm=gaps,plants=Counter(h['asset'] for h in plan),existing=Counter(r[0] for r in roots),max_ground_delta_cm=max(abs(h['delta']) for h in plan),packages=len(saved['sha256']))
print(out)
(d/'audit.json').write_text(json.dumps(out,indent=2))
