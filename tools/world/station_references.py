"""Cross-check station marks against three province rasters. Does not spawn, move or select actors.
Usage: python station_references.py <HOE_U> <geo folder> <new report.json> [--registry baseline.json]
"""
import argparse, hashlib, json, math, re, zlib
from pathlib import Path
import numpy as np
from PIL import Image

def require(test,reason):
    if not test:raise ValueError(reason)

def unpack(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def normalize(text):
    return text.replace("Мостовой пол. на Ржавице","Мостовой полустанок на Ржавице").replace("Железные Врата (Валт)","Железные Врата").strip()

def crosscheck(root,geo,registry=None):
    atlas=unpack(geo/'regions.json')
    directory=root/'docs/assets/maps/provinces'
    coordinates=directory/'cradle_rail_network.json'
    ids=directory/'province_ids.png'
    table=root/'docs/28_cradle_rail_network.md'
    station_doc=root/'docs/26_cradle_stations.md'
    source=unpack(coordinates)
    require(source['note'].find('ref-04')>=0,'coordinate reference')
    authoritative={}
    lines=table.read_text(encoding='utf-8').split('## 4. ',1)[1].split('## 5. ',1)[0].splitlines()
    for line in lines:
        if not re.match(r'^\| E\d\d \|',line):continue
        code,a,b=[s.strip() for s in line.strip('|').split('|')]
        for variant,column in zip(('A','B'),(a,b)):
            name=normalize(column.split(' — ',1)[0].replace(' [канон]',''))
            require(name not in authoritative,'duplicate station '+name)
            authoritative[name]=[code,variant]
    named={}
    for line in station_doc.read_text(encoding='utf-8').split('## 3. ',1)[0].splitlines():
        if re.match(r'^\| E\d\d \|',line):
            cols=[v.strip() for v in line.strip('|').split('|')]
            for variant,item in zip(('A','B'),cols[2:]):
                named[normalize(item.split('**')[1])]=[cols[0],variant]
    require(len(named)==28 and all(authoritative.get(k)==v for k,v in named.items()),'cross-document inconsistency')
    require(len(authoritative)==len(source['stations'])==30,'station count')
    require(hashlib.sha256(ids.read_bytes()).hexdigest()==atlas['source_sha256'][ids.relative_to(root).as_posix()],'changed master')
    with Image.open(ids) as im:master=np.asarray(im)
    def grid(name):
        raw=zlib.decompress((geo/(name+'.u8.z')).read_bytes())
        spec=atlas['rasters'][name]
        require(hashlib.sha256(raw).hexdigest()==spec['sha256'],'grid hash')
        return np.frombuffer(raw,'u1').reshape(spec['height'],spec['width'])
    fine,coarse,lock=map(grid,('ownership','districts','e09_guard'))
    codes=['water']+['E%02d'%i for i in range(1,16)]
    records=[]
    seen=set()
    original=unpack(registry) if registry else {}
    labels={'Мглистая Пристань':'Station_pristan','Поморская Стрелка':'Station_strelka'}
    for mark in source['stations']:
        name=normalize(mark['name'])
        require(name not in seen,'duplicate position')
        seen.add(name)
        code,variant=authoritative[name]
        px,py=[4*v for v in mark['pt']]
        xy=[(p-a)*atlas['cm_per_px'][0]/atlas['cm_per_px'][1] for p,a in zip((px,py),atlas['anchor_px'])]
        def indices(point,step):
            return tuple(math.floor(.5+(p-o)/step) for p,o in zip(point,atlas['origin_cm']))
        x,y=indices(xy,1600)
        i,j=indices(xy,9600)
        require(0<=x<4285 and 0<=y<4537 and 0<=i<715 and 0<=j<757,'outside of east')
        source_id=int(master[math.floor(py),math.floor(px)])
        require(source_id==0 or 7<=source_id<=21,'west')
        observed=[codes[max(0,source_id-6)],codes[fine[y,x]],codes[coarse[j,i]]]
        row=dict(name=name,province=code,variant=variant,reference_px=mark['pt'],
                 province_by_grid=dict(zip(('ref04','surface_16m','district_96m'),observed)),
                 mismatch=any(k!=code for k in observed))
        if code=='E09':
            row.update(action='preserve_existing',actor=labels[name])
            if registry:
                pos=original[labels[name]][1]
                ax,ay=indices(pos,1600)
                require(0<=ax<4285 and 0<=ay<4537 and lock[ay,ax] and fine[ay,ax]==9,'E09 protected station')
                row.update(registered_position_in_guard=True)
        elif row['mismatch'] or lock[y,x]:
            row.update(action='hold_for_reference_correction')
        else:
            row.update(action='reference_only',world_reference_xy_cm=xy)
        records.append(row)
    require(seen==set(authoritative),'missing source mark')
    return dict(schema='hoe.east.station-reference-check.1',unreal_import_allowed=False,
        sources={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                 for p in (table,station_doc,coordinates)},
        counts={k:sum(r['action']==k for r in records) for k in ('preserve_existing','hold_for_reference_correction','reference_only')},
        entries=sorted(records,key=lambda r:(r['province'],r['variant'])))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('root','geo','output','--registry'):parser.add_argument(key,type=Path)
    p=parser.parse_args()
    report=crosscheck(p.root,p.geo,p.registry)
    with p.output.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(report['counts'])
    for row in report['entries']:
        if row['mismatch']:print(row['name'],row['province'],row['province_by_grid'],row['action'])
