"""Pedestrian and cart routes through W06."""
from w06_moor import *
def run(tag):
    if tag=='join':yield from join()
    if tag=='obstacles':yield from obstacles()
    if tag=='crop':yield from crop()
    if tag=='walk':
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            trial=Crossing('way')
            while not trial.done:yield
        finally:test_et20.ws.set_level_viewport_camera_info(*view)
    if tag=='scan':scan(world)
    if tag.startswith('net'):
        import w06_network
        yield from importlib.reload(w06_network).run(tag[3:])
    if tag=='build':yield from build()
    if tag=='scene':yield from scene()
    if tag=='bore':yield from bore()
    if tag=='section':yield from section()
    if tag=='survey':yield from survey()
    yield
def survey():
    p,r=test_et20.ws.get_level_viewport_camera_info()
    dump('way_view',[xyz(p),[r.pitch,r.yaw,r.roll]])
    print('WAY_VIEW',xyz(p),r.pitch,r.yaw)
    raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple)else raw
    report={}
    for d in ds:
        k=str(d.get_editor_property('label'));name=d.get_editor_property('native_class').get_name()
        if name.startswith('Hoe')or k.startswith(('Place_','W06_','Resource_','Mine_')):
            box=d.get_editor_property('bounds')
            lo,hi=box.min,box.max
            x,y,z=[.5*(i+j)for i,j in zip(xyz(lo),xyz(hi))]
            if -1400000<x<-310000 and 400000<y<1100000:report[k]=[name,x,y,z]
    dump('way_places',report)
    print('WAY_PLACES',len(report))
    labels={k['name'] for k in load('talus')}|{'W06_PilgrimsRoad','W06_PCG_Embankment','W06_PCG_StationHeather'}
    cur=current(labels)
    dump('way_talus',{k:[pos(cur[k]),cur[k].static_mesh_component.static_mesh.get_name()] for k in labels if k in cur and isinstance(cur[k],u.StaticMeshActor)})
    for k in ('W06_PCG_Embankment','W06_PCG_StationHeather'):
        print('WAY_FOLIAGE',k,cur[k].get_editor_property('pcg_component').get_graph().get_name())
    yield

def waypoint(x,y,z=0):
    a,b=turn((x,y),14.093704224)
    return [-490500+100*a,933980+100*b,100*z]
def section():
    rows=[]
    for j in range(-340,343):
        row=[]
        for i in [-9,-5,0,5,9]:
            p=u.Vector(*waypoint(i,.5*j))
            hits=u.SystemLibrary.line_trace_multi(world,p+u.Vector(0,0,6000),p-u.Vector(0,0,9000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(hits,tuple):hits=hits[1]
            rec=[]
            for h in hits or []:
                t=h.to_tuple()
                c=next((v for v in t if isinstance(v,u.PrimitiveComponent)),None)
                if c:rec.append([round(t[4].z,2),c.get_owner().get_actor_label()])
            row.append(rec)
        rows.append(row)
        if j%97==0:yield
    dump('way_section',rows)
    print('WAY_SECTION',len(rows))
    yield from frames('',[bird('StationEye',waypoint(0,0,-12),waypoint(16,-228,54),75),bird('StationOut',waypoint(0,70,-32),waypoint(0,206,1),87)])


def shot(ctx,x,y,top=3600,bottom=-5600):
    h=u.SystemLibrary.line_trace_single(ctx,u.Vector(x,y,top),u.Vector(x,y,bottom),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
    if isinstance(h,tuple):h=h[1]
    if not h:return [None,'-']
    t=h.to_tuple()
    c=next((v for v in t if isinstance(v,u.PrimitiveComponent)),None)
    return [round(t[4].z,2),c.get_owner().get_actor_label()if c else '?']
def bore():
    rows=[]
    for i in range(-39,24):
        row=[]
        for j in range(-103,201):
            x,y,_=waypoint(i,j)
            row.append(shot(world,x,y,-2840 if -64<j<60 else 5400))
        rows.append(row)
        if i%7==0:yield
    dump('way_bore',rows)
    print('WAY_BORE',len(rows))
    yield

def build():
    import w06_waykit as wk,build_west_watershed as ws
    library();k=importlib.reload(wk)
    before=dirty();axis=load('way_axis')
    changes={}
    cur=current({row['name'].replace('Underpass','Talus') for row in load('way_notch')})
    old=ws.src,ws.dest
    try:
        ws.src=src;ws.dest=dest
        for row in load('way_notch'):
            key=row['name'].replace('Underpass','Talus');a=cur[key]
            assert dist(pos(a),row['center'])<.01 and a.static_mesh_component.static_mesh.get_name()in ['SM_'+key,'SM_'+row['name']]
            if not eal.does_asset_exist(dest+'/SM_'+row['name']):ws.bake(row,a.static_mesh_component.get_material(0))
            changes[key]=(row['name'][4:],pos(a),0)
            yield
    finally:ws.src,ws.dest=old
    forge('GarrisonVault',k.masons(axis,load('way_sides')));yield
    forge('SaddleLane',k.approach(axis));yield
    retrofit(changes,before)
    yield from make([(n,n,waypoint(0,0),14.093704224,True)for n in ('GarrisonVault','SaddleLane')],before,'underpass')
    lamps={}
    for i,y in enumerate(range(-47,51,14)):
        z=min(axis,key=lambda p:abs(p[1]-y))[2]
        lamps['W06_ArchLantern%02d'%i]=(waypoint(-13+(-1)**i*3.71,y,z+2.86),303.,1238.)
    for sign,y in [(-1,-52),(1,54)]:
        z=min(axis,key=lambda p:abs(p[1]-y))[2]
        for s in (-1,1):
            lamps['W06_Mouth_%s_%s'%(sign,s)]=(waypoint(-13+s*5.73,y+sign*2.7,z+3.46),382.,1090.)
    lights(lamps,before)
    print('WAY_BUILD',dirty()-before)
    yield from scene()
def scene():
    f=waypoint
    yield from frames('',[bird('GateUnder',f(-13,-52,-29.4),f(-7,-84,-31.2),76),bird('GateSouth',f(-13,54,-30),f(-13,88,-30.6),69),bird('Caravan',f(-13,19,-32.59),f(-11,-28,-33.1),85),bird('ArchAerial',f(-69,13,-24),f(-54,-253,103),81),bird('ArchJoin',f(-15,166,-35),f(-5,212,-21),79)])


def reserve(paths):
    table={}
    for path in paths:
        for x,y,z,r in path:
            k,l=floor(x/1600),floor(y/1600)
            for i in range(k-1,k+2):
                for j in range(l-1,l+2):table.setdefault((i,j),[]).append((x,y,z,r))
    return lambda x,y,z,r:any(abs(z-h)<1450+r and (x-a)**2+(y-b)**2<(s+r)**2 for a,b,h,s in table.get((floor(x/1600),floor(y/1600)),()))
def axle():
    return [[*waypoint(x,y,z),795 if -93<y<105 else 446]for x,y,z in load('way_axis')]
def obstacles():
    path=axle();test=reserve([path])
    a,b,c=zip(*[p[:3]for p in path])
    bounds=u.Box(min=u.Vector(min(a)-2200,min(b)-2200,-6000),max=u.Vector(max(a)+2200,max(b)+2200,2000))
    data={}
    for comp in u.ObjectIterator(u.InstancedStaticMeshComponent):
        o=comp.get_owner()
        if not comp.static_mesh or not o or o.get_world()!=world or comp.get_instance_count()<1:continue
        ids=comp.get_instances_overlapping_box(bounds,True)
        if not ids:continue
        b0=comp.static_mesh.get_bounding_box();box=(b0.max-b0.min)*.5
        for i in ids:
            t=comp.get_instance_transform(i,True)
            if isinstance(t,tuple):t=t[1]
            p=t.translation;rad=max(box.x,box.y)*t.scale3d.x
            if test(p.x,p.y,p.z,min(800.,rad)):
                data.setdefault(o.get_actor_label()+'__'+comp.static_mesh.get_name(),[]).append([*xyz(p),rad])
        yield
    dump('way_conflict',data)
    for k in data:print('WAY_CONFLICT',k,len(data[k]))


def prune(key,name,blocked,before):
    from place_w05_detail import groups
    v=current({key})[key]
    c=v.get_editor_property('pcg_component');old=c.get_graph()
    path=dest+'/Lanes/PCG_W06_'+name
    if old.get_path_name().startswith(path):return
    assert v.get_package().get_path_name() not in before
    count=sum(groups(v).values())
    removed=0;edits=[]
    for i,node in enumerate(old.get_editor_property('nodes')):
        s=node.get_settings()
        if not isinstance(s,u.PCGCreatePointsSettings):continue
        pts=s.get_editor_property('points_to_create')
        ok=[pt for pt in pts if not blocked(pt.transform)]
        if len(pts)!=len(ok):
            removed+=len(pts)-len(ok)
            edits.append((i,ok))
        yield
    print('WAY_PRUNE',key,removed,count)
    if not removed:return
    assert removed<count
    if not eal.does_asset_exist(path):
        h=eal.duplicate_asset(old.get_path_name().split('.')[0],path)
        for i,points in edits:
            h.get_editor_property('nodes')[i].get_settings().set_editor_property('points_to_create',points)
        h.force_notification_for_editor()
        assert eal.save_loaded_asset(h,False)
    h=u.load_asset(path)
    v.modify();c.modify()
    if c.get_editor_property('generated'):
        c.cleanup_local(True)
        end=time.monotonic()+70
        while c.get_editor_property('generated'):
            assert time.monotonic()<end
            yield
        yield
    c.set_graph(h);c.generate(True)
    end=time.monotonic()+90
    while not c.get_editor_property('generated') or sum(groups(v).values())!=count-removed:
        assert time.monotonic()<end,(key,count,removed,sum(groups(v).values()))
        yield
    for _ in range(3):yield
    commit([v],before)
    print('WAY_PLANTED',key,count-removed)
def crop():
    before=dirty();data=load('way_conflict')
    for key in ['Embankment','Cliffs']:
        label='W06_PCG_'+key
        points={(round(x/4),round(y/4))for k,v in data.items() if k.startswith(label+'__')for x,y,*_ in v}
        def blocked(t):
            p=t.translation
            return (round(p.x/4),round(p.y/4))in points
        yield from prune(label,'Arch'+key,blocked,before)
    print('WAY_CLEARED',dirty()-before)
    yield from scene()


def inspect_route(ctx,paths,hero=None,step=45.):
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero] if hero else [],u.DrawDebugTrace.NONE,False]
    r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size() if hero else (42.,96.)
    def take(x):return x[1]if isinstance(x,tuple)else x
    def who(v):
        c=next((x for x in v.to_tuple() if isinstance(x,u.PrimitiveComponent)),None)
        return c.get_owner().get_actor_label()if c else '?'
    errors=[];samples=0;limit=0
    for name,path in paths.items():
        prev=None
        for j,(a,b) in enumerate(zip(path,path[1:])):
            n=ceil(dist(a,b)/step)
            for i in range(n):
                p=u.Vector(*[x+(y-x)*i/n for x,y in zip(a,b)])
                ray=take(u.SystemLibrary.line_trace_single(ctx,p+u.Vector(0,0,66),p-u.Vector(0,0,77),*args));samples+=1
                if not ray:errors.append([name,j,'gap']);prev=None;continue
                elev=ray.to_tuple()[4].z
                if abs(elev-p.z)>28:errors.append([name,j,'height',who(ray),round(elev-p.z)])
                if prev:
                    limit=max(limit,abs(prev.z-elev))
                    if abs(prev.z-elev)>29:errors.append([name,j,'step',who(ray),round(prev.z-elev)])
                    lift=max(prev.z,elev)+h+18.
                    block=take(u.SystemLibrary.capsule_trace_single(ctx,u.Vector(prev.x,prev.y,lift),u.Vector(p.x,p.y,lift),r,h,*args))
                    if block:errors.append([name,j,'block',who(block)])
                prev=u.Vector(p.x,p.y,elev)
    print('WAY_SCAN',samples,len(errors),round(limit,2),errors[:3])
    return dict(count=samples,errors=errors,maxStep=limit)
def scan(ctx,hero=None):
    path=axle();paths={}
    for s in (0,-236,236):
        pts=[]
        for i,(x,y,z,_) in enumerate(path):
            a,b=path[max(i-1,0)][:2];c,d=path[min(i+1,len(path)-1)][:2];phi=atan2(d-b,c-a)
            pts.append([x-s*sin(phi),y+s*cos(phi),z])
        paths[str(s)]=pts
    report=inspect_route(ctx,paths,hero)
    dump('way_trace'+('pie' if hero else 'edit'),report)
    return len(report['errors'])


def join():
    import w06_waykit as wk,build_w06_approach as ap
    library();before=dirty()
    forge('ForkArrival',importlib.reload(ap).causeway(load('clear_entry')['road'],junction=True));yield
    forge('SaddleFork',importlib.reload(wk).approach(load('way_axis')));yield
    retrofit({'W06_PilgrimsRoad':('ForkArrival',ap.plan['road'][0],0),'W06_SaddleLane':('SaddleFork',waypoint(0,0),14.093704224)},before)
    scan(world)
    f=waypoint
    yield from frames('',[bird('GateFork',f(-16,190,-38),f(-21,149,-12),73),bird('GateRoad',f(-13,99,-35),f(-16,190,-33.5),70)])
    print('WAY_JOIN',dirty()-before)


class Crossing(Visit):
    def walk(self,w):
        for i in range(25):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        # Begin before the arch turn and continue along the original gate road.
        pts=[waypoint(*p) for p in load('way_axis') if p[0]>-42 and p[1]>-119]+load('clear_entry')['road'][110:147]
        v=hero.character_movement
        v.stop_movement_immediately()
        hero.set_actor_location(u.Vector(*pts[0])+u.Vector(0,0,h+27),False,True)
        v.set_movement_mode(u.MovementMode.MOVE_FALLING)
        for i in range(72):yield
        err=scan(w,hero)
        n=1;since=0;length=0;trace=[];falls=0
        start=u.GameplayStatics.get_time_seconds(w)
        for i in range(11500):
            p=hero.get_actor_location()
            while n<len(pts)and hypot(pts[n][0]-p.x,pts[n][1]-p.y)<92:
                length+=dist(pts[n-1],pts[n]);n+=1;since=i
                if n%82==0:print('WAY_TRAVEL',n,round(length/100,1),p)
            if n==len(pts):break
            dx,dy=pts[n][0]-p.x,pts[n][1]-p.y;d=hypot(dx,dy)
            if i%7==0:trace.append([n,*xyz(p),str(v.movement_mode)])
            if v.movement_mode==u.MovementMode.MOVE_FALLING:falls+=1
            if i-since>132 or d>440 or u.GameplayStatics.get_time_seconds(w)-start>210:break
            hero.add_movement_input(u.Vector(dx/d,dy/d,0),1.,True)
            yield
        v.stop_movement_immediately()
        stats=dict(success=n==len(pts),node=n,goal=len(pts),length=round(length/100,1),end=xyz(p),errors=err,fallFrames=falls)
        dump('way_play',dict(stats=stats,trace=trace))
        print('WAY_TEST',stats)

