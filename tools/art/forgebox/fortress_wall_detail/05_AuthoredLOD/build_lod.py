import bpy as b,bmesh,sys,math,json,random,hashlib
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import numpy as np
out=Path(__file__).parent
root=out.parent
source=root/'02_Detail'
b.ops.wm.open_mainfile(filepath=str(root/'03_WeatheredLookdev'/'Wall610_Weathered.blend'))
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
manifest={}
mats={k:b.data.materials[k] for k in ('Dress','Crown','Ashlar','Foot','Paving')}
kit=b.data.collections.new('Authored visual LODs');sc.collection.children.link(kit)
fine=True
def run(f):exec((root/f).read_text(encoding='utf-8-sig'),globals())
src=(root/'build.py').read_text(encoding='utf-8-sig')
exec(src[src.index('def start():'):src.index('def module(')],globals())
exec(src[src.index('a=-3.05;d=3.05'):src.index('for suffix,curve')],globals())
original_cut=cut
def cut(l,r,y,Y,z,Z,k,e):
 # Preserve all boundary-touching bricks byte-for-byte, including arrises.
 if abs(l+3.05)<.00001 or abs(r-3.05)<.00001:
  return original_cut(l,r,y,Y,z,Z,k,e)
 # Identical random sequence & texture phase of source brick.
 start=len(vs);off=(random.random(),random.random());shift=random.uniform(0,.004) if k!='Crown' else 0
 if level==1:
  c=e*.83
  poly=[(l+c,z),(r-c,z),(r,z+c),(r,Z-c),(r-c,Z),(l+c,Z),(l,Z-c),(l,z+c)]
 else:
  poly=[(l,z),(r,z),(r,Z),(l,Z)]
 n=len(poly)
 for py in (y+shift,Y-shift):vs.extend((u,py,v) for u,v in poly)
 for j in range(n):
  h=start+j;t=start+(j+1)%n;fs.append([h,t,t+n,h+n])
 fs.extend([list(range(start,start+n)),list(range(start+n,start+2*n))])
 ms.extend([k]*(n+2));shifts.extend([off]*(n+2))
def tris(mesh):mesh.calc_loop_triangles();return len(mesh.loop_triangles)
def bounds(mesh):return [[float(fn(v.co[i] for v in mesh.vertices)) for i in range(3)] for fn in (min,max)]
def seam(mesh,sign):
 mesh.calc_loop_triangles()
 return sorted(tuple(sorted(tuple(round(float(c),6) for c in mesh.vertices[i].co) for i in p.vertices)) for p in mesh.loop_triangles if all(abs(mesh.vertices[i].co.x-sign*3.05)<.00001 for i in p.vertices))
def seam_verts(mesh,sign):
 return sorted(set(tuple(round(float(c),6) for c in v.co) for v in mesh.vertices if abs(v.co.x-sign*3.05)<.00001))
def audit(mesh,name,curve):
 assert mesh.uv_layers and list(m.name for m in mesh.materials)==['Dress','Crown']
 mesh.calc_loop_triangles();uv=mesh.uv_layers[0].data
 bad=0
 for t in mesh.loop_triangles:
  q0,q1,q2=(uv[i].uv for i in t.loops)
  a=q1-q0;c=q2-q0
  bad+=abs(a.x*c.y-a.y*c.x)<1e-12
 assert bad==0,(name,bad)
 assert np.max(np.abs(np.array(bounds(mesh))-np.array([[-3.05,-3.84,0],[3.05,3.84,1.6]])))<.00001
 assert min(abs(v.co.y) for v in mesh.vertices)>3.23999
 if curve:
  xs={round(v.co.x,6) for v in mesh.vertices}
  assert all(any(abs(x-(i/24-.5)*6.1)<.00002 for x in xs) for i in range(25))
  maxedge=max(abs(mesh.vertices[e.vertices[0]].co.x-mesh.vertices[e.vertices[1]].co.x)for e in mesh.edges)
  assert maxedge<6.1/24+.0001,(name,maxedge)
 else:maxedge=None
 tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],[tuple(p.vertices)for p in mesh.polygons])
 for s in (-1,1):
  for j in range(5):
   x=-2.44+j*1.22
   hit=tree.ray_cast((x,s*3.54,2),(0,0,-1))[0];assert abs(hit.z-1.6)<.00001
   slit=tree.ray_cast((x,0,1.22),(0,s,0))[0] is None
   assert slit==(j%2==(1 if 'A_' in name or name.endswith('A') else 0))
   if j<4:
    hit=tree.ray_cast((x+.61,s*3.54,2),(0,0,-1))[0];assert abs(hit.z-.9)<.00001
 return dict(vertices=len(mesh.vertices),triangles=tris(mesh),bounds_m=bounds(mesh),material_slots=[m.name for m in mesh.materials],UV0='nondegenerate',sections=24 if curve else None,max_edge_x_m=maxedge,merlons=10,deck_clear_width_m=6.48)
def geometry_hash(mesh):
 h=hashlib.sha256()
 for a,k,t,d in [(mesh.vertices,'co','f',3),(mesh.loops,'vertex_index','i',1),(mesh.uv_layers[0].data,'uv','f',2)]:
  v=np.empty(len(a)*d,t);a.foreach_get(k,v);h.update(v.tobytes())
 return h.hexdigest()
def export(o,p):
 b.ops.object.select_all(action='DESELECT');o.hide_set(False);o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,mesh_smooth_type='FACE',use_tspace=True,path_mode='STRIP',add_leaf_bones=False)
 o.hide_set(True);o.hide_render=True
(out/'FBX').mkdir(exist_ok=True)
baseline=json.loads((source/'manifest.json').read_text(encoding='utf-8-sig'))
for mode,curve in [('Straight',False),('Curve',True)]:
 for j,variant in enumerate('AB'):
  base='Parapet610_'+mode+variant
  old=b.data.objects[base].data;oldhash=geometry_hash(old)
  entry=manifest[base]=dict(original=audit(old,base,curve),original_fbx_sha256=hashlib.sha256((source/baseline[base]['fbx']).read_bytes()).hexdigest(),origin_local_m=[0,0,0])
  for level in (1,2):
   name=base+'_LOD'+str(level);random.seed(900+j);para(j);emit(name,curve,'walk')
   obj=b.data.objects[name];m=obj.data
   # Face triangulation only (identical original exporter process).
   bm=bmesh.new();bm.from_mesh(m);bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY');bm.to_mesh(m);bm.free();m.update()
   stats=audit(m,name,curve);stats['retain_percent']=round(100*stats['triangles']/entry['original']['triangles'],2)
   # Compare exact boundary profiles against original pre-triangulated source.
   for s in (-1,1):assert seam_verts(old,s)==seam_verts(m,s),(name,s)
   stats['end_boundary_vertices_identical']=True
   obj.name='SM_'+name;m.name=obj.name
   p=out/'FBX'/(obj.name+'.fbx');export(obj,p);stats['fbx']='FBX/'+p.name
   entry[str(level)]=stats;print(base,level,stats['triangles'],stats['retain_percent'],flush=True)
  assert oldhash==geometry_hash(old)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(out/'Wall610_AuthoredLOD.blend'))
print('BUILD PASS',flush=True)
