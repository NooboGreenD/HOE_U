import hashlib, math
import w04_field as f
from w04_craft import local
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(n,obj):(d/(n+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
trial=read(d.parent/'trial.json')
assets=read(d.parent/'assets.json')
S=trial['origin_cm_yaw']
B=f.load('blocks')
graph=assets['graph'].split('.')[0]
file=root/'Content'/(graph[6:]+'.uasset')
orig=sha((d/'before.uasset').read_bytes())
assert orig=='5da815c4b53b1f815e3b0cc07400263ab82cf078fed599ab5db9ed63a59684a3'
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
    info=dict(dirty=sorted(dirty()),graph=g.get_path_name(),sha=sha(file.read_bytes()),nodes=len(nodes),signature=sha(json.dumps(sig).encode()),points=len(points),h05=digest(points[:45]),cam=camstate(),first=points[0].export_text(),cv={k:u.SystemLibrary.get_console_variable_float_value(k) for k in ['grass.Enable','foliage.DensityScale','grass.DensityScale']})
    put(task+'-info',info)
    if task=='inspect':
        assert len(points)==45 and info['sha']==orig
        ue.set_level_viewport_camera_info(*f.view(S,(496,149,-66),(496,161,-80)))
        yield
    else:yield from work()
def trace(h):
    x,y,z=h['world_ground_cm']
    hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+180),u.Vector(x,y,z-120),u.TraceTypeQuery.ECC_VISIBILITY,True,[],u.DrawDebugTrace.NONE,False)
    if isinstance(hit,tuple):hit=hit[1]
    if hit:
        t=hit.to_tuple()
        return [t[4].z,next((c.get_owner().get_actor_label() for c in t if isinstance(c,u.PrimitiveComponent)),'?')]
def scan():
    roots=[]
    center=u.Vector(*f.point(S,(501,150,-80)))
    others=[]
    for i,a in enumerate(u.GameplayStatics.get_all_actors_of_class(world,u.Actor)):
        for comp in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not comp.static_mesh:continue
            ids=comp.get_instances_overlapping_sphere(center,8200,True)
            if not ids:continue
            name=comp.static_mesh.get_name()
            for j in ids:
                tr=comp.get_instance_transform(j,True)
                roots.append([name,*xyz(tr.translation),tr.scale3d.x,a.get_actor_label()])
        if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh:
            pos=xyz(a.get_actor_location())
            if math.dist(pos,xyz(center))<8200:others.append([a.get_actor_label(),*pos,a.static_mesh_component.static_mesh.get_name()])
        if i%900==0:yield
    put(task+'-roots',roots)
    put(task+'-actors',others)
    put(task+'-hits',{h['id']:trace(h) for h in trial['plants']})
    put(task+'-bounds',{k:u.load_asset(assets[k]).get_bounding_box().export_text() for k in ['Meadow','Grass','Heads']})
def plans():
    for i in range(132,136):
        def L(a,b,h):return local((a,b,h),B[i][1],B[i][2])
        yield str(i)+'in',L(.15,1,.72),L(0,5,.25)
        yield str(i)+'out',L(1,11,1.05),L(0,4,.22)
    road=f.load('suburbways')['square']
    for i,j in [(0,9),(16,25),(32,41),(46,54),(56,62),(64,70),(75,69)]:
        def R(k,h):
            x,y,t,w,l,z,*_=road[k]
            return x,y,z+h
        yield 'road'+str(i),R(i,.85),R(j,.18)
    yield 'strip',(490,158,-76),(491,165,-79)
def shots():
    rt=u.RenderingLibrary.create_render_target2d(world,960,540,u.TextureRenderTargetFormat.RTF_RGBA8)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*f.point(S,(490,160,-76))),transient=True)
    try:
        cap=cam.capture_component2d
        for k,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,fov_angle=85.).items():cap.set_editor_property(k,v)
        for key,a,b in plans():
            cam.set_actor_location_and_rotation(*f.view(S,a,b),False,True)
            for _ in range(10):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(d),task+'-'+key+'.png')
    finally:
        actors.destroy_actor(cam)
        u.RenderingLibrary.release_render_target2d(rt)
def work():
    before=read(d/'inspect-info.json')
    assert digest(points[:45])==before['h05']
    assert sorted(dirty()-{graph})==before['dirty']
    if task in ('mask','narrow'):
        assert sha(file.read_bytes())==orig
        if task=='mask':assert graph not in dirty() and len(points)==45
        else:assert graph in dirty() and digest(points)==read(d/'expected.json')['all']
        for k,h in trial['sha256'].items():
            path=root/'Saved/Zasevye'/(k if k.endswith('.raw') else k+'.json')
            assert sha(path.read_bytes())==h,k
        boxes=read(d.parent/'Meadow-mask.json')
        assert len(boxes)==134
        added=[]
        for i,row in enumerate(boxes):
            tag,x,y,z,yaw,w,b=row
            extra=0 if task=='narrow' else .62-{'house':.4,'steps':.4,'road':.25,'approach':.27}[tag.split('/')[0]]
            w+=extra;b+=extra
            row[-2:]=[w,b]
            p=u.PCGPoint()
            p.bounds_min=u.Vector(-100*w,-100*b,-550)
            p.bounds_max=u.Vector(100*w,100*b,550)
            p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=yaw))
            p.seed=4040200+i;p.density=1.;p.steepness=1.
            added.append(p)
        put('applied-mask',boxes)
        put('expected',dict(all=digest(points[:45]+added)))
        g.modify()
        settings.modify()
        settings.set_editor_property('points_to_create',points[:45]+added)
        g.force_notification_for_editor()
        yield
        assert digest(list(settings.get_editor_property('points_to_create')))==read(d/'expected.json')['all']
        return
    if task=='restore':
        loc,(pitch,yaw,roll)=before['cam']
        ue.set_level_viewport_camera_info(u.Vector(*loc),u.Rotator(pitch=pitch,yaw=yaw,roll=roll))
        yield
        return
    assert digest(points)==read(d/'expected.json')['all']
    if task=='save':
        assert sha(file.read_bytes())==orig and graph in dirty()
        assert u.EditorAssetLibrary.save_loaded_asset(g,True)
        yield
        assert graph not in dirty() and sha(file.read_bytes())!=orig
        put('saved',dict(sha=sha(file.read_bytes()),dirty=sorted(dirty()),points=len(points),digest=digest(points)))
        return
    yield from scan()
    if task in ('after','final'):yield from shots()
