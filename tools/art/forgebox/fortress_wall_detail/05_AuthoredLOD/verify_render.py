import bpy as b,json,math
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import numpy as np
root=Path(__file__).parent
manifest={k:v for k,v in json.loads((root/'manifest.json').read_text()).items() if 'original' in v}
ref=root.parent/'02_Detail'/'FBX'
def load(path):
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.wm.fbx_import(filepath=str(path))
 objects=[o for o in b.context.scene.objects if o.type=='MESH'];assert len(objects)==1
 o=objects[0]
 assert o.location.length<.00001
 assert np.max(np.abs(np.array(o.matrix_world)-np.eye(4)))<.00001,(path,o.matrix_world)
 return o.data
def seam(mesh,s):
 return sorted(set(tuple(round(float(c),6) for c in v.co) for v in mesh.vertices if abs(v.co.x-s*3.05)<.00001))
for n,e in manifest.items():
 m=load(ref/('SM_'+n+'.fbx'));seams=[seam(m,s) for s in (-1,1)]
 for lev in ('1','2'):
  ent=e[lev];m=load(root/ent['fbx'])
  lohi=[[float(fn(v.co[i] for v in m.vertices)) for i in range(3)] for fn in (min,max)]
  delta=float(np.max(np.abs(np.array(lohi)-np.array(e['original']['bounds_m']))))
  assert delta<.00001,(n,lev,delta)
  assert [x.name for x in m.materials]==ent['material_slots']
  m.calc_loop_triangles();assert len(m.loop_triangles)==ent['triangles']
  uv=m.uv_layers[0].data
  for t in m.loop_triangles:
   a,c,d=(uv[i].uv for i in t.loops);q=c-a;r=d-a
   assert abs(q.x*r.y-q.y*r.x)>1e-12
  for s,se in zip((-1,1),seams):assert seam(m,s)==se,(n,lev,s)
  if 'Curve' in n:
   xs={round(v.co.x,6) for v in m.vertices}
   assert all(any(abs(x-(i/24-.5)*6.1)<.00002 for x in xs)for i in range(25))
   assert max(abs(m.vertices[edge.vertices[0]].co.x-m.vertices[edge.vertices[1]].co.x)for edge in m.edges)<6.1/24+.0001
  ent.update(roundtrip='PASS',roundtrip_bounds_m=lohi,roundtrip_bound_max_error_m=delta,roundtrip_origin_m=[0,0,0],roundtrip_end_plane_vertices_identical=True)
  print(n,lev,'PASS',delta,flush=True)
(out:=root/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('ROUNDTRIP PASS',flush=True)
b.ops.wm.open_mainfile(filepath=str(root/'Wall610_AuthoredLOD.blend'));sc=b.context.scene
for o in b.data.objects:
 if o.type=='MESH':o.hide_render=True
sc.cycles.samples=6
camera=b.data.objects['frieze'];sc.camera=camera;camera.data.type='ORTHO'
sc.render.resolution_x=1024;sc.render.resolution_y=896
for kind in ['Straight','Curve']:
 display=[]
 for i,lev in enumerate(('', '_LOD1','_LOD2')):
  for j,variant in enumerate('AB'):
   for s in [-1,1]:
    name='Parapet610_'+kind+variant
    src=b.data.objects[('SM_' if lev else '')+name+lev]
    # Show one side only, two adjacent sections so seam remains visibly testable.
    import bmesh
    clone=src.data.copy();bm=bmesh.new();bm.from_mesh(clone)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y<0],context='VERTS')
    bm.to_mesh(clone);bm.free()
    if s==1:continue
    for v in clone.vertices:
     x,y,z=v.co;x+=6.1*j;y-=3.54
     if kind=='Curve':
      R=31.07;a=x/R;x,y=(R-y)*math.sin(a),R-(R-y)*math.cos(a)
     v.co=(x,y+i*3.25,z)
    o=b.data.objects.new('Compare_'+str(i)+variant,clone);sc.collection.objects.link(o);o.hide_render=False;display.append(o)
 camera.location=(6,-17,19);target=V((3.05,3.8,.4));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=15.0
 # Add labels as geometry, aligned along top of rows, not texture.
 for i,lab in enumerate(('LOD0  |  Original','LOD1  |  Simplified arrises','LOD2  |  Distant silhouette')):
  f=b.data.curves.new('Label','FONT');f.body=lab;f.size=.29;f.align_x='LEFT'
  o=b.data.objects.new('CompareLabel',f);sc.collection.objects.link(o);o.location=(-3.0,i*3.25+.8,.02);o.rotation_euler=(0,0,0);display.append(o)
 sc.render.filepath=str(root/(kind+'_comparison.png'));b.ops.render.render(write_still=True)
 for o in display:b.data.objects.remove(o,do_unlink=True)

