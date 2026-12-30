import bpy as b,hashlib,struct
from pathlib import Path
src=Path(b.data.filepath)
def snapshot():
 d={}
 for o in b.context.scene.objects:
  if o.type not in ('MESH','LIGHT','CAMERA','EMPTY') or o.name=='reservoir' or o.name=='Vein_WPO':continue
  if o.name.split('.')[0] in ('Heart','Pulse','Fork','Spark','Filament') and o.name in b.data.collections['Vein core'].objects:continue
  sig=hashlib.sha256()
  for row in o.matrix_world:sig.update(struct.pack('4f',*row))
  if o.type=='MESH':
   for v in o.data.vertices:sig.update(struct.pack('3f',*v.co))
   for f in o.data.polygons:sig.update(bytes(str(f.vertices[:]),'ascii'))
  if o.type=='LIGHT':sig.update(struct.pack('5f',o.data.energy,o.data.size,*o.data.color))
  d[o.name]=sig.digest()
 return d
v=b.data.objects['Vein_WPO']
print('Radius and vertex count',max(x.co.xy.length for x in v.data.vertices),len(v.data.vertices))
for i in range(3):
 vals=[c.color[i] for c in v.data.color_attributes['VeinFlex'].data]
 print(i,min(vals),max(vals))
new=snapshot()
b.ops.wm.open_mainfile(filepath=str(src.parent.parent/'06'/src.name.replace('_07','_06')))
old=snapshot()
print('Unchanged objects',len(old),'differences',[k for k in set(new)|set(old) if new.get(k)!=old.get(k)][:10])
assert old==new

