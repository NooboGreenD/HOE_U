from pathlib import Path
import math,bpy as b,bmesh,sys,json,random
from math import sin,cos,pi,radians,atan2,hypot
from mathutils import Vector
exec((Path(__file__).parent/'study.py').read_text(encoding='utf-8-sig').split('if __name__')[0])
gate=sys.argv[-1]=='gate';out=root/('02_Gate' if gate else '01_Tower')
kit=b.data.collections.new('Modules');sc.collection.children.link(kit)
manifest={}
look=root.parent/'fortress_wall_detail/03_WeatheredLookdev'
keys=['Ashlar','Dress','Crown','Metal','Paving','Foot']
with b.data.libraries.load(str(look/'Wall610_Weathered.blend')) as (srcLib,dst):dst.materials=keys.copy()
mats={k:b.data.materials[k] for k in keys}
def start():
 global vs,fs,ms
 vs=[];fs=[];ms=[]
def push(v,f,k):
 n=len(vs);vs.extend(v);fs.extend([tuple(i+n for i in p) for p in f]);ms.extend([k]*len(f))
def arc(ri,ro,a,A,z,Z,n,k='Ashlar',cap=False):
 v=[];f=[]
 for j in range(n+1):
  u=radians(a+(A-a)*j/n)
  for r,h in [(ri,z),(ro,z),(ro,Z),(ri,Z)]:v.append((r*cos(u),r*sin(u),h))
 for j in range(n):
  for t in range(4):
   p=j*4+t;q=j*4+(t+1)%4;f.append([p,q,q+4,p+4])
 f.extend([[0,1,2,3],list(range(4*n,4*n+4))]);push(v,f,k)
def finish(name,rule,origin,scale=(1,1,1),bevel=0,mode='all'):
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 slots=list(dict.fromkeys(ms))
 for k in slots:me.materials.append(mats[k])
 for f,k in zip(me.polygons,ms):f.material_index=slots.index(k)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if bevel:
  def choose(e):
   if not e.is_manifold or e.calc_face_angle(0)<.61:return False
   ps=[v.co for v in e.verts]
   if mode=='crown':return min(p.z for p in ps)>1.59
   if mode=='door':return min(hypot(p.x,p.y) for p in ps)>9.399 and not any(abs(atan2(p.y,p.x))>radians(14.99) or p.z<.001 or p.z>3.199 for p in ps)
   if mode=='gate':return min(p.z for p in ps)>31.14
   if mode=='trim':return abs(ps[0].x)>13.26 and abs(ps[1].x)>13.26
   return True
  edges=[e for e in bm.edges if choose(e)]
  if edges:bmesh.ops.bevel(bm,geom=edges,offset=bevel,segments=2,affect='EDGES',clamp_overlap=True)
 bm.to_mesh(me);bm.free();me.update()
 uv=me.uv_layers.active or me.uv_layers.new(name='UV0');uv.name='UV0'
 for p in me.polygons:
  mat=slots[p.material_index];d=max(range(3),key=lambda j:abs(p.normal[j]))
  radial=not gate and abs(p.normal.z)<.5 and abs(p.normal.dot(Vector((p.center.x,p.center.y,0)).normalized()))>.75
  angle=atan2(p.center.y,p.center.x)
  for i in p.loop_indices:
   x,y,z=me.vertices[me.loops[i].vertex_index].co
   a,h=((x,y) if d==2 else (x,z) if d==1 else (y,z))
   if mat in ['Ashlar','Foot'] and radial:
    theta=angle+math.remainder(atan2(y,x)-angle,2*pi);st=(theta*6/pi+.5,z/3.2)
   elif mat in ['Ashlar','Foot']:st=(a/6.1,h/(4 if gate else 3.2))
   elif mat=='Paving':st=(a/6.1,h/6.48)
   else:st=(a/1.53,h/1.53)
   uv.data[i].uv=st
 for v in me.vertices:v.co=tuple(v.co[i]/scale[i] for i in range(3))
 me.update();o=b.data.objects.new(name,me);kit.objects.link(o);o.hide_set(True);o.hide_render=True
 bounds=[[round(func(v.co[i]*scale[i] for v in me.vertices),6) for i in range(3)] for func in (min,max)]
 manifest[name]=dict(materials=slots,anchor=rule,prototype=origin,scale_xyz=scale,physical_bounds_m=bounds,size_m=[(bounds[1][i]-bounds[0][i])/scale[i] for i in range(3)],instances=[])
 return me
def place(name,z=0,angle=0):
 o=obj('View_'+name,b.data.objects[name].data,(0,0,z));o.scale=manifest[name]['scale_xyz'];o.rotation_euler.z=radians(angle)
 manifest[name]['instances'].append([0,0,z,angle]);return o
def fromSource(key):
 o=source(key);m=o.data;v=[tuple(t.co) for t in m.vertices];f=[tuple(t.vertices) for t in m.polygons]
 b.data.objects.remove(o,do_unlink=True);return v,f
def groups(v,f):
 links=list(range(len(v)))
 def find(i):
  while links[i]!=i:i=links[i]
  return i
 for face in f:
  for i in face[1:]:links[find(i)]=find(face[0])
 chunks={}
 for face in f:chunks.setdefault(find(face[0]),[]).append(face)
 for faces in chunks.values():
  ids=sorted(set(i for p in faces for i in p));local={j:i for i,j in enumerate(ids)}
  yield [v[i] for i in ids],[tuple(local[i] for i in p) for p in faces]
def assemble():
 lights();sc.cycles.samples=4
 bpy=b
 if not gate:exec((root/'tower.py').read_text(encoding='utf-8-sig'),globals())
 else:exec((root/'gate.py').read_text(encoding='utf-8-sig'),globals())
 cams=[camera(*line) for line in views];sc.camera=cams[0]
 for a in b.context.screen.areas:
  if a.type=='VIEW_3D':
   r=a.spaces.active.region_3d;r.view_location=(0,0,14);r.view_distance=40;r.view_rotation=cams[0].rotation_euler.to_quaternion();a.spaces.active.shading.color_type='MATERIAL'
 sc.render.filepath='//three.png';sc.render.resolution_x=960;sc.render.resolution_y=900
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
 b.ops.wm.save_as_mainfile(filepath=str(out/'Detail.blend'),compress=True)
 for cam in cams:
  if gate:
   for o in sc.collection.objects:
    if o.type=='MESH' and o.name.startswith('View_'):o.hide_render=cam.name=='interior' and any(v in o.name for v in ('Facade','Roof','Portal','Quoins','Frieze'))
  render(cam,984,860 if cam.name=='three' else 736)
assemble()


