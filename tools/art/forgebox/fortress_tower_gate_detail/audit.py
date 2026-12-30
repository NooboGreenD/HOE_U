import bpy as b, numpy as np,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent
refs=json.loads((root/'00_Reference/manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True)
def tree(items):
 v=[];f=[]
 for o,s in items:
  n=len(v);v.extend([tuple(np.array(p.co)*s) for p in o.data.vertices]);f.extend([tuple(i+n for i in p.vertices) for p in o.data.polygons])
 return BVHTree.FromPolygons(v,f),np.array([np.min(v,0),np.max(v,0)])
def hit(t,p,d):
 q=t.ray_cast(p,d)[3]
 return 999 if q is None else q
ts={};items=[];report={}
for dirname in ['01_Tower','02_Gate']:
 folder=root/dirname
 for k,e in json.loads((folder/'manifest.json').read_text()).items():
  b.ops.object.select_all(action='DESELECT')
  b.ops.wm.fbx_import(filepath=str(folder/e['fbx']))
  o=b.context.selected_objects[0];item=(o,e['scale_xyz'])
  ts[k],bounds=tree([item])
  assert np.max(abs(bounds-e['physical_bounds_m']))<.0001,k
  if dirname=='02_Gate':items.append(item)
  elif e['prototype']:assert np.max(abs(bounds-refs[e['prototype']]['fbx']['bounds']))<.0001,k
  report[k]=len(o.data.polygons)
g,bb=tree(items);ref=refs['GatehouseFinalLanding']
assert np.max(abs(bb-np.array(ref['fbx']['bounds'])*ref['bp_scale']))<.0001
d=ts['DoorSector30'];r=ts['ObservationRoof']
for y in [-1,0,1]:
 assert hit(d,(5,y,2.59),(1,0,0))>5
 assert hit(d,(5,y,2.61),(1,0,0))<5
for a in range(30,151,30):
 t=math.radians(a);assert hit(r,(5*math.cos(t),5*math.sin(t),3),(0,0,-1))>4
for y in [-4.45,0,4.45]:assert hit(g,(-15,y,1),(1,0,0))>30
for s in [-1,1]:
 assert abs(hit(g,(0,0,6),(0,s,0))-6)<.0001
 for x in [-1.65,1.65]:
  assert hit(g,(x,0,1.7),(0,s,0))>7.5
  assert hit(g,(x,0,3.21),(0,s,0))<7.5
for z,Z in [(20,17.55),(25,23.4),(35,29.55)]:
 assert abs(hit(g,(0,0,z),(0,0,-1))-(z-Z))<.0001
assert abs(hit(g,(0,0,1),(0,0,1))-12.5)<.0001
with b.data.libraries.load(str(root.parent.parent/'w04/city_tools/GatehouseFinalLanding_Prototype.blend')) as (L,D):D.objects=['Gatehouse_Interior_Physical','Gatehouse_Roof_Physical']
orig,_=tree([(o,1) for o in D.objects])
count=0
for s in [-1,1]:
 for i in range(180 if s<0 else 144):
  a=-math.pi/2+(i+.5)*math.pi/18;z=(i+1)*.1625 if i<144 else 23.4+(i-143)*6.15/36
  p=(6.9+1.96*math.sin(a),s*11.5+1.96*math.cos(a),z+.1)
  dist=hit(orig,p,(0,0,-1))
  assert abs(dist-hit(g,p,(0,0,-1)))<.0001
  count+=abs(dist-.1)<.0001
print('MATCH',count,report)
(root/'audit.json').write_text(json.dumps(dict(triangles=report,gate_bounds=bb.tolist(),stairs_samples_equal=324,stairs_expected=count),indent=2))
