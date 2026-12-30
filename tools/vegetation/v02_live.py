import hashlib, math
import w04_field as f
from w04_craft import local
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(n,obj):(d/(n+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
trial=read(d.parent/'trial.json')
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def xyz(v):return [v.x,v.y,v.z]
def camstate():
    loc,rot=ue.get_level_viewport_camera_info()
    return [xyz(loc),[rot.pitch,rot.yaw,rot.roll]]
def trace(h):
    x,y,z=h['world_ground_cm']
    hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+180),u.Vector(x,y,z-120),u.TraceTypeQuery.ECC_VISIBILITY,True,[],u.DrawDebugTrace.NONE,False)
    if isinstance(hit,tuple):hit=hit[1]
    if hit:
        t=hit.to_tuple()
        return [t[4].z,next((c.get_owner().get_actor_label() for c in t if isinstance(c,u.PrimitiveComponent)),'?')]
def scan():
    roots=[]
    center=u.Vector(*f.point(S,(-647.701,-662.644,-82.8)))
    others=[]
    for i,a in enumerate(u.GameplayStatics.get_all_actors_of_class(world,u.Actor)):
        for comp in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not comp.static_mesh:continue
            ids=comp.get_instances_overlapping_sphere(center,5500,True)
            if not ids:continue
            name=comp.static_mesh.get_name()
            for j in ids:
                tr=comp.get_instance_transform(j,True)
                roots.append([name,*xyz(tr.translation),tr.scale3d.x,a.get_actor_label()])
        if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh:
            pos=xyz(a.get_actor_location())
            if math.dist(pos,xyz(center))<5500:others.append([a.get_actor_label(),*pos,a.static_mesh_component.static_mesh.get_name()])
        if i%900==0:yield
    put(task+'-roots',roots)
    put(task+'-actors',others)
    put(task+'-hits',{h['id']:trace(h) for h in trial['plants']})
    put(task+'-bounds',{k:u.load_asset(assets[k]).get_bounding_box().export_text() for k in ['Grass','Bent']})
def shots():
    rt=u.RenderingLibrary.create_render_target2d(world,960,540,u.TextureRenderTargetFormat.RTF_RGBA8)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*f.point(S,(-647,-663,-78))),transient=True)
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
S=trial['frame_cm_deg']
assets=trial['assets']
prefix='VEG-W04-04_'
def plans():
    yield 'overview',(-647,-676,-51),(-647,-663,-83)
    yield 'west',(-673,-662,-81.15),(-663,-658,-82.6)
    yield 'east',(-641,-664,-81.27),(-630,-658,-82.8)
    yield 'rye',(-641,-664,-81.35),(-631,-669,-82.9)
    yield 'oats',(-670,-664,-81.29),(-662,-668,-82.7)
    yield 'gate',(-650,-674,-81.83),(-647,-662,-82.8)
    yield 'edge',(-673,-659,-81.9),(-667,-658,-82.7)
    yield 'P01',(-631,-665,-81.15),(-631,-658,-82.75)
def group():return [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith(prefix)]
def job():
    graph=root/'Content/HOE/World/West/Zasevye/PCG_W04_CrownLand.uasset'
    info=dict(cam=camstate(),dirty=sorted(dirty()),group=len(group()),sha=sha(graph.read_bytes()),cv={k:u.SystemLibrary.get_console_variable_float_value(k) for k in ['grass.Enable','foliage.DensityScale','grass.DensityScale']})
    put(task+'-info',info)
    if task=='inspect':
        assert not group() and not (d/'origin.json').exists()
        put('origin',info)
        ue.set_level_viewport_camera_info(*f.view(S,(-647,-678,-67),(-647,-662,-83)))
        yield
        return
    old=read(d/'origin.json')
    assert old['sha']==info['sha']
    if task=='restore':
        loc,(pitch,yaw,roll)=old['cam']
        ue.set_level_viewport_camera_info(u.Vector(*loc),u.Rotator(pitch=pitch,yaw=yaw,roll=roll))
        yield
        return
    if task in ('before','after','verify'):
        yield from scan()
        if task!='verify':yield from shots()
    else:yield from work()
def record():
    rows=[]
    for a in sorted(group(),key=lambda a:a.get_actor_label()):
        c=a.static_mesh_component
        rows.append(dict(label=a.get_actor_label(),id=a.get_name(),package=a.get_package().get_path_name(),mesh=c.static_mesh.get_path_name(),world=xyz(a.get_actor_location()),yaw=a.get_actor_rotation().yaw,scale=xyz(a.get_actor_scale3d()),collision=str(c.get_collision_profile_name()),guid=a.get_editor_property('actor_guid').export_text()))
    return rows
def path(n):return root/'Content'/(n[6:]+'.uasset')
def work():
    baseline=set(read(d/'origin.json')['dirty'])
    if task=='make':
        assert not group() and dirty()==baseline and not (d/'made.json').exists()
        for name,value in trial['hashes_sha256'].items():
            assert sha((root/'Saved/Zasevye'/name).read_bytes())==value,name
        yield from scan()
        roots=read(d/'make-roots.json')
        assert sorted(roots)==sorted(read(d/'before-roots.json')) and not read(d/'make-actors.json')
        meshes={k:u.load_asset(v) for k,v in assets.items()}
        plan=[]
        for h in trial['plants']:
            x,y,z=h['world_ground_cm']
            height,label=trace(h)
            assert label.startswith('Landscape') and abs(height-z)<3
            sm=meshes[h['asset']]
            bounds=sm.get_bounding_box()
            scale=h['scale']
            radius=scale*max(math.hypot(a.x,b.y) for a in (bounds.min,bounds.max) for b in (bounds.min,bounds.max))
            gaps={k:v*100-radius for k,v in h['clearance_m'].items()}
            gaps['crop']=min(math.hypot(x-X,y-Y)-radius-600*k for name,X,Y,Z,k,_ in roots)
            gaps['other']=min([math.hypot(x-row['pos'][0],y-row['pos'][1])-radius-row['radius'] for row in plan]+[9999])
            plan.append(dict(label=prefix+h['id'],pos=[x,y,height-2],yaw=h['yaw_deg'],scale=scale,asset=h['asset'],radius=radius,gaps=gaps,delta=height-z,accept=min(gaps.values())>20))
        put('plan',plan)
        assert any(row['accept'] for row in plan)
        for row in plan:
            if not row['accept']:continue
            a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*row['pos']),u.Rotator(yaw=row['yaw']))
            a.set_actor_label(row['label'])
            a.set_editor_property('tags',['VEG-W04-04','W04'])
            a.set_folder_path('West/Zasevye')
            a.set_actor_scale3d(u.Vector(*([row['scale']]*3)))
            c=a.static_mesh_component
            c.set_static_mesh(meshes[row['asset']])
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('ld_max_draw_distance',10500.)
        yield
        put('made',record())
    if task=='save':
        rows=record()
        assert rows and rows==read(d/'made.json')
        packs={a.get_package().get_path_name():a.get_package() for a in group()}
        assert len(packs)==len(rows) and dirty()==baseline|set(packs)
        assert all(n.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/') and not path(n).exists() for n in packs)
        assert all(r['collision']=='NoCollision' for r in rows)
        assert save.save_packages(list(packs.values()),False)
        yield
        assert dirty()==baseline
        put('saved',dict(actors=record(),sha256={n:sha(path(n).read_bytes()) for n in packs},dirty=sorted(dirty())))
    if task=='bounds':
        radii={}
        for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor):
            for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                if not c.static_mesh or not c.static_mesh.get_name().startswith('SM_W06_Croft'):continue
                b=c.static_mesh.get_bounding_box()
                radii[c.static_mesh.get_name()]=max(math.hypot(i.x,j.y) for i in [b.min,b.max] for j in [b.min,b.max])
        put('crop-radii',radii)
