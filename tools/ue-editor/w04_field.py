"""Local west-map batches for the three Zasevye landmarks. UE centimetres."""
import time,math,importlib,random,json,traceback
from math import *
from pathlib import Path
from place_w05_detail import actors,editor,world,dirty,root,u,commit
from place_w05_travel import current
ws=u.get_editor_subsystem(u.UnrealEditorSubsystem)
folder=root/'Saved/Zasevye'
kit='/Game/HOE/World/West/Zasevye'
eal=u.EditorAssetLibrary
def load(k):return json.loads((folder/(k+'.json')).read_text(encoding='utf-8'))
def save(k,v):(folder/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False),encoding='utf-8')
def xyz(p):return [round(float(c),3) for c in (p.x,p.y,p.z)]
def run(task):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if task=='folio':yield from pit_folio()
    if task=='landing':yield from catchway()
    if task=='piers':yield from pierlevels()
    if task=='beachtest':yield from beachtest()
    if task=='tune':yield from tune()
    if task=='truth':yield from check_works()
    if task=='glints':yield from pit_glow()
    if task=='fishery':yield from fishery()
    if task=='pastures':yield from make_pastures()
    if task=='midtrips':yield from pit_middle()
    if task=='steads':yield from outland()
    if task=='threshold':yield from threshold()
    if task=='scree':yield from pit_scree()
    if task=='coach':yield from stagecoach()
    if task=='steam':yield from frames('Steam')
    if task=='platform':yield from inspect_post(world)
    if task=='deeptrip':yield from pit_trip(5)
    if task=='firsttrip':yield from pit_trip()
    if task=='incline':yield from plant()
    if task=='depots':yield from departures()
    if task=='close04':yield from closedown()
    if task=='estate':yield from rural_finish()
    elif task=='ruralcheck':yield from pit_check(True)
    elif task=='portrait':yield from frames('Pit')
    elif task=='verifyfinal':yield from proof()
    elif task=='soil':yield from paving()
    elif task=='collar':yield from cut_back()
    elif task=='anchors':yield from adit_anchors()
    elif task=='cranes':yield from lots(['fittings'])
    elif task=='spelunk':yield from pit_play()
    elif task=='walkcut':yield from galleries()
    elif task=='sorting':yield from sorting()
    elif task=='lifting':yield from lots(['derricks'])
    elif task=='seams':yield from lots(['strata','shingle','burdens'])
    elif task=='reserve':yield from exclusion()
    elif task=='climbdown':yield from lots(['hollow_v2'])
    elif task=='windowtest':yield from window_test()
    elif task=='harvest':yield from acreage()
    elif task=='hollow':yield from hollow()
    elif task=='window':yield from reveal()
    elif task=='sink':yield from deepen()
    elif task=='shafttest':yield from pit_check()
    elif task=='dip':yield from dip()
    elif task=='deepcheck':yield from pit_validate('deep_cut')
    elif task=='ridge':yield from lots(['fangs'])
    elif task=='verifybowl':yield from pit_validate()
    elif task=='excavate':yield from excavation()
    elif task=='fertile':yield from parcel_survey()
    elif task=='bore':yield from pit_survey()
    elif task=='look':yield from bearings()
    elif task=='finalize':yield from finishing()
    elif task=='treads':yield from stairscheck()
    elif task=='haul':yield from pit_walk()
    elif task=='audit':yield from audit_paths(world)
    elif task=='expand':yield from streets2()
    elif task=='suburbs':yield from suburbs()
    elif task=='ride':yield from pit_test()
    elif task=='pit':yield from pit()
    elif task=='rig':yield from rig()
    elif task=='household':yield from house_of_baron()
    elif task=='mineral':yield from mineral()
    elif task=='finish':yield from finish_city()
    elif task=='underpin':yield from underpin()
    elif task=='woods':yield from plants(True)
    elif task=='climb':yield from playtest(True)
    elif task=='play':yield from playtest()
    elif task=='cliffs':yield from works()
    elif task=='crosswalk':yield from barony(['terrace','portal'])
    elif task=='probe':yield from probe(world)
    elif task=='wards':yield from town()
    elif task=='halls':yield from barony(['terrace','portal','warehouses','smelting'])
    elif task=='bank':yield from treeline()
    elif task=='camps':yield from camps()
    elif task=='hill':yield from castle_grid()
    elif task=='keep':yield from frames('Keep')
    elif task=='workshop':yield from workshop()
    elif task=='isolate':yield from isolate()
    elif task=='plants':yield from plants()
    elif task=='trails':yield from tracks_to_sites()
    elif task=='tint':yield from glaze()
    elif task=='ruin':yield from hamlet()
    elif task=='seed':yield from landforms()
    elif task=='pre':yield from frames('Before')
    elif task=='scan':yield from survey()

def survey():
    data={}
    raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple)else raw
    keys={str(d.get_editor_property('label')) for d in ds}
    names={k for k in keys if k.startswith(('P1_','P2_','P3_','J1_','C1_','M1_','M2_','M3_','G1_','G2_','G3_','Shard_','W04_'))}
    print('Z04_LABELS',len(names),sorted(names)[:6])
    cur=current(names)
    for k in names & cur.keys():
        a=cur[k];pos=xyz(a.get_actor_location())
        mesh=a.get_components_by_class(u.StaticMeshComponent)
        instances={}
        for c in mesh:
            if not c.static_mesh:continue
            label=c.static_mesh.get_name()
            if isinstance(c,u.InstancedStaticMeshComponent):
                pts=[]
                for i in range(c.get_instance_count()):
                    p=c.get_instance_transform(i,True)
                    if isinstance(p,tuple):p=p[1]
                    pts.append(xyz(p.translation)+[round(p.rotation.rotator().yaw,3)])
                instances[label]=pts
            else:instances[label]=None
        center,extent=a.get_actor_bounds(False,True)
        data[k]=[pos,a.get_actor_rotation().yaw,a.get_class().get_name(),instances,xyz(center),xyz(extent),xyz(a.get_actor_scale3d()),a.get_package().get_path_name()]
    save('survey_latest' if (folder/'survey.json').exists()else 'survey',data)
    print('Z04_INVENTORY',len(data),[(k,v[0]) for k,v in data.items() if k.startswith('Shard_') and len(k)==8])
    yield

def sites():
    d=load('survey')
    q={}
    for i,k in enumerate(['P1','P2','P3'],2):
        x,y,z=d['Shard_%02d_Roots'%i][0];t=d[k+'_VeinCut_01'][1]-112.5
        q[k]=[x,y,z,t]
    x,y,z=next(iter(d['J1_Campfire'][3].values()))[0][:3]
    q['J1']=[x,y,z,158.2]
    return q
def point(site,p):
    x,y,z,t=site
    a,b,h=p;c=cos(radians(t));s=sin(radians(t))
    return [x+100*(a*c-b*s),y+100*(a*s+b*c),z+100*h]
def view(site,eye,at):
    p=point(site,eye)
    dx,dy,dz=[v-u0 for u0,v in zip(p,point(site,at))]
    return u.Vector(*p),u.Rotator(yaw=degrees(atan2(dy,dx)),pitch=degrees(atan2(dz,hypot(dx,dy))))
def frames(prefix):
    s=sites();save('sites',s)
    print('Z04_SITES',s)
    plans=[('Ring','P1',(139,25,102),(9,2,6),67),('Lane','P1',(51,-1,3),(0,0,9),86),('Cross','P2',(105,-63,47),(43,4,8),81),('Licence','P3',(133,-73,56),(48,6,9),68),('Copper','J1',(22,20,10),(0,0,2),67),('Dale','P1',(298,-120,142),(1,0,0),77)]
    v=load('survey')['C1_StoneGate_01'];s['C']=[*v[0],v[1]]
    if prefix in ('Keep','Town','Baron','Hold'):
        plans=[('Summit','C',(186,-146,114),(-30,0,6),68),('Slope','C',(459,80,224),(62,9,-14),76),('Land','C',(722,-672,464),(76,1,-7),69),('Toll','C',(47,0,7),(-8,0,5),81)]
    if prefix in ('Baron','Vault','Hold'):
        if prefix=='Vault':plans=[]
        plans.extend([('Roofs','C',(284,-204,90),(63,4,-8),67),('Rampart','C',(108,-131,29),(-52,0,9),67),('Gate','C',(233,-1,-25),(188,2,-20),72),('Aisle','C',(188,1,-24.4),(133,0,-23),81),('Furnace','C',(116,30,-21),(148,47,-22),79),('Trade','C',(149,-24,-23),(170,-39,-24),79),('Stairs','C',(126,-13.21,-24.66),(166,-13,-15),77),('Market','C',(235,2,-31.9),(236,50,-31),76)])
    if prefix.startswith('Land'):
        from w04_domain import ring,portal,CX,CY
        plans=[('Rock','C',(344,464,139),(-74,85,4),69),('Cut','C',(1081,1,285),(896,-254,-155),72),('Grade','C',(927,-209,-78),(909,-311,-228),85),('Overview','C',(860,461,407),(470,-126,-24),89),('Grain','C',(972,-302,334),(-74,-831,-95),78),('Bottom','C',(916,-237,-266),(CX,CY,-298),85)]
        for i in range(5):
            j,n=portal(i)
            plans.append(('Shaft%d'%i,'C',ring(j,-5,2.658),ring(j,8,2.354),79))
        if prefix=='LandFinal':
            for j,(x,y,z,t) in enumerate(load('granges')):plans.append(('Bailiff%d'%j,'C',(x+47,y+66,z+26),(x,y,z+2),71))
    if prefix=='City':
        plans=[('Main','C',(846,-321,285),(230,0,-12),64),('Lower','C',(639,164,45),(403,-14,-47),76),('Gardens','C',(387,-285,46),(170,-89,-23),73),('Freight','C',(286,175,4),(159,85,-20),72),('Adit','C',(265,102,-35),(197,100,-28),67),('Ore','C',(206,102,-30),(151,96,-28),75),('Hoist','C',(173,90,-30.7),(150,84,-28),84),('Flue','C',(151,34,-24.3),(151,68,-24),69),('High','C',(405,437,217),(143,15,-9),61),('Market','C',(235,2,-31.9),(236,50,-31),76),('Yard','C',(32,-39,31),(-38,1,6),79)]
    if prefix=='Household':
        plans=[('Manor','C',(71,-62,61),(-37,0,8),66),('Court','C',(26,1,7),(-75,0,11),79),('Range','C',(18,53,8),(-30,47,2),77),('Hall','C',(-71,2,2),(-101,0,5),83),('Entry','C',(61,-2,4),(25,1,6),79)]
    if prefix=='Hold':
        plans.extend([('Towers','C',(185,175,63),(-46,0,9),67),('Ridge','C',(-258,-271,96),(-27,-2,7),63),('Arcade','C',(214,-8,-31.79),(215,-49,-32),73),('Casting','C',(150.7,30,-24.4),(144,50,-23.5),82),('Parade','C',(2,28,2.1),(19,-4,2),84)])
    if prefix in ('Final','Camp'):
        for k,r in load('camps').items():s['X'+k]=r['site']
        if prefix=='Camp':plans=[]
        plans.extend([('Survey','XP1',(-51,-25,34),(0,0,1.4),65),('Tents','XP2',(-11,1,2.1),(8,6,1.52),79),('Field','XP3',(-32,41,21),(-2,3,1),77),('Span','P2',(1058,-45,1),(1015,0,-20),60),('Deck','P2',(988,0,-18.31),(1034,1,-18),78)])
    if prefix=='Pit':
        plans=[('Crown','C',(954,-425,292),(925,-302,-121),71),('Steps','C',(966,-421,199),(931,-302,-138),69),('Drift','C',(879,-288,-59),(909,-233,-211),85),('Workers','C',(960,-487,-58),(917,-448,-93),78)]
    if prefix=='Winch':
        import w04_domain as b
        plans=[]
        for i,k in [(0,'One'),(4,'Five')]:
            bot,up,t,x,run,bridge=b.incline(i)
            s[k]=[*point(s['C'],bot),s['C'][3]+t]
            s[k+'T']=[*point(s['C'],up),s['C'][3]+t]
            plans.extend([(k+'Head',k+'T',(13,-13,10),(0,0,1.12),64),(k+'Wagon',k+'T',(4.49,1.21,1.63),(0,0,1.23),77),(k+'Mine',k,(6,1.34,2),(run,0,1.6),69),(k+'Loading',k,(run-6,1.36,1.86),(run,0,1.51),78)])
        plans.extend([('Faces','C',(909,-276,-96),(991,-218,-139),81),('Bench','C',(945,-387,-4),(875,-297,-168),74)])
    if prefix=='Fisher':
        s.update(load('fieldsites'))
        plans=[('Cove','M3',(-65,76,45),(8,-2,2),73),('Rack','M1',(25,-62,4),(20,-72,1.3),67),('Market','M1',(-13,6,2.38),(-21,0,1.73),73),('Boats','M1',(-98,-9,21),(-26,12,1),69)]
    if prefix=='Folds':
        plans=[]
        for k,r in load('croftwork').items():
            s[k]=load('fieldsites')[k]
            x,y,z=r['centre'];t=r['yaw']
            s['Y'+k]=[*point(s[k],(x,y,z)),t]
            plans.append((k,'Y'+k,(-77,-42,45),(8,0,1.3),67))
        plans+=[('Ford','C',(1064,-1124,-80),(1041,-1179,-103),65),('Toll','C',(1012,-1261,-58),(1041,-1183,-108),70),('Rim','C',(964,-460,215),(912,-264,-110),69),('Wall','C',(917,-312,-91),(1008,-193,-139),77)]
    if prefix in ('Steam','Haul'):
        import w04_domain as b
        plans=[]
        for i,k in [(0,'Lower'),(4,'Deep'),(2,'Middle')]:
            bot,up,t,x,run,bridge=b.incline(i)
            s[k]=[*point(s['C'],bot),s['C'][3]+t]
            s[k+'T']=[*point(s['C'],up),s['C'][3]+t]
            plans.extend([(k+'View',k+'T',(10,-10,7),(0,0,2),67),(k+'Cart',k+'T',(5.8,-1.23,1.76),(-.5,0,1.28),77),(k+'Face',k,(2,.5,2.38),(run,0,1.8),71)])
        plans.extend([('Crown','C',(977,-493,223),(923,-300,-112),72),('Drops','C',(918,-297,-59),(1031,-222,-139),85)])
    if prefix=='Coach':
        plans=[('Bridge','C',(1073,-1133,-80),(1041,-1178,-103),65),('Towards','C',(1090,-1221,260),(1550,-1932,-93),71),('Start','C',(593,-54,-61),(609,-4,-93),70)]
        sta=load('depots')['Station_castle']
        s['S']=[*sta[0],sta[1]]
        plans.extend([('Yard','S',(13,-52,19),(-13,-12,0),67),('Arrival','S',(-33,-19,1.8),(-33,-3,2),72)])
    rt=u.RenderingLibrary.create_render_target2d(world,1296 if prefix=='Pit' else 1600,1440 if prefix=='Pit' else 896,u.TextureRenderTargetFormat.RTF_RGBA8)
    if prefix.startswith('Land') or prefix=='Pit':
        x,y,z,t,pitch=load('look')
        ws.set_level_viewport_camera_info(u.Vector(x,y,z),u.Rotator(yaw=t,pitch=pitch))
    else:ws.set_level_viewport_camera_info(*view(s['P1'],(121,-40,74),(7,0,6)))
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*s['P1'][:3]),transient=True)
    try:
        cap=cam.capture_component2d
        for key,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True).items():cap.set_editor_property(key,v)
        pp=cap.get_editor_property('post_process_settings')
        pp.set_editor_property('override_auto_exposure_bias',True);pp.set_editor_property('auto_exposure_bias',1.77)
        cap.set_editor_property('post_process_settings',pp);cap.set_editor_property('post_process_blend_weight',1.)
        for k,r,p,q,fov in plans:
            cap.set_editor_property('fov_angle',fov)
            cam.set_actor_location_and_rotation(*view(s[r],p,q),False,True)
            for _ in range(6 if prefix.startswith("Land") or prefix in ('Fisher','Winch') else 13):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(folder),prefix+k+'.png')
            print('Z04_VIEW',prefix+k)
    finally:actors.destroy_actor(cam)


def usekit():
    import w04_craft
    a=importlib.reload(w04_craft)
    if not eal.does_directory_exist(kit):eal.make_directory(kit)
    a.init()
    path=kit+'/M_W04_Rhythm'
    if not eal.does_asset_exist(path):
        import dress_borpassazh_level as base
        from w06_downs import expr
        m=eal.duplicate_asset(a.art.pal['Nightglass'].get_path_name().split('.')[0],path)
        out=expr(m,"""
        float phase=Tick*1.9634954+Place.x*.00059+Place.y*.00087+Place.z*.0015;
        float beat=pow(saturate(.5+.5*sin(phase)),5.);
        float veins=.68+.32*cos(Place.x*.041-Place.y*.017+Place.z*.035);
        return float3(.073,.86,1.08)*veins*(.38+3.45*beat);
        """,u.CustomMaterialOutputType.CMOT_FLOAT3,'Vein pulse, 3.2 seconds',-254,970,
        Tick=base._expr(m,u.MaterialExpressionTime,-743,909),Place=base._expr(m,u.MaterialExpressionWorldPosition,-743,1114))
        assert u.MaterialEditingLibrary.connect_material_property(out,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
        u.MaterialEditingLibrary.recompile_material(m);assert eal.save_loaded_asset(m,False)
    a.setup()
    return a
def publish(name,m):
    from w04_craft import art
    path=kit+'/SM_W04_'+name
    if eal.does_asset_exist(path):return u.load_asset(path)
    dy,slots=art.base.to_dynamic(m)
    missing=[k for k in slots if not art.pal.get(k)]
    assert dy.get_triangle_count() and not missing,missing
    opt=u.GeometryScriptCreateNewStaticMeshAssetOptions();opt.enable_recompute_normals=False
    u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dy,path,opt)
    sm=u.load_asset(path)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[art.pal[k] for k in slots];opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False;opt.enable_recompute_tangents=True;opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dy,sm,opt,u.GeometryScriptMeshWriteLOD())
    sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(sm,False)
    print('Z04_MESH',name,dy.get_triangle_count(),len(slots))
    return sm

def spawn(cls,key,p,t=0):
    a=actors.spawn_actor_from_class(cls,u.Vector(*p),u.Rotator(yaw=t))
    assert a
    a.set_actor_label(key);a.set_editor_property('tags',['HOE_W04_Zasevye','W04'])
    a.set_editor_property('is_spatially_loaded',False)
    a.set_folder_path('West/Zasevye')
    return a
def piece(cur,batch,key,p,t,sm,solid=False,limit=90000):
    a=cur.get(key)
    if not a:
        a=spawn(u.StaticMeshActor,key,p,t)
        cur[key]=a
    else:
        assert a.actor_has_tag('HOE_W04_Zasevye') and a.get_package().get_path_name() not in dirty()
        a.modify();a.set_actor_location_and_rotation(u.Vector(*p),u.Rotator(yaw=t),False,True)
    c=a.static_mesh_component;c.modify();c.set_static_mesh(sm)
    if key.endswith(('avenues','footings','gardens','terrace','bailey')):c.set_editor_property('receives_decals',False)
    c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
    c.set_editor_property('ld_max_draw_distance',float(limit))
    batch.append(a)
    return c
def existing(cur,k,before):
    a=cur[k]
    info=load('survey')[k]
    assert a.get_package().get_path_name()==info[7] and info[7] not in before,k
    return a
def retire(cur,batch,k,before):
    a=existing(cur,k,before);a.modify()
    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
        c.modify();c.set_hidden_in_game(True,True);c.set_visibility(False,True)
        c.set_collision_profile_name('NoCollision')
    batch.append(a)
def landforms():
    a=usekit()
    before=dirty();s=sites()
    for i,k in enumerate(['P1','P2','P3']):
        yield
        rock=publish(k+'_Seed',a.shell(i))
        yield
        cable=publish(k+'_Roots',a.roots(i,k))
        yield
        key='Shard_%02d'%(i+2)
        cur=current({key,key+'_Roots',k+'_VeinRun'})
        batch=[]
        for label,sm in [(key,rock),(key+'_Roots',cable)]:
            obj=existing(cur,label,before);c=obj.static_mesh_component
            assert c.static_mesh.get_name() in set(load('survey')[label][3])|{sm.get_name()},label
            obj.modify();c.modify();c.set_static_mesh(sm)
            obj.set_actor_scale3d(u.Vector(1,1,1))
            obj.set_actor_location_and_rotation(u.Vector(*s[k][:3]),u.Rotator(yaw=s[k][3]),False,True)
            c.set_collision_profile_name('BlockAll' if label==key else 'NoCollision')
            batch.append(obj)
        retire(cur,batch,k+'_VeinRun',before)
        commit(batch,before)
        print('Z04_SHARD',k,xyz(cur[key].get_actor_location()),dirty()-before)
        yield
    yield from frames('Seed')

def retrofit(cur,batch,k,before,sm):
    a=existing(cur,k,before)
    c,=a.get_components_by_class(u.InstancedStaticMeshComponent)
    assert c.static_mesh.get_name() in set(load('survey')[k][3])|{sm.get_name()},k
    a.modify();c.modify();c.set_static_mesh(sm);batch.append(a)
def hamlet():
    a=usekit();s=sites();before=dirty()
    models=[]
    for i in range(5):
        models.append(publish('BurntHouse%d'%i,a.house(i)))
        yield
    wreck=publish('SuspendedCart',a.airborne());yield
    fence=publish('Quarantine',a.enclosure());yield
    pulley=publish('Reel',a.instrument());yield
    houses=next(iter(load('survey')['P1_RuinHouse'][3].values()))
    names=['W04_Husk%02d'%j for j in range(len(houses))]
    extras=['P1_RuinHouse','P1_Debris','W04_Drift']
    cur=current(set(names+extras+[k+'_'+obj for k in ('P1','P2','P3') for obj in ('BrassFence','Tripod')]))
    batch=[]
    for k in ('P1','P2','P3'):
        retrofit(cur,batch,k+'_BrassFence',before,fence)
        retrofit(cur,batch,k+'_Tripod',before,pulley)
    retire(cur,batch,'P1_RuinHouse',before)
    retire(cur,batch,'P1_Debris',before)
    piece(cur,batch,'W04_Drift',s['P1'][:3],s['P1'][3],wreck,False,147000)
    variations=[3,0,1,2,4,0,2,3,1,4,0,3,2,1,0]
    q=random.Random(6103)
    for j,(x,y,z,t)in enumerate(houses):
        piece(cur,batch,names[j],(x,y,z-3),t+q.uniform(-5.3,5.3),models[variations[j]],True,245000)
    commit(batch,before)
    print('Z04_HOUSES',len(batch),dirty()-before)
    yield from frames('House')


def meadow(k,cx,cy,span):
    from w06_downs import setprops,expr
    import dress_borpassazh_level as base
    name='M_W04_Sward_'+k
    if eal.does_asset_exist(kit+'/'+name):return u.load_asset(kit+'/'+name)
    tex='T_W04_'+k
    if not eal.does_asset_exist(kit+'/'+tex):
        task=u.AssetImportTask()
        setprops(task,filename=str(folder/(tex+'.tga')),destination_path=kit,automated=True,replace_existing=False,save=False)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=u.load_asset(kit+'/'+tex)
    setprops(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,
        address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
        never_stream=True,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert eal.save_loaded_asset(tex,False)
    old=base.MAT_DIR
    try:
        base.MAT_DIR=kit;m=base._new_material(name)
    finally:base.MAT_DIR=old
    setprops(m,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,material_domain=u.MaterialDomain.MD_DEFERRED_DECAL)
    E=base._expr;ty=u.CustomMaterialOutputType
    p=E(m,u.MaterialExpressionWorldPosition,-1554,-310)
    bounds='return (Pos.xy-float2(%.2f,%.2f))/%.2f+.5;'%(cx,cy,span)
    uv=expr(m,bounds,ty.CMOT_FLOAT2,'W04 world space',-1311,164,Pos=p)
    mask=E(m,u.MaterialExpressionTextureSample,-1018,179,texture=tex,sampler_type=base._sampler(tex))
    base._link(uv,mask,'UVs')
    t=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
    grit=E(m,u.MaterialExpressionTextureObject,-997,-329,texture=t,sampler_type=base._sampler(t))
    albedo="""
    float2 w=Pos.xy*.01;
    float2 t=mul(float2x2(.801,-.599,.599,.801),w);
    float2 warp=Texture2DSample(Grit,GritSampler,t/113.).rg-.49;
    float a=Texture2DSample(Grit,GritSampler,w/29.7+warp*.56).r;
    float b=Texture2DSample(Grit,GritSampler,t/7.15+.19*warp).g;
    float c=Texture2DSample(Grit,GritSampler,w/1.82+.08*warp).b;
    float d=Texture2DSample(Grit,GritSampler,t/.49).r;
    float v=Site+.16*(warp.x+warp.y)+.137*(a-.46)+.138*(b-.48);
    float3 scar=lerp(float3(.047,.036,.027),float3(.093,.082,.059),smoothstep(.2,.72,b+.26*warp.x));
    float3 green=lerp(float3(.042,.078,.042),float3(.105,.128,.043),smoothstep(.28,.61,v+.16*(c-.52)));
    float3 hay=float3(.208,.146,.055);
    float3 earth=lerp(scar,green,smoothstep(.103,.302,v+.19*(c-.46)));
    earth=lerp(earth,hay,smoothstep(.50,.83,v+.23*(b-.5)+.19*(c-.46)));
    return earth*(.48+1.47*smoothstep(.19,.85,a*.29+b*.26+c*.26+d*.19));
    """
    opacity="""
    float heightCM=(Bounds.g*256.+Bounds.b)*(25800./257.)-6200.;
    return saturate(Bounds.r)*(.942-.942*smoothstep(12.,57.,abs(Pos.z-heightCM)));
    """
    color=expr(m,albedo,ty.CMOT_FLOAT3,'Sward, hay and charred glass',-499,-380,Pos=p,Grit=grit,Site=(mask,'A'))
    alpha=expr(m,opacity,ty.CMOT_FLOAT1,'Exclude above ground',-465,233,Pos=p,Bounds=mask)
    for n,key in [(color,u.MaterialProperty.MP_BASE_COLOR),(alpha,u.MaterialProperty.MP_OPACITY)]:
        assert u.MaterialEditingLibrary.connect_material_property(n,'',key)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def glaze(castle=False):
    before=dirty()
    for k,(cx,cy,span) in load('atlasC' if castle else 'atlas').items():
        mat=meadow(k,cx,cy,span)
        yield
        label='W04_Sward_'+k
        a=current({label}).get(label)
        if not a:a=spawn(u.DecalActor,label,(cx,cy,4000))
        assert a.actor_has_tag('HOE_W04_Zasevye') and a.get_package().get_path_name() not in before
        a.modify();c=a.get_component_by_class(u.DecalComponent);c.modify()
        a.set_actor_rotation(u.Rotator(pitch=-90),False)
        c.set_editor_property('decal_size',u.Vector(10600,span*.5,span*.5))
        c.set_editor_property('fade_screen_size',0.)
        c.set_editor_property('sort_order',3)
        c.set_decal_material(mat)
        commit([a],before)
        print('Z04_MEADOW',k,mat.get_name())
        yield
    if not castle:yield from frames('Meadow')

def tracks_to_sites():
    a=usekit();s=sites();before=dirty()
    for k in ('P2','P1','P3','J1'):
        label='W04_Byway_'+k
        batch=[]
        if k=='P2':
            bridge=publish('OakCrossing',a.footbridge())
            yield
        path=publish('Holloway_'+k,a.lane(k))
        yield
        cur=current({label,'W04_OakCrossing'})
        if k=='P2':
            piece(cur,batch,'W04_OakCrossing',point(s[k],(1016.5,0,-20.18)),s[k][3],bridge,True,198000)
        piece(cur,batch,label,s[k][:3],s[k][3],path,False,137000)
        commit(batch,before)
        print('Z04_LANE',k,len(batch),dirty()-before)
        yield
    yield from inspectdeck(world)
def inspectdeck(w):
    from w06_way import shot
    s=sites()['P2'];bad=[];samples=[];gap=0
    for v in (-1.13,0,1.13):
        last=None
        for i in range(-109,110):
            x=i*.25
            px,py,pz=point(s,(1016.5+x,v,-20.18))
            z,name=shot(w,px,py,top=pz+230,bottom=pz-300)
            if z is None or (abs(x)<26.499 and name!='W04_OakCrossing'):bad.append([x,v,z,name])
            if z is not None and last is not None:gap=max(gap,abs(z-last))
            last=z
            samples.append([x,v,z,name])
        yield
    save('deck_'+w.get_name(),samples)
    print('Z04_DECK',len(samples),'failed',len(bad),bad[:2],'step',gap)

def plants(extras=False,regions=None):
    from w06_downs import setprops
    from build_west_banks import mesh_entry
    from place_w05_detail import groups
    spec={'Oaks':(1430,'GaleOak0 GaleOak1 GaleOak1 GaleOak2'),'Alders':(1350,'Carr0 Carr1 Carr2'),
        'Hazel':(624,'Coppice0 Coppice0 Coppice1 Coppice2'),'Grass':(175,'Fescue0 Fescue1 Fescue2 Fescue3 Fescue3 Fescue4 Fescue5'),
        'Bent':(212,'Bent0 Bent0 Bent1 Bent2'),'Briar':(315,'Briar0 Briar1'),'Shale':(379,'Slate0 Slate1'),
        'Heads':(186,'Bell3 Bell3 Bell2 Bell3 Bell0 Fescue5')}
    before=dirty()
    if extras=='Harvest':
        spec.update({crop:(142,'Croft'+crop+'0 Croft'+crop+'1')for crop in ('Oats','Rye','Wheat')})
    for index,k in enumerate(regions if regions else ['Fringes'] if extras=='Fringes' else ['Demesne','Sheaves'] if extras=='Harvest' else ['Orchards'] if extras=='Marches' else ['Castle','CampP1','CampP2','CampP3'] if extras else sites()):
        key='W04_PCG_'+('Castle' if k in ('Orchards','Demesne') else k)
        data=load('seed_'+k)
        layers={tag:pair for tag,pair in spec.items() if tag in data}
        name='PCG_W04_'+k
        path=kit+'/'+name
        if not eal.does_asset_exist(path):
            g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,kit,u.PCGGraph,u.PCGGraphFactory())
            setprops(g,use_hierarchical_generation=False)
            for i,(tag,(end,models)) in enumerate(layers.items()):
                pts=[]
                for j,(x,y,z,az,t,pitch,roll) in enumerate(data[tag]):
                    p=u.PCGPoint()
                    p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=az,pitch=pitch,roll=roll),scale=u.Vector(t,t,t))
                    p.density=1.;p.seed=71268+index*337+i*31+j*48371
                    pts.append(p)
                a,c=g.add_node_of_type(u.PCGCreatePointsSettings)
                setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
                b,c=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
                c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
                models=models.split()
                entries=[mesh_entry('/Game/HOE/World/West/Violet/SM_W06_'+j,models.count(j),end,i<3)for j in sorted(set(models))]
                setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
                setprops(c,seed=4217+i)
                for j,node in enumerate([a,b]):
                    node.set_node_position(171+440*j,i*251)
                    setprops(node,node_title=tag+[' seed',' foliage'][j])
                assert g.add_edge(a,'Out',b,'In')
                yield
            g.force_notification_for_editor()
            assert eal.save_loaded_asset(g,False)
        g=u.load_asset(path)
        assert len(g.get_editor_property('nodes'))==2*len(layers)
        loc=[row[:3]for rows in data.values()for row in rows]
        cur=current({key})
        v=cur.get(key)
        if not v:
            lo=[min(d)-1800 for d in zip(*loc)];hi=[max(d)+1800 for d in zip(*loc)]
            v=spawn(u.PCGVolume,key,[(a+b)/2 for a,b in zip(lo,hi)])
            v.set_actor_scale3d(u.Vector(1,1,1));_,e=v.get_actor_bounds(False)
            v.set_actor_scale3d(u.Vector(*[(a-b)*.5/d for a,b,d in zip(hi,lo,[e.x,e.y,e.z])]))
            c=v.get_editor_property('pcg_component')
            c.set_editor_property('generation_trigger',u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
            c.set_editor_property('is_component_partitioned',False)
            v.get_component_by_class(u.BrushComponent).set_visibility(False,False)
        assert v.actor_has_tag('HOE_W04_Zasevye')
        c=v.get_editor_property('pcg_component')
        if c.get_graph()!=g or not c.get_editor_property('generated'):
            assert v.get_package().get_path_name() not in before
            v.modify();c.modify()
            if c.get_editor_property('generated') and c.get_graph()!=g:
                c.cleanup_local(True)
                end=time.monotonic()+80
                while c.get_editor_property('generated'):
                    assert time.monotonic()<end
                    yield
                yield
            c.set_graph(g);c.generate(True)
            end=time.monotonic()+80
            while not c.get_editor_property('generated') or sum(groups(v).values())!=len(loc):
                assert time.monotonic()<end,groups(v)
                yield
            for _ in range(5):yield
            commit([v],before)
        counts=groups(v)
        assert sum(counts.values())==len(loc)
        print('Z04_PCG',k,len(loc),len(counts))
        save(key,counts)
        yield
    if not extras and not regions:yield from frames('Grass')


def isolate():
    # UE switches on instanced rendering when assigning the new fence and hoist.
    # Give them private copies so those switches are not needed in W06.
    slots=['WaterOak','SmokeLarch','Pitch','PortGreenCopper','PortDampStone']
    clay={};batch=[]
    for tag in slots:
        orig='/Game/HOE/World/West/Violet/M_W06_'+tag
        new=kit+'/M_W04_'+tag
        if not eal.does_asset_exist(new):
            m=eal.duplicate_asset(orig,new)
            assert m
            m.set_editor_property('used_with_instanced_static_meshes',True)
            u.MaterialEditingLibrary.recompile_material(m)
            assert eal.save_loaded_asset(m,False)
        clay[orig]=u.load_asset(new)
        yield
    assert eal.save_loaded_asset(u.load_asset(kit+'/M_W04_Rhythm'),False)
    for name in ('Quarantine','Reel'):
        sm=u.load_asset(kit+'/SM_W04_'+name)
        sm.modify()
        for i in range(sm.get_num_sections(0)):
            mat=sm.get_material(i)
            if not mat:continue
            k=mat.get_path_name().split('.')[0]
            if k in clay:sm.set_material(i,clay[k])
        assert eal.save_loaded_asset(sm,False)
        print('Z04_ISM',name,[sm.get_material(i).get_name()for i in range(sm.get_num_sections(0)) if sm.get_material(i)])
        yield
    print('Z04_RELOAD',u.EditorLoadingAndSavingUtils.reload_packages.__doc__ if hasattr(u.EditorLoadingAndSavingUtils,'reload_packages')else 'no reload')
    yield


def workshop():
    a=usekit()
    before=dirty()
    models={}
    for name,builder in [('Record',a.writing),('Incision',a.seep),('Condenser',a.condenser)]+[('Bivouac%d'%i,lambda i=i:a.pavilion(i)) for i in range(4)]:
        models[name]=publish(name,builder())
        yield
    changes={'J1_Still_01':'Condenser'}
    for n in load('survey'):
        if not n.startswith(('P1_','P2_','P3_','J1_')):continue
        if n.split('_')[1] in ('LicenceDesk','ForgerDesk'):changes[n]='Record'
        if '_VeinCut_' in n:changes[n]='Incision'
        if '_ExpeditionTent_' in n:changes[n]='Bivouac%d'%(([2,1,2]if n.startswith('J1')else [0,1])[int(n[-1])-1])
    cur=current(set(changes));batch=[]
    for n,name in changes.items():
        obj=existing(cur,n,before)
        c,=obj.get_components_by_class(u.StaticMeshComponent)
        assert c.static_mesh.get_name() in set(load('survey')[n][3])|{models[name].get_name()},n
        obj.modify();c.modify();c.set_static_mesh(models[name])
        c.set_editor_property('override_materials',[])
        if name in ('Incision','Record'):c.set_relative_scale3d(u.Vector(1,1,1))
        batch.append(obj)
    commit(batch,before)
    print('Z04_WORKSHOP',len(batch),dirty()-before)
    yield


def castle_grid():
    from w06_way import shot
    from collections import Counter
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    rows=[];hit=Counter()
    for x in range(-200,701,5):
        row=[]
        for y in range(-440,441,5):
            a,b,z=point(s,(x,y,0))
            top,key=shot(world,a,b,18200,-5800)
            hit[key]+=1;row.append([top,key])
        rows.append(row)
        if x%50==0:yield
    print('Z04_CASTLE',hit.most_common(7))
    save('castle_grid',[s,rows])
    yield

def glow(cur,batch,label,p,power=19,r=612):
    if label in cur:return
    obj=spawn(u.PointLight,label,p)
    c=obj.get_component_by_class(u.PointLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_light_color(u.LinearColor(1.,.452,.17,1.))
    c.set_intensity(float(power));c.set_cast_shadows(False)
    for key,value in [('attenuation_radius',float(r)),('max_draw_distance',17500.),('source_radius',21.)]:c.set_editor_property(key,value)
    batch.append(obj)
def camps():
    a=usekit();before=dirty()
    publish('Assay',a.assay())
    yield
    for k,data in load('camps').items():
        mesh,unit,lamps=a.expedition(k)
        lab=publish('Fieldwork_'+k,mesh)
        yield
        site=data['site']
        base='W04_Survey_'+k
        names=[base]+[base+'_'+n+'_%02d'%j for j,(n,p,t)in enumerate(unit)]+[base+'_Lantern_%02d'%j for j in range(len(lamps))]
        cur=current(set(names));batch=[]
        piece(cur,batch,base,site[:3],site[3],lab,True,86200)
        for j,(n,p,t)in enumerate(unit):
            sm=u.load_asset(kit+'/SM_W04_'+n)
            assert sm
            piece(cur,batch,names[j+1],point(site,p),site[3]+t,sm,True,153000 if n.startswith('Bivouac')else 43400)
        for j,p in enumerate(lamps):
            glow(cur,batch,base+'_Lantern_%02d'%j,point(site,p))
        commit(batch,before)
        print('Z04_OUTPOST',k,len(batch),dirty()-before)
        save('layout_'+k,unit)
        yield
    yield from frames('Camp')


def treeline():
    from place_w05_detail import groups
    key='W04_PCG_Riverbanks'
    v=current({key})[key]
    c=v.get_editor_property('pcg_component');old=c.get_graph()
    path=kit+'/PCG_W04_CrossingBanks'
    if old.get_path_name().startswith(path):return
    assert old.get_name()=='PCG_W04_Riverbanks'
    before=dirty();assert v.get_package().get_path_name() not in before
    count=sum(groups(v).values());edits=[];cleared=[]
    s=sites()['P2']
    x0,y0,z0=point(s,(1016.5,0,-20.18));t=radians(s[3]);co=cos(t);si=sin(t)
    def hit(p,r):
        x,y=(p.x-x0)/100,(p.y-y0)/100
        return abs(x*co+y*si)<59 and abs(x*si-y*co)<r
    for i,node in enumerate(old.get_editor_property('nodes')):
        cfg=node.get_settings()
        if not isinstance(cfg,u.PCGCreatePointsSettings):continue
        radius=[10.3,4.,4.,6.1][i//4]
        pts=cfg.get_editor_property('points_to_create')
        ok=[pt for pt in pts if not hit(pt.transform.translation,radius)]
        if len(pts)!=len(ok):
            cleared.append((i,len(pts)-len(ok)))
            edits.append((i,ok))
        yield
    print('Z04_TREES',count,cleared)
    if not edits:return
    assert sum(n for i,n in cleared)<100
    if not eal.does_asset_exist(path):
        g=eal.duplicate_asset(old.get_path_name().split('.')[0],path)
        for i,points in edits:g.get_editor_property('nodes')[i].get_settings().set_editor_property('points_to_create',points)
        g.force_notification_for_editor()
        assert eal.save_loaded_asset(g,False)
    g=u.load_asset(path)
    v.modify();c.modify();c.cleanup_local(True)
    end=time.monotonic()+80
    while c.get_editor_property('generated'):
        assert time.monotonic()<end
        yield
    yield
    c.set_graph(g);c.generate(True)
    end=time.monotonic()+90
    while not c.get_editor_property('generated') or sum(groups(v).values())<count-100:
        assert time.monotonic()<end
        yield
    for _ in range(6):yield
    print('Z04_BANKS',count,sum(groups(v).values()))
    assert abs(sum(groups(v).values())-count)<100
    commit([v],before)
    yield from frames('Final')

def barony(part):
    a=usekit()
    import w04_hold
    b=importlib.reload(w04_hold)
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    before=dirty()
    for name in part:
        suffix='_Verge' if name=='terrace' else '_Mine' if name in ('scarp','basalt','strains') else '_Access' if name=='portal' else ''
        sm=publish('C1_'+name+suffix,getattr(b,name)())
        yield
        label='W04_Blackroot_'+name
        cur=current({label});batch=[]
        piece(cur,batch,label,s[:3],s[3],sm,True,{'smelting':41000,'warehouses':41000,'yards':61000,'scarp':126000,'strains':149000,'soffit':71900}.get(name,278000))
        commit(batch,before)
        print('Z04_KEEP',name,dirty()-before)
        yield

def streets():
    a=usekit();import w04_hold as b
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]];before=dirty()
    q=random.Random(43472);manifest=[]
    for i,(l,r,z,w,c) in enumerate(b.rows):
        for side in (-1,1):
            for rank in (-1,1):
                y=12.95+q.uniform(.35,2.4)
                if i==2 and side<0:y=24.28
                while y<w-6.12:
                    x=c+rank*(9.4+q.uniform(-.72,.89))
                    if i==0 and rank<0:x=55.8+q.uniform(-.23,.41)
                    if i==5 and rank>0:x=351.5+q.uniform(-.52,.74)
                    if not (i in (1,2) and side>0 and y>45 and x>=116):
                        style=q.choice([[1,4,0,5,7],[0,2,3,7,5],[0,2,4,5,7],[5,4,1,6,2],[6,0,1,2,3],[1,4,5,7]][i])
                        angle=rank*90+q.uniform(-5.4,5.4)
                        manifest.append([i,style,[x,y*side,z-.065],angle,q.uniform(.9,1.04)])
                    y+=q.uniform(11.45,14.23)
    names=['W04_Ward_%d_%03d'%(d[0],j)for j,d in enumerate(manifest)]
    cur=current(set(names))
    for j in range(0,len(names),12):
        batch=[]
        for i in range(j,min(j+12,len(names))):
            ward,style,p,t,scale=manifest[i]
            sm=u.load_asset('/Game/HOE/World/West/Violet/SM_W06_LivedHouse%d'%style)
            assert sm
            # Door is on local +Y. Use local overrides rather than change shared assets.
            c=piece(cur,batch,names[i],point(s,p),s[3]+t,sm,True,197000)
            batch[-1].set_actor_scale3d(u.Vector(scale,scale,scale))
            for n in range(c.get_num_materials()):
                mat=sm.get_material(n)
                if not mat:continue
                kind=mat.get_name().split('_')[-1]
                replace={'Verdigris':'PortCinder','Woad':'Marl','Clay':'PortRedEarth','Sailcloth':'PortDun','FadedBlue':'PortTarOak','Ochre':'PortDun'}
                if kind in replace:c.set_material(n,a.art.pal[replace[kind]])
        commit(batch,before)
        yield
    print('Z04_WARDS',len(names),dirty()-before)
    save('city',manifest)
    yield
def city_lamps():
    before=dirty();v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    spec=[]
    for i in range(4):
        x=126+i*17
        spec.extend([((x,47.51,-22.81),464,1225,True),((x,39.77,-24.18),238,966,True),
            ((x,-31,-24.31),74,920,False),((x,-50,-21.59),172,1323,False)])
    for x in [119,144,168,190]:
        for y in [-16,0,19]:
            spec.append(((x,y,-21.24),241,1532,False))
    for y in (-8.4,8.4,-21.6,21.6):spec.append(((196.31,y,-21.45),153,1013,True))
    names=['W04_Undercroft_Light_%02d'%j for j in range(len(spec))]
    cur=current(set(names));batch=[]
    for label,(p,power,r,hot)in zip(names,spec):
        if label in cur:continue
        glow(cur,batch,label,point(s,p),power,r)
        c=batch[-1].get_component_by_class(u.PointLightComponent)
        c.set_editor_property('max_draw_distance',24100.)
        c.set_light_color(u.LinearColor(1.,.232,.057,1.) if hot else u.LinearColor(.986,.708,.413,1.))
    commit(batch,before)
    print('Z04_LIGHTS',len(batch))
    yield
def town():
    yield from city_lamps()
    yield from streets()
    yield from frames('Town')


def routeset():
    import w04_hold as b
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    turn=[(121,0,b.F),(121,-13.2,b.F),(128,-13.2,b.F),(182,-13.2,-14.),(185.6,-13.2,-14.),(185.6,0,-14.)]
    trunk=[(x,0,h)for x,h in reversed(b.lower[1:])]+turn+[(x,0,h)for x,h in reversed(b.upper[:-1])]
    paths={'A':trunk,'Goods':[(153,0,b.F),(153,-43,b.F),(147,-44,b.F),(147,-48,b.F)],
        'Furnaces':[(151,0,b.F),(151,25,b.F),(165,25,b.F),(165,30,b.F)]}
    for i,(_,_,z,w,x)in enumerate(b.rows):
        for d in (-1,1):
            t=0
            paths[str(i)+'-'+str(d)]=[(x,t,z),(x,(w-5)*d,z)]
    return {k:[point(s,p)for p in path]for k,path in paths.items()}
def probe(w,hero=None):
    from w06_way import inspect_route
    path=routeset();log={}
    for k,pts in path.items():
        d=inspect_route(w,{k:pts},hero,step=34.)
        log[k]=d
        if d['errors']:print('Z04_OBSTACLE',k,len(d['errors']),d['errors'][:3])
        yield
    print('Z04_TRACE',sum(d['count']for d in log.values()),sum(len(d['errors'])for d in log.values()))
    save('passage'+('PIE'if hero else 'Edit'),log)


def works():
    yield from barony(['basalt','strains','crown'])
    yield from probe(world)
    yield from frames('Baron')


def playtest(citadel=False):
    from w06_wild import Visit
    class Inspection(Visit):
        def walk(self,w):
            from place_w05_detail import groups
            gs=u.GameplayStatics
            for _ in range(24):yield
            if gs.is_game_paused(w):gs.set_game_paused(w,False)
            hero=gs.get_player_pawn(w,0)
            if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
            r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
            v=hero.character_movement
            pc=gs.get_player_controller(w,0)
            stats={}
            def put(p,yaw):
                v.stop_movement_immediately()
                hero.set_actor_location(u.Vector(*p)+u.Vector(0,0,h+23.),False,True)
                v.set_movement_mode(u.MovementMode.MOVE_FALLING)
                pc.set_control_rotation(u.Rotator(yaw=yaw,pitch=-13.))
            def follow(label,pts,delay=11):
                dx,dy,_=[b-a for a,b in zip(pts[0],pts[1])]
                put(pts[0],degrees(atan2(dy,dx)))
                for _ in range(delay):yield
                start=gs.get_time_seconds(w);n=1;since=start;falls=0;steps=0;trace=[]
                for i in range(7400):
                    p=hero.get_actor_location()
                    delta=gs.get_time_seconds(w)
                    while n<len(pts)and hypot(pts[n][0]-p.x,pts[n][1]-p.y)<119:
                        n+=1;since=delta
                    if n>=len(pts):break
                    dx,dy=pts[n][0]-p.x,pts[n][1]-p.y
                    length=hypot(dx,dy)
                    if i%7==0:trace.append([n,*xyz(p),str(v.movement_mode)])
                    if v.movement_mode==u.MovementMode.MOVE_FALLING:falls+=1
                    if delta-since>7+dist(pts[n-1],pts[n])/240 or delta-start>105:break
                    if i%5==0:pc.set_control_rotation(u.Rotator(yaw=degrees(atan2(dy,dx)),pitch=-12.))
                    hero.add_movement_input(u.Vector(dx/length,dy/length,0),1.,True)
                    steps=i+1
                    yield
                v.stop_movement_immediately()
                stats[label]=[n,len(pts),xyz(hero.get_actor_location()),falls,round(gs.get_time_seconds(w)-start,2),steps]
                print('Z04_WALK',label,stats[label])
                save('journey_'+label,trace)
                save('journeys',stats)
            if citadel:
                route=routeset()['A'][6:]
                put(route[0],-78.)
                for _ in range(49):yield
                yield from probe(w,hero)
                yield from follow('Citadel',route)
                return
            s=sites()['P2'];deck=[point(s,(x,0,-20.18))for x in [986,1007,1026,1047]]
            put(deck[0],s[3])
            for i in range(57):yield
            yield from follow('Bridge',deck)
            allactors=gs.get_all_actors_with_tag(w,'HOE_W04_Zasevye')
            g={v.get_actor_label():sum(groups(v).values())for v in allactors if isinstance(v,u.PCGVolume)}
            print('Z04_LIVE',len(allactors),g)
            cuts={a.get_actor_label():xyz(a.get_actor_location())for a in gs.get_all_actors_of_class(w,u.load_class(None,'/Script/HOE.HoeVeinCut'))}
            src=load('survey');wanted={k:v[0]for k,v in src.items()if k.startswith(('P1_','P2_','P3_','J1_'))and '_VeinCut_'in k}
            print('Z04_CUTS',len(wanted),[k for k,p in wanted.items()if k not in cuts or dist(p,cuts[k])>2.])
            print('Z04_TRIAL',stats)
    assert not dirty() and not editor.is_in_play_in_editor()
    old=ws.get_level_viewport_camera_info()
    try:
        inspection=Inspection()
        while not inspection.done:yield
    finally:ws.set_level_viewport_camera_info(*old)
    print('Z04_STOP_PIE',dirty())


def records():
    before=dirty();s=sites()
    rec=load('survey')
    snap={k:v for k,v in rec.items()if k[:2] in s and ('_VeinCut_' in k or '_ForgerDesk_' in k or '_LicenceDesk_' in k)}
    cur=current(set(snap))
    for k,data in snap.items():
        obj=cur[k]
        assert dist(data[0],xyz(obj.get_actor_location()))<.1
        c,=obj.get_components_by_class(u.StaticMeshComponent)
        assert c.static_mesh.get_name() in ('SM_W04_Incision','SM_W04_Record')
    print('Z04_INTACT',len(snap),sum('_VeinCut_' in k for k in snap))
    for k,v in load('camps').items():
        px,py,az=v['rel']
        stop={'P1':-2,'P2':15,'P3':19}[k]
        route=[(v['site'],(0,0,.14),'Gather'),(v['site'],(-4.42,-3.381,.21),'Measure'),(v['site'],(7.11,-3.57,.14),'Distil'),(v['site'],(-13,0,.15),'Gate'),(v['site'],(-28,stop,.15),'Junction')]
        lane=load('lane_'+k)
        n=min(range(len(lane)),key=lambda i:dist(point(s[k],lane[i][:3]),point(v['site'],(-39,stop,0))))
        route+=[(s[k],p[:3],'Walk%02d'%j) for j,p in enumerate(lane[n::-20])]
        route.append((s[k],lane[0][:3],'Ring'))
        labels=['W04_FieldTeam_'+k+'_'+tag for _,_,tag in route]
        cur=current(set(labels));batch=[]
        for label,(basis,p,tag) in zip(labels,route):
            if label in cur:continue
            at=point(basis,p)
            if basis==v['site']:at[2]=basis[2]+100*(v['floor'][round(p[1])+45][round(p[0])+45]+.09)
            a=spawn(u.TargetPoint,label,at,s[k][3]+180)
            a.set_editor_property('tags',['HOE_W04_Zasevye','W04','Research.'+k,'Research.'+tag])
            batch.append(a)
        commit(batch,before)
        print('Z04_MARKERS',k,len(batch))
        yield
def underpin():
    yield from records()
    yield from barony(['soffit'])
    yield from probe(world)


def finish_city():
    yield from barony(['yards','scarp'])
    yield from probe(world)
    yield from glaze(True)
    yield from frames('Hold')
    yield from frames('Camp')
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    ws.set_level_viewport_camera_info(*view(s,(264,-228,107),(81,0,-8)))
    print('Z04_OVERVIEW',dirty())
    yield

def mineral():
    # The interactive cut uses its native PulseLight. Only the ambient roots have their own clock.
    mesh=u.load_asset(kit+'/SM_W04_Incision')
    dark=u.load_asset(kit+'/M_W04_PortGreenCopper')
    assert dark and mesh
    path=mesh.get_path_name().split('.')[0]
    assert path not in dirty()
    changed=0
    for i,slot in enumerate(mesh.get_editor_property('static_materials')):
        if mesh.get_material(i).get_name()=='M_W04_Rhythm':
            mesh.modify();mesh.set_material(i,dark);changed+=1
    if changed:assert eal.save_loaded_asset(mesh,False)
    print('Z04_PULSE',changed,[mesh.get_material(i).get_name() for i,slot in enumerate(mesh.get_editor_property('static_materials'))])
    yield
    from place_w05_detail import groups
    listed=[a for a in actors.get_all_level_actors()if a.actor_has_tag('HOE_W04_Zasevye')]
    patches={v.get_actor_label():sum(groups(v).values())for v in listed if isinstance(v,u.PCGVolume)}
    paths=[str(v.get_package().get_path_name())for v in listed]
    missing=[k for k in paths if not(root/'Content'/(k[6:]+'.uasset')).exists()]
    print('Z04_PACKAGES',len(listed),len(set(paths)),sum(patches.values()),missing[:4])
    save('inventory',dict(actors={v.get_actor_label():v.get_package().get_path_name()for v in listed},pcg=patches,missing=missing))
    assert len(set(paths))==len(listed)and not missing and not dirty()
    yield

def works_at_court(names):
    usekit()
    import w04_hold,w04_manor
    importlib.reload(w04_hold)
    b=importlib.reload(w04_manor)
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    before=dirty()
    for name in names:
        suffix='_V4' if name=='gardens'else '_V2' if name in ('avenues','gardenbase')else ''
        sm=publish('Court_'+name+suffix,getattr(b,name)())
        yield
        label='W04_Demesne_'+name
        cur=current({label});batch=[]
        piece(cur,batch,label,s[:3],s[3],sm,True,{'practice':55600,'freight':71900,'gardens':134000}.get(name,248000))
        commit(batch,before)
        print('Z04_RESIDENCE',name,dirty()-before)
        yield

def house_of_baron():
    usekit()
    import w04_hold,w04_manor
    importlib.reload(w04_hold)
    b=importlib.reload(w04_manor)
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    before=dirty()
    parts=['hall','bailey','practice','fortifications','flues']
    models=[]
    for name in parts:
        models.append(publish('Court_'+name,getattr(b,name)()))
        yield
    names={'W04_Demesne_'+x for x in parts}
    inventory=load('survey')
    old={k for k,a in inventory.items() if k.startswith('C1_')and (a[2]=='StaticMeshActor'and '_Well_'not in k or k in ['C1_StoneWall','C1_VeinRun'])}
    crown='W04_Blackroot_crown'
    cur=current(old|names|{crown});batch=[]
    for n in old|{crown}:
        if n!=crown:existing(cur,n,before)
        else:assert cur[n].actor_has_tag('HOE_W04_Zasevye')
        obj=cur[n];obj.modify()
        for c in obj.get_components_by_class(u.StaticMeshComponent):
            c.modify();c.set_visibility(False,True);c.set_hidden_in_game(True,True);c.set_collision_profile_name('NoCollision')
        batch.append(obj)
    for sm,name in zip(models,parts):
        piece(cur,batch,'W04_Demesne_'+name,s[:3],s[3],sm,True,61500 if name=='practice'else 256000)
    commit(batch,before)
    print('Z04_PALACE',sorted(old),dirty()-before)
    yield
    light=[(-78,0,8),(-89,0,8),(-99,0,8),(-70,-34,3),(-70,34,3),(-23,-29,3),(-23,28,3),(15,21,3),(34,0,6)]
    names=['W04_Hall_Lustre%d'%j for j in range(len(light))]
    batch=[];cur=current(set(names))
    for j,p in enumerate(light):glow(cur,batch,names[j],point(s,p),411 if j<3 else 126,1730 if j<3 else 930)
    commit(batch,before)
    print('Z04_HALL',len(batch))
    yield from frames('Household')


def pit():
    yield from barony(['terrace','basalt','scarp','strains'])
    yield from works_at_court(['cavern','escarpment'])
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    before=dirty();batch=[];cur=current(set())
    for i,(x,y) in enumerate([(136,100),(154,100),(178,100),(205,100),(219,100),(151,86),(151,71)]):
        glow(cur,batch,'W04_Adits_%02d'%i,point(s,(x,y,-28.43 if i<5 else -23.46)),251,1272)
    commit(batch,before)
    yield from rig()
def rig():
    usekit()
    import w04_manor
    b=importlib.reload(w04_manor)
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    name='W04_PitCage'
    motor='W04_Headgear'
    p=point(s,(151.5,85.,b.BASE+.032))
    sm=publish('Hoist',b.cage())
    yield
    cur=current({name,motor});base=dirty();batch=[]
    if not name in cur:
        c=piece(cur,batch,name,p,s[3],sm,True,40100)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        commit(batch,base)
        yield
    actor=cur[name]
    seqname='LS_W04_WindingGear'
    path=kit+'/'+seqname
    if not eal.does_asset_exist(path):
        seq=u.AssetToolsHelpers.get_asset_tools().create_asset(seqname,kit,u.LevelSequence,u.LevelSequenceFactoryNew())
    else:seq=u.load_asset(path)
    print('Z04_RIG',seq.get_name(),len(seq.get_bindings()),u.MovieSceneSequencePlaybackSettings())
    seq.set_display_rate(u.FrameRate(30,1))
    seq.set_playback_start(0);seq.set_playback_end(720)
    bind=seq.get_bindings()[0]if seq.get_bindings()else seq.add_possessable(actor)
    track=bind.get_tracks()[0]if bind.get_tracks()else bind.add_track(u.MovieScene3DTransformTrack)
    section=track.get_sections()[0]if track.get_sections()else track.add_section()
    section.set_range(0,720)
    channels=section.get_all_channels()
    print('Z04_TRACK',len(channels),str(channels[2].add_key.__doc__)[:116])
    for c,val in zip(channels,p+[0.,0.,s[3],1.,1.,1.]):c.set_default(val)
    height=channels[2]
    for key in height.get_keys():height.remove_key(key)
    for frame,offset in [(0,0),(162,0),(198,81),(312,584),(348,665),(522,665),(558,584),(672,81),(708,0),(720,0)]:
        height.add_key(u.FrameNumber(frame),p[2]+offset,interpolation=u.MovieSceneKeyInterpolation.LINEAR)
    assert eal.save_loaded_asset(seq,False)
    print('Z04_KEYED',len(height.get_keys()))
    settings=u.MovieSceneSequencePlaybackSettings()
    settings.set_editor_property('auto_play',True)
    loop=settings.get_editor_property('loop_count')
    loop.set_editor_property('value',-1)
    settings.set_editor_property('loop_count',loop)
    obj=cur.get(motor)
    if not obj:obj=spawn(u.LevelSequenceActor,motor,p)
    obj.modify();obj.set_sequence(seq);obj.set_editor_property('playback_settings',settings)
    commit([obj],base)
    print('Z04_HOIST',obj.get_actor_label(),dirty())
    yield

def pit_test():
    from w06_wild import Visit
    class Travel(Visit):
        def walk(self,w):
            from w06_way import shot
            gs=u.GameplayStatics
            for i in range(24):yield
            if gs.is_game_paused(w):gs.set_game_paused(w,False)
            who={a.get_actor_label():a for a in gs.get_all_actors_with_tag(w,'HOE_W04_Zasevye')}
            cage=who['W04_PitCage'];motor=who['W04_Headgear']
            v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
            actor=gs.get_player_pawn(w,0)
            if actor.get_attach_parent_actor():actor.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
            r,h=actor.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
            actor.character_movement.stop_movement_immediately()
            start=gs.get_time_seconds(w)
            p=cage.get_actor_location()
            actor.set_actor_location(p+u.Vector(0,0,h+25),False,True)
            actor.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
            print('Z04_RIDING',p,start,h)
            log=[];last=-5
            while gs.get_time_seconds(w)<start+29.:
                dt=gs.get_time_seconds(w)-start
                if dt-last>.19:
                    p=cage.get_actor_location();q=actor.get_actor_location()
                    log.append([round(dt,2),round(p.z,2),round(q.z-h,2),round(hypot(p.x-q.x,p.y-q.y),1)])
                    if len(log)%20==1:print('Z04_CAGE',log[-1])
                    last=dt
                yield
            save('trip',log)
            print('Z04_MINE_TRIAL',min(x[1]for x in log),max(x[1]for x in log),max(abs(x[1]-x[2]) for x in log[6:]),max(x[3]for x in log))
    assert not dirty() and not editor.is_in_play_in_editor()
    old=ws.get_level_viewport_camera_info()
    try:
        inspection=Travel()
        while not inspection.done:yield
    finally:ws.set_level_viewport_camera_info(*old)
    print('Z04_WINDING_END',dirty())


def suburbs():
    usekit()
    import w04_manor
    b=importlib.reload(w04_manor)
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    before=dirty()
    types=[u.load_asset('/Game/HOE/World/West/Violet/SM_W06_LivedHouse%d'%i)for i in range(8)]
    for i in range(8):
        types.append(publish('HouseOverlook%d'%i,b.lowerhouse(i)))
        yield
    blocks=load('blocks')
    names=['W04_Burgess_%03d'%j for j in range(len(blocks))]
    cur=current(set(names))
    for j in range(0,len(names),16):
        batch=[]
        for i in range(j,min(j+16,len(names))):
            style,base,t,scale,*_=blocks[i]
            p=point(s,base)
            p[2]-=4.
            piece(cur,batch,names[i],p,s[3]+t,types[style],True,107000)
            batch[-1].set_actor_scale3d(u.Vector(scale,scale,scale))
        commit(batch,before)
        yield
    print('Z04_SUBURB',len(names),dirty()-before)
    yield from works_at_court(['footings'])


def streets2():
    yield from barony(['terrace'])
    yield from works_at_court(['gardens','gardenbase','avenues'])
    yield from plants('Marches')
    yield from audit_paths(world)
    yield from frames('City')


def audit_paths(w):
    from w06_way import inspect_route,shot
    v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
    paths=routeset()
    for k,path in load('suburbways').items():
        paths[k]=[point(s,(x,y,z+.064))for x,y,t,b,l,z,r,h in path]
    for k,levels in {
        'Gallery':[(150.9,81.4,-26.5),(151.5,50,-26.5),(151.5,26,-26.5),(151.5,0,-26.5)],
        'Loader':[(158,100,-33.15),(158,85,-33.15),(155,85,-33.15)],
        'HighCourt':[(26,0,.114),(-93,0,.234),(-99,0,.234)],
        'StairHall':[(-70,9,.234),(-72,9,.234),(-89.316,9,6.83),(-91,9,6.83),(-91,18,6.83)],
        'Service':[(-5,0,.10),(-5,28.5,.08),(-19,28.5,.23)],
        'Guard':[(15,0,.10),(15,22,.231)],
        'Drill':[(1,0,.105),(1,42,.083),(-6,46,.156),(-6,57,.15)]}.items():
        paths[k]=[point(s,p)for p in levels]
    for x,z,w0 in ((104,-5,68),(146,-10,64),(236,-34,61),(289,-43.7,64),(343,-53.5,53)):
        data=min(load('orchard'),key=lambda row:abs(x-row[0][0]))
        from w04_manor import garden_end
        y,tail,h=garden_end(x,w0,data)
        paths['Garden%d'%x]=[point(s,(x,-w0+5.,z)),point(s,(x,y,z)),point(s,(x,tail,h+.13)),point(s,(x,tail-3.816,h-.243))]
    log={}
    for k,path in paths.items():
        d=inspect_route(w,{k:path},None,step=42.)
        log[k]=d
        if d['errors']:print('Z04_BAD',k,len(d['errors']),d['errors'][:2])
        yield
    print('Z04_STATUS',sum(d['count']for d in log.values()),sum(len(d['errors'])for d in log.values()))
    save('audit',log)


def pit_walk():
    from w06_wild import Visit
    class Travel(Visit):
        def walk(self,w):
            gs=u.GameplayStatics
            for i in range(25):yield
            if gs.is_game_paused(w):gs.set_game_paused(w,False)
            cage=next(a for a in gs.get_all_actors_with_tag(w,'HOE_W04_Zasevye') if a.get_actor_label()=='W04_PitCage')
            v=load('survey')['C1_StoneGate_01'];s=[*v[0],v[1]]
            actor=gs.get_player_pawn(w,0)
            if actor.get_attach_parent_actor():actor.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
            pc=gs.get_player_controller(w,0)
            r,h=actor.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
            actor.character_movement.stop_movement_immediately()
            pc.set_control_rotation(u.Rotator(yaw=s[3]+180,pitch=-14.))
            start=gs.get_time_seconds(w)
            p=point(s,(224,100,-33.1))
            actor.set_actor_location(u.Vector(*p)+u.Vector(0,0,h+25),False,True)
            actor.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
            low=s[2]-3312;high=low+665
            for _ in range(35):yield
            track=[(194,100),(158,100),(158,85),(151.5,85),(151.5,75),(151.5,61),(151.5,34),(151.5,24)]
            past=None;record=[];n=0;started=gs.get_time_seconds(w);falls=0
            lock=False
            while n<len(track):
                dt=gs.get_time_seconds(w)
                if dt-start>116 or dt-started>37:break
                p=actor.get_actor_location()
                z=cage.get_actor_location().z
                tx,ty,_=point(s,(*track[n],0))
                dx,dy=tx-p.x,ty-p.y
                d=hypot(dx,dy)
                if d<79:
                    print('Z04_WALKIN',n,round(dt-start,1),round(p.z-h,2),round(z,2))
                    n+=1;started=dt
                    if n in (3,4):
                        actor.character_movement.stop_movement_immediately()
                        lock=True
                    continue
                if actor.character_movement.movement_mode==u.MovementMode.MOVE_FALLING:falls+=1
                if n==3 and lock and past and past>low+.63 and z<=low+.63:lock=False
                if n==4 and lock and z>=high-.42:lock=False
                past=z
                if not lock:
                    pc.set_control_rotation(u.Rotator(yaw=degrees(atan2(dy,dx)),pitch=-12.))
                    actor.add_movement_input(u.Vector(dx/d,dy/d,0),1.,True)
                record.append([n,round(dt-start,2),*xyz(p),round(z,2)])
                yield
            actor.character_movement.stop_movement_immediately()
            save('freight_walk',record)
            print('Z04_FREIGHT',n,len(track),falls,record[-1])
    assert not dirty() and not editor.is_in_play_in_editor()
    old=ws.get_level_viewport_camera_info()
    try:
        inspection=Travel()
        while not inspection.done:yield
    finally:ws.set_level_viewport_camera_info(*old)
    print('Z04_MINE_END',dirty())


def stairscheck():
    yield from works_at_court(['gardens'])
    yield from audit_paths(world)


def finishing():
    yield from works_at_court(['gardens','revetments','frontages','regalia'])
    names={'W04_Demesne_'+key for key in ('bailey','footings','hall','regalia','practice')}
    cur=current(names);batch=[];before=dirty()
    for name in names:
        a=cur[name]
        assert a.actor_has_tag('HOE_W04_Zasevye')
        a.modify();c=a.static_mesh_component;c.modify();c.set_editor_property('receives_decals',False)
        if name.endswith(('frontages','regalia')):c.set_editor_property('ld_max_draw_distance',61200.)
        batch.append(a)
    commit(batch,before)
    yield from audit_paths(world)
    yield from frames('Household')
    yield from frames('City')
    yield from mineral()
    s=load('castle_grid')[0]
    ws.set_level_viewport_camera_info(*view(s,(101,-86,61),(-37,0,9)))
    print('Z04_FINISHED',dirty())
    yield

def bearings():
    p,r=ws.get_level_viewport_camera_info()
    print('Z04_EYE',xyz(p),r)
    save('look_current' if (folder/'look.json').exists()else 'look',[*xyz(p),r.yaw,r.pitch])
    print('Z04_NEAR',[(x.get_actor_label(),xyz(x.get_actor_location())) for x in actors.get_all_level_actors() if isinstance(x,u.LandscapeStreamingProxy) and abs(x.get_actor_location().x-p.x)<405000 and abs(x.get_actor_location().y-p.y)<405000])
    yield


def pit_survey(after=False):
    from w06_way import shot
    s=load('castle_grid')[0]
    rows=[]
    for y in range(-853600,-775200,800):
        for x in range(-2364800,-2264800,800):
            dx=(x-s[0])*.01;dy=(y-s[1])*.01;c=cos(radians(s[3]));b=sin(radians(s[3]))
            i,j=dx*c+dy*b,dy*c-dx*b
            if (i-922)**2/282**2+(j+264)**2/442**2>1.:continue
            z,k=shot(world,x,y,13000,-17500)
            rows.append([x,y,z,k])
        yield
    print('Z04_CORE_SAMPLE',len(rows),len([1 for x,y,z,k in rows if z==None]),{k for x,y,z,k in rows})
    save('rock_after' if after or (folder/'rock_before.json').exists() else 'rock_before',rows)


def parcel_survey():
    from w06_way import shot
    s=load('castle_grid')[0];rows=[];c=cos(radians(s[3]));b=sin(radians(s[3]))
    for y in range(-1038400,-784000,800):
        for x in range(-2370400,-2160000,800):
            dx=(x-s[0])*.01;dy=(y-s[1])*.01
            i,j=dx*c+dy*b,dy*c-dx*b
            if not ((-1250<i<835 and -1220<j<-274)or(-355<i<322 and 46<j<320)):continue
            z,k=shot(world,x,y,22000,-14500)
            rows.append([x,y,z,k])
        if y%2400==0:yield
    from collections import Counter
    print('Z04_PARCEL',len(rows),Counter(v[3]for v in rows).most_common(10))
    save('c1_plots',rows)


def excavation():
    from raise_w06_downs import grid_object,join
    from w06_way import shot
    import shutil
    key='LandscapeStreamingProxy_4_8_0'
    land,=[a for a in actors.get_all_level_actors()if a.get_actor_label()==key and isinstance(a,u.LandscapeStreamingProxy)]
    pkg=land.get_package().get_path_name()
    before=dirty();assert not before
    if (folder/'bench_saved.json').exists():return
    src=root/'Content'/(pkg[6:]+'.uasset')
    assert src.exists() and pkg.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/')
    rows=load('bench_cut')
    assert len(rows)==2077 and all(x%800==y%800==0 and -2335000<x<-2283000 and -830000<y<-792000 and -3370<z<1580 and 0<old-z<5660 for x,y,z,old in rows)
    def trace():
        out=[]
        for x,y,z,old in rows:
            zz,k=shot(world,x,y,11000,-8500)
            assert k==key,(x,y,zz,k)
            out.append((abs(zz-old),abs(zz-z)))
        return [max(v) for v in zip(*out)]
    initial=trace()
    if initial[1]<2:return
    assert initial[0]<1,initial
    backup=folder/('BeforePit_'+src.name)
    if not backup.exists():shutil.copy2(src,backup)
    print('Z04_DIG',key,initial,src.name,flush=True)
    assert u.HoeWorldBuilderLibrary.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',grid_object(),join(rows),[])
    for _ in range(8):yield
    print('Z04_DIG_PACKAGES',dirty()-before)
    delta=trace()
    print('Z04_DIG_RESULT',delta,pkg)
    assert delta[1]<2 and pkg in dirty()
    commit([land],before)
    save('bench_saved',dict(package=pkg,deviation=delta[1],backup=str(backup)))
    print('Z04_DIG_SAVED',dirty()-before)
    yield


def lots(names):
    usekit()
    import w04_domain,w04_works
    importlib.reload(w04_domain)
    b=importlib.reload(w04_works);b.pal()
    s=load('castle_grid')[0];before=dirty()
    for name in names:
        mesh=getattr(b,name)()
        sm=publish('Estate_'+name,mesh)
        yield
        label='W04_Estate_'+('workings'if name.startswith('hollow')else name)
        cur=current({label});batch=[]
        comp=piece(cur,batch,label,s[:3],s[3],sm,name not in ('fields','drove','shingle','strata','gravel'),310000 if name not in ('derricks','shingle','hedging') else 137000)
        comp.set_editor_property('receives_decals',False)
        commit(batch,before)
        print('Z04_ESTATE',name,dirty()-before)
        yield


def pit_validate(dataset='bench_cut'):
    key='LandscapeStreamingProxy_4_8_0'
    land,=[a for a in actors.get_all_level_actors()if a.get_actor_label()==key and isinstance(a,u.LandscapeStreamingProxy)]
    pkg=land.get_package().get_path_name()
    assert pkg.endswith('/3/IC/LCMH3047ZDQ68WX60XQL42')
    skip=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='W04_Ridges' or a.actor_has_tag('HOE_W04_Zasevye')]
    changed={(x,y):z for x,y,z,old in load(dataset)}
    diff=[];check=[];gaps=[]
    for x,y,z,k in load('rock_before'):
        if not k.startswith('Landscape'):continue
        r=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,12800),u.Vector(x,y,-25500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,skip,u.DrawDebugTrace.NONE,False)
        if isinstance(r,tuple):r=r[1]
        if not r:gaps.append((x,y));continue
        h=r.to_tuple()[4].z
        if (x,y)in changed:diff.append(abs(h-changed[x,y]))
        else:check.append(abs(h-z))
    print('Z04_VALIDATE',len(diff),max(diff),len(check),max(check),len(gaps))
    assert len(diff)==len(changed) and max(diff)<2 and max(check)<1 and not gaps
    if pkg in dirty():commit([land],dirty()-{pkg})
    save('bench_saved',dict(package=pkg,deviation=max(diff),controls=len(check),drift=max(check)))
    print('Z04_DIG_SAVED',dirty())
    yield
    yield from pit_survey(True)


def oldbed():
    a=current({'W04_Ridges'})['W04_Ridges'];sm=a.static_mesh_component.static_mesh
    d=u.DynamicMesh()
    cfg=u.GeometryScriptCopyMeshFromAssetOptions()
    u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm,d,cfg,u.GeometryScriptMeshReadLOD())
    print('Z04_BED_SIZE',d.get_triangle_count(),d.get_vertex_count(),sm.get_path_name(),a.get_actor_transform(),len(sm.get_editor_property('static_materials')))
    return a,sm,d


def dip():
    from w04_domain import radial,outline
    a,sm,d=oldbed();before=dirty()
    assert a.get_package().get_path_name()==load('survey')['W04_Ridges'][7]
    s=load('castle_grid')[0];ox,oy,oz=xyz(a.get_actor_location());t=radians(s[3])
    path=kit+'/SM_W04_DeepRim'
    if sm.get_path_name().startswith(path):return
    assert sm.get_name() in ('SM_W04_Ridges','SM_W04_MineralRim')
    pts=u.GeometryScript_List.convert_vector_list_to_array(d.get_all_vertex_positions(False)[1])
    moved=[]
    for i,p in enumerate(pts):
        x,y=(ox+p.x-s[0])*.01,(oy+p.y-s[1])*.01
        if hypot(x,y)>1500:continue
        r,theta=radial(x*cos(t)+y*sin(t),y*cos(t)-x*sin(t))
        r/=outline(1,theta)
        if r>189:continue
        floor=s[2]-35800+min(10700,max(0.,r-83)*151)
        f=min(1.,(189-r)/17.)
        if oz+p.z>floor:
            moved.append(i)
            assert d.set_vertex_position(i,u.Vector(p.x,p.y,p.z+(floor-oz-p.z)*f),True)[1]
    print('Z04_SEAM',len(moved),len(pts))
    assert 20<len(moved)<740
    model=u.load_asset(path)if eal.does_asset_exist(path)else eal.duplicate_asset(sm.get_path_name().split('.')[0],path)
    cfg=u.GeometryScriptCopyMeshToAssetOptions();cfg.emit_transaction=False
    cfg.enable_recompute_normals=False;cfg.enable_recompute_tangents=True
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(d,model,cfg,u.GeometryScriptMeshWriteLOD())
    assert model.get_num_triangles(0)==d.get_triangle_count()
    model.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(model,False)
    yield
    a.modify();c=a.static_mesh_component;c.modify();c.set_static_mesh(model)
    commit([a],before)
    yield
    yield from pit_survey(True)


def pit_check(final=False,ctx=None,pawn=None):
    import w04_domain
    from w06_way import inspect_route
    p=importlib.reload(w04_domain)
    s=load('castle_grid')[0]
    paths=p.lanes()
    if final:
        paths.update(load('cartways'))
        v=paths['LoadRoad']
        top=[(x,y,z+p.loading_surface(i,len(v)))for i,(x,y,z)in enumerate(v)]
        paths['LoadRoad']=[paths['Sacks'][-3],*top,p.ring(0,7),p.ring(0),p.ring(1)]
    report={}
    for k,path in paths.items():
        d=inspect_route(ctx or world,{k:[point(s,v)for v in path]},pawn,step=48. if k not in ('Sheaves','Sacks')else 81.)
        report[k]=d
        if d['errors']:print('Z04_LIP',k,len(d['errors']),d['errors'][:3])
        yield
    print('Z04_CARTCHECK',sum(d['count']for d in report.values()),sum(len(d['errors']) for d in report.values()))
    if ctx is not None:
        save('game_routes',report)
        return
    save('haulage',report)
    yield from frames('LandFinal'if final else 'Land')
    x,y,z,t,p=load('look')
    ws.set_level_viewport_camera_info(u.Vector(x,y,z),u.Rotator(yaw=t,pitch=p))


def deepen():
    from raise_w06_downs import grid_object,join
    from w04_domain import radial,outline
    import shutil
    s=load('castle_grid')[0];t=radians(s[3]);q=load('bench_saved')
    land,=[a for a in actors.get_all_level_actors()if a.get_actor_label()=='LandscapeStreamingProxy_4_8_0' and isinstance(a,u.LandscapeStreamingProxy)]
    pkg=land.get_package().get_path_name()
    assert pkg==q['package'] and not dirty()
    if (folder/'portal_cut.json').exists():return
    assert (folder/('BeforePit_'+Path(pkg).name+'.uasset')).exists()
    rows=[]
    for x,y,z,old in load('bench_cut'):
        a,b=(x-s[0])*.01,(y-s[1])*.01
        r,u0=radial(a*cos(t)+b*sin(t),b*cos(t)-a*sin(t));r/=outline(1,u0)
        h=-323+max(0.,r-88)*2.85+max(0.,r-139)*4.41
        rows.append([x,y,min(z,s[2]+100*h),old])
    assert len(rows)==2077 and min(v[2]for v in rows)>-23500
    save('deep_cut',rows)
    print('Z04_DEEP',len(rows))
    assert u.HoeWorldBuilderLibrary.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',grid_object(),join(rows),[])
    for _ in range(10):yield
    yield from pit_validate('deep_cut')


def reveal():
    from raise_w06_downs import grid_object
    from w04_domain import radial,outline
    s=load('castle_grid')[0];t=radians(s[3])
    land,=[a for a in actors.get_all_level_actors()if a.get_actor_label()=='LandscapeStreamingProxy_4_8_0' and isinstance(a,u.LandscapeStreamingProxy)]
    pkg=land.get_package().get_path_name()
    assert pkg==load('bench_saved')['package'] and not dirty()-{pkg}
    assert (folder/('BeforePit_'+Path(pkg).name+'.uasset')).exists()
    pts=[];strips=[];a0=None
    for x,y,z,old in load('deep_cut'):
        a,b=(x-s[0])*.01,(y-s[1])*.01
        r,u0=radial(a*cos(t)+b*sin(t),b*cos(t)-a*sin(t));r/=outline(1,u0)
        if r>=143:continue
        if not pts or pts[-1]!=[x-800,y]:strips.append([])
        strips[-1].append([x,y]);pts.append([x,y])
    assert 1680<len(pts)<2000 and len(strips)<70
    lines=[]
    for v in strips:
        l=u.HoeTrackStroke()
        l.set_editor_property('points',[u.Vector2D(*p) for p in (v if len(v)==1 else [v[0],v[-1]])])
        l.set_editor_property('half_width_cm',105.)
        l.set_editor_property('strength',1.)
        lines.append(l)
    print('Z04_WINDOW',len(pts),len(lines))
    save('hole_cells',pts)
    import dress_borpassazh_level as base
    target=kit+'/M_W04_PitEdge'
    if eal.does_asset_exist(target):mat=u.load_asset(target)
    else:
        mat=eal.duplicate_asset(land.get_editor_property('landscape_material').get_path_name().split('.')[0],target)
        mat.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
        mask=base._expr(mat,u.MaterialExpressionLandscapeVisibilityMask,-298,1350)
        assert base.mel.connect_material_property(mask,'',u.MaterialProperty.MP_OPACITY_MASK)
        base.mel.recompile_material(mat)
        assert eal.save_loaded_asset(mat,False)
        yield
    touched=[]
    for part in land.get_components_by_class(u.LandscapeComponent):
        center,extent,_=u.SystemLibrary.get_component_bounds(part)
        if abs(center.x+2309200)>extent.x+28400 or abs(center.y+811200)>extent.y+20600:continue
        if not part.get_editor_property('override_hole_material'):
            part.modify();part.set_editor_property('override_hole_material',mat)
        touched.append(part)
    print('Z04_WINDOW_MAT',dirty(),[part.get_name() for part in touched])
    assert 1<=len(touched)<=4
    for _ in range(10):yield
    assert all(part.get_editor_property('override_hole_material')==mat for part in touched)
    assert not dirty()-{pkg}
    if not (folder/'portal_cut.json').exists() and not (folder/'hole_repeat.json').exists():
        u.HoeWorldBuilderLibrary.cut_landscape_holes(world,grid_object(),lines,True)
        yield
    n=u.HoeWorldBuilderLibrary.cut_landscape_holes(world,grid_object(),lines,False)
    print('Z04_HOLE',n,dirty())
    save('hole_repeat',n)
    for _ in range(9):yield
    yield from window_test(pts,n)
def window_test(pts=None,n=1815):
    if pts is None:pts=load('hole_cells')
    land,=[a for a in actors.get_all_level_actors()if a.get_actor_label()=='LandscapeStreamingProxy_4_8_0' and isinstance(a,u.LandscapeStreamingProxy)]
    assert not dirty()-{load('bench_saved')['package']}
    # Only the editor's visibility channel hits the solid field used by the landscape sculpting tools.
    blocked=[];ctrl=[]
    ignore=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='W04_Ridges' or a.actor_has_tag('HOE_W04_Zasevye')]
    pset=set(tuple(p)for p in pts)
    for x,y in pts:
        if not all((x+i,y+j)in pset for i in (-800,800)for j in (-800,800)):continue
        h=u.SystemLibrary.line_trace_single(world,u.Vector(x+3,y+3,7500),u.Vector(x+3,y+3,-36100),u.TraceTypeQuery.TRACE_TYPE_QUERY2,False,ignore,u.DrawDebugTrace.NONE,False)
        if isinstance(h,tuple):h=h[1]
        if h:blocked.append([x,y,round(h.to_tuple()[4].z,3)])
        else:ctrl.append([x,y])
    print('Z04_OPEN',len(ctrl),len(blocked),blocked[:2],dirty())
    assert len(ctrl)>1400 and not blocked and n>=0
    before=dirty()
    targets=[a for a in actors.get_all_level_actors() if isinstance(a,(u.LandscapeStreamingProxy,u.Landscape)) and a.get_package().get_path_name() in before]
    assert all(v==land or isinstance(v,u.Landscape) and v.get_actor_location().x<0 for v in targets)
    commit(targets,set())
    save('portal_cut',dict(samples=len(ctrl),changed=n,packages=list(before)))
    print('Z04_VOID_SAVED',dirty())
    yield


def hollow():
    usekit()
    import w04_domain,w04_works
    p=importlib.reload(w04_domain)
    b=importlib.reload(w04_works)
    s=load('castle_grid')[0];before=dirty()
    for i in range(5):
        key='W04_Adit_%d_TemporaryEnd'%(i+1)
        batch=[];cur=current({key})
        model=publish('EndGate%d'%i,b.stop(i))
        piece(cur,batch,key,s[:3],s[3],model,True,88000.)
        j,n=p.portal(i)
        for k,r in enumerate([6,16]):
            glow(cur,batch,'W04_Lantern%d_%d'%(i,k),point(s,p.ring(j,r,3.825)),181,984.)
        commit(batch,before)
        yield
    yield from lots(['hollow_v2'])
    yield from pit_check()


def acreage():
    a=usekit()
    import w04_works
    b=importlib.reload(w04_works);b.pal()
    s=load('castle_grid')[0];before=dirty()
    for name,layers in [('Arable',['Rye','Oats','Wheat','Stubble','Plough']),('Cartway',['Cart','Rut'])]:
        m=a.Mesh(173)
        for k in layers:
            for tri in load('strip_'+k):
                pts=[(x-s[0],y-s[1],z-s[2])for x,y,z in tri]
                x,y,z=pts[0]
                m.face(k,pts,(x,y,z-15),.95)
            yield
        model=publish(name,m);label='W04_Demesne_'+name
        batch=[];cur=current({label})
        c=piece(cur,batch,label,s[:3],0,model,False,396000.)
        c.set_editor_property('receives_decals',False)
        commit(batch,before)
        yield
    keys=[];data=[]
    from w06_way import shot
    for i,(x,y,z,t)in enumerate(load('granges')):
        org=[*point(s,(x,y,z)),s[3]+t]
        rows=[('RidgeBarn'if i!=1 else 'InletBarn',11,-17,4,.21),('Crofter',-22,14,-13,.34),('CerealCart',-9,-6,9,.096)]
        if i!=1:rows.append(('RidgeMill'if i==0 else 'InletMill',-23,-17,7,.01))
        rows.extend([('HayRick',a,b,d,.01)for a,b,d in [(18,13,28),(22,15,49),(16,19,17),(-7,21,-45)]])
        for j,(asset,x0,y0,ang,offset)in enumerate(rows):
            pos=point(org,(x0,y0,0))
            zz,k=shot(world,pos[0],pos[1],12400,-10500)
            assert k.startswith('Landscape'),(k,i,j)
            pos[2]=zz+offset*100
            keys.append('W04_Grange_%02d_%d'%(i,j))
            data.append([pos,org[3]+ang,asset])
    cur=current(set(keys));batch=[]
    for key,(p,t,asset)in zip(keys,data):
        model=u.load_asset('/Game/HOE/World/West/Violet/SM_W06_'+asset)
        assert model,asset
        piece(cur,batch,key,p,t,model,True,168000.)
    commit(batch,before)
    print('Z04_STEADS',len(keys),load('strip_info'),dirty())
    yield from plants('Harvest')


def exclusion():
    from w06_downs import setprops
    key='Nature_West'
    a=current({key})[key]
    c=a.get_editor_property('pcg_component');base=c.get_graph()
    target=kit+'/PCG_W04_CrownLand'
    if base.get_path_name().startswith(target):return
    assert base.get_name()=='PCG_Weir_Nature_West'
    before=dirty();assert a.get_package().get_path_name() not in before
    pts=[]
    for i,(x,y,l,w) in enumerate(load('acre_mask')):
        assert -2460000<x<-2160000 and -1050000<y<-770000,(x,y)
        p=u.PCGPoint();p.bounds_min=u.Vector(-l,-w,-33500);p.bounds_max=u.Vector(l,w,33000)
        p.transform=u.Transform(location=u.Vector(x,y,0.));p.seed=467951+i
        p.steepness=1.;p.density=1.
        pts.append(p)
    if not eal.does_asset_exist(target):
        g=eal.duplicate_asset(base.get_path_name().split('.')[0],target)
        nodes=list(g.get_editor_property('nodes'))
        n,st=g.add_node_of_type(u.PCGCreatePointsSettings)
        n.set_node_position(-385,-1547);setprops(n,node_title='W04 fields, rock and open cut')
        setprops(st,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        count=0
        for node in nodes:
            if str(node.get_editor_property('node_title')) in ['W06 verges '+v for v in ['Oaks','OakTrunks','MidOaks','FarOaks','OakEdge','Meadow']]:
                assert g.add_edge(n,'Out',node,'Differences');count+=1
        assert count==6
        g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
        yield
    h=u.load_asset(target)
    crown_nodes=list(h.get_editor_property('nodes'))
    if len(crown_nodes)==130:
        import hashlib
        signature=[[n.get_name(),str(n.get_editor_property('node_title')),n.get_settings().get_class().get_name()]for n in crown_nodes]
        signature.remove(['CreatePoints_4','C1 H05 Meadow 000 001 porters','PCGCreatePointsSettings'])
        assert hashlib.sha256(json.dumps(sorted(signature)).encode()).hexdigest()=='eb3b6bb708e9c21014ef1b689b0faf66e25dc11461d2ff68b03c8bd6bbd079ce'
    else:
        assert len(crown_nodes)==129
    a.modify();c.modify();c.set_graph(h)
    for _ in range(14):yield
    commit([a],before)
    print('Z04_NO_SPROUTS',len(pts),dirty())


def sorting():
    yield from plants('Fringes')
    yield from pit_check(True)
    yield from mineral()


def pit_play(index=5,verify=False):
    import w04_domain
    from w06_wild import Visit
    p=importlib.reload(w04_domain)
    class Descent(Visit):
        def walk(self,w):
            gs=u.GameplayStatics
            for _ in range(20):yield
            if gs.is_game_paused(w):gs.set_game_paused(w,False)
            s=load('castle_grid')[0]
            a=gs.get_player_pawn(w,0)
            if a.get_attach_parent_actor():a.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
            pc=gs.get_player_controller(w,0)
            v=a.character_movement
            r,h=a.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
            trials=[('Level%d'%i,p.ring(p.portal(i)[0],-.9),p.ring(p.portal(i)[0],17.81))for i in range(5)]
            trials.append(('Bottom',p.ring(1200,-1.31),(p.CX,p.CY,-298.)))
            data=load('descent') if (folder/'descent.json').exists()else {}
            for key,src,dst in [trials[index]]:
                A=u.Vector(*point(s,src));B=u.Vector(*point(s,dst));dx,dy=B.x-A.x,B.y-A.y
                d=hypot(dx,dy);dx/=d;dy/=d
                pc.set_control_rotation(u.Rotator(yaw=degrees(atan2(dy,dx)),pitch=-12.))
                v.stop_movement_immediately()
                a.set_actor_location(A+u.Vector(0,0,h+16),False,True)
                v.set_movement_mode(u.MovementMode.MOVE_FALLING)
                for _ in range(19):yield
                start=gs.get_time_seconds(w);bad=0;zmax=0
                for _ in range(480):
                    pos=a.get_actor_location()
                    x,y=pos.x-A.x,pos.y-A.y
                    length=x*dx+y*dy;lateral=y*dx-x*dy
                    bad+=int(v.movement_mode!=u.MovementMode.MOVE_WALKING)
                    zmax=max(zmax,abs(pos.z-A.z-h))
                    if length>=d-68 or abs(lateral)>117 or gs.get_time_seconds(w)-start>16 or zmax>123:break
                    factor=max(-.41,min(.41,lateral/116))
                    a.add_movement_input(u.Vector(dx+dy*factor,dy-dx*factor,0),1.,True)
                    yield
                v.stop_movement_immediately()
                data[key]=dict(metres=round(length*.01,2),distance=round(d*.01,2),arrival=abs(length-d)<172 and abs(lateral)<90 and zmax<34,offFoot=bad,altitude=round((pos.z-h)/100,3),deviation=round(zmax,1),mode=str(v.movement_mode))
                print('Z04_STEP',key,data[key]);save('descent',data)
            print('Z04_DEEP_WALK',sum(t['arrival'] for t in data.values()),sum(t['offFoot'] for t in data.values()))
            if verify:yield from pit_check(True,w,a)
    old=ws.get_level_viewport_camera_info()
    try:
        inspection=Descent()
        while not inspection.done:yield
    finally:ws.set_level_viewport_camera_info(*old)
    print('Z04_MINE_END',dirty())


def galleries():
    import w04_domain
    p=importlib.reload(w04_domain)
    from w06_way import inspect_route
    s=load('castle_grid')[0]
    for k,path in p.lanes().items():
        d=inspect_route(world,{k:[point(s,v)for v in path]},step=38.)
        print('Z04_MINELANE',k,d['count'],len(d['errors']),d['errors'][:3])
        if d['errors']:return
        yield
    for i in [5,4,3,2,1,0]:
        assert not dirty()
        yield from pit_play(i)
        for _ in range(24):yield
        report=load('descent')
        entry=report.get('Bottom' if i==5 else 'Level%d'%i,{})
        if not entry.get('arrival') or entry.get('offFoot',1):break


def adit_anchors():
    import w04_domain as p
    s=load('castle_grid')[0];before=dirty()
    labels={'W04_Adit_%d_TemporaryEnd'%(i+1)for i in range(5)}
    names=['W04_Adit_%d_Continuation'%(i+1)for i in range(5)]
    cur=current(labels.union(names));batch=[];report=[]
    for i,name in enumerate(names):
        j,n=p.portal(i)
        gate='W04_Adit_%d_TemporaryEnd'%(i+1)
        assert cur[gate].actor_has_tag('HOE_W04_Zasevye')
        begin=point(s,p.ring(j,20.86))
        end=point(s,p.ring(j,48.86))
        length=dist(begin,end)
        dx,dy=(end[0]-begin[0])/length,(end[1]-begin[1])/length
        yaw=degrees(atan2(dy,dx))
        if not cur.get(name):
            a=spawn(u.TargetPoint,name,begin,yaw)
            a.set_editor_property('tags',['HOE_W04_Zasevye','W04','W04_MineContinuation',gate])
            batch.append(a)
        distance=28.;nearest=None
        for offset in (-215,0,215):
            for high in (53,217,402):
                a=u.Vector(begin[0]-dy*offset,begin[1]+dx*offset,begin[2]+high)
                b=a+u.Vector(dx*2800.,dy*2800.,0.)
                hit=u.SystemLibrary.line_trace_single(world,a,b,u.TraceTypeQuery.TRACE_TYPE_QUERY2,False,[cur[gate]],u.DrawDebugTrace.NONE,False)
                if isinstance(hit,tuple):hit=hit[1]
                if not hit:continue
                d=(hit.to_tuple()[4]-a).length()*.01
                if d<distance:
                    distance=d
                    comp=next((v for v in hit.to_tuple()if isinstance(v,u.PrimitiveComponent)),None)
                    nearest=comp.get_owner().get_actor_label()if comp else '?'
        report.append(dict(portal=i+1,end=gate,marker=name,position_cm=begin,yaw=yaw,metresFree=round(distance,3),nearest=nearest))
        print('Z04_BEYOND',name,round(distance,3),nearest)
        yield
    if batch:commit(batch,before)
    save('adit_clearance',report)
def rural_finish():
    yield from adit_anchors()
    yield from lots(['hedging','gravel'])
    yield from paving()
    yield from frames('Pit')
    yield from pit_check(True)
    yield from mineral()


def paving():
    # Keep shadows on tower frames, stonework and fences. Thin ground overlays do not need a second shadow pass.
    names={'W04_Demesne_Cartway','W04_Demesne_Arable','W04_Estate_gravel','W04_Estate_shingle'}
    cur=current(names);batch=[];before=dirty()
    for label in names:
        a=cur[label];c=a.static_mesh_component
        assert a.actor_has_tag('HOE_W04_Zasevye') and a.get_package().get_path_name()not in before
        if not c.get_editor_property('cast_shadow'):continue
        a.modify();c.modify();c.set_cast_shadow(False);batch.append(a)
    if batch:commit(batch,before)
    print('Z04_SOIL',len(batch),dirty())
    yield


def cut_back():
    # Keep the seam beneath the overhang, away from the backs of the horizontal drives.
    from raise_w06_downs import grid_object,join
    from w04_domain import radial,outline
    import shutil
    s=load('castle_grid')[0];t=radians(s[3])
    land,=[a for a in actors.get_all_level_actors()if a.get_actor_label()=='LandscapeStreamingProxy_4_8_0' and isinstance(a,u.LandscapeStreamingProxy)]
    pkg=land.get_package().get_path_name()
    assert pkg in load('portal_cut')['packages'] and not dirty()
    assert len(load('hole_cells'))==1815
    src=root/'Content'/(pkg[6:]+'.uasset')
    bk=folder/('BeforeLip_'+src.name)
    if not bk.exists():shutil.copy2(src,bk)
    rows=[]
    for x,y,z,old in load('deep_cut'):
        a,b=(x-s[0])*.01,(y-s[1])*.01
        r,u0=radial(a*cos(t)+b*sin(t),b*cos(t)-a*sin(t));r/=outline(1,u0)
        if r>=128:rows.append([x,y,old-min(320,max(0.,(153-r)*53)),z])
    assert 400<len(rows)<900
    save('crown_lip',rows)
    print('Z04_LIP_SHAPE',len(rows))
    assert u.HoeWorldBuilderLibrary.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',grid_object(),join(rows),[])
    for _ in range(10):yield
    yield from window_test()
    yield from adit_anchors()
    yield from pit_check(True)


def proof():
    yield from pit_play(0,True)
    yield from frames('Pit')
    x,y,z,t,p=load('look')
    ws.set_level_viewport_camera_info(u.Vector(x,y,z),u.Rotator(yaw=t,pitch=p))
    yield from mineral()

def departures():
    raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple)else raw
    names={str(d.get_editor_property('label')) for d in ds}
    names={k for k in names if 'station' in k.lower() or 'hub' in k.lower() or 'cher' in k.lower() or k.startswith('C1_')}
    data={}
    for k,a in current(names).items():
        if k not in names and 'StationHub' not in a.get_class().get_name():continue
        pos=xyz(a.get_actor_location())
        center,ext=a.get_actor_bounds(False,True)
        data[k]=[pos,a.get_actor_rotation().yaw,a.get_class().get_name(),xyz(center),xyz(ext),[(c.static_mesh.get_name(),xyz(c.get_world_location()))for c in a.get_components_by_class(u.StaticMeshComponent) if c.static_mesh][:24]]
    save('depots',data)
    print('Z04_DEPOTS',len(data))
    yield

def closedown():
    assert not dirty() and not editor.is_in_play_in_editor()
    print('Z04_CLEAN_SHUTDOWN')
    u.SystemLibrary.quit_editor()
    yield


def pitkit():
    usekit()
    import w04_domain,w04_works,w04_incline
    importlib.reload(w04_domain)
    importlib.reload(w04_works)
    b=importlib.reload(w04_incline);b.pal()
    return b

def plant():
    b=pitkit();s=load('castle_grid')[0]
    print('Z04_CLASSES',u.HoeQuarryControl,u.HoeQuarryHoist)
    parts={}
    for name in ['cage','axle','truck','drum','ore','machinery','hollow_v2','derricks']:
        parts[name]=publish(('Incline_Landing_' if name=='machinery' else 'Incline_')+name,getattr(b,name)())
        yield
    labels={'W04_Estate_'+k for k in ('workings','derricks','machinery')}
    labels.update('W04_'+k+'_'+str(i+1) for i in range(5) for k in ['Hoist','PitTop','PitBottom','PitCart'])
    cur=current(labels);before=dirty();batch=[]
    for name,key in [('machinery','machinery'),('hollow_v2','workings'),('derricks','derricks')]:
        c=piece(cur,batch,'W04_Estate_'+key,s[:3],s[3],parts[name],True,310000.)
        c.set_editor_property('receives_decals',False)
    commit(batch,before)
    yield
    for i in range(5):
        bottom,top,t,reach,run,bridge=b.incline(i)
        def put(cls,k,o):
            k='W04_'+k+'_'+str(i+1)
            p=point(s,o)
            a=cur.get(k)
            if not a:a=spawn(cls,k,p,s[3]+t)
            else:
                assert a.actor_has_tag('HOE_W04_Zasevye')
                a.modify()
                a.set_actor_location_and_rotation(u.Vector(*p),u.Rotator(yaw=s[3]+t),False,True)
            return a
        a=put(u.HoeQuarryHoist,'Hoist',bottom)
        a.set_editor_property('tier',i+1)
        a.set_editor_property('track_cm',run*100.)
        a.set_editor_property('upper_offset',u.Vector(reach*100,0,(top[2]-bottom[2])*100))
        for prop,part in [('deck','cage'),('truck','truck'),('front_axle','axle'),('rear_axle','axle'),('ore','ore'),('drum','drum')]:
            c=a.get_editor_property(prop)
            c.modify();c.set_static_mesh(parts[part])
        print('Z04_LIFT',i+1,xyz(a.get_editor_property('deck').get_world_location()),point(s,top),run)
        cards=[a]
        for name,upper,loader in [('PitTop',True,False),('PitBottom',False,False),('PitCart',False,True)]:
            v=put(u.HoeQuarryControl,name,b.machine_point(top if upper else bottom,t,2.38,1.72 if upper else -2.77 if loader else 2.77,1.10))
            v.set_editor_property('hoist',a)
            v.set_editor_property('upper',upper)
            v.set_editor_property('loader',loader)
            cards.append(v)
        commit(cards,before)
        yield
    print('Z04_LIFTS_SAVED',dirty()-before)


def pit_trip(tier=1):
    from w06_wild import Visit
    class Haul(Visit):
        def walk(self,w):
            gs=u.GameplayStatics
            for _ in range(16):yield
            if gs.is_game_paused(w):gs.set_game_paused(w,False)
            a=gs.get_player_pawn(w,0)
            if a.get_attach_parent_actor():a.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
            controls=gs.get_all_actors_of_class(w,u.HoeQuarryControl)
            lifts=gs.get_all_actors_of_class(w,u.HoeQuarryHoist)
            print('Z04_GAME',len(lifts),len(controls),a)
            lift=next(x for x in lifts if x.get_editor_property('tier')==tier)
            deck=lift.get_editor_property('deck')
            veh=lift.get_editor_property('truck')
            cargo=lift.get_editor_property('ore')
            inv=a.get_component_by_class(u.HoeInventoryComponent)
            v=a.character_movement
            h=a.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_half_height()
            pace=v.max_walk_speed
            keys={(x.get_editor_property('upper'),x.get_editor_property('loader')):x for x in controls if x.get_editor_property('hoist')==lift}
            now=lambda:gs.get_time_seconds(w)
            def localpos():return lift.get_actor_transform().inverse_transform_location(a.get_actor_location())
            def act(upper,loader=False):
                c=keys[upper,loader]
                print('Z04_INPUT',c.get_prompt_text(),round(c.get_distance_to(a)),xyz(localpos()),str(v.movement_mode))
                assert c.can_interact(a)
                assert min(controls,key=lambda x:x.get_distance_to(a))==c
                c.interact(a)
            def await_phase(name):
                start=now()
                while lift.cycle_name()!=name:
                    assert now()-start<51,(lift.cycle_name(),name)
                    yield
                for _ in range(6):yield
                print('Z04_ARRIVE',name,round(now()-start,2),xyz(localpos()),str(v.movement_mode))
            pc=gs.get_player_controller(w,0)
            pc.set_control_rotation(u.Rotator(yaw=lift.get_actor_rotation().yaw,pitch=-14.))
            start=deck.get_world_transform().transform_location(u.Vector(144,132,h+16.))
            v.stop_movement_immediately()
            a.set_actor_location(start,False,True)
            v.set_movement_mode(u.MovementMode.MOVE_FALLING)
            for _ in range(18):yield
            old=inv.count_of('AditOre');lean=inv.count_of('ZasevyeLeanOre')
            act(True)
            yield from await_phase('Landing')
            assert abs(localpos().z-h)<32
            assert not a.get_attach_parent_actor()
            def walkto(y):
                for _ in range(90):
                    p=localpos()
                    if abs(y-p.y)<28:break
                    a.add_movement_input(lift.get_actor_right_vector(),1. if p.y<y else -1.,True)
                    yield
                v.stop_movement_immediately()
                for _ in range(4):yield
            if tier==1:
                # The two boarding seams are also crossed on foot, with no transfer or attachment.
                for target in (933.,137.):
                    v.max_walk_speed=224.
                    for _ in range(255):
                        x=localpos().x
                        if abs(x-target)<43:break
                        a.add_movement_input(lift.get_actor_forward_vector(),1. if x<target else -1.,True)
                        yield
                    v.stop_movement_immediately()
                    for _ in range(4):yield
                    print('Z04_SEAM',target,xyz(localpos()),str(v.movement_mode))
                    assert abs(localpos().x-target)<84
                v.max_walk_speed=pace
            yield from walkto(-136)
            act(False,True)
            yield from await_phase('Filling')
            reach=(veh.get_world_location()-deck.get_world_location()).length()
            yield from await_phase('Landing')
            assert reach>=1999 and cargo.is_visible()
            yield from walkto(132)
            act(False)
            yield from await_phase('Rim')
            assert abs(a.get_actor_location().z-start.z)<50
            act(True)
            count=inv.count_of('ZasevyeLeanOre')-lean
            assert inv.count_of('AditOre')==old
            assert count==4 and not cargo.is_visible() and not a.get_attach_parent_actor()
            print('Z04_HAULED',tier,round(reach*.01,2),count)
            if tier in (2,5):
                yield from coach_check(w,a)
                yield from pit_clearance(w,a,lifts)
            save('hoist_lean_'+str(tier),dict(tier=tier,lean=count,trackMetres=reach*.01,mode=str(v.movement_mode)))
            if tier==1:
                yield from inspect_post(w,a)
                yield from coach_check(w,a)
                yield from outland(w,a)
                yield from pit_clearance(w,a,lifts)
    old=ws.get_level_viewport_camera_info()
    try:
        inspection=Haul()
        while not inspection.done:yield
    finally:ws.set_level_viewport_camera_info(*old)
    print('Z04_MINE_END',dirty())

def inspect_post(w,pawn=None):
    from w06_way import shot
    x,y,z=load('depots')['Station_castle'][0];yaw=load('depots')['Station_castle'][1]
    result={}
    for i in (-76,-62,-42,-23,-9,0):
        line=[]
        for j in range(-48,49):
            a,b,_=point((x,y,z,yaw),(i,j*.5,0))
            h,k=shot(w,a,b,12000,-12000)
            line.append([h,k])
        result[i]=line
    save('station_surface',result)
    print('Z04_STATION',result[-42][::8])
    yield


def stagecoach():
    b=pitkit();s=load('castle_grid')[0];before=dirty()
    m=b.Mesh(7421)
    for k in ('Cart','Rut'):
        for tri in load('post_'+k):
            pts=[(x-s[0],y-s[1],z-s[2])for x,y,z in tri]
            x,y,z=pts[0]
            m.face(k,pts,(x,y,z-15),.95)
        yield
    model=publish('CoachGate2',m)
    bridge=publish('OakCrossing',b.footbridge())
    cur=current({'W04_StationCoachway','W04_DuesBridge'});batch=[]
    c=piece(cur,batch,'W04_StationCoachway',s[:3],0,model,False,357000.)
    c.set_editor_property('receives_decals',False)
    piece(cur,batch,'W04_DuesBridge',point(s,(1041,-1178,-103.53)),s[3]-90,bridge,True,214000.)
    commit(batch,before)
    yield
    yield from inspect_post(world)
    yield from coach_check(world)
    yield from frames('Coach')

def coach_check(w,hero=None):
    from w06_way import inspect_route
    report={}
    for key,path in dict(load('postpaths'),regional=load('coach_existing')).items():
        result=inspect_route(w,{key:path},hero,step=61.)
        report[key]=result
        print('Z04_COACH',key,result['count'],len(result['errors']),result['errors'][:3])
        yield
    save('coach_game' if hero else 'coach_edit',report)


def pit_clearance(w,a,lifts):
    from w06_way import inspect_route
    import w04_domain as b
    s=load('castle_grid')[0];audit={}
    for i in range(5):
        bottom,top,t,reach,run,bridge=b.incline(i)
        def v(o,x,y,z):return point(s,b.machine_point(o,t,x,y,z))
        paths={'apron':[v(top,x,0,0 if x<=bridge+4 else -.2)for x in [2.41,bridge+4,bridge+5,bridge+8]],
               'track':[v(bottom,x,0,.052)for x in [2.42,run]]}
        for name,path in paths.items():
            r=inspect_route(w,{name:path},a,step=45)
            audit[str(i+1)+name]=r
            print('Z04_PASSAGE',i+1,name,len(r['errors']),r['errors'][:2])
        hits=[]
        for x in (-1.84,0,1.84):
            for y in (-1.9,0,1.9):
                start=u.Vector(*v(bottom,x,y,.16));end=u.Vector(*v(top,x,y,.16))
                hit=u.SystemLibrary.capsule_trace_single(w,start,end,28,49,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[a,*lifts],u.DrawDebugTrace.NONE,False)
                if isinstance(hit,tuple):hit=hit[1]
                if hit:
                    c=next((x for x in hit.to_tuple() if isinstance(x,u.PrimitiveComponent)),None)
                    hits.append((x,y,c.get_owner().get_actor_label()if c else '?',xyz(hit.to_tuple()[4])))
        audit[str(i+1)+'hoist']=hits
        print('Z04_GUIDE',i+1,len(hits),hits[:1])
        yield
    save('cage_checks',audit)


def pit_scree():
    b=pitkit();s=load('castle_grid')[0];before=dirty()
    for name in ['bins','faultstone']:
        sm=publish('Ore_'+name,getattr(b,name)())
        yield
        label='W04_Estate_'+name
        cur=current({label});batch=[]
        comp=piece(cur,batch,label,s[:3],s[3],sm,False,142000.)
        comp.set_editor_property('receives_decals',False)
        commit(batch,before)
        yield
    print('Z04_SORTED',dirty())


def threshold():
    from w06_way import shot
    raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple)else raw
    names={str(d.get_editor_property('label'))for d in ds}
    names={k for k in names if k.startswith(('H5_','G1_','G2_','G3_','M1_','M2_','M3_','RentYard_castle','Station_castle'))}
    cur=current(names)
    data={}
    for k in cur.keys() & names:
        a=cur[k];p,e=a.get_actor_bounds(False,True)
        data[k]=[xyz(a.get_actor_location()),a.get_actor_rotation().yaw,xyz(p),xyz(e)]
    save('thresh',data)
    d=load('depots')['Station_castle'];s=[*d[0],d[1]]
    surface={}
    for x in range(-95,15):
        row=[]
        for y in range(-90,0):
            a,b,z=point(s,(x,y,0))
            h,k=shot(world,a,b,z+1700,z-600)
            if k.startswith('Landscape') or k=='W04_Castle_Lanes':continue
            row.append([y,k,round((h or -1)-z)])
        surface[x]=row
        if x%10==0:yield
    save('threshgrid',surface)
    print('Z04_BOUNDARY',len(names),len(data),dirty())


def outland(w=None,hero=None):
    from w06_way import inspect_route,shot
    import collections
    roads=load('steads')
    if w:roads.update(load('shoreline'))
    results={}
    for k,path in roads.items():
        v=inspect_route(w or world,{k:path},hero,step=88.)
        results[k]=v
        print('Z04_OUT',k,len(v['errors']),v['errors'][:2])
        yield
    save('stead_report' if not w else 'stead_game',results)
    if w:return
    coast={}
    for k,p in load('fieldsites').items():
        rows=[]
        for i in range(-150,211,4):
            for j in range(-231,181,4):
                x,y,z=point(p,(i,j,0))
                h,label=shot(world,x,y,z+7000,z-7000)
                if not label.startswith('Landscape'):rows.append((i,j,h,label))
            if i%20==2:yield
        coast[k]=rows
        print('Z04_DISTRICT',k,len(rows),collections.Counter(r[3]for r in rows).most_common(4))
    save('stead_obstacles',coast)


def pit_middle():
    for i in [2,3,4]:
        yield from pit_trip(i)
        for _ in range(13):yield
        assert not editor.is_in_play_in_editor() and not dirty()


def make_pastures():
    b=pitkit();before=dirty()
    hay=u.load_asset('/Game/HOE/World/West/Violet/SM_W06_HayRick')
    s=load('fieldsites')
    assert hay
    for k,d in load('croftwork').items():
        paths=b.Mesh(8172);origin=s[k]
        for kind in ['Cart','Rut']:
            for tri in d[kind]:
                vertices=[[c-a for c,a in zip(v,origin)]for v in tri]
                x,y,z=vertices[0]
                paths.face(kind,vertices,(x,y,z-15),.95)
        meshes=[publish('Drove_'+k,paths),publish('Folds_'+k,b.pastures(k,d))]
        yield
        prefix='W04_Heaths_'+k+'_'
        cur=current({prefix+str(i)for i in range(14)});batch=[]
        for i,sm in enumerate(meshes):
            c=piece(cur,batch,prefix+str(i),origin[:3],0,sm,i==1,248000 if i==0 else 128000)
            c.set_editor_property('receives_decals',False)
        for i,(x,y,z,t,key) in enumerate(d['stuff']):
            if key=='rick':piece(cur,batch,prefix+str(2+i),point(origin,(x,y,z-.048)),t+7*i,hay,True,82000)
        commit(batch,before)
        print('Z04_PASTURE',k,len(batch),dirty())
        yield
    yield from outland()
    yield from verges()

def verges():
    from w06_way import shot
    regions=[]
    for key in ('C','G1','G2','G3','M2'):
        k='Post'+key
        d=load('seed_'+k);kept={};n=0
        for group,rows in d.items():
            vals=[]
            for x,y,z,t,sc,p,r in rows:
                h,label=shot(world,x,y,z+3300,z-700)
                if h is None or not label.startswith('Landscape') or abs(h-z)>20:continue
                vals.append([x,y,h-2,t,sc,p,r])
                n+=1
                if n%450==0:yield
            if vals:kept[group]=vals
        print('Z04_CULL',k,sum(map(len,d.values())),n)
        save('seed_'+k,kept)
        regions.append(k)
    yield from plants(regions=regions)
    yield from frames('Folds')


def fishery():
    from w06_way import shot
    b=pitkit();before=dirty()
    mats=[]
    for i in range(3):
        mats.append(publish('Catchwork'+str(i),b.catchworks(i)))
        yield
    sites=load('fieldsites')
    # Actual gate clearance, river-facing poles. Exclude both the path and the dock decks.
    plan={'M1':[(-21,0,127,1),(-32,8,121,0),(-46,49,-58,2),(10,-62,32,1),(20,-72,125,0),(36,-97,122,2)],
          'M3':[(72,-18,-89,1),(86,-12,-72,0),(78,-33,-103,2)]}
    for k,ops in plan.items():
        s=sites[k];batch=[]
        prefix='W04_Fishery_'+k+'_'
        cur=current({prefix+str(i) for i in range(len(ops))})
        for i,(x,y,t,typ) in enumerate(ops):
            p=point(s,(x,y,0))
            heights=[]
            for a in range(-3,4):
                for v in range(-2,3):
                    X,Y,Z=point([*p,t],(a,v,0))
                    z,who=shot(world,X,Y,Z+3300,Z-2600)
                    if who.startswith('Landscape'):heights.append(z)
            if len(heights)!=35 or max(heights)-min(heights)>44:
                print('Z04_NO_STALL',k,i,len(heights));continue
            p[2]=sum(heights)/len(heights)
            piece(cur,batch,prefix+str(i),p,t,mats[typ],True,55700.)
        commit(batch,before)
        print('Z04_LANDING',k,len(batch),dirty())
        yield
    yield from frames('Fisher')


def pit_glow():
    import w04_domain as b
    from place_w05_detail import groups
    s=load('castle_grid')[0];before=dirty()
    labels={'W04_ShaftLamp_%d_%s'%(i,j)for i in range(5)for j in ('Top','Low','Bin')}
    cur=current(labels);batch=[]
    for i in range(5):
        bottom,top,t,reach,run,bridge=b.incline(i)
        for key,o,x,y,z,power,r in [('Top',top,2.52,1.87,1.74,476,671),('Low',bottom,2.63,-1.92,1.74,368,645),('Bin',bottom,run-.57,-.41,3.94,631,815)]:
            p=b.machine_point(o,t,x,y,z)
            glow(cur,batch,'W04_ShaftLamp_%d_%s'%(i,key),point(s,p),power,r)
    commit(batch,before)
    print('Z04_LAMPS',len(batch))
    yield
    yield from frames('Winch')

def check_works():
    from place_w05_detail import groups
    import w04_domain as b
    listed=[a for a in actors.get_all_level_actors()if a.actor_has_tag('HOE_W04_Zasevye')]
    patches={v.get_actor_label():sum(groups(v).values())for v in listed if isinstance(v,u.PCGVolume)}
    paths=[str(v.get_package().get_path_name())for v in listed]
    missing=[k for k in paths if not(root/'Content'/(k[6:]+'.uasset')).exists()]
    lifts=[v for v in listed if isinstance(v,u.HoeQuarryHoist)]
    controls=[v for v in listed if isinstance(v,u.HoeQuarryControl)]
    assert len(lifts)==5 and len(controls)==15
    for a in lifts:
        assert len([c for c in controls if c.get_editor_property('hoist')==a])==3
    assert len(set(paths))==len(listed)and not missing
    print('Z04_PACKAGES',len(listed),len(set(paths)),sum(patches.values()),missing[:4])
    save('inventory',dict(actors={v.get_actor_label():v.get_package().get_path_name()for v in listed},pcg=patches,missing=missing))
    s=load('castle_grid')[0]
    bot,top,t,reach,run,bridge=b.incline(0)
    ws.set_level_viewport_camera_info(*view(s,b.machine_point(top,t,13,-13,10),b.machine_point(top,t,0,0,1.12)))
    yield


def beachtest():
    from w06_way import shot,inspect_route
    r={}
    for k,path in load('shoreline').items():
        v=inspect_route(world,{k:path},step=54)
        print('Z04_BEACH',k,len(v['errors']),v['errors'][:3])
        r[k]=v
    save('cove_scan',r)
    for X,Y,Z,t,typ in load('cove_pads'):
        touches=[]
        for i in range(-4,5):
            for j in range(-3,4):
                x,y,z=point((X,Y,Z,t),(i,j,0))
                h,key=shot(world,x,y,z+3300,z-1800)
                if not key.startswith('Landscape'):touches.append(key)
        print('Z04_RACK',typ,set(touches))
    yield

def tune():
    labels={'W04_ShaftLamp_%d_%s'%(i,j)for i in range(5)for j in ('Top','Low','Bin')}
    cur=current(labels);before=dirty();batch=[]
    for k in labels:
        a=cur[k]
        assert a.actor_has_tag('HOE_W04_Zasevye')
        a.modify();c=a.get_component_by_class(u.PointLightComponent);c.modify()
        c.set_intensity(132. if k.endswith('Bin')else 89.)
        batch.append(a)
    commit(batch,before)
    yield from beachtest()


def pierlevels():
    from w06_way import shot
    s=load('fieldsites')['M3'][:3]+[135]
    for y in (-56,-12,32):
        row=[]
        for i in range(13,25):
            X,Y,Z=point(s,(i,y,0))
            h,k=shot(world,X,Y,Z+660,Z-680)
            row.append((i,round((h or 0)-Z),k[:4]))
        print('Z04_SHORE',y,row)
    yield


def catchway():
    b=pitkit();before=dirty()
    s=load('fieldsites')['M3'][:3]+[135]
    m=b.Mesh(7325)
    for tri in load('cove_paving'):
        pts=[[x-y for x,y in zip(p,s)] for p in tri]
        X,Y,Z=pts[0]
        m.face('Cart',pts,(X,Y,Z-18),.928)
    sm=publish('SlipLane',m)
    m=b.Mesh(7351)
    for y in (-56,-12,32):
        def z(x):return .061+.172*min(1,max(0,(x-11.4)/3.41))
        for i in range(16):
            x=11.4+i*.24
            b.box(m,'WaterOak' if i%4 else 'SmokeLarch',(x+.123,y,z(x+.123)-.047),(.236,2.273,.094),0,2.8 if i<14 else 0)
            for sgn in (-1,1):
                b.box(m,'iron',(x+.122,y+sgn*.922,z(x+.123)+.006),(.046,.044,.014))
        for sgn in (-1,1):b.stick(m,'PortTarOak',(11.41,y+sgn*.918,-.083),(15.11,y+sgn*.918,.083),.182)
    wood=publish('PierShoes',m)
    work=['W04_Cove_Lane','W04_Cove_Shoes']+['W04_Cove_Fish_%d'%i for i in range(4)]
    cur=current(set(work));batch=[]
    c=piece(cur,batch,work[0],s[:3],0,sm,False,104000)
    c.set_editor_property('receives_decals',False)
    piece(cur,batch,work[1],s[:3],135.,wood,True,65800)
    for i,(X,Y,Z,t,typ) in enumerate(load('cove_pads')):
        sm=u.load_asset(kit+'/SM_W04_Catchwork'+str(typ))
        piece(cur,batch,work[2+i],(X,Y,Z),t,sm,True,54600)
    commit(batch,before)
    yield
    yield from plants(regions=['BankM1','BankM3'])
    yield from beachtest()
    yield from frames('Fisher')


def pit_folio():
    yield from frames('Winch')
    yield from check_works()

