import unreal as u, sys, json, pathlib, math, random
from math import sin,cos,pi
root=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tools/ue-editor'))
import dress_borpassazh_level as b
b.MESH_DIR='/Game/HOE/World/East'
u.EditorAssetLibrary.make_directory(b.MESH_DIR)
mats={k:u.load_asset('/Game/HOE/Art/Environment/'+v) for k,v in dict(stone='Ashwood/Materials/MI_Dress_Fieldstone',grass='West/Materials/MI_West_MeadowGrass',dark='West/Materials/MI_West_WetStone',soil='Ashwood/Materials/MI_Dress_Soil',sand='West/Materials/MI_West_DuneSand').items()}
assert all(mats.values())
def save(m,name):
    dyn,slots=b.to_dynamic(m)
    path=b.MESH_DIR+'/'+name
    if not u.EditorAssetLibrary.does_asset_exist(path):
        opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,opt)
    sm=u.load_asset(path)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[mats[k] for k in slots]
    opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,sm,opt,u.GeometryScriptMeshWriteLOD())
    sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert u.EditorAssetLibrary.save_loaded_asset(sm,False)
    print('BUILT',name,sm.get_bounding_box())
m=b.Mesh(16)
rng=random.Random(16)
def island(x,y,z,r,aspect,rot):
    n=72
    rings=[]
    for j,(scale,dz,mat) in enumerate([(0,.14,'stone'),(.25,.095,'stone'),(.48,.04,'grass'),(.55,.038,'grass'),(.57,0,'stone'),(.81,-.008,'grass'),(.84,-.06,'stone'),(1,-.068,'grass'),(.97,-.19,'stone'),(.92,-.21,'soil'),(.91,-.29,'dark'),(.83,-.31,'stone'),(.8,-.4,'soil'),(.58,-.52,'stone'),(.47,-.61,'dark'),(.23,-.76,'stone'),(0,-.87,'dark')]):
        ring=[]
        for i in range(n):
            t=2*pi*i/n
            a=r*scale*(1+.12*sin(3*t+rot)+.06*cos(7*t)+.035*sin(17*t)+rng.uniform(-.015,.015))
            h=dz+scale*(.016*sin(5*t)+.014*cos(9*t)+rng.uniform(-.008,.008))
            if 0<j<3:h+=.16*max(0,cos(t*2+.3))**6*rng.random()
            ring.append((x+a*(cos(t)*cos(rot)-aspect*sin(t)*sin(rot)),y+a*(cos(t)*sin(rot)+aspect*sin(t)*cos(rot)),z+h*r))
        if rings:
            prev=rings[-1]
            for i in range(n):
                a,b1,c,d=prev[i-1],prev[i],ring[i],ring[i-1]
                m.face(mat,[a,b1,c])
                m.face(mat,[a,c,d])
        rings.append(ring)
island(0,0,0,112000,.72,.24)
island(-103000,54000,-15000,39000,.65,1.1)
island(109000,-35000,-9000,51000,.57,.9)
for i in range(19):
    t=i*2.4
    island(148000*cos(t),107000*sin(t),-rng.uniform(12000,70000),rng.uniform(2300,15300),rng.uniform(.4,.86),t)
save(m,'SM_E16_FloatingProvince')
import struct,zlib
h=struct.unpack('<103041f',zlib.decompress((root/'tools/world/e09_port_heights.f32.zlib').read_bytes()))
assert len(h)==321**2 and all(map(math.isfinite,h))
m=b.Mesh(9)
def point(i,j):
    x,y=400*i-60000,400*j-66000
    r=math.hypot(x/38700,y/48200)+.018*sin(y/1700)+.022*cos(x/2900)
    z=h[321*j+i]
    z-=max(0,min(1,(r-1)*4))*3200
    return (x,y,z+4500)
for j in range(320):
    for i in range(320):
        a,b1,c,d=point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j)
        if max(q[2] for q in (a,b1,c,d)) < -550:continue
        mat='dark' if a[2]<30 else 'sand' if a[2]<135 else 'soil' if a[2]<370 else 'grass'
        m.face(mat,[a,b1,c])
        m.face(mat,[c,d,a])
save(m,'SM_E09_HarbourGround')

