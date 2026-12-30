import hashlib, math
import w04_field as f

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(n,obj):(d/(n+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
trial=read(d.parent/'calculation.json')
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
folder=root/'Saved/Zasevye/C1Review/B01'
def plans():yield from (r for r in read(folder/'B01-fix-cameras.json') if r[0] in ('Street','Rise','Arch','Plan','Court','Facade'))
def inside(x,y,q):
    return sum((b>y)!=(e>y) and x<a+(c-a)*(y-b)/(e-b) for (a,b),(c,e) in zip(q,q[1:]+q[:1]))%2
def audit(stage):
    surfaces=read(folder/'B01-mask.json')['C1metres']
    rows=read(d/(stage+'-roots.json'))
    result={'inside':[],'outside':[],'edge':[]}
    for name,x,y,z,scale,owner in rows:
        if name!='SM_West_Meadow':continue
        def offset(a,b,t):
            t=math.radians(t)
            return ((a*math.cos(t)+b*math.sin(t))/100,(b*math.cos(t)-a*math.sin(t))/100)
        a,b=offset(x-S[0],y-S[1],S[3])

        on=[k for k,q in surfaces.items() if inside(a,b,q)]
        hit=False
        for tag,i,j,h,t,w,r in delta:
            u0,v0=offset(x-i,y-j,t)
            if abs(u0)<=w and abs(v0)<=r and abs(z-h)<=550:hit=True;break
        row=[round(x,2),round(y,2),round(z,2),on]
        result['inside' if on else 'edge' if hit else 'outside'].append(row)
    put(stage+'-audit',result)
    assert result['outside']
    return result

delta=read(d/'refined.json')
def job():
    assert __debug__ and sha((d.parent/'calculation.json').read_bytes())=='b120ad3393c956a991f50e8e9d932eb114dfcb78f619aec0b575bf75fae36fa5'
    assert sha((d.parent/'delta.json').read_bytes())==trial['delta_sha256'] 
    assert sha((d/'refined.json').read_bytes())=='cf33394d1bef2b8dade649d788e92ab71ae1f68796501fa5a3e80c494b634d9a'
    assert digest(points[:218])==trial['graph']['digest']
    if task=='restore':
        loc,(pitch,yaw,roll)=read(d/'before-info.json')['cam']
        rot=u.MathLibrary.find_look_at_rotation(u.Vector(*loc),u.Vector(*f.point(S,(526.3,119,-78.6))))
        ue.set_level_viewport_camera_info(u.Vector(*loc),rot)
        yield
        put('return-view',camstate())
        yield
        return
    for k,h in trial['sha256'].items():assert sha((root/'Saved/Zasevye'/(k+'.json')).read_bytes())==h,k
    manifest=read(folder/'B01-saved.json')
    for n,h in manifest['sha256'].items():assert sha((root/'Content'/(n[6:]+'.uasset')).read_bytes())==h,n
    for row in manifest['actors']:
        a,=[a for a in aa if a.get_actor_label()==row['label']]
        assert math.dist(xyz(a.get_actor_location()),row['world'])<.2
        assert abs((a.get_actor_rotation().yaw-row['yaw']+180)%360-180)<.01
        assert math.dist(xyz(a.get_actor_scale3d()),row['scale'])<.001
        assert a.static_mesh_component.static_mesh.get_path_name()==row['mesh']
    assert u.SystemLibrary.get_console_variable_float_value('grass.Enable')>0
    if task=='before':
        assert sha(file.read_bytes())==orig and graph not in dirty() and len(points)==218
        put('before-info',dict(cam=camstate(),dirty=sorted(dirty()),sha=orig))
        yield from scan()
        audit(task)
        yield from shots()
        return
    before=read(d/'before-info.json')
    assert sorted(dirty()-{graph})==before['dirty']
    if task=='trim':
        assert digest(points)==read(d/'expected.json')['all'] and graph in dirty() and sha(file.read_bytes())==orig
        check=audit('before')
        assert check['inside'] and not check['edge']
        added=[]
        for i,(tag,x,y,z,t,w,b) in enumerate(delta):
            assert tag==f'B01/{i:03}' and 0<w<5.1 and 0<b<5.1
            p=u.PCGPoint()
            p.bounds_min=u.Vector(-100*w,-100*b,-550)
            p.bounds_max=u.Vector(100*w,100*b,550)
            p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=t))
            p.seed=4041000+i;p.density=1.;p.steepness=1.
            added.append(p)
        put('expected',dict(all=digest(points[:218]+added)))
        g.modify()
        settings.modify()
        settings.set_editor_property('points_to_create',points[:218]+added)
        g.force_notification_for_editor()
        yield
        assert digest(list(settings.get_editor_property('points_to_create')))==read(d/'expected.json')['all']
        return
    assert len(points)==218+len(delta) and digest(points)==read(d/'expected.json')['all']
    if task.startswith('probe'):
        yield from scan()
        audit(task)
        return
    if task in ('after','verify'):
        if task=='verify':assert graph not in dirty() and sha(file.read_bytes())==read(d/'saved.json')['sha']
        yield from scan()
        check=audit(task)
        yield from shots()
        assert not check['inside'] and not check['edge'] and sorted(check['outside'])==sorted(audit('before')['outside'])
        put(task+'-ok',dict(digest=digest(points),sha=sha(file.read_bytes())))
        return
    assert task=='save' and graph in dirty() and sha(file.read_bytes())==orig
    assert read(d/'after-ok.json')==dict(digest=digest(points),sha=orig)
    assert u.EditorAssetLibrary.save_loaded_asset(g,True)
    yield
    assert sorted(dirty())==before['dirty'] and sha(file.read_bytes())!=orig
    put('saved',dict(sha=sha(file.read_bytes()),dirty=sorted(dirty()),points=len(points),digest=digest(points)))
    put('applied-mask',delta)





