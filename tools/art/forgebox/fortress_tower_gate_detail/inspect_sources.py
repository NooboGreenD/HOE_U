import bpy as b, numpy as np,json,hashlib
from pathlib import Path
root=Path(__file__).parent;src=root.parent.parent/'w04/city_tools';out=root/'00_Reference'
def data(o):
 p=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',p);return p.reshape(-1,3)
def stats(o):
 p=data(o);return dict(bounds=[p.min(0).tolist(),p.max(0).tolist()],pivot=list(o.location),scale=list(o.scale),rotation=list(o.rotation_euler),v=len(p),triangles=len(o.data.loop_triangles))
def signature(p):
 return np.unique(np.round(p.astype(float),4),axis=0)
refs={};gateScale=np.array([3,3500/1880,2500/1200]);vertices={}
for blend,items in [('TowerModules',['Tower_ShellSector30','Tower_DoorSector30','Tower_RadialLanding']),('TowerSafetyRoof',['Tower_ObservationRoof']),('GatehouseFinalLanding',['GatehouseFinalLanding'])]:
 b.ops.wm.open_mainfile(filepath=str(src/(blend+'_Prototype.blend')))
 for k in items:
  o=b.data.objects['SM_HOE_'+k+'_Proto'];vertices[k]=data(o);refs[k]=dict(blend=stats(o))
 if blend=='GatehouseFinalLanding':
  physical=np.vstack([data(b.data.objects[n]) for n in ('Gatehouse_Interior_Physical','Gatehouse_Roof_Physical')])
  print('physical',physical.min(0),physical.max(0),len(physical))
  assert np.max(abs(physical-data(o)*gateScale))<.00001
for k in refs:
 b.ops.wm.read_factory_settings(use_empty=True)
 f=src/'TowerPrototypeFBX'/('SM_HOE_'+k+'_Proto.fbx')
 b.ops.wm.fbx_import(filepath=str(f));o=next(o for o in b.context.scene.objects if o.type=='MESH')
 refs[k].update(fbx=stats(o),sha256=hashlib.sha256(f.read_bytes()).hexdigest())
 print(k,refs[k]['fbx'],flush=True)
 assert np.array_equal(signature(vertices[k]),signature(data(o)))
 assert o.location.length<1e-6 and list(o.scale)==[1,1,1]
refs['GatehouseFinalLanding']['bp_scale']=gateScale.tolist()
(out/'manifest.json').write_text(json.dumps(refs,indent=2))
print('OK')
