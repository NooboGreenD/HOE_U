import bpy,bmesh,math,sys,os
from mathutils import Vector
root=sys.argv[sys.argv.index("--")+1]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def box(x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 return v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def beam(a,b,w=.1):
 a=Vector(a);b=Vector(b);d=(b-a).normalized();s=d.cross(Vector((0,0,1)))
 if s.length<.001:s=Vector((1,0,0))
 s.normalize();s*=w/2;u=d.cross(s).normalized()*w/2
 v=[tuple(p+q) for p in (a,b) for q in (-s-u,s-u,s+u,-s+u)]
 return v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def create(name,parts):
 v=[];f=[]
 for a,b in parts:
  off=len(v);v+=a;f.extend([tuple(off+j for j in p) for p in b])
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
 bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free()
 mat=bpy.data.materials.new(name+"_Iron");mat.diffuse_color=(.08,.085,.09,1);m.materials.append(mat)
 uv=m.uv_layers.new(name="UVMap")
 for p in m.polygons:
  for i in p.loop_indices:
   q=m.vertices[m.loops[i].vertex_index].co;uv.data[i].uv=(q.x,q.z)
 ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob)
 bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.fbx(filepath=os.path.join(root,"TowerPrototypeFBX",name+".fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1,mesh_smooth_type="FACE",add_leaf_bones=False)
 return ob
r=4.46;a=math.radians(4)
x,y=r*math.cos(a),r*math.sin(a)
# rail segment is sloped, with a slightly overlapping thick cap to accommodate varying risers
curved=[box(r-.045,r+.045,-.045,.045,0,1.10),beam((r,-.025,1.07),(x,y+.025,1.22),.15),beam((r,-.02,.52),(x,y+.02,.67),.09)]
create("SM_HOE_Tower_CurvedRail4deg_Proto",curved)
straight=[]
for y in (-1.055,1.055):
 straight += [box(-.045,.045,y-.045,y+.045,0,1.10),beam((-.025,y,1.07),(.345,y,1.22),.15),beam((-.02,y,.52),(.34,y,.67),.09)]
create("SM_HOE_Tower_StraightRail_Proto",straight)
middle=[]
for y in (-1.055,1.055):
 middle += [box(x-.045,x+.045,y-.045,y+.045,0,1.10) for x in (-3.35,-2.25,-1.15,0,1.15,2.25,3.35)]
 middle += [beam((-3.39,y,1.07),(3.39,y,1.07),.13),beam((-3.39,y,.52),(3.39,y,.52),.08)]
create("SM_HOE_Tower_MiddleRail_Proto",middle)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"TowerRails_Prototype.blend"))
print("HOE RAIL MODULES READY")
