from pathlib import Path
import bpy as b,json,collections,numpy as np
root=Path(__file__).parent
src=root.parent/'vein_locomotive/07/VeinLocomotive_07_rigid.blend'
old=json.loads((root.parent/'rigid_preview_export/manifest.json').read_text())
b.ops.wm.open_mainfile(filepath=str(src));s=b.context.scene;s.frame_set(1)
objs=[o for o in s.objects if o.type=='MESH' and not any(c.name.startswith(('98 ','99 ')) for c in o.users_collection)]
print('Source UV',collections.Counter(tuple(o.data.uv_layers.keys()) for o in objs))
print('Slots',sorted({m.name for o in objs for m in o.data.materials if m}))
print('Cameras',[(o.name,tuple(round(x,2) for x in o.location)) for o in s.objects if o.type=='CAMERA'],s.camera.name if s.camera else None)
print('Mask',[(a.name,a.domain,a.data_type) for a in b.data.objects['Vein_WPO'].data.color_attributes])
def load(path):
 b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(path))
 return next(o for o in b.context.scene.objects if o.type=='MESH')
def inspect(o):
 m=o.data
 out=dict(verts=len(m.vertices),origin=list(o.location),scale=list(o.scale),uv=list(m.uv_layers.keys()),colors=list(m.color_attributes.keys()),slots=[a.name if a else '' for a in m.materials])
 if m.uv_layers:
  uv=np.empty(len(m.loops)*2,'f');m.uv_layers[0].data.foreach_get('uv',uv)
  t=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('loops',t)
  a,c,d=uv.reshape(-1,2)[t.reshape(-1,3)].transpose(1,0,2);c-=a;d-=a
  out['collapsed']=int((abs(c[:,0]*d[:,1]-c[:,1]*d[:,0])<1e-12).sum());out['tris']=len(t)//3
 return out
results={}
for key,E in old.items():
 o=load(E['file']);results[key]=inspect(o);print(key,results[key],flush=True)
(root/'uv_audit.json').write_text(json.dumps(results,indent=2))
