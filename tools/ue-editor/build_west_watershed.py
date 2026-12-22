"""Create new Western assets only. Does not open, rebuild or save the game world."""
import json,sys,struct
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import dress_borpassazh_level as base
src=Path(__file__).resolve().parents[2]/'HOE/Saved/WestSurface'
dest='/Game/HOE/World/West/Watershed'
eal=u.EditorAssetLibrary
if not eal.does_directory_exist(dest):eal.make_directory(dest)

def material(wet):
    base.MAT_DIR=dest
    name='M_WestFlow' if wet else 'M_WestRelief'
    if eal.does_asset_exist(dest+'/'+name):return u.load_asset(dest+'/'+name)
    m=base._new_material(name)
    prop=u.MaterialProperty
    link=u.MaterialEditingLibrary.connect_material_property
    vc=base._expr(m,u.MaterialExpressionVertexColor,-530,80)
    tex=u.load_asset('/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq')
    uv=base._expr(m,u.MaterialExpressionTextureCoordinate,-1690,350)
    samples=[]
    for i,scale in enumerate(([1.,.276,3.8] if wet else [.84,7.8,194.])):
        y=i*250+270
        xy=base._op(m,u.MaterialExpressionMultiply,-1490,y,uv,None,const_b=scale)
        if wet:
            pan=base._expr(m,u.MaterialExpressionPanner,-1290,y,speed_x=[.0008,-.0006,-.0012][i],speed_y=[.012,.003,.032][i])
            base._link(xy,pan,'Coordinate')
            xy=pan
        node=base._expr(m,u.MaterialExpressionTextureSample,-1080,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(xy,node,'UVs')
        samples.append((node,'R'))
    lerp=u.MaterialExpressionLinearInterpolate
    wide=base._op(m,lerp,-820,455,samples[0],samples[1],None,const_alpha=.43)
    fine=base._op(m,lerp,-640,560,wide,samples[2],None,const_alpha=.32)
    shade=base._op(m,lerp,-430,460,None,None,fine,const_a=.63 if wet else .46,const_b=1.44 if wet else 1.53)
    tint=base._op(m,u.MaterialExpressionMultiply,-190,30,vc,shade)
    assert link(tint,'',prop.MP_BASE_COLOR)
    assert link(base._expr(m,u.MaterialExpressionConstant,-390,260,r=.21 if wet else .85),'',prop.MP_ROUGHNESS)
    assert link(base._expr(m,u.MaterialExpressionConstant,-370,345,r=.52 if wet else .2),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def bake(row,m):
    path=dest+'/SM_'+row['name']
    data=(src/(row['name']+'.mesh')).read_bytes()
    split=44*row['vertices']
    assert len(data)==split+12*row['triangles']
    v=list(struct.iter_unpack('<11f',data[:split]))
    b=u.GeometryScriptSimpleMeshBuffers()
    b.vertices=[u.Vector(*q[:3]) for q in v]
    b.normals=[u.Vector(*q[3:6]) for q in v]
    b.vertex_colors=[u.LinearColor(*q[6:9],1) for q in v]
    b.uv0=[u.Vector2D(*q[9:11]) for q in v]
    # Grid derivatives use a right-handed cross product. UE front faces are clockwise.
    b.triangles=[u.IntVector(a,c,b_) for a,b_,c in struct.iter_unpack('<3i',data[split:])]
    dyn=u.new_object(u.DynamicMesh)
    dyn.append_buffers_to_mesh(b,0)
    assert dyn.get_triangle_count()==row['triangles']
    if not eal.does_asset_exist(path):
        c=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        c.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,c)
    asset=u.load_asset(path)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[m]
    opt.new_material_slot_names=[row['kind']]
    opt.enable_recompute_normals=False
    opt.enable_recompute_tangents=True
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opt,u.GeometryScriptMeshWriteLOD())
    if row['kind']!='Flow':
        asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(asset,False)
    print('WEST_BAKED',row['name'],row['triangles'])

def build(index):
    materials={False:material(False),True:material(True)}
    rows=json.loads((src/(index+'.json')).read_text())
    for r in rows:
        path=dest+'/SM_'+r['name']
        if not eal.does_asset_exist(path):bake(r,materials[r['kind']=='Flow'])
    print('WEST_BUILT',index,len(rows))

if __name__=='__main__':build('water')
