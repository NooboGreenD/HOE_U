import bpy as b,json,math,numpy as np
from pathlib import Path
root=Path(__file__).parent
folders=[root/'StandardCouplingLink',root/'StandardKeeperHut']+sorted(p for p in (root/'StandardBufferRig').iterdir()if p.is_dir())
report={}
for folder in folders:
 m=json.loads((folder/'manifest.json').read_text())
 b.ops.wm.read_factory_settings(use_empty=True)
 for p in m['parts']:
  b.ops.wm.fbx_import(filepath=str(folder/'FBX'/(p['name']+'.fbx')))
  o=next(o for o in b.context.selected_objects if o.type=='MESH')
  assert np.max(np.abs(np.array(o.matrix_world)-np.eye(4)))<1e-5
  lohi=np.array([[fn(v.co[i]for v in o.data.vertices)for i in range(3)]for fn in(min,max)])
  err=float(np.max(np.abs(lohi-(np.array(p['bounds_world_m'])-np.array(p['pivot_m'])))))
  assert err<.00002,(p['name'],err)
  assert len(o.data.polygons)==p['polygons']
  assert o.data.uv_layers and set(x.name.split('.')[0]for x in o.data.materials)==set(p['material_slots'])
  report[p['name']]=dict(roundtrip='PASS',bounds_error_m=err,axis_identity=True,UV0=True)
  b.ops.object.select_all(action='DESELECT')
 print(folder.name,'PASS',len(m['parts']),flush=True)
(root/'StandardBufferRig'/'verification_all.json').write_text(json.dumps(report,indent=2))
print('ALL COMPONENTS ROUNDTRIP PASS',len(report),max(v['bounds_error_m']for v in report.values()),flush=True)
