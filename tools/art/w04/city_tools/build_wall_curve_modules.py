import bpy,bmesh,sys,os
root=sys.argv[sys.argv.index("--")+1]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def slab(x0,x1,y0,y1,z0,z1,n=20):
    v=[];f=[]
    for j in range(n+1):
        x=x0+(x1-x0)*j/n
        v.extend([(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)])
    for j in range(n):
        k=4*j;l=k+4
        f.extend([(k,l,l+1,k+1),(k+1,l+1,l+2,k+2),(k+2,l+2,l+3,k+3),(k+3,l+3,l,k)])
    f.extend([(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)])
    return v,f
def build(name,parts):
    v=[];f=[]
    for a,b in parts:
        off=len(v);v.extend(a);f.extend([tuple(off+j for j in p) for p in b])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free()
    mat=bpy.data.materials.new(name+"_Stone");mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name="UVMap")
    for p in mesh.polygons:
        for i in p.loop_indices:
            q=mesh.vertices[mesh.loops[i].vertex_index].co;uv.data[i].uv=(q.x,q.z if abs(p.normal.z)<.5 else q.y)
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob)
    return ob
core=build("SM_HOE_Wall_Core610_CurveProto",[slab(-3.05,3.05,-3.84,3.84,-3,23.4,24)])
parts=[]
for y0,y1 in [(-3.84,-3.24),(3.24,3.84)]:
    parts.append(slab(-3.05,3.05,y0,y1,0,.9,24))
    for ix in range(5):
        cx=-2.44+ix*1.22;parts.append(slab(cx-.36,cx+.36,y0,y1,.9,1.6,4))
para=build("SM_HOE_Wall_Parapet610_CurveProto",parts)
for ob in [core,para]:
    bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(root,"TowerPrototypeFBX",ob.name+".fbx"),use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1.0,mesh_smooth_type="FACE",add_leaf_bones=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"WallCurveModules_Prototype.blend"))
print("HOE_CURVED_WALL_MODULES_READY",len(core.data.vertices),len(para.data.vertices))