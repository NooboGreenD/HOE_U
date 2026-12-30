"""W06 headwater mill race between the two surveyed rivers."""
from w06_ecotone import *
def run(tag):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if tag=='skypie':yield from skytrial()
    if tag in ('valley','valleysky'):
        test_et20.ws.set_level_viewport_camera_info(u.Vector(-533413,897905,125236),u.Rotator(pitch=-56.0,yaw=283.25))
        yield from checkrace()
        if tag=='valleysky':yield from skytrial()
    if tag=='pcg':yield from existing()
    if tag=='land':yield from carve()
    if tag=='bake':yield from bake()
    if tag=='mills':yield from mills()
    if tag=='plant':yield from plant()
    if tag=='wash':yield from wash()
    if tag=='views':yield from views()
    if tag=='check':yield from checkrace()
    if tag=='weather':yield from weather()
    if tag=='flow':yield from flow()
    if tag=='survey':
        p,r=test_et20.ws.get_level_viewport_camera_info()
        view=[xyz(p),[r.pitch,r.yaw,r.roll]]
        print('WEIR_START',view,dirty())
        dump('weir_view',view)
        out={}
        for a in actors.get_all_level_actors():
            k=a.get_actor_label();c,e=a.get_actor_bounds(False)
            if c.x+e.x<-900000 or c.x-e.x>-275000 or c.y+e.y<510000 or c.y-e.y>880000:continue
            if k.startswith(('Landscape','PCGPartition','WorldPartition','InstancedFoliage')):continue
            out[k]=[a.get_class().get_name(),xyz(c),xyz(e),xyz(a.get_actor_location()),a.get_actor_rotation().yaw]
        dump('weir_objects',out)
        print('WEIR_COUNT',len(out))
    yield

def profile():
    from raise_w06_downs import owner,sample
    before=dirty();land,fam=owner();assert not set(fam).intersection(before)
    z=[]
    try:
        for j in range(888,1119,40):
            pts=[(x*800,y*800)for y in range(j,min(j+40,1119))for x in range(-830,-413)]
            z.extend(list(sample(land,pts)))
            yield
    finally:
        assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
        for k in (dirty()-before)&set(fam):assert assets.set_dirty_flag(fam[k],False)
    dump('weir_land',z)
    print('WEIR_HEIGHTS',len(z),min(z),max(z),dirty())
    cur=current(set())
    for k in ('West_River_34','West_River_38','W06_HeatherWeather','W06_Scroll38_0'):
        if k not in cur:continue
        a=cur[k];c=a.get_component_by_class(u.StaticMeshComponent)
        if c:print('WEIR_RIVER',k,c.static_mesh.get_path_name(),[m.get_path_name()for m in c.get_materials()if m])
def existing():
    cur=current(set())
    print('WEIR_EXIST',len(cur),dirty())
    habitats={}
    for k,a in cur.items():
        if k.startswith('W06_PCG_Wild')or k in ('W06_PCG_Bends','W06_PCG_Riverbanks','W06_PCG_WaysideScree','W06_PCG_Embankment','W06_PCG_Leeward','Nature_West','W05_PCG_Waterline'):
            g=a.get_editor_property('pcg_component').get_graph();details={}
            for n in g.get_editor_property('nodes'):
                s=n.get_settings()
                if not isinstance(s,u.PCGCreatePointsSettings):continue
                l=s.get_editor_property('points_to_create')
                if len(l)==0:continue
                details[str(n.get_editor_property('node_title'))]=[len(l),xyz(l[0].transform.translation)]
            habitats[k]=[g.get_path_name(),details]
            yield
    dump('weir_pcg',habitats);print('WEIR_BIOTA',len(habitats))


def carve():
    import raise_w06_downs as sculpt,shutil,re
    land,fam=sculpt.owner();before=dirty()
    data=load('weir_earth');pts=sum(data.values(),[])
    assert set(data)=={'8_12','9_12'} and not set(fam)&before
    assert all(-590000<x<-353000 and 787000<y<879000 and x%800==y%800==0 and -4460<z<old and old-z<3800 for x,y,z,old in pts)
    needed={sculpt.key(x+i,y+j)for x,y,*_ in pts for i in (-1600,0,1600) for j in (-1600,0,1600)}
    tiles={}
    for k,a in fam.items():
        m=re.search(r'_504_(\d+_\d+)',a.get_name())
        if m and m[1]in needed:tiles[m[1]]=k
    assert set(tiles)==needed,(needed,tiles)
    bk=src/'WeirBefore';bk.mkdir(exist_ok=True)
    for k in tiles.values():
        p=src.parents[1]/'Content'/(k[6:]+'.uasset')
        if not (bk/p.name).exists():shutil.copy2(p,bk/p.name)
    changed={(x,y)for x,y,*_ in pts}
    controls=[(x,y)for x in range(-587200,-359200,4000) for y in range(792000,883200,4000) if (x,y)not in changed and sculpt.key(x,y) in needed]
    # Do the survey, native carve and package verification together on the same editor tick.
    # Do not let an autosave interleave reads and the subsequent save.
    vals=sculpt.sample(land,pts+controls)
    err=[(x,y,h,old)for (x,y,z,old),h in zip(pts,vals)if min(abs(h-z),abs(h-old))>.91]
    print('WEIR_PREFLIGHT',len(pts),len(controls),len(err),err[:2],list(tiles))
    assert not err
    if max(abs(h-z)for (x,y,z,_),h in zip(pts,vals))>.91:
        for tile,rows in data.items():
            assert sculpt.lib.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',sculpt.grid_object(),sculpt.join(rows),[])
        actual=sculpt.sample(land,pts+controls)
        err=max(abs(h-z)for (x,y,z,_),h in zip(pts,actual))
        drift=max(abs(p-q)for p,q in zip(vals[len(pts):],actual[len(pts):]))
        print('WEIR_DELTA',err,drift)
        assert err<.92 and drift<.92
        packs=[fam[k]for k in tiles.values()if k in dirty()]
        assert len(packs)>=2
        commit(packs,before)
        dump('weir_saved',dict(changes=len(pts),controls=len(controls),error=err,drift=drift,tiles=tiles))
    assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
    for k in (dirty()-before)&set(fam):
        if k not in tiles.values():assert assets.set_dirty_flag(fam[k],False)
    print('WEIR_CARVED',len(pts),dirty()-before)
    yield


def bake():
    from w06_farm import extended
    import w06_cliffkit as mk
    before=dirty();mk.init()
    art.pal['Stream']=u.load_asset('/Game/HOE/World/West/Ashwood/M_W05_River')
    rows=[];path=load('weir_bed')
    for j in range(0,len(path)-1,245):
        org=path[j][:3];m=Mesh(491+j);last=None
        for i in range(j,min(len(path),j+246)):
            x,y,z,r,s=path[i]
            offset=0
            if i==0:offset=-645
            if i==len(path)-1:offset=345
            a,b=path[max(i-2,0)],path[min(i+2,len(path)-1)]
            t=atan2(b[1]-a[1],b[0]-a[0])
            r+=1107
            if i<9:r=min(r,826+175*i)
            if len(path)-i<11:r=min(r,1090+168*(len(path)-i-1))
            ring=[(x-org[0]-v*sin(t)+offset*cos(t),y-org[1]+v*cos(t)+offset*sin(t),z-org[2])for v in (-r,-.56*r,0,.56*r,r)]
            if last:
                for k in range(4):
                    tri=[last[k],last[k+1],ring[k+1],ring[k]]
                    for f in (tri[:3],[tri[0],tri[2],tri[3]]):
                        m.face('Stream',f,(f[0][0],f[0][1],f[0][2]-61),.921)
            last=ring
        key='Spillway'+str(j);forge(key,m)
        rows.append((key,key,org,0,False))
        yield
    yield from extended(rows,before,'millwater',455000.)
    cur=current(set());batch=[]
    for k,*_ in rows:
        a=cur['W06_'+k];a.modify();a.static_mesh_component.modify();a.static_mesh_component.set_cast_shadow(False);batch.append(a)
    commit(batch,before)
    # Carry the original carriageway across the valley, preserving all of its junctions.
    route=load('way_courses')['30_1']['path'];org=route[453][:3]
    m=Mesh(319)
    def at(j,v=0,h=0):
        x,y,z,l,r=route[j];a,b=route[j-1],route[j+1]
        t=atan2(b[1]-a[1],b[0]-a[0])
        return (x-org[0]-v*sin(t),y-org[1]+v*cos(t),z-org[2]+h+abs(v/361)*((r if v>=0 else l)-z))
    for j in range(405,486):
        beam(m,'Reef',at(j,0,-94),at(j+1,0,-94),902,113)
        for side in (-1,1):
            v=side*421
            beam(m,'PortPewter',at(j,v,-26),at(j+1,v,-26),106,83)
            beam(m,'PortDampStone',at(j,v,-158),at(j+1,v,-158),115,51)
            for h in [54,112]:beam(m,'PortTarOak',at(j,v,h),at(j+1,v,h),17,17)
            m.box('WaterOak',at(j,v,58),(25,25,132))
            if j%7==0:
                m.box('Reef',at(j,v,72),(59,59,158))
                m.box('PortGlow1',at(j,v,184),(26,26,63))
                m.tube('PortGreenCopper',at(j,v,217),at(j,v,252),38,4,8)
    for j,k in zip([406,413,420,427,434,441,446,460,467,474,481],[413,420,427,434,441,446,460,467,474,481,486]):
        x,y,z,*_=route[j];a,b=route[j],route[k]
        yaw=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        bottom=load('weir_piers')[str(j)]
        h=max(281,z-bottom+368)
        m.box('PortDampStone',at(j,0,-.5*h-73),(396,896,h-128),yaw)
        for e in (-1,1):
            m.tube('Reef',at(j,396*e,-h),at(j,396*e,-123),211,152,9)
            for z0 in range(-228,-int(h),-323):
                m.tube('PortPewter',at(j,e*396,z0-42),at(j,e*396,z0),181,181,9)
        for e in [-1,1]:
            old=None
            for i in range(19):
                t=i/18;r=(k-j)*125;f=1-2*t
                x,y,z=[a+t*(b-a)for a,b in zip(at(j,353*e),at(k,353*e))]
                p=(x,y,z-173-r*(1-sqrt(max(0,1-f*f))))
                if old:beam(m,'Marl',old,p,211,148)
                if i%2==0 and 1<i<17:beam(m,'PortDampStone',p,(x,y,z-107),175,151)
                old=p
    forge('WeaversSpan',m)
    yield from make([('WeaversSpan','WeaversSpan',org,0,True)],before,'millbridge')
    print('WEIR_BRIDGE',dirty()-before)


def plant():
    from w06_sightline import raw_count
    from w06_fen import scatter
    from collections import defaultdict
    keys=load('weir_pcg');cur=current(set(keys))
    reserve=load('weir_mask')
    ranges=defaultdict(list)
    for x,y,l,w in reserve:ranges[round(y/800)].append((x-l,x+l))
    def keep(p):
        t=p.transform.translation
        return not any(x<=t.x<=y for x,y in ranges.get(round(t.y/800),()))
    pts=[]
    for i,(x,y,l,w) in enumerate(reserve):
        p=u.PCGPoint();p.bounds_min=u.Vector(-l,-w,-22000);p.bounds_max=u.Vector(l,w,22000)
        p.transform=u.Transform(location=u.Vector(x,y,0.))
        p.density=1.;p.steepness=1.;p.seed=23868+i
        pts.append(p)
    changes={}
    for k,(asset,_) in keys.items():
        if k in ('W05_PCG_Waterline','W06_PCG_Embankment'):continue
        before=dirty();a=cur[k];c=a.get_editor_property('pcg_component');base=u.load_asset(asset)
        target=dest+'/Uplands/PCG_Weir_'+k.replace('W06_PCG_','')
        if c.get_graph().get_name()==target.split('/')[-1]:continue
        assert base==c.get_graph() and a.get_package().get_path_name() not in before
        dynamic=k in ('Nature_West','W06_PCG_Leeward')
        edits={};removed=0
        for i,n in enumerate(base.get_editor_property('nodes')):
            s=n.get_settings()
            if not isinstance(s,u.PCGCreatePointsSettings):continue
            if dynamic and str(n.get_editor_property('node_title'))!='W06 worked land and cartways':continue
            items=list(s.get_editor_property('points_to_create'))
            valid=items+pts if dynamic else [p for p in items if keep(p)]
            if len(valid)!=len(items):
                edits[i]=valid
                removed+=len(items)-len(valid)
            yield
        if not edits:continue
        h=u.load_asset(target) if eal.does_asset_exist(target)else eal.duplicate_asset(asset.split('.')[0],target)
        for i,v in edits.items():h.get_editor_property('nodes')[i].get_settings().set_editor_property('points_to_create',v)
        h.force_notification_for_editor();assert eal.save_loaded_asset(h,False)
        total=sum(raw_count(a).values())
        print('WEIR_REGEN',k,removed,total)
        a.modify();c.modify();c.set_graph(h)
        if not dynamic:
            c.generate(True)
            for _ in range(220):
                yield
                if c.get_editor_property('generated')and sum(raw_count(a).values())==total-removed:break
            else:
                print('WEIR_RESTORE',k,sum(raw_count(a).values()),total-removed)
                c.set_graph(base);c.generate(True)
                for _ in range(35):yield
                assert sum(raw_count(a).values())==total
                commit([a],before)
                continue
        else:
            for _ in range(12):yield
        commit([a],before);changes[k]=removed
        dump('weir_reseed',changes)
        yield
    data=load('weir_cover')
    spec={'Alder':(2570,'Carr0 Carr1 Carr2 GaleOak1'),'Coppice':(718,'Coppice0 Coppice1 Coppice2'),'Thorn':(213,'Bell0 Billow1 Briar1 Bell1 Bell2'),'Meadow':(114,'Fescue0 Bent2 Fescue4 Fescue5'),'Boulder':(942,'Slate1 Slate0 @Gravel'),'Sedge':(292,'FoxSedge @Cattails @Sedge Brake')}
    yield from scatter('MillWoods','weir_trees',{'Alder':data['Alder']},{'Alder':spec.pop('Alder')},dirty(),{'Alder'},bark=u.load_asset(dest+'/Uplands/Sight/M_W06_SightBark'))
    yield from scatter('MillMargins','weir_banks',data,spec,dirty(),{'Coppice','Boulder'})
    print('WEIR_VEGETATION',changes,dirty())


def wash():
    import w06_downs
    before=dirty();key='W06_WaterMeadow'
    path=dest+'/M_W06_WaterMeadow'
    if not eal.does_asset_exist(path):yield from importlib.reload(w06_downs).atlas(True)
    mat=u.load_asset(path);assert mat
    a=current({key}).get(key)
    if a is None:a=spawn(u.DecalActor,key,[-497600,802400,1310])
    assert a.get_package().get_path_name() not in before
    a.modify();c=a.get_component_by_class(u.DecalComponent);c.modify()
    a.set_actor_rotation(u.Rotator(pitch=-90),False)
    setprops(c,decal_size=u.Vector(10100,92400,166800),fade_screen_size=0.,sort_order=6)
    c.set_decal_material(mat);commit([a],before)
    print('WEIR_MEADOW',dirty()-before)
    yield


def mills():
    import w06_waterworks as kit
    importlib.reload(kit);kit.init();before=dirty()
    forge('StreamWheel',kit.wheel());yield
    forge('RunnerStone',kit.millstone());yield
    rows=[];moving=[]
    for i,(x,y,upper,z,t,w)in enumerate(load('weir_mills')):
        key='Upper' if not i else 'Lower'
        def p(a,b,h):
            xx,yy=turn((a*100,b*100),t)
            return [x+xx,y+yy,z+h*100]
        name=key+'HeadWorks';forge(name,kit.lock(i,(upper-z)/100))
        rows.append((name,name,[x,y,z],t,True))
        for title,asset,origin,tag in [('Waterwheel','StreamWheel',p(5.04,-10,2.44),'W06.Wheel'),('Grinder','RunnerStone',p(9.6,-17.39,3.316),'W06.Millstone')]:
            rows.append((key+title,asset,origin,t,False));moving.append(('W06_'+key+title,tag))
        yield
    yield from make(rows,before,'millworks')
    cur=current({k for k,t in moving});batch=[]
    for k,t in moving:
        a=cur[k];a.modify();c=a.static_mesh_component;c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('ld_max_draw_distance',241000. if t.endswith('Wheel')else 17500.)
        tags=list(a.get_editor_property('tags'))
        if not a.actor_has_tag(t):a.set_editor_property('tags',tags+[u.Name(t)])
        batch.append(a)
    commit(batch,before)
    print('WEIR_MILLS',len(rows),dirty()-before)
    yield from views()

def views():
    test_et20.ws.set_level_viewport_camera_info(u.Vector(-533413,897905,125236),u.Rotator(pitch=-56.0,yaw=283.25))
    for _ in range(49):yield
    shots=[bird('WeirVale',[-486600,826200,-1990],[-533413,897905,125236],94),
           bird('WeirMouth',[-574200,874100,-3718],[-597300,886300,20213],72),
           bird('WeirHead',[-367256,818226,-1716],[-383800,801200,21420],68),
           bird('WeirBridge',[-552942,817698,-2100],[-564619,837855,5910],76)]
    for i,(x,y,upper,z,t,w)in enumerate(load('weir_mills')):
        def p(a,b,h):
            xx,yy=turn((a*100,b*100),t)
            return [x+xx,y+yy,z+h*100]
        shots.append(bird('Weir'+str(i),p(4,-9,4),p(41,24,17),69))
        shots.append(bird('Race'+str(i),p(1,0,1.5),p(-68,-55,79),73))
    yield from frames('',shots)
    print('WEIR_FRAMES',dirty())


def flow():
    import build_west_watershed as ws
    before=dirty();rows=load('weir_meshes');keys={r['label']for r in rows}
    cur=current(keys);check(cur,keys,before)
    for r in rows:
        a=cur[r['label']];c=a.static_mesh_component;old=ws.dest
        assert c.static_mesh.get_name() in ('SM_'+r['label'],'SM_'+r['name'])
        try:
            ws.dest=dest
            ws.bake(r,c.get_material(0))
        finally:ws.dest=old
        yield
    batch=[]
    for r in rows:
        a=cur[r['label']];c=a.static_mesh_component
        a.modify();c.modify();c.set_static_mesh(u.load_asset(dest+'/SM_'+r['name']));batch.append(a)
    commit(batch,before)
    print('WEIR_RIPPLES',len(batch),dirty()-before)
    yield from views()


def weather():
    import w06_airkit as air
    yield from importlib.reload(air).cook()
    print('WEIR_SKY',dirty())
def checkrace():
    from w06_way import shot
    p=load('weir_bed');err=[];deck=[];lookup={}
    for i,(x,y,z,r,s)in enumerate(p):
        zz,k=shot(world,x,y,z+22,-6700)
        if zz is None or zz>z-24:err.append([i,k,zz,z])
        lookup[k]=1+lookup.get(k,0)
        if i%150==0:yield
    for i,(x,y,z,*_)in enumerate(load('way_courses')['30_1']['path'][405:487]):
        zz,k=shot(world,x,y,z+190,z-270)
        if zz is None or abs(z-zz)>38:deck.append([i,k,z,zz])
    print('WEIR_CLEAR',len(p),len(err),err[:3],len(deck),deck[:3])
    dump('weir_audit',dict(errors=err,bridge=deck,surfaces=lookup))
    assert not deck and all(k in ('W06_UpperHeadWorks','W06_LowerHeadWorks') for i,k,*_ in err)
    from w06_sightline import raw_count
    keys={'W06_PCG_MillWoods':'weir_trees_saved','W06_PCG_MillMargins':'weir_banks_saved'}
    changes=load('weir_reseed')
    scene=current(set(keys)|set(changes)|{'W06_WeaversSpan','W06_WaterMeadow'})
    for _ in range(10):yield
    for k,data in keys.items():
        counts=raw_count(scene[k])
        print('WEIR_REOPEN',k,sum(counts.values()),counts==load(data)['counts'])
        assert counts==load(data)['counts']
    for k in changes:
        g=scene[k].get_editor_property('pcg_component').get_graph()
        assert g.get_name()=='PCG_Weir_'+k.removeprefix('W06_PCG_'),(k,g.get_name())
    print('WEIR_CLEAN',dirty())
    yield


def skytrial():
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West' and not dirty()
    view=test_et20.ws.get_level_viewport_camera_info()
    cam=actors.spawn_actor_from_class(u.CameraActor,u.Vector(-527290,826120,120),transient=True)
    try:
        cam.set_editor_property('tags',[u.Name('W06.PreviewCamera')])
        trial=AirVisit()
        while not trial.done:yield
    finally:
        actors.destroy_actor(cam)
        test_et20.ws.set_level_viewport_camera_info(*view)
    print('WEIR_SKY_END',dirty())

class AirVisit(Visit):
    def walk(self,w):
        def cmd(s):u.SystemLibrary.execute_console_command(w,s)
        def wait(sec):
            start=u.GameplayStatics.get_time_seconds(w)
            while u.GameplayStatics.get_time_seconds(w)<start+sec:yield
        def mechanism():
            data={}
            for tag in ['W06.Wheel','W06.Millstone']:
                for item in u.GameplayStatics.get_all_actors_with_tag(w,tag):
                    r=item.get_actor_rotation()
                    data[item.get_actor_label()]=[round(v,1) for v in [r.pitch,r.yaw,r.roll]]
            return data
        for _ in range(24):yield
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        pc=u.GameplayStatics.get_player_controller(w,0)
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        def locate(place,yaw):
            hero.character_movement.stop_movement_immediately()
            hero.set_actor_location(u.Vector(*place)+u.Vector(0,0,h+25),False,True)
            hero.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
            pc.set_control_rotation(u.Rotator(yaw=yaw,pitch=-12))
        def picture(name):
            cmd('hoe.Sky status')
            cmd('shot -nosuffix filename='+str((src/('W06PIE'+name+'.png')).as_posix()))
            print('WEIR_CAMERA',name,xyz(u.GameplayStatics.get_player_camera_manager(w,0).get_camera_location()),mechanism())
            sky=u.GameplayStatics.get_all_actors_of_class(w,u.load_class(None,'/Script/HOE.HoeAshwoodAtmosphere'))
            for a in sky:
                clouds={c.static_mesh.get_name(): c.is_visible() for c in a.get_components_by_class(u.StaticMeshComponent) if c.static_mesh and 'W06_' in c.static_mesh.get_name()}
                soil=[c.is_visible() for c in a.get_components_by_class(u.DecalComponent)]
                print('WEIR_AIR',name,clouds,soil)
        cmd('hoe.Time 13')
        cmd('hoe.Sky sun')
        cmd('hoe.Sky panel')
        def mill(i):
            x,y,upper,z,t,width=load('weir_mills')[i]
            a,b=turn((-132.,-262.),t)
            locate([x+a,y+b,upper+148.5],t-47)
        mill(1)
        yield from wait(7.5)
        mill(1)
        yield from wait(2)
        print('WEIR_SKY_START',w.get_name(),mechanism())
        report={}
        for name,mode,seconds in [('Sun','sun',2.),('Rain','rain',16.),('Mist','mist',5.),('Evening','cloud',5.)]:
            if name=='Evening':cmd('hoe.Time 19.5')
            cmd('hoe.Sky '+mode)
            yield from wait(seconds)
            picture(name)
            report[name]=mechanism()
            yield from wait(.8)
        cams=u.GameplayStatics.get_all_actors_with_tag(w,'W06.PreviewCamera')
        print('WEIR_CAMERAS',len(cams))
        cam=cams[0] if cams else u.GameplayStatics.get_all_actors_of_class(w,u.CameraActor)[0]
        cam.camera_component.set_editor_property('constrain_aspect_ratio',False)
        cam.camera_component.set_editor_property('field_of_view',72.)
        def place(loc,target):
            p=u.Vector(*loc)
            dx,dy,dz=[b-a for a,b in zip(loc,target)]
            cam.set_actor_location_and_rotation(p,u.Rotator(yaw=degrees(atan2(dy,dx)),pitch=degrees(atan2(dz,hypot(dx,dy)))),False,True)
            pc.set_view_target_with_blend(cam,0.)
        x,y,upper,z,t,width=load('weir_mills')[0]
        def upperplace(a,b,height):
            dx,dy=turn((100*a,100*b),t)
            return (x+dx,y+dy,z+height*100)
        place(upperplace(28,9,7.6),upperplace(4,-11,3.8))
        cmd('hoe.Sky sun');cmd('hoe.Time 11')
        yield from wait(7.)
        picture('Upper')
        report['upper']=mechanism()
        yield from wait(1.5)
        x,y=load('farm_yards')[0][0]
        place((x+7600,y+1350,6060),(x,y,4050))
        cmd('hoe.Sky auto')
        yield from wait(9.)
        picture('Hill')
        dump('weir_drive',report)
        yield from wait(1.2)
        cmd('hoe.Sky rain')
        x,y,upper,z,t,width=load('weir_mills')[0]
        place(upperplace(11.,-22.,4.7),upperplace(9.6,-17.4,3.35))
        yield from wait(6.)
        picture('Grind')
        yield from wait(1.2)
        cmd('hoe.Sky auto')
        print('WEIR_SKY_PLAY_OK')

