import hashlib, math
import w04_field as f

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(n,obj):(d/(n+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
trial=read(d.parent/'009-check.json')
assets=read(d.parent.parent/'assets.json')
S=trial['frame']

graph=assets['graph'].split('.')[0]
file=root/'Content'/(graph[6:]+'.uasset')
orig=sha((d/'before.uasset').read_bytes())
assert orig==trial['graph']['sha']
aa=actors.get_all_level_actors()
nature,=[a for a in aa if a.get_actor_label()=='Nature_West']
g=nature.get_editor_property('pcg_component').get_graph()
assert g.get_path_name()==assets['graph']
nodes=list(g.get_editor_property('nodes'))
sig=sorted([[n.get_name(),str(n.get_editor_property('node_title')),n.get_settings().get_class().get_name()]for n in nodes])
assert sig==sorted(read(root/'Saved/Zasevye/C1Review/H05-nodesAfter.json'))
node,=[n for n in nodes if str(n.get_editor_property('node_title'))=='C1 H05 Meadow 000 001 porters']
settings=node.get_settings()
points=list(settings.get_editor_property('points_to_create'))
def digest(pts):return sha(json.dumps([p.export_text() for p in pts]).encode())
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def xyz(v):return [v.x,v.y,v.z]
def camstate():
    loc,rot=ue.get_level_viewport_camera_info()
    return [xyz(loc),[rot.pitch,rot.yaw,rot.roll]]
def scan():
    roots=[]
    center=u.Vector(*f.point(S,(527,121,-83)))
    others=[]
    for i,a in enumerate(u.GameplayStatics.get_all_actors_of_class(world,u.Actor)):
        for comp in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not comp.static_mesh:continue
            ids=comp.get_instances_overlapping_sphere(center,3900,True)
            if not ids:continue
            name=comp.static_mesh.get_name()
            for j in ids:
                tr=comp.get_instance_transform(j,True)
                roots.append([name,*xyz(tr.translation),tr.scale3d.x,a.get_actor_label()])
        if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh:
            pos=xyz(a.get_actor_location())
            if math.dist(pos,xyz(center))<3900:others.append([a.get_actor_label(),*pos,a.static_mesh_component.static_mesh.get_name()])
        if i%900==0:yield
    put(task+'-roots',roots)
    put(task+'-actors',others)
def shots():
    rt=u.RenderingLibrary.create_render_target2d(world,1440,810,u.TextureRenderTargetFormat.RTF_RGBA8)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*f.point(S,(527,121,-73))),transient=True)
    try:
        cap=cam.capture_component2d
        for k,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,fov_angle=85.).items():cap.set_editor_property(k,v)
        for key,a,b,angle in plans():
            cap.set_editor_property('fov_angle',float(angle))
            pp=cap.get_editor_property('post_process_settings')
            pp.set_editor_property('override_auto_exposure_bias',True)
            pp.set_editor_property('auto_exposure_bias',2.36)
            pp.set_editor_property('override_color_gamma',True)
            pp.set_editor_property('color_gamma',u.Vector4(1.,1.,1.,1.19))
            pp.set_editor_property('override_color_saturation',True)
            pp.set_editor_property('color_saturation',u.Vector4(1.,1.,1.,.79))
            cap.set_editor_property('post_process_settings',pp)
            cam.set_actor_location_and_rotation(*f.view(S,a,b),False,True)
            for _ in range(10):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(d),task+'-'+key+'.png')
    finally:
        actors.destroy_actor(cam)
        u.RenderingLibrary.release_render_target2d(rt)
from collections import Counter
def plans():return trial['cameras']
delta=read(d.parent/'009-delta.json')
def meadow(path):
    return Counter(tuple(r) for r in read(path) if r[0]=='SM_West_Meadow')
def job():
    assert __debug__ and sha((d.parent/'009-check.json').read_bytes())=='1c41ee70173967794bd8304438969f22d1f2b84bfbc35dc3400c499df9f7562e'
    assert len(delta)==2 and sha((d.parent/'009-delta.json').read_bytes())==trial['delta_sha256']
    for k,h in trial['sha256'].items():assert sha((root/'Saved'/k).read_bytes())==h,k
    assert digest(points[:454])==trial['graph']['digest']
    assert u.SystemLibrary.get_console_variable_float_value('grass.Enable')>0
    original=meadow(d.parent.parent/'B01/live/verify-roots.json')
    target=Counter(tuple(r) for r in trial['targets'].values())
    if task=='before':
        assert len(points)==454 and graph not in dirty() and sha(file.read_bytes())==orig
        put('before-info',dict(cam=camstate(),dirty=sorted(dirty()),sha=orig,prior=digest(points),nodes=len(nodes)))
        yield from scan()
        fresh=meadow(d/'before-roots.json')
        assert not (original-fresh) and not (target-fresh) and sum(fresh.values())==1862
        yield from shots()
        put('before-ok',dict(before=sum(fresh.values()),targets=sum(target.values())))
        return
    original=meadow(d/'before-roots.json')
    before=read(d/'before-info.json')
    assert sorted(dirty()-{graph})==before['dirty']
    if task=='mask':
        assert read(d/'before-ok.json')==dict(before=1862,targets=4)
        assert len(points)==454 and graph not in dirty() and sha(file.read_bytes())==orig
        added=[]
        for i,(tag,x,y,z,t,w,b) in enumerate(delta):
            assert tag==f'B02/009/{i}' and 0<w<.83 and 0<b<.26
            p=u.PCGPoint()
            p.bounds_min=u.Vector(-100*w,-100*b,-550)
            p.bounds_max=u.Vector(100*w,100*b,550)
            p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=t))
            p.seed=4042000+i;p.density=1.;p.steepness=1.
            added.append(p)
        put('expected',dict(all=digest(points+added)))
        g.modify()
        settings.modify()
        settings.set_editor_property('points_to_create',points+added)
        g.force_notification_for_editor()
        yield
        assert digest(list(settings.get_editor_property('points_to_create')))==read(d/'expected.json')['all']
        return
    assert len(points)==456 and digest(points)==read(d/'expected.json')['all']
    if task in ('after','verify'):
        if task=='verify':assert graph not in dirty() and sha(file.read_bytes())==read(d/'saved.json')['sha']
        yield from scan()
        fresh=meadow(d/(task+'-roots.json'))
        put(task+'-audit',dict(before=sum(original.values()),after=sum(fresh.values()),external_losses=list((original-target-fresh).elements()),added=list((fresh-original).elements()),remaining=list((target&fresh).elements()),prior=digest(points[:454]),cam=camstate()))
        yield from shots()
        assert fresh==original-target
        put(task+'-ok',dict(digest=digest(points),sha=sha(file.read_bytes())))
        return
    assert task=='save' and graph in dirty() and sha(file.read_bytes())==orig
    assert read(d/'after-ok.json')==dict(digest=digest(points),sha=orig)
    assert u.EditorAssetLibrary.save_loaded_asset(g,True)
    yield
    assert sorted(dirty())==before['dirty'] and sha(file.read_bytes())!=orig
    put('saved',dict(sha=sha(file.read_bytes()),dirty=sorted(dirty()),points=len(points),digest=digest(points)))
    put('applied-mask',delta)

