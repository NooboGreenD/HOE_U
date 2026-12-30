"""VEG-W04-05b. Offline preparation and shared admission checks. No UE imports."""
from pathlib import Path
from math import dist,isfinite
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[2]
SAVED=ROOT/'HOE/Saved'
V=SAVED/'Vegetation/W04/V02'
OUT=V/'edge05b'
LABEL='VEG-W04-05_edge05'
PIN='4321fd2956e10047063661d220a5423a8ce97ac476e75d374c84307e0d1d7496'

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def load(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def write(p,obj,exclusive=False):
    with p.open('x' if exclusive else 'w',encoding='utf8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)

def source():
    p=V/'edge05/edge.json'
    require(digest(p)==PIN,'Changed edge05')
    data=load(p)
    for k,h in data['sha256'].items():
        require(digest(SAVED/'Zasevye'/k)==h,'Changed input '+k)
    rows=[r for g in data['groups'] for r in g['instances']]
    require(len(rows)==60 and len({r['id'] for r in rows})==60,'IDs')
    require(len({tuple(r['ground_cm'][:2]) for r in rows})==60,'Duplicate XY')
    require(all(min(r['gaps_m'].values())>.07 for r in rows),'Insufficient envelope gap')
    return data,rows

def check_owner(labels,receipt):
    require(not receipt and not any(s.casefold().startswith('veg-w04-05') for s in labels),
            'Existing group or receipt. Stop without replacement.')

def select(rows,obstacles,hits):
    """Coordinates, radii and elevations in world cm. Unknown support fails closed."""
    accepted=[]; rejected={}
    for h in rows:
        key=h['id'];x,y,z=h['ground_cm']
        hit=hits.get(key)
        if not hit or not hit[1].startswith('Landscape') or not isfinite(hit[0]) or abs(hit[0]-z)>3:
            rejected[key]='support';continue
        gap,name=min(((dist([x,y],xy)-r-100*h['r_m'],tag) for xy,r,tag in obstacles),default=(-1,'no inventory'))
        if not gap>=6:
            rejected[key]=name;continue
        accepted.append(dict(id=key,asset=h['asset'],world_cm=[x,y,hit[0]-2],
            yaw_deg=h['yaw_deg'],scale=h['scale'],gap_cm=gap))
    return accepted,rejected

def batch(data,accepted):
    return [dict(kind=g['mesh'],mesh=data['assets'][g['mesh']],
        instances=[dict(h,index=i) for i,h in enumerate(r for r in accepted if r['asset']==g['mesh'])])
        for g in data['groups'] if any(r['asset']==g['mesh'] for r in accepted)]

def offline():
    data,rows=source()
    old=load(V/'live/saved.json')['actors']
    by_id={s[-2:]:r*100 for _,r,s in data['excluded_actors']}
    obstacles=[(a['world'][:2],by_id[a['label'][-2:]],a['label']) for a in old]
    crop=load(V/'live/crop-radii.json')
    obstacles.extend(([x,y],crop[k]*scale,k) for k,x,y,z,scale,_ in load(V/'live/verify-roots.json'))
    require(len(obstacles)==111,'V02 snapshot')
    # Synthetic trace only for exercising decision branches offline.
    hits={r['id']:[r['ground_cm'][2],'Landscape_SIMULATED'] for r in rows}
    accepted,denied=select(rows,obstacles,hits)
    require(not denied and len(accepted)==60,'Baseline')
    conflict=rows[0]
    _,blocked=select(rows,obstacles+[(conflict['ground_cm'][:2],10,'new root')],hits)
    require(blocked.get(conflict['id'])=='new root','Root test')
    for bad in [None,[0,'Landscape'],[conflict['ground_cm'][2],'P01']]:
        _,blocked=select([conflict],obstacles,{conflict['id']:bad})
        require(blocked=={conflict['id']:'support'},'Support test')
    for names,flag in [([LABEL],False),([LABEL+'_copy'],False),([],True)]:
        try:check_owner(names,flag)
        except RuntimeError:continue
        raise RuntimeError('Repeat not blocked')
    require(not select(rows,[],hits)[0],'No inventory')
    require(not batch(data,[]),'Empty actor')
    groups=batch(data,accepted)
    require([len(g['instances']) for g in groups]==[56,4],'Grouping')
    OUT.mkdir(exist_ok=True)
    write(OUT/'preview.json',dict(id='VEG-W04-05b',enabled=False,source_sha256=PIN,
        support='SIMULATED Landscape.raw minus 2 cm',inventory=len(obstacles),groups=groups,
        tests=['snapshot','root','no hit','wrong Z','foreign support','label','suffix','receipt','empty inventory','empty group']))
    print('Offline OK',[(g['kind'],len(g['instances'])) for g in groups],min(h['gap_cm'] for h in accepted))

if __name__=='__main__':offline()
