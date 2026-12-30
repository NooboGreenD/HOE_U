import bpy as b
from pathlib import Path
from mathutils import Vector,Matrix
from math import *
root=Path(__file__).parent
b.ops.wm.open_mainfile(filepath=str(root/'Turnout'/'Turnout.blend'))
sc=b.context.scene;obs=b.data.objects
def load(name):
 with b.data.libraries.load(str(root/name/(name+'.blend')),link=False) as (src,dst):
  dst.collections=[n for n in src.collections if n!='99 Studio']
 return dst.collections[0]
line=load('Straight');curve=load('Curve')
def connect(n,coll,port):
 inst=b.data.objects.new(n,None);sc.collection.objects.link(inst);inst.instance_type='COLLECTION';inst.instance_collection=coll
 inst.matrix_world=port@Matrix.Translation((0,0,-.155))
 start=coll.objects.get('Start') or next(o for o in coll.objects if o.name.startswith('Start'))
 stop=next(o for o in coll.objects if o.name.startswith('Finish'))
 end=inst.matrix_world@stop.matrix_basis
 assert (inst.matrix_world@start.matrix_basis.translation-port.translation).length<.00001
 return end
m0=obs['In'].matrix_world.copy();m1=obs['Through'].matrix_world.copy();m2=obs['Diverge'].matrix_world.copy()
connect('Approach 4m',line,m0@Matrix.Translation((-4,0,0)))
connect('Main extension',line,m1)
connect('Curve extension',curve,m2)
b.context.view_layer.update()
def heads(coll,mat):
 return [mat@o.matrix_basis@v.co for o in coll.objects if o.type=='MESH' and o.name.startswith('Rail') for v in o.data.vertices if (o.matrix_basis@v.co).z>.15499]
def interface(points,port):
 return [v for v in points if abs((port.inverted()@v).x)<.0001]
stock=[o for c in ('01 Stocks','03 Closures') for o in b.data.collections[c].objects]
tips=[o.matrix_world@v.co for o in stock for v in o.data.vertices if (o.matrix_basis@v.co).z>.15499]
for key,coll,m in [('Approach 4m',line,m0),('Main extension',line,m1),('Curve extension',curve,m2)]:
 hw=interface(heads(coll,obs[key].matrix_world),m);sw=interface(tips,m)
 print(key,len(hw),len(sw))
 assert len(hw)==len(sw)==4
 diff=max(min((v-w).length for w in sw) for v in hw)
 print('Top mismatch m',diff,flush=True)
 assert diff<.00001
sc.camera.location=(13,2.4,26);sc.camera.data.ortho_scale=36.5
sc.render.resolution_x=1728;sc.render.resolution_y=664
sc.render.filepath='//assembly.png';sc.cycles.samples=4
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(root/'Assembly.blend'))
b.ops.render.render(write_still=True)

