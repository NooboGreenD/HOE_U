import bpy,bmesh,math,sys,os
from mathutils import Vector
root=sys.argv[sys.argv.index("--")+1]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def box(x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 return v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def sector(ri,ro,a0,a1,z0,z1,n=10):
 v=[];f=[]
 for j in range(n+1):
  a=math.radians(a0+(a1-a0)*j/n)
  v.extend([(ri*math.cos(a),ri*math.sin(a),z0),(ro*math.cos(a),ro*math.sin(a),z0),(ro*math.cos(a),ro*math.sin(a),z1),(ri*math.cos(a),ri*math.sin(a),z1)])
 for j in range(n):
  k=4*j;l=k+4
  f.extend([(k,l,l+1,k+1),(k+1,l+1,l+2,k+2),(k+2,l+2,l+3,k+3),(k+3,l+3,l,k)])
 f.extend([(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)])
 return v,f
def beam(a,b,w=.1):
 a=Vector(a);b=Vector(b);d=(b-a).normalized();s=d.cross(Vector((0,0,1)))
 if s.length<.001:s=Vector((1,0,0))
 s.normalize();s*=w/2;u=d.cross(s).normalized()*w/2
 v=[tuple(p+q) for p in (a,b) for q in (-s-u,s-u,s+u,-s+u)]
 return v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def create(name,parts,metal=False):
 v=[];f=[]
 for a,b in parts:
  off=len(v);v+=a;f.extend([tuple(off+j for j in p) for p in b])
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
 bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free()
 mat=bpy.data.materials.new(name+("_Iron" if metal else "_Stone"));mat.diffuse_color=(.08,.085,.09,1) if metal else (.38,.37,.33,1);m.materials.append(mat)
 uv=m.uv_layers.new(name="UVMap")
 for p in m.polygons:
  for i in p.loop_indices:
   q=m.vertices[m.loops[i].vertex_index].co;uv.data[i].uv=(q.x,q.z if abs(p.normal.z)<.5 else q.y)
 ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob)
 bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.fbx(filepath=os.path.join(root,"TowerPrototypeFBX",name+".fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1,mesh_smooth_type="FACE",add_leaf_bones=False)
 return ob
# One side of the upper radial landing is open toward the first roof tread.
# FBX mirrors Y: Blender +Y becomes Unreal -Y (away from the ascent).
small=[]
y=1.05
small.extend([beam((x,y,0),(x,y,1.08),.09) for x in (4.38,5.4,6.38)])
small.extend([beam((4.35,y,z),(6.4,y,z),.12) for z in (.52,1.08)])
create("SM_HOE_Tower_LandingGuardRoofEntry_Proto",small,True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"TowerRoofEntryGuard_Prototype.blend"))
print("HOE ROOF ENTRY GUARD READY")