"""Verify the disk survey, confluences, W06 seam and drainage geometry in UE cm."""
from w05_basin import *
import math
from collections import Counter
data=json.loads((D/'basin.json').read_text())
plan=json.loads((D/'drainage.json').read_text())['channels']
after=np.fromfile(D/'basin.after','<f4')
assert len(after)==len(oldZ)
grid[gy,gx]=after
changed=np.abs(oldZ-after)>1.1
expected=np.vstack(list(json.loads((D/'sculpt.json').read_text()).values()))
active=set(map(tuple,samples[changed]))
intended=set(map(tuple,expected[:,:2]))
print('W05_DELTA',len(active),len(intended),'unexpected',len(active-intended))
assert intended==active
clear=float(rail.query(samples[changed])[0].min())
assert clear>4200
depths=[]
for i,p in enumerate(rr+[np.array(c['line']) for c in plan]):
    line=along(p,130)
    depths.extend((line[:,2]-ground_tri(line[:,:2])).tolist())
    if i>=37:assert (np.diff(line[:,2])<=.001).all()
assert min(depths)>30
vertices={}
owners=defaultdict(set)
edges=Counter()
if (D/'wet_edges.json').is_file():
    for r in json.loads((D/'wet_edges.json').read_text()):data['rows'][r['index']]=r
for i,r in enumerate(data['rows']):
    data0=(root/(r['name']+'.mesh')).read_bytes()
    buf=np.frombuffer(data0,'<f4',count=r['vertices']*11).reshape(-1,11)
    assert np.isfinite(buf).all()
    xyz=buf[:,:3].astype(float)+r['center']
    faces=np.frombuffer(data0,'<i4',offset=44*r['vertices']).reshape(-1,3)
    keys=[tuple(map(round,p)) for p in xyz[:,:2]]
    for k,z in zip(keys,xyz[:,2]):
        if k in vertices:assert abs(z-vertices[k])<.1
        vertices[k]=z
        owners[k].add(i)
    for a,b,c in faces:
        for j,k in ((a,b),(b,c),(c,a)):edges[tuple(sorted([keys[j],keys[k]]))]+=1
assert max(edges.values())==2
surface=np.full_like(grid,np.nan)
for (x,y),z in vertices.items():
    surface[round((y-o[1])/800),round((x-o[0])/800)]=z
line=np.vstack([along(p[:,:3],95) for p in rr+[np.array(c['line']) for c in plan]])
uv=(line[:,:2]-o)/800
x,y=np.floor(uv).astype(int).T
a,b=(uv-np.floor(uv)).T
level=surface[y,x]*(1-np.maximum(a,b))+surface[y+1,x+1]*np.minimum(a,b)+surface[y,x+1]*np.maximum(0,a-b)+surface[y+1,x]*np.maximum(0,b-a)
depths=level-ground_tri(line[:,:2])
assert np.isfinite(depths).all() and np.min(depths)>25
contacts=set()
for k,group in owners.items():
    for a in group:
        for b in group:
            if a<b:contacts.add((a,b))
for i,j in [(0,1),(0,2),(0,3),(1,5),(5,6),(13,14),(13,16),(14,15),(16,17),(19,20),(28,29)]:
    if (i,j) not in contacts:print('Check joint',i,j)
assert (28,29) in contacts
print('W05_CONTACTS',sorted(contacts))
print('W05_VALIDATED',len(depths),round(min(depths),2),round(clear/100,2),len(vertices),sum(r['triangles'] for r in data['rows']))
(D/'hydro_audit.json').write_text(json.dumps(dict(samples=len(depths),depth=min(depths),rail=clear,changes=len(active),junctions=sorted(contacts)),indent=2))
