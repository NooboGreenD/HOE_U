import bpy,json,gzip,runpy
from pathlib import Path
D=Path(__file__).parent
o=bpy.data.objects['SM_W04_G01_Copper']
m=o.data;m.calc_loop_triangles()
data={}
for tri in m.loop_triangles:
 k={'Iron':'Pewter','Brass':'Copper'}.get(m.materials[tri.material_index].name,'Copper')
 p,n,s,t,uv=data.setdefault(k,[[],[],[],[],[]]);a=len(p)
 for i in tri.loops:
    x,y,z=m.vertices[m.loops[i].vertex_index].co
    p.append([100*(x-10.84),100*(5.262-y),100*(.48+z+.137*min(8,max(0,z-1)))])
    X,Y,Z=m.corner_normals[i].vector;n.append([X,-Y,Z]);s.append(.93)
    uv.append(list(m.uv_layers.active.data[i].uv))
 t.append([a,a+1,a+2])
runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair'](data,True)
with gzip.open(D/'Trim.json.gz','wt')as h:json.dump(data,h)
print([(min(c),max(c))for c in zip(*[p for r in data.values()for p in r[0]])])
