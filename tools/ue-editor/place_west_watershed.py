"""Apply in the open editor. Save only western river and new relief/PCG actor packages."""
from pathlib import Path
import json,time,traceback
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/WestSurface'
dest='/Game/HOE/World/West/Watershed/'
def read(key):return json.loads((src/(key+'.json')).read_text())
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West' and not editor.is_in_play_in_editor()
save=u.EditorLoadingAndSavingUtils
tag='HOE_West_Watershed'

def dirty():
    return {p.get_path_name():p for p in list(save.get_dirty_content_packages())+list(save.get_dirty_map_packages())}

def commit(items,prior):
    packages={a.get_package().get_path_name():a.get_package() for a in items}
    assert len(packages)==len(items)
    assert all(k.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and k not in prior for k in packages)
    for k,p in dirty().items():
        if k.startswith('/Game/__ExternalObjects__/HOE/Maps/Province_West/') and k not in prior:
            packages[k]=p
    if packages:assert save.save_packages(list(packages.values()),False)

def create(cls,label,loc):
    a=actors.spawn_actor_from_class(cls,loc)
    a.set_actor_label(label)
    a.set_editor_property('tags',[tag,label[:3]])
    a.set_editor_property('is_spatially_loaded',False)
    a.set_folder_path('West/Watershed/'+label[:3])
    return a

def run():
    cur={a.get_actor_label():a for a in actors.get_all_level_actors()}
    selected=actors.get_selected_level_actors()
    rivers=read('rivers')
    banks=read('banks')
    rows=read('water')+read('relief')
    assert len(rivers)==92 and len(rows)==110 and len(banks)==6
    if (src/'w05.json').exists() and u.EditorAssetLibrary.does_asset_exist(dest+'SM_W05_WatchShrine'):
        sites=read('w05')
        banks['W05_Sites']=read('w05_plants')
        for n in ('LogWharf','Rigging','LogBoom','VeinFan','WatchShrine'):
            on_river=n in ('LogWharf','Rigging','LogBoom')
            center=sites['s4']+[-740] if on_river else sites['shard']+[0]
            rows.append(dict(name='W05_'+n,kind='Site',center=center,yaw=18 if on_river else 0))
    meshes={}
    for i,r in enumerate(rows):
        name=r['name']
        m=u.load_asset(dest+'SM_'+name)
        assert m and m.get_material(0),name
        if r['kind']!='Site':
            assert m.get_material(0).get_name()==('M_WestFlow' if name in rivers else 'M_WestRelief'),name
        meshes[name]=m
        if i%12==11:yield
    graphs={k:u.load_asset(dest+'PCG_'+k+'_Riverbanks') for k in banks}
    assert all(g and len(g.get_editor_property('nodes'))==16 for g in graphs.values())
    before=dirty()
    for name,(old,package,x,y,z) in rivers.items():
        a=cur[name]
        assert a.get_package().get_path_name()==package and package not in before,name
        p=a.get_actor_location()
        assert max(abs(p.x-x),abs(p.y-y),abs(p.z-z))<.5
        assert a.static_mesh_component.static_mesh.get_path_name()==old or a.static_mesh_component.static_mesh==meshes[name]
    for name in list(meshes)+[k+'_PCG_Riverbanks' for k in banks]:
        if name in cur and name not in rivers:
            assert cur[name].actor_has_tag(tag) and cur[name].get_package().get_path_name() not in before,name
    targets=[]
    for r in rows:
        name=r['name']
        actor=cur.get(name)
        if not actor:
            assert name not in rivers
            actor=create(u.StaticMeshActor,name,u.Vector(*r['center']))
            if r.get('yaw'):actor.set_actor_rotation(u.Rotator(yaw=r['yaw']),True)
        comp=actor.static_mesh_component
        if comp.static_mesh==meshes[name]:continue
        actor.modify()
        comp.modify()
        comp.set_static_mesh(meshes[name])
        comp.set_collision_profile_name('NoCollision' if name in rivers or name in ('W05_VeinFan','W05_LogBoom') else 'BlockAll')
        if name in rivers:comp.set_cast_shadow(False)
        assert comp.static_mesh==meshes[name]
        targets.append(actor)
    commit(targets,before)
    print('WEST_HYDRO_APPLIED',len(targets),'PENDING_OTHER',len(dirty()))
    yield
    wp=u.WorldPartitionBlueprintLibrary
    raw=wp.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple) else raw
    wp.load_actors([d.get_editor_property('guid') for d in ds if str(d.get_editor_property('label')).startswith(
        ('S4_','E0_Causeway_0_','E0_CausewayFire_0','Shard_00','Shard_06','EmberSpire_0'))])
    yield
    result={}
    for k,layers in banks.items():
        prior=dirty()
        name=k+'_PCG_Riverbanks'
        v=cur.get(name)
        if not v:
            lo=[min(q['lo'][i] for q in layers)-5400 for i in range(3)]
            hi=[max(q['hi'][i] for q in layers)+5400 for i in range(3)]
            center=u.Vector(*[(a+b)/2 for a,b in zip(lo,hi)])
            v=create(u.PCGVolume,name,center)
            comp=v.get_editor_property('pcg_component')
            comp.set_editor_property('generation_trigger',u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
            comp.set_editor_property('is_component_partitioned',False)
            v.set_actor_scale3d(u.Vector(1,1,1))
            _,e=v.get_actor_bounds(False)
            v.set_actor_scale3d(u.Vector(*[(a-b)*.5/d for a,b,d in zip(hi,lo,[e.x,e.y,e.z])]))
            comp.set_editor_property('seed',3962+int(k[1:3]))
            comp.set_graph(graphs[k])
            brush,=v.get_components_by_class(u.BrushComponent)
            brush.modify()
            brush.set_visibility(False,False)
        comp=v.get_editor_property('pcg_component')
        assert comp.get_graph()==graphs[k] and not comp.get_editor_property('is_component_partitioned')
        if not comp.get_editor_property('generated'):comp.generate(True)
        deadline=time.monotonic()+90
        while not comp.get_editor_property('generated'):
            assert time.monotonic()<deadline,k
            yield
        yield
        groups=v.get_components_by_class(u.InstancedStaticMeshComponent)
        counts={c.static_mesh.get_name():c.get_instance_count() for c in groups if c.static_mesh}
        total=sum(counts.values())
        available=sum(q['n'] for q in layers)
        assert .74*available<total<=available and len(counts)>=9,(k,counts)
        assert all(c.is_visible() for c in groups)
        for c in groups:
            if c.get_instance_count():
                p=c.get_instance_transform(0,True).translation
                assert -4132801<p.x<2016100 and -4132801<p.y<1411300,(k,p)
        # Capture only the new volume and its own folders.
        if name not in cur:commit([v],prior)
        result[k]=counts
        print('WEST_BANK_APPLIED',k,total,len(counts))
        yield
    actors.set_selected_level_actors(selected)
    (src/'generated.json').write_text(json.dumps(result,indent=2))
    print('WEST_WATERSHED_DONE',sum(sum(c.values()) for c in result.values()),'UNSAVED_OTHER',len(dirty()))

def install():
    it=run()
    def tick(dt):
        if it.gi_running or editor.is_in_play_in_editor():return
        try:next(it)
        except StopIteration:u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            u.log_error(traceback.format_exc())
    handle=u.register_slate_post_tick_callback(tick)
install()
