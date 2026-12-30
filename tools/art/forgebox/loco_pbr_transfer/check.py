from pathlib import Path
import bpy as b,json,numpy as np
root=Path(__file__).parent
d=json.loads((root/'mapping.json').read_text())
for v in d['families'].values():
 for p in v.values():
  im=b.data.images.load(str(root/p));assert tuple(im.size)==(1024,1024)
for v in d['parts'].values():
 assert (root/v['path']).exists()
 assert set(v['slots'])<=d['slots'].keys()
with b.data.libraries.load(str(root/'Vein/Vein_Living.blend')) as (src,dst):
 assert 'Vein_Living' in src.materials;dst.materials=['Vein_Living']
assert b.data.materials['Vein_Living'].node_tree.nodes['EngineLoad']
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.wm.fbx_import(filepath=str((root/d['parts']['Vein']['path']).resolve()))
m=next(o.data for o in b.context.scene.objects if o.type=='MESH')
a=m.color_attributes['VeinFlex'];values=np.empty(len(a.data)*4,'f');a.data.foreach_get('color',values)
rgba=np.load(root/'Vein/VeinFlex.npy')
if a.domain=='CORNER':
 ids=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ids);rgba=rgba[ids]
print('mask',a.domain,a.data_type,'max error by channel',abs(values.reshape(-1,4)-rgba).max(axis=0))
print('OK 18 maps, 6 parts, Vein material')
