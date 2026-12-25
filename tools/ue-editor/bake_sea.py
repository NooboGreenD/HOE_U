"""Build a single non-blocking sea surface. Physics uses the same rings."""
from pathlib import Path
import struct
import sys
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import dress_borpassazh_level as base

src=Path(__file__).resolve().parents[2]/'HOE/Saved/Sea'
folder='/Game/HOE/World/Sea'
path=folder+'/SM_SeaCoast'
eal=u.EditorAssetLibrary

def water():
    if eal.does_asset_exist(folder+'/M_OpenSea'):return u.load_asset(folder+'/M_OpenSea')
    base.MAT_DIR=folder
    m=base._new_material('M_OpenSea')
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    mul,lerp=u.MaterialExpressionMultiply,u.MaterialExpressionLinearInterpolate
    pos=e(m,u.MaterialExpressionWorldPosition,-2040,0)
    uv=e(m,u.MaterialExpressionComponentMask,-1780,0,r=True,g=True,b=False,a=False)
    base._link(pos,uv,'')
    tex=u.load_asset('/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq')
    def wave(y,a,b,s,t):
        scale=e(m,u.MaterialExpressionConstant2Vector,-1750,y+110,r=a,g=b)
        grid=op(m,mul,-1520,y,uv,scale)
        pan=e(m,u.MaterialExpressionPanner,-1320,y,speed_x=s,speed_y=t)
        base._link(grid,pan,'Coordinate')
        noise=e(m,u.MaterialExpressionTextureSample,-1120,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(pan,noise,'UVs')
        return op(m,u.MaterialExpressionSubtract,-890,y,(noise,'R'),None,const_b=.5)
    a=wave(-270,.00039,.00082,.011,.035)
    b=wave(60,.00061,.00027,-.015,.009)
    pair=op(m,u.MaterialExpressionAppendVector,-655,40,a,b)
    pert=op(m,mul,-445,40,pair,None,const_b=.16)
    normal=op(m,u.MaterialExpressionAppendVector,-230,40,pert,e(m,u.MaterialExpressionConstant,-427,190,r=1.))
    assert link(normal,'',prop.MP_NORMAL)
    color=e(m,u.MaterialExpressionConstant3Vector,-226,300,constant=u.LinearColor(.012,.029,.039,1))
    assert link(color,'',prop.MP_BASE_COLOR)
    assert link(e(m,u.MaterialExpressionConstant,-221,470,r=.23),'',prop.MP_ROUGHNESS)
    m.set_editor_property('two_sided',True)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def bake():
    if not eal.does_directory_exist(folder):eal.make_directory(folder)
    material=water()
    vertices=list(struct.iter_unpack('<ff',(src/'verts.bin').read_bytes()))
    faces=list(struct.iter_unpack('<iii',(src/'faces.bin').read_bytes()))
    buf=u.GeometryScriptSimpleMeshBuffers()
    buf.vertices=[u.Vector(x,y,0) for x,y in vertices]
    buf.normals=[u.Vector(0,0,1)]*len(vertices)
    buf.uv0=[u.Vector2D(.5+x/2e7,.5+y/2e7) for x,y in vertices]
    buf.triangles=[u.IntVector(*t) for t in faces]
    dyn=u.new_object(u.DynamicMesh)
    dyn.append_buffers_to_mesh(buf,0)
    print('SEA_BUILD',len(vertices),len(faces),dyn.get_triangle_count())
    assert dyn.get_triangle_count()==len(faces)
    if not eal.does_asset_exist(path):
        create=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        create.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,create)
    mesh=u.load_asset(path)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[material]
    opt.new_material_slot_names=['Sea']
    opt.enable_recompute_normals=False
    opt.enable_recompute_tangents=True
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opt,u.GeometryScriptMeshWriteLOD())
    assert eal.save_loaded_asset(mesh,False)
    print('SEA_BAKED',mesh.get_bounding_box(),mesh.get_material(0))

if __name__=='__main__':bake()
