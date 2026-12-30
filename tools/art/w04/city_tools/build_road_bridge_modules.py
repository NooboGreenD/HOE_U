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
def box(x0,x1,y0,y1,z0,z1):
 return extrude([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],y0,y1)
L=10; W=4
# Stone single arch, open under the whole clear span, flat deck at z=0.
p=[(0,-7),(1.2,-7),(1.2,-4)]
for i in range(1,49):
 t=i/48;x=1.2+7.6*t;z=-4+3.25*math.sqrt(max(0,1-(2*t-1)**2));p.append((x,z))
p.extend([(8.8,-7),(10,-7),(10,-.1),(0,-.1)])
create("SM_HOE_RoadBridgeStoneArch_Proto",[extrude(p,-2,2)])
# Stone parapet, with continuous cap and masonry piers.
stone=[box(0,L,-.18,.18,.15,1.02),box(0,L,-.23,.23,1.02,1.16)]
for x in (.25,2.5,5,7.5,9.75):stone.append(box(x-.18,x+.18,-.25,.25,.15,1.25))
create("SM_HOE_RoadBridgeStoneParapet_Proto",stone)
# Timber deck supported by longitudinal beams and braced end piers.
wood=[box(0,L,-2,2,-.34,-.1)]
for y in (-1.6,-.55,.55,1.6):
 wood.append(box(0,L,y-.14,y+.14,-.82,-.32))
for x in (.8,9.2):
 wood.append(box(x-.22,x+.22,-1.92,1.92,-1.0,-.75))
 for y in (-1.6,1.6):
  wood.append(box(x-.21,x+.21,y-.21,y+.21,-7,-.85))
 wood.append(beam((x,-1.6,-3.9),(x,1.6,-.95),.21))
 wood.append(beam((x,1.6,-3.9),(x,-1.6,-.95),.21))
create("SM_HOE_RoadBridgeTimber_Proto",wood)
woodrail=[]
for x in (0,1.65,3.3,5,6.7,8.35,10):
 woodrail.append(box(max(0,x-.09),min(10,x+.09),-.09,.09,.15,1.22))
for z in (.63,1.13):woodrail.append(beam((0,0,z),(10,0,z),.14))
create("SM_HOE_RoadBridgeTimberRail_Proto",woodrail)
# Metal bridge deck on end abutments; side panels are separate through-trusses.
steel=[box(0,L,-2,2,-.36,-.1)]
for y in (-1.65,-.55,.55,1.65):steel.append(box(0,L,y-.10,y+.10,-.82,-.35))
for x in (.65,9.35):steel.append(box(x-.5,x+.5,-1.9,1.9,-7,-.75))
for x in range(1,10):steel.append(box(x-.08,x+.08,-1.8,1.8,-.94,-.77))
create("SM_HOE_RoadBridgeMetalDeck_Proto",steel)
truss=[]
for z in (.25,1.1):truss.append(beam((0,0,z),(10,0,z),.12))
truss.append(beam((1,0,3.0),(9,0,3.0),.15))
truss.append(beam((0,0,.25),(1,0,3),.15));truss.append(beam((9,0,3),(10,0,.25),.15))
for i,x in enumerate((1,3,5,7,9)):
 truss.append(beam((x,0,.25),(x,0,3),.12))
 if i<4:
  x2=x+2
  truss.append(beam((x,0,3 if i%2==0 else .25),(x2,0,.25 if i%2==0 else 3),.12))
create("SM_HOE_RoadBridgeMetalTruss_Proto",truss)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"RoadBridgeModules_Prototype.blend"))
print("HOE ROAD BRIDGE MODULES READY",6)