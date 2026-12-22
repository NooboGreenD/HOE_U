"""Bake E01..E15 as independent, collision-enabled meshes. Does not open or save any map."""
import json
import struct
import sys
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/ue-editor'))
import dress_borpassazh_level as base

SOURCE = ROOT/'HOE/Saved/EastSurface'
DEST = '/Game/HOE/World/East/Surface'
eal = u.EditorAssetLibrary
if not eal.does_directory_exist(DEST):
    eal.make_directory(DEST)


def ground_material():
    base.MAT_DIR = DEST
    m = base._new_material('M_EastTerrain')
    prop = u.MaterialProperty
    link = u.MaterialEditingLibrary.connect_material_property
    vc = base._expr(m, u.MaterialExpressionVertexColor, -600, 0)
    tex = u.load_asset('/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq')
    world = base._expr(m, u.MaterialExpressionWorldPosition, -1800, 500)
    xy = base._expr(m, u.MaterialExpressionComponentMask, -1580, 500, r=True, g=True, b=False, a=False)
    base._link(world, xy, '')
    samples = []
    for i, size in enumerate((125000., 12800., 470.)):
        uv = base._op(m, u.MaterialExpressionMultiply, -1360, i*270+220, xy, None, const_b=1/size)
        node = base._expr(m, u.MaterialExpressionTextureSample, -1150, i*270+220,
                          texture=tex, sampler_type=base._sampler(tex))
        base._link(uv, node, 'UVs')
        samples.append((node, 'R'))
    lerp = u.MaterialExpressionLinearInterpolate
    wide = base._op(m, lerp, -900, 410, samples[0], samples[1], None, const_alpha=.53)
    fine = base._op(m, lerp, -700, 620, wide, samples[2], None, const_alpha=.37)
    shade = base._op(m, lerp, -470, 560, None, None, fine, const_a=.47, const_b=1.51)
    tint = base._op(m, u.MaterialExpressionMultiply, -210, 0, vc, shade)
    assert link(tint, '', prop.MP_BASE_COLOR)
    assert link(base._expr(m, u.MaterialExpressionConstant, -400, 200, r=.9), '', prop.MP_ROUGHNESS)
    assert link(base._expr(m, u.MaterialExpressionConstant, -400, 300, r=.18), '', prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m, False)
    return m


def bake(row, material):
    name = 'SM_' + row['code'] + '_Terrain'
    path = DEST + '/' + name
    data = (SOURCE/(row['code']+'.bin')).read_bytes()
    split = 36*row['vertices']
    assert len(data) == split + 12*row['triangles']
    vertices = list(struct.iter_unpack('<9f', data[:split]))
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.vertices = [u.Vector(*v[:3]) for v in vertices]
    buf.normals = [u.Vector(*v[3:6]) for v in vertices]
    buf.uv0 = [u.Vector2D((row['x']+v[0])/100000., (row['y']+v[1])/100000.) for v in vertices]
    buf.vertex_colors = [u.LinearColor(*v[6:], 1) for v in vertices]
    buf.triangles = [u.IntVector(*t) for t in struct.iter_unpack('<3i', data[split:])]
    dyn = u.new_object(u.DynamicMesh)
    dyn.append_buffers_to_mesh(buf, 0)
    assert dyn.get_triangle_count() == row['triangles']
    if not eal.does_asset_exist(path):
        create = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        create.enable_recompute_normals = False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn, path, create)
    mesh = u.load_asset(path)
    options = u.GeometryScriptCopyMeshToAssetOptions()
    options.replace_materials = True
    options.new_materials = [material]
    options.new_material_slot_names = ['Terrain']
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = True
    options.emit_transaction = False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn, mesh, options, u.GeometryScriptMeshWriteLOD())
    mesh.get_editor_property('body_setup').set_editor_property(
        'collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(mesh, False)
    print('EAST_BAKED', name, row['triangles'], mesh.get_bounding_box())


def build():
    rows = json.loads((SOURCE/'surface.json').read_text())
    assert len(rows) == 15
    dirty = {p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    assert not any(p.startswith(DEST + '/') for p in dirty), 'Save pending eastern surface edits first'
    material = ground_material()
    for row in rows:
        bake(row, material)
        yield row['code']
    print('EAST_BAKE_COMPLETE', len(rows))


if __name__ == '__main__':
    for code in build():
        pass

