import bpy, bmesh, math, json, os, sys
from mathutils import Vector
from math import sin, cos, radians, ceil
root=sys.argv[sys.argv.index("--")+1]
fbxdir=os.path.join(root,"TowerPrototypeFBX")
os.makedirs(fbxdir,exist_ok=True)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.unit_settings.system="METRIC";scene.unit_settings.scale_length=1
def collection(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
modules=collection("01_MODULES_export_at_origin")
large=collection("02_LARGE_7m2_perimeter_cutaway")
small=collection("03_SMALL_1m08_middle_landing_cutaway")
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    if p:p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=.82
    return m
stone=mat("Prototype_WarmGreyStone",(.32,.33,.32))
deck=mat("Prototype_DeckStone",(.54,.43,.29))
stepmat=mat("Prototype_StairStone",(.48,.37,.24))
doorMat=mat("Prototype_DoorArchStone",(.43,.36,.25))
railmat=mat("Prototype_RailIron",(.12,.14,.15))
def combine_parts(parts):
    vs=[];fs=[]
    for v,f in parts:
        n=len(vs);vs.extend(v);fs.extend([tuple(n+i for i in p) for p in f])
    return vs,fs
def box(x0,x1,y0,y1,z0,z1):
    v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return v,f
def sector(ri,ro,a0,a1,z0,z1,n=8):
    v=[];f=[]
    for j in range(n+1):
        a=radians(a0+(a1-a0)*j/n)
        v.extend([(ri*cos(a),ri*sin(a),z0),(ro*cos(a),ro*sin(a),z0),(ro*cos(a),ro*sin(a),z1),(ri*cos(a),ri*sin(a),z1)])
    for j in range(n):
        k=4*j;l=k+4
        f.extend([(k,l,l+1,k+1),(k+1,l+1,l+2,k+2),(k+2,l+2,l+3,k+3),(k+3,l+3,l,k)])
    f.extend([(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)])
    return v,f
def object_from(name,parts,material,coll):
    v,f=combine_parts(parts);m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free()
    uv=m.uv_layers.new(name="UVMap")
    for p in m.polygons:
        for i in p.loop_indices:
            q=m.vertices[m.loops[i].vertex_index].co;uv.data[i].uv=(q.x,q.z if abs(p.normal.z)<.5 else q.y)
    m.materials.append(material);ob=bpy.data.objects.new(name,m);coll.objects.link(ob);return ob
def inst(source,coll,name,loc=(0,0,0),yaw=0,scale=(1,1,1)):
    ob=bpy.data.objects.new(name,source.data);coll.objects.link(ob);ob.location=loc;ob.rotation_euler.z=radians(yaw);ob.scale=scale;return ob
# Interface: 1880 cm outer diameter, 1280 cm clear interior, center pivot, +X door direction.
ri=6.4;ro=9.4;layer_h=3.2;deck_h=23.4
shell=object_from("SM_HOE_Tower_ShellSector30_Proto",[sector(ri,ro,-15,15,0,layer_h)],stone,modules)
portal=object_from("SM_HOE_Tower_DoorSector30_Proto",[sector(ri,ro,-15,-10,0,layer_h),sector(ri,ro,10,15,0,layer_h),sector(ri,ro,-10,10,2.6,layer_h)],doorMat,modules)
tread=object_from("SM_HOE_Tower_CurvedTread4deg_Proto",[sector(4.4,6.35,0,4,-.18,0,4)],stepmat,modules)
landing=object_from("SM_HOE_Tower_RadialLanding_Proto",[box(4.35,9.4,-1.10,1.10,-.22,0)],deck,modules)
straight=object_from("SM_HOE_Tower_StraightTread_Proto",[box(0,.32,-1.1,1.1,-.18,0)],stepmat,modules)
platform=object_from("SM_HOE_Tower_MiddlePlatform_Proto",[box(-3.39,3.39,-1.1,1.1,-.22,0)],deck,modules)
post=object_from("SM_HOE_Tower_RailPost_Proto",[box(-.045,.045,-.045,.045,0,1.05)],railmat,modules)
wall=object_from("SM_HOE_Wall_Core610_Proto",[box(-3.05,3.05,-3.84,3.84,-3,deck_h)],stone,modules)
parapets=[]
for y0,y1 in [(-3.84,-3.24),(3.24,3.84)]:
    parapets.append(box(-3.05,3.05,y0,y1,0,.9))
    for ix in range(5):
        cx=-2.44+ix*1.22;parapets.append(box(cx-.36,cx+.36,y0,y1,.9,1.6))
parapet=object_from("SM_HOE_Wall_Parapet610_Proto",parapets,doorMat,modules)
# Explicit reference sockets as local empties. They are never used as collision bounds.
for name,loc in [("WALL_WALK_START",(-3.05,0,deck_h)),("WALL_WALK_END",(3.05,0,deck_h)),("TOWER_ENTRY_THRESHOLD",(9.4,0,0)),("TOWER_ENTRY_INNER",(6.4,0,0))]:
    e=bpy.data.objects.new(name,None);modules.objects.link(e);e.empty_display_type="ARROWS";e.empty_display_size=.6;e.location=loc
# Export render-free individual source meshes (same pivots).
assets=[shell,portal,tread,landing,straight,platform,post,wall,parapet]
manifest={}
for ob in assets:
    bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
    path=os.path.join(fbxdir,ob.name+".fbx")
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,global_scale=1.0,mesh_smooth_type="FACE",add_leaf_bones=False)
    coords=[v.co for v in ob.data.vertices]
    manifest[ob.name]={"bounds_m":[[round(min(v[i] for v in coords),4) for i in range(3)],[round(max(v[i] for v in coords),4) for i in range(3)]],"vertex_count":len(coords),"pivot_m":[0,0,0]}
# Two cutaway assembly studies, not game-ready actors. Opposite doors at distinct absolute levels.
def fill_sector(coll,origin,angle,z0,z1,tag):
    while z0<z1-1e-4:
        h=min(layer_h,z1-z0);inst(shell,coll,tag,(*origin,z0),angle,(1,1,h/layer_h));z0+=h
def tower_shell(coll,origin,high,cutaway=True):
    bottom=-1.2;top=max(high+3.2,9.6)
    for k in range(12):
        angle=k*30
        # Cut front half for inspection, preserve the two entrances.
        if cutaway and k in (7,8,9,10,11):continue
        if k in (0,6):
            level=0 if k==0 else high
            fill_sector(coll,origin,angle,bottom,level,"FoundationBay")
            inst(portal,coll,"RealDoorOpening",(*origin,level),angle)
            fill_sector(coll,origin,angle,level+layer_h,top,"UpperBay")
        else:fill_sector(coll,origin,angle,bottom,top,"ShellBay")
    inst(landing,coll,"LowerEntryPlatform",(*origin,0),0)
    inst(landing,coll,"UpperEntryPlatform",(*origin,high),180)
# Perimeter stair, circular rather than center spiral. Two landing zones held level.
o=(-12,0);H=7.2;tower_shell(large,o,H)
N=ceil(H/.18-1e-6);riser=H/N
start=14;stop=166;da=(stop-start)/N
# A matched tread module at the computed angular step; riser is selected, not a stretched tread.
demo_step=object_from("Demo_CurvedTread_Matched",[sector(4.4,6.35,0,da,-riser,0,4)],stepmat,modules)
for i in range(N):
    theta=start+i*da;inst(demo_step,large,f"CurvedStep_{i+1:02d}",(*o,(i+1)*riser),theta)
    if i%4==0:
        a=radians(theta);inst(post,large,"InnerRailPost",(o[0]+4.42*cos(a),o[1]+4.42*sin(a),(i+1)*riser),theta)
# Extend level entry platforms up to each stair start/end; no gap through the door.
object_from("LowerLandingArc",[sector(4.4,6.35,-14,14,-.22,0,8)],deck,large).location=(*o,0)
object_from("UpperLandingArc",[sector(4.4,6.35,166,194,-.22,0,8)],deck,large).location=(*o,H)
# Small rise: direct bridge via midpoint with short flights and landing.
o2=(12,0);h2=1.08;tower_shell(small,o2,h2);mid=h2/2;ns=ceil(mid/.18-1e-6);rise=mid/ns
# Landing at x=+4.35 to x=-4.35; two three-step flights toward the center.
module_len=.32;inner=4.35-ns*module_len
middle=object_from("SmallRise_CenterLanding",[box(-inner,inner,-1.1,1.1,-.22,0)],deck,small);middle.location=(*o2,mid)
for j in range(ns):
    # +X low door -> middle, then middle -> -X high door.
    x=4.35-j*module_len
    inst(straight,small,"LowerStraightStep",(o2[0]+x,o2[1],(j+1)*rise),180)
    x=-inner-j*module_len
    inst(straight,small,"UpperStraightStep",(o2[0]+x,o2[1],mid+(j+1)*rise),180)
# Add two simple exposed wall walk connections for scale/context.
for origin,coll,high in [(o,large,H),(o2,small,h2)]:
    for side,z in [(1,0),(-1,high)]:
        x=origin[0]+side*(9.4+3.05)
        # Exposed wall deck only, logical walk surface matches doorway exactly.
        ob=object_from("ConnectedWallWalk",[box(-3.05,3.05,-3.84,3.84,-.35,0)],deck,coll);ob.location=(x,origin[1],z)
        inst(parapet,coll,"WallParapetSample",(x,origin[1],z),0)
modules.hide_render=True
# Hide source primitives in viewport by hiding collection render/display; exports above done.
modules.hide_viewport=True
# Save before rendering, preserve independent collections for Blender inspection.
scene.render.engine="BLENDER_WORKBENCH"
scene.display.shading.light="STUDIO";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True;scene.display.shading.cavity_type="BOTH";scene.display.shading.background_type="WORLD"
scene.world.color=(.055,.055,.055)
bpy.ops.object.camera_add(location=(35,-48,42));cam=bpy.context.object;cam.name="InspectBothTowerStudies"
cam.rotation_euler=(Vector((0,0,4))-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=55;scene.camera=cam
scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100
# Show assembled module studies upon opening.
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_distance=64
            area.spaces.active.region_3d.view_location=(0,0,3)
            area.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
with open(os.path.join(root,"TowerModules_Prototype.json"),"w",encoding="utf-8") as f:
    json.dump({"units":"m","tower_radius_outer":ro,"tower_radius_inner":ri,"door_clear_width_inner":2*ri*sin(radians(10)),"door_clear_height":2.6,"wall_deck_z":deck_h,"wall_crest_z":25.0,"large_example":{"rise_m":H,"treads":N,"riser_m":riser,"angular_step_deg":da,"inside_tread_m":4.4*radians(da)},"small_example":{"rise_m":h2,"middle_z":mid,"steps_per_flight":ns,"riser_m":rise},"assets":manifest},f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root,"TowerModules_Prototype.blend"))
scene.render.filepath=os.path.join(root,"TowerModules_Prototype_preview.png")
bpy.ops.render.render(write_still=True)
print("HOE_TOWER_MODULES_OK",len(assets),"Large",N,"Small",ns)