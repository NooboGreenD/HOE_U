import bpy as b,math
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'RopeBridge_02.blend'))
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
planks=[];clear=10
for obj in sc.collection.objects:
 o=obj.evaluated_get(dg);vs=[o.matrix_world@v.co for v in o.data.vertices]
 if o.name.startswith('Demo_Plank'):
  planks.append((o.location.copy(),vs))
  assert abs(min(p.y for p in vs)+.9)<1e-5 and abs(max(p.y for p in vs)-.9)<1e-5
 elif o.name.startswith(('Demo_Post','Demo_Lashing','Demo_Anchor')):
  clear=min(clear,min(abs(p.y) for p in vs if p.z>o.location.z or not o.name.startswith('Demo_Anchor')))
planks.sort(key=lambda t:t[0].x)
assert len(planks)==45 and clear>.89999
gaps=[]
for (x,a),(y,c) in zip(planks,planks[1:]):
 t=(y-x).normalized();gaps.append(min(t.dot(p) for p in c)-max(t.dot(p) for p in a))
print('Clear width above deck',clear*2,'board joints',len(gaps),'gap range mm',min(gaps)*1000,max(gaps)*1000)
assert min(gaps)>0 and max(gaps)<.015
print('OK')
