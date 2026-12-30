'''Import independent standard steam kit only. Validate local FBX bounds against manifest in cm.'''
import unreal as u,json,math,hashlib
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert w and 'Forgebox_StandardRailTest' in w.get_path_name()
src=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\standard_rail')
base='/Game/HOE/Art/Transportation/Forgebox/StandardRail';mp=base+'/Materials'
manifest_names=['Locomotive_232','Tender','DayCoach','CompartmentCoach','MailCoach','Boxcar','Flatcar','Gondola']
man={n:json.loads((src/n/'manifest.json').read_text(encoding='utf-8')) for n in manifest_names}
assert all(abs(m['gauge_inner_m']-1.435)<1.e-6 and abs(m['coupler_z_m']-1.)<1.e-6 for m in man.values())
man['StandardTrack']=json.loads((src/'StandardTrack'/'manifest.json').read_text(encoding='utf-8'))
assert abs(man['StandardTrack']['gauge_inner_m']-1.435)<1.e-6 and abs(man['StandardTrack']['rail_head_width_m']-.07)<1.e-6
spec={}
for m in man.values():spec.update(m['PBR'])
assets=[]
def imp(file,folder,name,ui=None,replace=False):
    t=u.AssetImportTask()
    for k,v in (('filename',str(file.resolve())),('destination_path',folder),('destination_name',name),('automated',True),('replace_existing',replace),('save',False)):S(t,k,v)
    if ui:
        S(t,'options',ui);S(t,'factory',u.FbxFactory())
        if replace:S(t,'replace_existing_settings',True)
    tools.import_asset_tasks([t]);a=u.load_asset(folder+'/'+name);assert a,(file,name,G(t,'imported_object_paths'));return a
def create(name):
    path=mp+'/'+name
    if eal.does_asset_exist(path):return u.load_asset(path)
    a=tools.create_asset(name,mp,u.Material,u.MaterialFactoryNew());assert a;assets.append(a);return a
def node(m,k,x,y):return ml.create_material_expression(m,getattr(u,'MaterialExpression'+k),x,y)
def prop(n,output,p):assert ml.connect_material_property(n,output,getattr(u.MaterialProperty,p)),p
def scalar(m,name,value,x,y):
    n=node(m,'ScalarParameter',x,y);S(n,'parameter_name',name);S(n,'default_value',value);return n
def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
material={}
for name,sp in sorted(spec.items()):
    m=create('M_StdRail_'+name);material[name]=m
    if ml.get_num_material_expressions(m)>0:
        print('HOE STANDARD MATERIAL REUSE',name);continue
    for kind in ('BaseColor','Normal','Roughness'):
        f=src/'Textures'/('T_'+name+'_'+kind+'.png')
        if not f.exists():continue
        n='T_StdRail_'+name+'_'+kind;path=base+'/Textures/'+n
        t=u.load_asset(path) if eal.does_asset_exist(path) else imp(f,base+'/Textures',n)
        assert isinstance(t,u.Texture2D)
        if kind=='Normal':
            S(t,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);S(t,'srgb',False);S(t,'flip_green_channel',True);sam='SAMPLERTYPE_NORMAL';out='RGB';pm='MP_NORMAL'
        elif kind=='Roughness':
            S(t,'compression_settings',u.TextureCompressionSettings.TC_MASKS);S(t,'srgb',False);sam='SAMPLERTYPE_MASKS';out='R';pm='MP_ROUGHNESS'
        else:S(t,'srgb',True);sam='SAMPLERTYPE_COLOR';out='RGB';pm='MP_BASE_COLOR'
        n=node(m,'TextureSample',-700,{'BaseColor':-300,'Normal':-50,'Roughness':200}[kind]);S(n,'texture',t);S(n,'sampler_type',getattr(u.MaterialSamplerType,sam));prop(n,out,pm);assets.append(t)
    if not (src/'Textures'/('T_'+name+'_BaseColor.png')).exists():
        tint=node(m,'VectorParameter',-650,-300);S(tint,'parameter_name','Tint');rgb=[linear(x) for x in sp['base_srgb']];S(tint,'default_value',u.LinearColor(*rgb,1));prop(tint,'RGB','MP_BASE_COLOR')
        if name in ('Lamp','RedLamp','VeinIndicator'):
            strength=scalar(m,'Glow',2.5 if name=='Lamp' else .8,-650,-100)
            mul=node(m,'Multiply',-350,-100);assert ml.connect_material_expressions(tint,'RGB',mul,'A');assert ml.connect_material_expressions(strength,'',mul,'B');prop(mul,'','MP_EMISSIVE_COLOR')
    if not (src/'Textures'/('T_'+name+'_Roughness.png')).exists():prop(scalar(m,'Roughness',sp['roughness'],-650,200),'','MP_ROUGHNESS')
    prop(scalar(m,'Metallic',sp['metallic'],-650,400),'','MP_METALLIC')
    if name=='Glass':
        S(m,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);S(m,'two_sided',True)
        S(m,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        prop(scalar(m,'Opacity',.2,-650,600),'','MP_OPACITY')
    ml.recompile_material(m);assets.append(m)
    print('HOE STANDARD MATERIAL',name,ml.get_num_material_expressions(m))
def expected(part,sign):
    lo,hi=part['bounds_world_m'];p=part['pivot_m']
    a=[100*(lo[i]-p[i]) for i in range(3)];b=[100*(hi[i]-p[i]) for i in range(3)]
    if sign<0:a[1],b[1]=-b[1],-a[1]
    return a,b
def bounds_error(mesh,part,sign):
    a,b=expected(part,sign);q=mesh.get_bounding_box()
    v=[q.min.x,q.min.y,q.min.z];z=[q.max.x,q.max.y,q.max.z]
    return max(abs(x-y) for x,y in zip(a+b,v+z))
def ui_for(scale,force,yaw):
    ui=u.FbxImportUI()
    for k,v in (('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,k,v)
    d=G(ui,'static_mesh_import_data')
    for k,v in (('combine_meshes',True),('import_uniform_scale',scale),('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',force),('import_rotation',u.Rotator(yaw=yaw)),('auto_generate_collision',False),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):S(d,k,v)
    return ui
settings=None;signs={1,-1};total=0
for family,m in man.items():
    folder=base+'/Meshes/'+family
    for part in m['parts']:
        name=part['name'];path=folder+'/'+name
        file=src/part['file'];assert file.is_file(),file
        mesh=u.load_asset(path) if eal.does_asset_exist(path) else None
        if not mesh or min(bounds_error(mesh,part,s) for s in signs)>.6:
            # One readback calibration for import scale and axis on a new asset only.
            trials=[settings] if settings else [(1.,True,90.)] # fresh legacy import: measured native X->-Y, yaw +90 restores declared X-forward
            for cfg in trials:
                mesh=imp(file,folder,name,ui_for(*cfg),replace=eal.does_asset_exist(path))
                errs={s:bounds_error(mesh,part,s) for s in signs}
                print('HOE STANDARD FBX CHECK',family,name,cfg,errs,mesh.get_bounding_box())
                if min(errs.values())<=.6:
                    settings=cfg;break
            else:raise RuntimeError(('FBX bounds do not match measured local manifest',family,name,errs))
        opts={s for s in signs if bounds_error(mesh,part,s)<=.6}
        assert opts,(family,name,signs,[(s,bounds_error(mesh,part,s)) for s in signs])
        signs=opts
        used=[];slots=G(mesh,'static_materials')
        for i,slot in enumerate(slots):
            choices=(str(G(slot,'material_slot_name')),str(G(slot,'imported_material_slot_name')))
            key=next((x for x in choices if x in material),None)
            assert key,(family,name,choices)
            mesh.set_material(i,material[key]);used.append(key)
        assert set(used)==set(part['material_slots']),(family,name,used,part['material_slots'])
        # Complex query surface for exact railhead and the separate cab shell; no hull auto-generated.
        if name in ('SM_StdTrack_Rail4m','SM_StdLoco_232_Body'):
            try:
                bs=G(mesh,'body_setup');S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                assert str(G(bs,'collision_trace_flag')).endswith('CTF_USE_COMPLEX_AS_SIMPLE') or G(bs,'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
                print('HOE STANDARD COMPLEX COLLISION',name)
            except Exception as e:raise RuntimeError(('Required exact rail/cab mesh collision setup failed',name,repr(e)))
        assets.append(mesh);total+=1
        print('HOE STANDARD MESH PASS',family,name,'err cm',min(bounds_error(mesh,part,s) for s in signs),'slots',used)
assert len(signs)==1,('Ambiguous axis calibration',signs)
sign=next(iter(signs))
V=u.Vector
def vec(v):return V(v[0]*100,v[1]*100*sign,v[2]*100)
def getmesh(f,n):
    m=u.load_asset(base+'/Meshes/'+f+'/'+n);assert m,(f,n)
    return m
for f in manifest_names:
    m=man[f];loco=f=='Locomotive_232';name='DA_StdRail_'+f;folder=base+'/Definitions';path=folder+'/'+name
    if eal.does_asset_exist(path):D=u.load_asset(path)
    else:
        factory=u.DataAssetFactory();S(factory,'data_asset_class',u.HOEStandardRailDefinition)
        D=tools.create_asset(name,folder,u.HOEStandardRailDefinition,factory)
    assert D
    S(D,'locomotive',loco);S(D,'body',getmesh(f,next(e['name'] for e in m['parts'] if e['name'].endswith('_Body'))))
    S(D,'gauge_cm',143.5);S(D,'axle_load_tonnes',16.)
    pin=m['length_pin_to_pin_m']*50;S(D,'front_pin_cm',pin);S(D,'rear_pin_cm',pin)
    bg=sorted(m['bogies'],key=lambda x:x['pivot_m'][0],reverse=True);assert len(bg)==2
    S(D,'front_kingpin_cm',100*bg[0]['pivot_m'][0]);S(D,'rear_kingpin_cm',-100*bg[1]['pivot_m'][0])
    S(D,'wheel_radius_cm',82. if loco else bg[0]['wheel_radius_m']*100)
    if loco:
        S(D,'seat',vec(m['cab']['driver_pose_capsule_center_m']));S(D,'entry',vec(m['cab']['entry_position_m']))
    else:
        S(D,'front_wheel',getmesh(f,bg[0]['wheel_names'][0]));S(D,'rear_wheel',getmesh(f,bg[1]['wheel_names'][0]))
        links=[e['name'] for e in m['parts'] if '_Coupler_' in e['name']]
        S(D,'front_coupler',getmesh(f,next(n for n in links if n.endswith('Front'))));S(D,'rear_coupler',getmesh(f,next(n for n in links if n.endswith('Rear'))))
    wheels={a['part']:a['radius_m'] for a in m.get('driving_axles',[])}
    bog={a['name']:a for a in m['bogies']}
    for b in bog.values():
        for n in b['wheel_names']:wheels[n]=b['wheel_radius_m']
    rods={a['part']:a for a in m.get('rods',[])};parts=[]
    for e in m['parts']:
        n=e['name']
        if loco and n.endswith('_Body'):continue
        P=u.HOEStandardRailRenderPart();S(P,'mesh',getmesh(f,n));S(P,'pivot',vec(e['pivot_m']))
        role=u.HOEStandardRailRenderRole.FIXED
        if n in wheels:role=u.HOEStandardRailRenderRole.WHEELSET;S(P,'wheel_radius_cm',100*wheels[n])
        elif n in bog:role=u.HOEStandardRailRenderRole.BOGIE
        elif n in rods:
            r=rods[n];conn='ConnectingRod' in n;role=u.HOEStandardRailRenderRole.CONNECTING_ROD if conn else u.HOEStandardRailRenderRole.SIDE_ROD
            center=m['driving_axles'][-1 if conn else 0]['center_m'];p0=r['pin_base_m']
            S(P,'crank_base',V((p0[0]-center[0])*100,0,(p0[2]-center[2])*100));S(P,'wheel_radius_cm',82.)
            if conn:S(P,'crosshead',vec(r['idle_crosshead_m']))
        S(P,'role',role);parts.append(P)
    S(D,'parts',parts);assets.append(D)
    print('HOE STANDARD DEFINITION',f,len(parts),pin)
# Original independent low steam whistle source, spatialized for the full-size family.
audio=base+'/Audio';aname='SA_StandardSteamWhistle'
att=u.load_asset(audio+'/'+aname) if eal.does_asset_exist(audio+'/'+aname) else tools.create_asset(aname,audio,u.SoundAttenuation,u.SoundAttenuationFactory())
assert att
settings_at=G(att,'attenuation');S(settings_at,'attenuate',True);S(settings_at,'spatialize',True)
S(settings_at,'attenuation_shape_extents',V(1500,0,0));S(settings_at,'falloff_distance',18000.)
S(att,'attenuation',settings_at);assets.append(att)
for n in ('SFX_StandardSteamWhistle_Single','SFX_StandardSteamWhistle_Double'):
    f=src/'Audio'/(n+'.wav');assert f.is_file(),f
    wave=u.load_asset(audio+'/'+n) if eal.does_asset_exist(audio+'/'+n) else imp(f,audio,n)
    assert wave and wave.get_class().get_name()=='SoundWave'
    S(wave,'attenuation_settings',att);assets.append(wave)
    assert abs(G(wave,'duration')-(1.3 if n.endswith('Single') else 2.22))<.1
    print('HOE STANDARD WHISTLE',n,G(wave,'duration'))
for a in {x.get_path_name():x for x in assets}.values():assert eal.save_loaded_asset(a,False),a
dest=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_27_StandardArtImport.json')
dest.write_text(json.dumps({'y_sign':sign,'fbx_settings':settings,'assets':total,'families':manifest_names},indent=2),encoding='utf-8')
print('HOE STANDARD ART IMPORT PASS',total,'parts',len(material),'materials','Y sign',sign,'FBX',settings)
