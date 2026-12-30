from pathlib import Path
import bpy as b,bmesh,json
from mathutils import Vector
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'IndustrialBridge_02.blend'))
out=root/'FBX';out.mkdir(exist_ok=True)
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
from mathutils.bvhtree import BVHTree
from itertools import combinations
objs=[]
for o in sc.collection.objects:
 t=o.evaluated_get(dg);m=t.data
 v=[t.matrix_world@p.co for p in m.vertices]
 f=[tuple(q.vertices) for q in m.loop_triangles]
 ext=[(min(q[i]for q in v),max(q[i]for q in v))for i in range(3)]
 objs.append((o.name,ext,v,f,BVHTree.FromPolygons(v,f,all_triangles=True)))
def split(p,q):
 n=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
 d=[(v-p[0]).dot(n) for v in q]
 return min(d)<-.00002 and max(d)>.00002
# Strict intersection of open triangle interiors along the shared line of planes.
def penetrates(p,q):
 n=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
 m=(q[1]-q[0]).cross(q[2]-q[0]).normalized()
 axis=n.cross(m).normalized()
 def chord(t,r,N):
  d=[(v-r[0]).dot(N) for v in t];a=[]
  for i in range(3):
   j=(i+1)%3
   if d[i]*d[j]<0:a.append((t[i].lerp(t[j],d[i]/(d[i]-d[j]))-p[0]).dot(axis))
   elif d[i]==0:a.append((t[i]-p[0]).dot(axis))
  return min(a),max(a)
 a,d=chord(p,q,m);c,e=chord(q,p,n)
 return min(d,e)-max(a,c)>.00002
problems=[]
for (n,bb,v,f,tree1),(n2,bb2,v2,f2,tree2) in combinations(objs,2):
 if any(min(u[1],w[1])-max(u[0],w[0])<.00002 for u,w in zip(bb,bb2)):continue
 for a,d in tree1.overlap(tree2):
  p=[v[k]for k in f[a]];q=[v2[k]for k in f2[d]]
  if split(p,q) and split(q,p) and penetrates(p,q):
   problems.append((n,n2));print('Crossing',n,n2,p,q);break
print('Module penetrations',problems);assert not problems
manifest=json.loads((root/'manifest.json').read_text())
b.ops.object.select_all(action='DESELECT')
for name,entry in manifest.items():
 src=b.data.objects[name]
 m=b.data.meshes.new_from_object(src.evaluated_get(dg),depsgraph=dg)
 bm=bmesh.new();bm.from_mesh(m)
 bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
 bm.to_mesh(m);bm.free();m.update()
 src.name='Preview_'+name;m.name='SM_'+name
 o=b.data.objects.new('SM_'+name,m);sc.collection.objects.link(o)
 b.context.view_layer.objects.active=o;o.select_set(True);b.context.view_layer.update()
 dest=out/(o.name+'.fbx')
 b.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,mesh_smooth_type='FACE',use_tspace=True,path_mode='STRIP',add_leaf_bones=False)
 lo=[min(v.co[i] for v in m.vertices) for i in range(3)]
 hi=[max(v.co[i] for v in m.vertices) for i in range(3)]
 entry.setdefault('size_m_before_bevel',entry['size_m'])
 entry['size_m']=[round(h-l,6) for l,h in zip(lo,hi)]
 entry['bounds_local_m']=[[round(v,6) for v in values] for values in (lo,hi)]
 entry.update(fbx='FBX/'+dest.name,triangles=len(m.polygons),origin_local_m=[0,0,0],units='m',ue_size_cm=[round(q*100,4) for q in entry['size_m']])
 b.data.objects.remove(o,do_unlink=True)
 print(name,len(m.polygons),dest.stat().st_size,flush=True)
(root/'manifest.json').write_text(json.dumps(manifest,indent=2))
for name,e in manifest.items():
 b.ops.wm.read_factory_settings(use_empty=True)
 path=str(root/e['fbx'])
 if hasattr(b.ops.wm,'fbx_import') and 'fbx_import' in dir(b.ops.wm):b.ops.wm.fbx_import(filepath=path)
 else:b.ops.import_scene.fbx(filepath=path)
 objects=[o for o in b.context.scene.objects if o.type=='MESH']
 assert len(objects)==1
 o=objects[0];b.context.view_layer.update()
 print('Roundtrip',name,o.dimensions[:],o.location[:],[m.name for m in o.data.materials],flush=True)
 assert max(abs(o.dimensions[i]-e['size_m'][i])for i in range(3))<.0002,name
 assert o.location.length<.00001 and o.data.uv_layers
 assert set(m.name for m in o.data.materials)==set(e['materials']),name
 assert len(o.data.polygons)==e['triangles']
print('OK')




