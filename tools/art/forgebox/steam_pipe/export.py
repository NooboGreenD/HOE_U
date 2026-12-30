from pathlib import Path
import bpy as b,bmesh,json
from mathutils import Vector
root=Path(__file__).parent/'02_Final'
b.ops.wm.open_mainfile(filepath=str(root/'SteamPipe_02.blend'))
out=root/'FBX';out.mkdir(exist_ok=True)
sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
manifest=json.loads((root/'manifest.json').read_text())
b.ops.object.select_all(action='DESELECT')
for name,entry in manifest.items():
 src=b.data.objects[name];src.hide_set(False)
 m=b.data.meshes.new_from_object(src.evaluated_get(dg),depsgraph=dg)
 bm=bmesh.new();bm.from_mesh(m)
 bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
 bm.to_mesh(m);bm.free();m.update()
 src.name='Preview_'+name;m.name='SM_'+name
 o=b.data.objects.new('SM_'+name,m);sc.collection.objects.link(o)
 b.context.view_layer.objects.active=o;o.select_set(True);b.context.view_layer.update()
 dest=out/(o.name+'.fbx')
 b.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,mesh_smooth_type='FACE',use_tspace=True,path_mode='STRIP',add_leaf_bones=False)
 lo=[min(v.co[i] for v in m.vertices) for i in range(3)]
 hi=[max(v.co[i] for v in m.vertices) for i in range(3)]
 entry.setdefault('size_m_before_bevel',entry['size_m'])
 entry['size_m']=[round(h-l,6) for l,h in zip(lo,hi)]
 entry['bounds_local_m']=[[round(v,6) for v in values] for values in (lo,hi)]
 entry.update(fbx='FBX/'+dest.name,triangles=len(m.polygons),origin_local_m=[0,0,0],units='m',ue_size_cm=[round(q*100,4) for q in entry['size_m']])
 b.data.objects.remove(o,do_unlink=True)
 print(name,len(m.polygons),dest.stat().st_size,flush=True)
(root/'manifest.json').write_text(json.dumps(manifest,indent=2))
for name,e in manifest.items():
 b.ops.wm.read_factory_settings(use_empty=True)
 path=str(root/e['fbx'])
 if hasattr(b.ops.wm,'fbx_import') and 'fbx_import' in dir(b.ops.wm):b.ops.wm.fbx_import(filepath=path)
 else:b.ops.import_scene.fbx(filepath=path)
 objects=[o for o in b.context.scene.objects if o.type=='MESH']
 assert len(objects)==1
 o=objects[0];b.context.view_layer.update()
 print('Roundtrip',name,o.dimensions[:],o.location[:],[m.name for m in o.data.materials],flush=True)
 assert max(abs(o.dimensions[i]-e['size_m'][i])for i in range(3))<.0002,name
 assert o.location.length<.00001 and o.data.uv_layers
 assert set(m.name for m in o.data.materials)==set(e['materials']),name
 assert len(o.data.polygons)==e['triangles']
 if name in ['PipeBody','Flange']:
  m=o.data
  radii=[(v.co.x**2+v.co.y**2)**.5 for v in m.vertices]
  assert abs(min(radii)-(.274 if name=='PipeBody' else .30))<1e-5
  assert abs(max(radii)-(.30 if name=='PipeBody' else .38))<1e-5
  assert abs(o.dimensions.z-(3 if name=='PipeBody' else .1))<1e-5
  if name=='PipeBody':
   assert len(set(round(v.co.z,4) for v in m.vertices))==31
   sides={i for f in m.polygons if abs(f.normal.z)<.01 for i in f.loop_indices}
   for i,L in enumerate(m.loops):
    if i in sides and radii[L.vertex_index]>.29:
     assert abs(m.uv_layers.active.data[i].uv.y-m.vertices[L.vertex_index].co.z-1.5)<.0001
print('OK')


