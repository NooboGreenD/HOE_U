from pathlib import Path
import hashlib,collections
root=Path(__file__).parent
audit=(root/'audit.py').read_text(encoding='utf-8-sig')
exec(audit.split('ts={}')[0])
out=root/'03_Compat';out.mkdir(exist_ok=True)
dest=out/'GatehouseFinalLanding_Detailed_Compat.fbx'
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
files=list(root.glob('0[12]_* /FBX/*.fbx'.replace(' ','')))
snapshot={str(p.relative_to(root)):sha(p) for p in files}
assert len(snapshot)==15
ref=refs['GatehouseFinalLanding'];s=np.array([3,3500/1880,2500/1200])
assert np.allclose(s,ref['bp_scale']) and ref['fbx']['pivot']==[0]*3 and ref['fbx']['scale']==[1]*3
assert sha(root.parent.parent/'w04/city_tools/TowerPrototypeFBX/SM_HOE_GatehouseFinalLanding_Proto.fbx')==ref['sha256']
folder=root/'02_Gate'
objects=[]
for e in json.loads((folder/'manifest.json').read_text()).values():
 b.ops.object.select_all(action='DESELECT')
 b.ops.wm.fbx_import(filepath=str(folder/e['fbx']))
 o=b.context.selected_objects[0]
 assert o.location.length<1e-6 and np.allclose(o.scale,[1]*3) and np.allclose(e['scale_xyz'],s)
 for slot in o.material_slots:slot.material=b.data.materials[slot.material.name.split('.')[0]]
 objects.append(o)
assert len(objects)==11
def signature(obs):
 c=collections.Counter()
 for o in obs:
  m=o.data;uv=m.uv_layers.active.data
  coords=[tuple(round(float(x),4) for x in v.co) for v in m.vertices]
  for p in m.polygons:
   c[m.materials[p.material_index].name,tuple(sorted((coords[m.loops[i].vertex_index],tuple(round(float(x),4) for x in uv[i].uv)) for i in p.loop_indices))]+=1
 return c
before=signature(objects)
for o in objects:o.select_set(True)
b.context.view_layer.objects.active=objects[0]
b.ops.object.join()
o=objects[0];o.name=o.data.name=dest.stem
# The source parts already carry inverse BP scale. Preserve coordinates verbatim.
if not dest.exists():exec(next(line.strip() for line in (root/'export.py').read_text(encoding='utf-8-sig').splitlines() if 'b.ops.export_scene.fbx(' in line))
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.wm.fbx_import(filepath=str(dest))
o,=[x for x in b.context.scene.objects if x.type=='MESH']
assert o.location.length<1e-6 and np.allclose(o.scale,[1]*3)
assert signature([o])==before
g,bb=tree([(o,s)])
local=bb/s
assert np.max(abs(local-ref['fbx']['bounds']))<.00001
assert np.max(abs(bb-[[-13.29,-18.745,-18],[13.335,18.745,31.15]]))<.00001
exec(audit[audit.index('for y in [-4.45'):audit.index("print('MATCH'")])
assert count==324 and all(sha(root/p)==h for p,h in snapshot.items())
result=dict(file=dest.name,sha256=sha(dest),pivot_m=list(o.location),scale=list(o.scale),apply_bp_scale_once=ref['bp_scale'],bounds_m=local.tolist(),physical_bounds_m=bb.tolist(),slots=[m.name for m in o.data.materials],triangles=len(o.data.polygons),source_files=snapshot,prototype_sha256=ref['sha256'],stairs_matched=count,passage_rays=True,triangle_uv_material_match_decimals=4)
(out/'manifest.json').write_text(json.dumps(result,indent=2))
print('PASS',result['sha256'],result['slots'],count,flush=True)

