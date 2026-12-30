import bpy,bmesh,sys,os,math,json
root=sys.argv[sys.argv.index("--")+1]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
parts=[]
def solid(poly,y0,y1):
    # poly in (wallwise,vertical), extruded along approach; Blender X=approach, Y=wallwise
    n=len(poly);v=[(y0,x,z) for x,z in poly]+[(y1,x,z) for x,z in poly]
    f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    parts.append((v,f))
def box(x0,x1,y0,y1,z0,z1):
    solid([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],y0,y1)
half=17.5;depth=13.29;spring=7.5;r=6.;deck=23.4;wall=3.0
# Two solid side piers, extend foundation only on either side of vehicle opening
box(-half,-r,-depth,depth,-18,spring)
box(r,half,-depth,depth,-18,spring)
# arch spandrel: each strip has exact common edges on smooth semicircle
for i in range(48):
    x0=-r+2*r*i/48;x1=-r+2*r*(i+1)/48
    z0=spring+math.sqrt(max(0,r*r-x0*x0));z1=spring+math.sqrt(max(0,r*r-x1*x1))
    solid([(x0,z0),(x1,z1),(x1,deck),(x0,deck)],-depth,depth)
box(-half,-r,-depth,depth,spring,deck)
box(r,half,-depth,depth,spring,deck)
# Guard room with flat walk-through aligned with wall deck, full room width
room_depth=6.0;door_half=1.6;door_h=3.2;ceiling=deck+5.0
for y0,y1 in [(-room_depth,-room_depth+.75),(room_depth-.75,room_depth)]:
    box(-half,half,y0,y1,deck,ceiling)
for x0,x1 in [(-half,-half+.75),(half-.75,half)]:
    box(x0,x1,-room_depth,-door_half,deck,ceiling)
    box(x0,x1,door_half,room_depth,deck,ceiling)
    box(x0,x1,-door_half,door_half,deck+door_h,ceiling)
# roof; battlements above side terraces, keep doorway paths free
box(-half,half,-room_depth,room_depth,ceiling,ceiling+.5)
for y0,y1 in [(-depth,-depth+.65),(depth-.65,depth)]:
    box(-half,half,y0,y1,deck,deck+.9)
    for i in range(26):
        cx=-half+.7+i*(2*half-1.4)/25
        box(cx-.35,cx+.35,y0,y1,deck+.9,deck+1.6)
# export geometry normalized for existing gate local Transform (X depth; Y width; Z height)
def build(name,scale,material):
    v=[];f=[]
    for a,b in parts:
        off=len(v);v.extend([(q[0]/scale[0],q[1]/scale[1],q[2]/scale[2]) for q in a]);f.extend([tuple(off+j for j in p) for p in b])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free()
    mat=bpy.data.materials.new(material);mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name="UVMap")
    for p in mesh.polygons:
        for i in p.loop_indices:
            q=mesh.vertices[mesh.loops[i].vertex_index].co;uv.data[i].uv=(q.y,q.z if abs(p.normal.z)<.5 else q.x)
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob)
    return ob
# physical source retained; export variant uses the existing Blueprint gate transform
source=build("Gatehouse_Physical_35m", (1,1,1),"Gatehouse_Stone")
export=build("SM_HOE_GatehouseWalkthrough_Proto",(3,3500/1880,2500/1200),"Gatehouse_Stone_UE")
bpy.ops.object.select_all(action="DESELECT");export.select_set(True);bpy.context.view_layer.objects.active=export
bpy.ops.export_scene.fbx(filepath=os.path.join(root,"TowerPrototypeFBX",export.name+".fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1.0,mesh_smooth_type="FACE",add_leaf_bones=False)
export.hide_set(True);export.hide_render=True
bpy.ops.object.select_all(action="DESELECT");source.select_set(True);bpy.context.view_layer.objects.active=source
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"GatehouseWalkthrough_Prototype.blend"))
with open(os.path.join(root,"GatehouseWalkthrough_Prototype.json"),"w") as f:json.dump(dict(gate_width_m=35,depth_m=26.58,clear_width_m=12,clear_height_center_m=13.5,deck_m=23.4,door_clear_m=[3.2,3.2],room_height_m=5,room_width_m=12,UE_transform_scale=[3,3500/1880,2500/1200]),f,indent=2)
print("GATEHOUSE_READY",len(source.data.vertices),len(source.data.polygons))
