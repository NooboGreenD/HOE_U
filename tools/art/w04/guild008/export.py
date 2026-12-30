"""blender -b Guild008.blend -P export.py. 008 floor centres, cm, UE clockwise faces."""
import bpy,gzip,json
from pathlib import Path
D=Path(bpy.data.filepath).parent
for col in bpy.data.collections:col.hide_viewport=False
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
stats=[];houses={n:{} for n in ('Reception','Council','Archive','Title')}
for obj in sorted(bpy.context.scene.objects,key=lambda o:o.name):
 group=obj.users_collection[0].name
 if group.startswith('00') or obj.type!='MESH':continue
 data=houses[group]
 k=obj.data.materials[0].name
 p,n,s,t,uv=data.setdefault(k,[[],[],[],[],[]])
 ob=obj.evaluated_get(dg);me=ob.to_mesh();me.calc_loop_triangles()
 W=ob.matrix_world;N=W.to_3x3().inverted().transposed()
 cache={};pts=[W@v.co for v in me.vertices];start=len(p)
 dims=obj.dimensions.copy()
 for tri in me.loop_triangles:
  face=[]; direction=N@tri.normal; axes=sorted(range(3),key=lambda l:-abs(direction[l]))
  for j in tri.loops:
   i=me.loops[j].vertex_index
   normal=tuple(round(x,5)for x in (N@me.corner_normals[j].vector).normalized())
   key=(i,normal,axes[0])
   if key not in cache:
    cache[key]=len(p);q=pts[i];p.append([round(x*100,4)for x in q]);n.append(normal);s.append(round(.91+.089*(len(stats)%13)/12,3))
    a,b=sorted(sorted(axes[1:]),key=lambda l:-dims[l])
    uv.append([round(q[a]/2.31,9),round(q[b]/(.49 if k in ('Cut','Oak','Beam') else 1.36),9)])
   face.append(cache[key])
  a,b,c=face;t.append([a,c,b])
 stats.append(dict(collection=group,name=obj.name,material=k,vertices=len(p)-start,triangles=len(me.loop_triangles),bounds=[[round(f(q[i]for q in pts),5) for i in range(3)]for f in (min,max)]))
 ob.to_mesh_clear()
import runpy
repair=runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair']
for code,data in houses.items():
 repair(data,True)
 with gzip.open(D/(code+'.json.gz'),'wt',compresslevel=3)as h:json.dump(data,h,separators=(',',':'))
(D/'models.json').write_text(json.dumps(stats,ensure_ascii=False,indent=1),encoding='utf8')
print(len(stats),sum(a['triangles']for a in stats))



