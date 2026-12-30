import bpy,bmesh,math,os,sys
from mathutils import Vector
root=sys.argv[sys.argv.index("--")+1]
scene=bpy.data.scenes.new("HOE Road Stair Modules")
bpy.context.window.scene=scene
def extrude(poly,y0,y1):
 n=len(poly);v=[(x,y0,z) for x,z in poly]+[(x,y1,z) for x,z in poly]
 f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return v,f
def beam(a,b,w=.09):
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
 bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
 uv=m.uv_layers.new(name="UVMap")
 for p in m.polygons:
  for i in p.loop_indices:
   q=m.vertices[m.loops[i].vertex_index].co;uv.data[i].uv=(q.x,q.z if abs(p.normal.z)<.5 else q.y)
 ob=bpy.data.objects.new(name,m);scene.collection.objects.link(ob)
 mat=bpy.data.materials.new(name+"_Material");m.materials.append(mat)
 for selected in bpy.context.selected_objects:selected.select_set(False)
 ob.select_set(True);bpy.context.view_layer.objects.active=ob
 bpy.ops.export_scene.fbx(filepath=os.path.join(root,"TowerPrototypeFBX",name+".fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1,mesh_smooth_type="FACE",add_leaf_bones=False)
 return ob
L=4;H=4
for N in range(5,12,2):
 p=[(0,-6),(L,-6),(L,H)]
 for i in reversed(range(N)):
  x=L*i/N;z=H*i/(N-1)
  p.append((x,z))
  if i>0:p.append((x,H*(i-1)/(N-1)))
 create(f"SM_HOE_RoadStairMonolithN{N:02d}_Proto",[extrude(p,-2,2)])
 # Match handrail height to representative actual rise of this stair profile.
 nominal_rise=(N-1)*.15
 height=1.10*H/nominal_rise
 r=[]
 for i in range(5):
  x=L*i/4;z=H*i/4
  r.append(beam((x,0,z-.12),(x,0,z+height),.11))
 for zz in (height*.48,height):r.append(beam((0,0,zz),(L,0,H+zz),.11))
 create(f"SM_HOE_RoadStairRailN{N:02d}_Proto",r)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"RoadStairFixedAngleProfiles_Prototype.blend"))
print("HOE ROAD ADAPTIVE PROFILES READY",len(range(5,12,2)))