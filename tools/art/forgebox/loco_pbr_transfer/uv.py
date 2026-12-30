exec((__import__('pathlib').Path(__file__).parent/'audit.py').read_text(encoding='utf-8-sig').split('results={}')[0])
import hashlib
out=root/'FBX';out.mkdir(exist_ok=True)
mask=root/'Vein';mask.mkdir(exist_ok=True)
vein=b.data.objects['Vein_WPO'].data
rgba=np.empty(4*len(vein.vertices),'f');vein.color_attributes['VeinFlex'].data.foreach_get('color',rgba)
np.save(mask/'VeinFlex.npy',rgba.reshape(-1,4))
for k in ['face','wood','glass','seat']:
 m=b.data.materials[k];print(k,m.diffuse_color[:])
for n in ['Vein_Living','glass']:
 m=b.data.materials[n]
 print(n,[(x.name,tuple(x.default_value) if hasattr(x.default_value,'__len__') else x.default_value)for p in m.node_tree.nodes if p.type=='BSDF_PRINCIPLED' for x in p.inputs if x.name in ['Base Color','Metallic','Roughness','Transmission Weight','IOR','Alpha']])
def array(collection,key,dtype,n):
 dest=np.empty(n*len(collection),dtype);collection.foreach_get(key,dest);return dest.reshape(-1,n)
def data(m):
 return (array(m.vertices,'co','f',3),array(m.loops,'vertex_index','i',1),array(m.polygons,'loop_total','i',1),array(m.polygons,'material_index','i',1))
report={}
for key,E in old.items():
 o=load(E['file']);m=o.data;before=data(m)
 report[key]=dict(path='../rigid_preview_export/'+Path(E['file']).name,slots=inspect(o)['slots'],pivot_ue_cm=E['pivot_ue_cm'],pivot_blender_m=E['pivot_blender_m'],bounds_m=E['bounds_m'])
 if key=='Vein':continue
 if key.startswith('Rod'):
  p=before[0];idx=array(m.loop_triangles,'loops','i',3)
  a,c,d=p[before[1].flatten()[idx]].transpose(1,0,2);A=np.linalg.norm(np.cross(c-a,d-a),axis=1)
  a,c,d=array(m.uv_layers[0].data,'uv','f',2)[idx].transpose(1,0,2);c-=a;d-=a
  density=np.sqrt(abs(c[:,0]*d[:,1]-c[:,1]*d[:,0])/np.maximum(A,1e-14))
  report[key]['uv_per_m']=float(np.median(density));print(key,np.percentile(density,[10,50,90]));continue
 co=before[0][before[1].flatten()]
 normal=array(m.polygons,'normal','f',3);major=np.abs(normal).argmax(axis=1)
 dim=np.repeat(major,before[2].flatten());side=np.repeat(np.sign(normal[np.arange(len(normal)),major]),before[2].flatten())
 ix=np.arange(len(co));u=co[ix,(dim+1)%3];v=co[ix,(dim+2)%3]*side
 uv=np.column_stack([u,v]).astype('f')
 m.uv_layers[0].data.foreach_set('uv',uv.ravel());m.update()
 print('before export',key,inspect(o),flush=True)
 path=out/('SM_Loco07_'+key+'_UV.fbx')
 b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',bake_anim=False,path_mode='STRIP',add_leaf_bones=False)
 copy=load(path);after=data(copy.data);info=inspect(copy);print('after',key,info,flush=True)
 error=float(abs(after[0]-before[0]).max())
 assert error<1e-6 and all(np.array_equal(a,c) for a,c in zip(before[1:],after[1:]))
 assert info['slots']==report[key]['slots'] and info['collapsed']==0 and copy.location.length<1e-7 and list(copy.scale)==[1,1,1]
 assert abs(np.array(E['bounds_m'])-np.array([after[0].min(axis=0),after[0].max(axis=0)]).T).max()<1e-6
 report[key].update(path='FBX/'+path.name,verified=info,max_position_error_m=error,uv_per_m=1)
(root/'parts.json').write_text(json.dumps(report,indent=2))
print('OK')
