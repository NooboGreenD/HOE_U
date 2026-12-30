import unreal as u
import os,json,gzip,hashlib,time,math,re
from pathlib import Path
src=Path(__file__).resolve().parent
repo=src.parents[3]
out=repo/'HOE/Saved/Zasevye/C1Review/Rebuild'
folder=src.parent/'rebuild'
mode=os.environ['HOE_MODE']
target='/Game/HOE/Maps/Chernokorye'
assets='/Game/HOE/World/West/Chernokorye'
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
view=u.get_editor_subsystem(u.UnrealEditorSubsystem)
eal=u.EditorAssetLibrary
def report(n,d):
 (out/(n+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
def palette():
 p={k:'/Game/HOE/World/West/Zasevye/C1H02/M_H02_'+k for k in 'Beam Oak Cut Paver Slate Lime Pewter Wool Flax Glaze Straw'.split()}
 p.update(gold='/Game/HOE/Art/Kit/Materials/MI_Kit_BrassPatina',Copper='/Game/HOE/Art/Kit/Materials/MI_Kit_Copper',Wine='/Game/HOE/World/West/Violet/M_W06_Wine',Clay='/Game/HOE/World/West/Violet/M_W06_Clay')
 mats={k:u.load_asset(v) for k,v in p.items()}
 assert all(mats.values()),p
 return mats
def dynamic(file):
 data=json.load(gzip.open(file,'rt',encoding='utf-8-sig'))
 dyn=u.new_object(u.DynamicMesh)
 count=0
 for mid,(k,(p,n,s,t,uv))in enumerate(data.items()):
    assert k in mats and len(p)==len(n)==len(s)==len(uv) and len(t)>0,(file,k)
    assert all(0<=i<len(p)for tri in t for i in tri)
    buf=u.GeometryScriptSimpleMeshBuffers()
    buf.vertices=[u.Vector(*a)for a in p]
    buf.normals=[u.Vector(*a)for a in n]
    buf.uv0=[u.Vector2D(*a)for a in uv]
    buf.vertex_colors=[u.LinearColor(a,a,a,1)for a in s]
    buf.triangles=[u.IntVector(*a)for a in t]
    dyn.append_buffers_to_mesh(buf,mid)
    count+=len(t)
 assert dyn.get_triangle_count()==count,(file,count,dyn.get_triangle_count())
 dyn.compute_tangents(u.GeometryScriptTangentsOptions())
 return dyn,list(data),count
mats=palette()
if mode=='test':
 file=src.parent/'roadside/B05/Barrel.json.gz'
 mesh,slots,count=dynamic(file)
 assert count==2008
 report('test',dict(slots=slots,count=count,materials=list(mats),editor=str(editor),actors=str(actors)))
 print('CROWN_TEST_OK',count)
def cm(pt):return u.Vector(*(100*x for x in pt))
def spawn(cls,key,pt,yaw=0,pitch=0):
 a=actors.spawn_actor_from_class(cls,cm(pt),u.Rotator(yaw=yaw,pitch=pitch))
 assert a,key
 a.set_actor_label('Crown_'+key)
 return a
def light(a,power,rgb):
 c=a.get_component_by_class(u.LightComponent)
 c.set_mobility(u.ComponentMobility.MOVABLE)
 c.set_intensity(power)
 c.set_light_color(u.LinearColor(*rgb,1))
 return c
def scene():
 assert view.get_editor_world().get_path_name().split('.')[0]==target
 sun=spawn(u.DirectionalLight,'Sun',(173,180,185),-37,-34)
 c=light(sun,6.8,(1.,.817,.59))
 c.set_editor_property('atmosphere_sun_light',True)
 c.set_editor_property('light_source_angle',1.64)
 spawn(u.SkyAtmosphere,'Sky',(172,252,-86))
 sky=spawn(u.SkyLight,'Fill',(173,264,134))
 c=sky.get_component_by_class(u.SkyLightComponent)
 c.set_mobility(u.ComponentMobility.MOVABLE)
 c.set_intensity(1.14)
 c.set_editor_property('real_time_capture',True)
 fog=spawn(u.ExponentialHeightFog,'Haze',(172,240,-61))
 c=fog.get_component_by_class(u.ExponentialHeightFogComponent)
 c.set_fog_density(.006)
 c.set_fog_height_falloff(.17)
 for x in (72,96,240,264):
    c=light(spawn(u.PointLight,'Forge'+str(x),(x,168,-29)),82.,(1.,.287,.073))
    c.set_attenuation_radius(1000.)
    c.set_cast_shadows(False)
    c.set_editor_property('source_radius',65.)
 for n,p,yaw,pitch,fov in [('Overview',(185,548,102),-90,-22,82),('K02',(127,310,-51.24),3,5,80),('U4',(172,207,-32.2),-90,12,82),('Plan',(172,248,512),-90,-89.98,92)]:
    a=spawn(u.CameraActor,n,p,yaw,pitch)
    a.get_component_by_class(u.CameraComponent).set_field_of_view(fov)
    a.set_folder_path('Cameras')
if mode=='scene':
 assert not (repo/'HOE/Content/HOE/Maps/Chernokorye.umap').exists()
 assert editor.new_level(target,False)
 scene()
 assert editor.save_current_level()
 report('scene',dict(world=str(view.get_editor_world()),actors=[a.get_actor_label()for a in actors.get_all_level_actors()]))
 print('CROWN_SCENE_OK')
def install(zone):
 assert view.get_editor_world().get_path_name().split('.')[0]==target
 d=folder/zone
 spec=json.loads((d/'manifest.json').read_text(encoding='utf-8-sig'))
 assert spec['zone']==zone
 rows=spec['instances']
 assert len({q['id'] for q in rows})==len(rows)
 models={};stats={}
 for key,entry in spec['meshes'].items():
    assert re.fullmatch('[a-zA-Z0-9_]+',key)
    file=d/entry['file']
    path=assets+'/'+zone+'/SM_'+key
    dy,slots,count=dynamic(file)
    if not eal.does_asset_exist(path):
        opt=u.GeometryScriptCreateNewStaticMeshAssetOptions();opt.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dy,path,opt)
    sm=u.load_asset(path)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True;opt.new_materials=[mats[k] for k in slots];opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False;opt.enable_recompute_tangents=False;opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dy,sm,opt,u.GeometryScriptMeshWriteLOD())
    sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(sm,False)
    models[key]=sm
    stats[key]=dict(path=path,slots=slots,triangles=count,inputSHA=hashlib.sha256(file.read_bytes()).hexdigest())
    print('CROWN_MESH',zone,key,count)
 existing={a.get_actor_label():a for a in actors.get_all_level_actors()}
 for r in rows:
    label=zone+'_'+r['id'];key=r['mesh']
    a=existing.get('Crown_'+label)
    if not a:a=spawn(u.StaticMeshActor,label,r['xyz'],r.get('yaw',0))
    a.modify()
    a.set_actor_location_and_rotation(cm(r['xyz']),u.Rotator(yaw=r.get('yaw',0)),False,True)
    a.set_actor_scale3d(u.Vector(*r.get('scale',[1,1,1])))
    c=a.static_mesh_component;c.modify();c.set_static_mesh(models[key])
    c.set_collision_profile_name('BlockAll' if spec['meshes'][key].get('collision','complex')=='complex' else 'NoCollision')
    a.set_folder_path(zone)
 assert editor.save_current_level()
 report(zone,dict(models=stats,instances=rows))
 print('CROWN_ZONE_OK',zone,len(rows))
if mode.startswith('load'):
 assert editor.load_level(target)
 for zone in mode[4:].split('_'):install(zone)

