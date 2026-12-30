import bpy as b,json,math,numpy as np
from pathlib import Path
root=Path(__file__).parent;m=json.loads((root/'manifest.json').read_text());result={}
for key,p in m.items():
 b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(root/p['file']))
 o=next(o for o in b.context.selected_objects if o.type=='MESH')
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 lohi=np.array([[fn(v[i]for v in vs)for i in range(3)]for fn in(min,max)])
 e=float(np.max(np.abs(lohi-np.array(p['bounds_source_m']))));assert e<.00002
 assert o.location.length<1e-5 and o.data.uv_layers and set(x.name for x in o.data.materials)==set(p['material_slots'])
 idx=next(i for i,x in enumerate(o.data.materials)if x.name=='Lamp')
 lamp=[vs[i] for f in o.data.polygons if f.material_index==idx for i in f.vertices]
 lb=np.array([[fn(v[i]for v in lamp)for i in range(3)]for fn in(min,max)])
 ep=np.array(p['emitter_source_m']);assert np.all(ep>=lb[0]-1e-5)and np.all(ep<=lb[1]+1e-5)
 bottom=[v for v in vs if v.z<=.07001];base=np.array([[fn(v[i]for v in bottom)for i in (0,1)]for fn in(min,max)])
 assert np.max(base[1]-base[0])<=p['base_footprint_max_m']+.00001
 result[key]=dict(roundtrip='PASS',bounds_error_m=e,height_m=float(lohi[1,2]),ground_min_z=float(lohi[0,2]),base_measured_m=(base[1]-base[0]).tolist(),emitter_in_lamp_slot=True,material_slots=p['material_slots'])
 print(key,result[key],flush=True)
(root/'verification.json').write_text(json.dumps(result,indent=2))
