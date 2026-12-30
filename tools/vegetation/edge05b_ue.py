"""Explicit UE 5.8 entry points. Import does not run an operation."""
import math
import unreal as u
from edge05b import OUT,V,PIN,LABEL,ROOT,source,check_owner,require,select,batch,load,write,digest
RUN=OUT/'live'
PENDING=RUN/'pending.json'
RECEIPT=RUN/'saved.json'
current=None

def xyz(v):return [v.x,v.y,v.z]
def dirty():
    api=u.EditorLoadingAndSavingUtils
    return {p.get_path_name() for p in list(api.get_dirty_map_packages())+list(api.get_dirty_content_packages())}
def context():
    editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    require(not editor.is_in_play_in_editor() and world.get_path_name()=='/Game/HOE/Maps/Province_West.Province_West','Wrong session')
    return world,u.get_editor_subsystem(u.EditorActorSubsystem)
def radius(sm):
    b=sm.get_bounding_box()
    return max(math.hypot(i.x,j.y) for i in [b.min,b.max] for j in [b.min,b.max])
def trace(world,h):
    x,y,z=h['ground_cm']
    hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+180),u.Vector(x,y,z-120),
        u.TraceTypeQuery.ECC_VISIBILITY,True,[],u.DrawDebugTrace.NONE,False)
    if isinstance(hit,tuple):hit=hit[1]
    if hit:
        t=hit.to_tuple()
        return [t[4].z,next((c.get_owner().get_actor_label() for c in t if isinstance(c,u.PrimitiveComponent)),'?')]
def inventory(world,rows,ignore=None):
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor)
    labels=[]
    existing={a['label']:a for a in load(V/'live/saved.json')['actors']}
    found=set();obs=[];crops=0
    centre=[sum(h['ground_cm'][j] for h in rows)/len(rows) for j in range(3)]
    for actor in actors:
        if actor==ignore:continue
        label=actor.get_actor_label()
        labels.extend([label]+[str(t) for t in actor.get_editor_property('tags') if str(t).startswith('VEG-W04-05')])
        if label in existing:
            a=existing[label]
            require(label not in found and actor.get_name()==a['id'] and
                actor.static_mesh_component.static_mesh.get_path_name()==a['mesh'] and
                math.dist(xyz(actor.get_actor_location()),a['world'])<.1 and
                math.dist(xyz(actor.get_actor_scale3d()),a['scale'])<.001,'V02 drift '+label)
            found.add(label)
        for comp in actor.get_components_by_class(u.StaticMeshComponent):
            sm=comp.static_mesh
            if not sm:continue
            if isinstance(comp,u.InstancedStaticMeshComponent):
                ids=comp.get_instances_overlapping_sphere(u.Vector(*centre),5500,True)
                if not ids:continue
                rad=radius(sm)
                for idx in ids:
                    tr=comp.get_instance_transform(idx,True)
                    scale=max(map(abs,xyz(tr.scale3d)))
                    obs.append((xyz(tr.translation)[:2],rad*scale,label+'/'+sm.get_name()))
                    if sm.get_name().startswith('SM_W06_Croft'):crops+=1
            else:
                # The two regional ground overlays are screened by their pinned strip triangles.
                if label in ('W04_Demesne_Cartway','W04_Demesne_Arable'):continue
                p=xyz(comp.get_world_location())
                r=radius(sm)*max(map(abs,xyz(comp.get_world_transform().scale3d)))
                if math.dist(p[:2],centre[:2])<=5500+r:
                    obs.append((p[:2],r,label))
    check_owner(labels,ignore is None and (PENDING.exists() or RECEIPT.exists()))
    require(found==set(existing) and crops>0,'Missing V02 actors or crop cells')
    return obs,centre

def preflight(ignore=None):
    data,rows=source()
    world,_=context()
    for name in ['grass.Enable','foliage.DensityScale','grass.DensityScale']:
        require(abs(u.SystemLibrary.get_console_variable_float_value(name)-1)<.001,'Unexpected density '+name)
    for k,path in data['assets'].items():
        sm=u.load_asset(path)
        require(sm and all(abs(radius(sm)*h['scale'][0]-100*h['r_m'])<.1 for h in rows if h['asset']==k),'Bounds drift')
    obs,centre=inventory(world,rows,ignore)
    hits={h['id']:trace(world,h) for h in rows}
    accepted,rejected=select(rows,obs,hits)
    return dict(source=PIN,centre=centre,inventory=len(obs),hits=hits,groups=batch(data,accepted),rejected=rejected)
def preview():
    require(current is None,'Already staged')
    plan=preflight()
    RUN.mkdir(exist_ok=True)
    write(RUN/'review.json',plan)
    return [(g['kind'],len(g['instances'])) for g in plan['groups']]
def package_path(actor):
    name=actor.get_package().get_path_name()
    require(name.startswith('/Game/__ExternalActors__/HOE/Maps/Province_West/'),'Not an external actor')
    return ROOT/'HOE/Content'/(name[6:]+'.uasset')
def verify(a,plan):
    require(a.get_actor_label()==LABEL and a.actor_has_tag(LABEL),'Lost ownership')
    components=a.get_components_by_class(u.InstancedStaticMeshComponent)
    require(len(components)==len(plan['groups']),'Unexpected components')
    for g in plan['groups']:
        c,=[c for c in components if c.static_mesh.get_path_name()==g['mesh']]
        require(c.get_instance_count()==len(g['instances']) and str(c.get_collision_profile_name())=='NoCollision'
            and not c.get_editor_property('can_ever_affect_navigation'),'Count, collision or navigation')
        for h in g['instances']:
            tr=c.get_instance_transform(h['index'],True)
            require(math.dist(xyz(tr.translation),h['world_cm'])<.3 and
                math.dist(xyz(tr.scale3d),h['scale'])<.001 and
                abs((tr.rotation.rotator().yaw-h['yaw_deg']+180)%360-180)<.1,'Transform '+h['id'])
def stage():
    global current
    require(current is None,'Already staged')
    world,api=context()
    before=dirty()
    plan=preflight()
    require(plan==load(RUN/'review.json') and plan['groups'],'Review changed or empty')
    require(before==dirty(),'Packages changed during review')
    write(PENDING,dict(plan=plan,dirty=sorted(before)),exclusive=True)
    a=api.spawn_actor_from_class(u.Actor,u.Vector(*plan['centre']))
    require(a,'Spawn failed')
    current=(a,plan,before)
    a.set_actor_label(LABEL)
    a.set_editor_property('tags',[LABEL,'W04'])
    a.set_folder_path('West/Zasevye')
    require(not package_path(a).exists(),'Existing package')
    sds=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    for group in plan['groups']:
        cls=u.InstancedStaticMeshComponent
        prior=list(a.get_components_by_class(cls))
        parent=sds.k2_gather_subobject_data_for_instance(a)[0]
        sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent,new_class=cls,blueprint_context=None))
        c,=[v for v in a.get_components_by_class(cls) if v not in prior]
        c.set_editor_property('mobility',u.ComponentMobility.STATIC)
        c.set_static_mesh(u.load_asset(group['mesh']))
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('can_ever_affect_navigation',False)
        c.set_cull_distances(8000,10500)
        transforms=[u.Transform(u.Vector(*h['world_cm']),u.Rotator(yaw=h['yaw_deg']),u.Vector(*h['scale'])) for h in group['instances']]
        c.add_instances(transforms,False,True)
    verify(a,plan)
    require(dirty()==before|{a.get_package().get_path_name()},'Unexpected dirty packages')
    write(RUN/'staged.json',dict(id=a.get_name(),package=a.get_package().get_path_name(),plan=plan),exclusive=True)
def save_reviewed():
    require(current is not None and not RECEIPT.exists(),'No unique staged actor')
    a,plan,before=current
    require(preflight(a)==plan,'Changed occupancy or ground')
    verify(a,plan)
    staged=load(RUN/'staged.json')
    pkg=a.get_package()
    path=package_path(a)
    require(staged==dict(id=a.get_name(),package=pkg.get_path_name(),plan=plan),'Stage changed')
    require(not path.exists() and pkg.get_path_name() not in before and dirty()==before|{pkg.get_path_name()},'Save refused')
    require(u.EditorLoadingAndSavingUtils.save_packages([pkg],False),'Save failed')
    require(path.is_file() and dirty()==before,'Check save state')
    verify(a,plan)
    write(RECEIPT,dict(sha256=digest(path),actor=staged,dirty=sorted(dirty())),exclusive=True)
