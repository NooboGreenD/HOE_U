import hashlib, math
import w04_field as f
from w04_craft import local
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(n,obj):(d/(n+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
trial=read(d.parent/'check.json')
assets=read(d.parent.parent/'assets.json')
S=trial['frame']
B=f.load('blocks')
graph=assets['graph'].split('.')[0]
file=root/'Content'/(graph[6:]+'.uasset')
orig=sha((d/'before.uasset').read_bytes())
assert orig==trial['expected_graph']['sha']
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
def job():
    info=dict(dirty=sorted(dirty()),graph=g.get_path_name(),sha=sha(file.read_bytes()),nodes=len(nodes),signature=sha(json.dumps(sig).encode()),points=len(points),prior=digest(points[:198]),h05=digest(points[:45]),cam=camstate(),first=points[0].export_text(),cv={k:u.SystemLibrary.get_console_variable_float_value(k) for k in ['grass.Enable','foliage.DensityScale','grass.DensityScale']})
    put(task+'-info',info)
    if task=='inspect':
        assert len(points)==198 and info['sha']==orig
        ue.set_level_viewport_camera_info(*f.view(S,(529,128,-68),(526,117,-82)))
        yield
    else:yield from work()
def scan():
    roots=[]
    center=u.Vector(*f.point(S,(527,121,-83)))
    others=[]
    for i,a in enumerate(u.GameplayStatics.get_all_actors_of_class(world,u.Actor)):
        for comp in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not comp.static_mesh:continue
            ids=comp.get_instances_overlapping_sphere(center,3100,True)
            if not ids:continue
            name=comp.static_mesh.get_name()
            for j in ids:
                tr=comp.get_instance_transform(j,True)
                roots.append([name,*xyz(tr.translation),tr.scale3d.x,a.get_actor_label()])
        if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh:
            pos=xyz(a.get_actor_location())
            if math.dist(pos,xyz(center))<3100:others.append([a.get_actor_label(),*pos,a.static_mesh_component.static_mesh.get_name()])
        if i%900==0:yield
    put(task+'-roots',roots)
    put(task+'-actors',others)
def shots():
    rt=u.RenderingLibrary.create_render_target2d(world,960,540,u.TextureRenderTargetFormat.RTF_RGBA8)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*f.point(S,(527,121,-73))),transient=True)
    try:
        cap=cam.capture_component2d
        for k,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,fov_angle=85.).items():cap.set_editor_property(k,v)
        for key,a,b,angle in plans():
            cap.set_editor_property('fov_angle',float(angle))
            cam.set_actor_location_and_rotation(*f.view(S,a,b),False,True)
            for _ in range(10):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(d),task+'-'+key+'.png')
    finally:
        actors.destroy_actor(cam)
        u.RenderingLibrary.release_render_target2d(rt)
folder=root/'Saved/Zasevye/C1Review/H07'
assert digest(points[:198])==trial['expected_graph']['digest']
def plans():
    yield from read(folder/'H07-make-cameras.json')
    yield 'Joint',(529,132,-83.3),(531.3,130.3,-84.2),78
    yield 'Verge',(534,129,-83.5),(529,131,-84.05),82
    yield 'Landing',(530.5,125.5,-83.2),(528.7,121.2,-82.8),80
def work():
    before=read(d/'inspect-info.json')
    assert sorted(dirty()-{graph})==before['dirty']
    if task=='restore':
        loc,(pitch,yaw,roll)=before['cam']
        ue.set_level_viewport_camera_info(u.Vector(*loc),u.Rotator(pitch=pitch,yaw=yaw,roll=roll))
        yield
        return
    if task=='before':
        put('cameras',list(plans()))
        yield from scan()
        yield from shots()
        return
    if task in ('mask','frontage'):
        assert sha(file.read_bytes())==orig
        if task=='mask':assert graph not in dirty() and len(points)==198
        else:assert graph in dirty() and len(points)==213 and digest(points)==read(d/'expected.json')['all']
        for k,h in trial['sha256'].items():
            assert sha((root/'Saved/Zasevye'/(k+'.json')).read_bytes())==h,k
        for n,h in read(folder/'H07-saved.json')['sha256'].items():
            assert sha((root/'Content'/(n[6:]+'.uasset')).read_bytes())==h,n
        delta=read(d.parent/'delta.json')
        assert sha((d.parent/'delta.json').read_bytes())==trial['stats']['delta_sha256']
        assert len(delta)==13 and all(row[0].split('/')[1]=='008' for row in delta)
        assert delta[-1][0]=='join/008/porters' and len(read(d/'before-roots.json'))>0
        delta=delta[:-1]+read(d/'road.json')
        assert len(delta)==15 and [v[0] for v in delta[-3:]]==['road/porters/'+str(j) for j in (141,142,143)]
        if task=='frontage':
            delta=delta[:12]+read(d/'frontage.json')
            assert len(delta)==20 and [v[0] for v in delta[12:]]==['road/porters/'+str(j) for j in range(136,144)]
        put('applied-mask',delta)
        added=[]
        for i,(tag,x,y,z,t,w,b) in enumerate(delta):
            assert (0<w<9.21 and 0<b<6.41) if tag=="house/008" else (0<w<6 and 0<b<6)
            p=u.PCGPoint()
            p.bounds_min=u.Vector(-100*w,-100*b,-550)
            p.bounds_max=u.Vector(100*w,100*b,550)
            p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=t))
            p.seed=4040700+i;p.density=1.;p.steepness=1.
            added.append(p)
        put('expected',dict(all=digest(points[:198]+added),delta=digest(added)))
        g.modify()
        settings.modify()
        settings.set_editor_property('points_to_create',points[:198]+added)
        g.force_notification_for_editor()
        yield
        assert digest(list(settings.get_editor_property('points_to_create')))==read(d/'expected.json')['all']
        return
    assert len(points)==218 and digest(points)==read(d/'expected.json')['all']
    if task=='save':
        audit=read(d/'audit.json')
        assert not any(audit['after']['porters'].values()) and not audit['after']['surface'] and not audit['after']['masks'] and not audit['added']
        assert sha(file.read_bytes())==orig and graph in dirty()
        assert u.EditorAssetLibrary.save_loaded_asset(g,True)
        yield
        assert sorted(dirty())==before['dirty'] and sha(file.read_bytes())!=orig
        put('saved',dict(sha=sha(file.read_bytes()),dirty=sorted(dirty()),points=len(points),digest=digest(points)))
        return
    yield from scan()
    if task in ('front','verify'):yield from shots()
