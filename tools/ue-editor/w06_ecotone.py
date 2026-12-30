"""Streaming verge and meadow work on the W06 side of the border."""
from w06_roves import *
def run(tag):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if tag.startswith('lens'):
        import w06_sightline
        yield from importlib.reload(w06_sightline).run(tag[4:])
        return
    if tag=='survey':yield from survey_edge()
    if tag.startswith(('beforeperf','afterperf','tuneperf','control','steady')):yield from bench(tag)
    if tag=='place':yield from place()
    if tag=='soil':yield from soil()
    if tag=='touch':yield from footprints()
    if tag=='readend':finish_read(set(load('edge_foot')))
    if tag=='models':yield from models()
    if tag=='stream':yield from stream()
    if tag=='canopy':yield from conifers()
    if tag=='views':yield from photos_edge('Now')
    if tag=='glint':yield from glint()
    if tag=='fringe':yield from fringe()
    if tag=='leaves':yield from leaves()
    if tag=='last':yield from photos_edge('Field')
    if tag=='sight1':yield from bench(tag)
    if tag=='audit':yield from finalcheck()
    if tag=='inspect':
        yield from finalcheck()
        yield from photos_edge('Field')
        yield from bench('steady')
    if tag=='before':yield from photos_edge('Before')
    yield

def survey_edge():
    p,r=test_et20.ws.get_level_viewport_camera_info()
    dump('edge_view',[xyz(p),[r.pitch,r.yaw,r.roll]])
    print('EDGE_VIEW',xyz(p),r.pitch,r.yaw,dirty())
    v=current({'Nature_West'})['Nature_West']
    g=v.get_editor_property('pcg_component').get_graph()
    out={};print('EDGE_GRAPH',g.get_path_name())
    for i,n in enumerate(g.get_editor_property('nodes')):
        k=str(n.get_editor_property('node_title'));s=n.get_settings()
        if isinstance(s,u.HoePlantingSettings):
            out[str(i)+' '+k]=[s.get_editor_property('biomes'),s.get_editor_property('map').get_path_name(),s.get_editor_property('step_cm'),s.get_editor_property('fill')]
        if isinstance(s,u.PCGStaticMeshSpawnerSettings):
            items=s.get_editor_property('mesh_selector_parameters').get_editor_property('mesh_entries')
            out[str(i)+' '+k]=[[d.get_editor_property('static_mesh').get_path_name(),d.get_editor_property('instance_min_draw_distance'),d.get_editor_property('instance_end_cull_distance')]for d in [a.get_editor_property('descriptor') for a in items] if d.get_editor_property('static_mesh')]
    dump('edge_graph',out)
    print('EDGE_SURVEY',len(out),dirty())
    yield

stations=[
    ('Upland',-699250,728250,144,153),
    ('Coppice',-983250,698250,-38,75),
    ('Frontier',-749000,553000,-64,118),
    ('Knoll',-735000,564000,-96,191),
    ('Mire',-669750,745750,-35,148)]
def bench(tag):
    camera=test_et20.ws.get_level_viewport_camera_info()
    try:
        for idx in (range(len(stations)) if not tag[-1].isdigit() else [int(tag[-1])]):
            job=EdgeTest((tag.rstrip('0123456789'),idx))
            while not job.done:yield
            for j in range(10):yield
            if (src/'rooms.go').exists():break
    finally:test_et20.ws.set_level_viewport_camera_info(*camera)
    print('EDGE_STOP',tag,dirty())
class EdgeTest(Visit):
    def walk(self,w):
        import statistics as stats
        from collections import Counter
        for i in range(24):yield
        gs=u.GameplayStatics;hero=gs.get_player_pawn(w,0)
        if gs.is_game_paused(w):gs.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        pc=gs.get_player_controller(w,0);mv=hero.character_movement
        h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()[1]
        phase,idx=self.site
        marks=load('edge_perf_'+phase)['samples'] if (src/('edge_perf_'+phase+'.json')).exists()else {}
        opts={n:u.SystemLibrary.get_console_variable_float_value(n)for n in ('r.ScreenPercentage','r.ViewDistanceScale','sg.FoliageQuality','sg.ShadowQuality','t.MaxFPS','r.VSync')}
        print('EDGE_BENCH',self.site,opts)
        for key,x,y,yaw,clearance in [stations[idx]]:
            z,hit=shot(world,x,y,34000,-6000)
            assert z is not None and hit.startswith(('Landscape','W06_Ridges')),(key,z,hit)
            mv.stop_movement_immediately()
            hero.set_actor_location(u.Vector(x,y,z+h+5.),False,True)
            hero.set_actor_rotation(u.Rotator(yaw=yaw),True)
            pc.set_control_rotation(u.Rotator(yaw=yaw,pitch=-7.))
            mv.set_movement_mode(u.MovementMode.MOVE_FALLING)
            times=[];warm=time.perf_counter()
            for i in range(73):yield
            if phase in ('steady','sight'):
                previous=0
                for j in range(11):
                    fescue,heath=at_feet(w,x,y,z)
                    times.append([round(time.perf_counter()-warm,2),fescue,heath])
                    print('EDGE_WARM',key,times[-1])
                    if fescue>340 and previous>0 and abs(previous-fescue)<.04*fescue:break
                    previous=fescue
                    for i in range(52):yield
                for i in range(22):yield
            landing=xyz(hero.get_actor_location())
            print('EDGE_ARRIVE',key,landing)
            assert dist(landing[:2],[x,y])<140 and abs(landing[2]-z-h)<130,(key,landing,z)
            if phase=='sight':
                cam=gs.get_player_camera_manager(w,0)
                data={}
                for j,heading in enumerate((yaw,yaw+52,yaw-56,yaw+146)):
                    pc.set_control_rotation(u.Rotator(yaw=heading,pitch=-7.))
                    for _ in range(18):yield
                    eye=xyz(cam.get_camera_location())
                    b=u.Box(min=u.Vector(eye[0]-91,eye[1]-91,eye[2]-110),max=u.Vector(eye[0]+91,eye[1]+91,eye[2]+110))
                    close=[]
                    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
                        o=c.get_owner()
                        if not o or o.get_world()!=w or not c.static_mesh or not c.get_instance_count():continue
                        for q in c.get_instances_overlapping_box(b,True):
                            t=c.get_instance_transform(q,True)
                            if isinstance(t,tuple):t=t[1]
                            pt=xyz(t.translation)
                            close.append([round(dist(pt[:2],eye[:2])),c.static_mesh.get_name(),pt])
                    data[j]=[eye,sorted(close)]
                    dump('edge_eyes',data)
                    print('EDGE_EYE',j,sorted(close)[:3])
                    u.SystemLibrary.execute_console_command(w,'Shot -nosuffix filename='+(src/('W06GrovePlay'+str(j)+'.png')).as_posix(),pc)
                    for _ in range(6):yield
                return
            samples=[];start=t0=time.perf_counter()
            for j in range(320):
                yield
                now=time.perf_counter();samples.append(round(1000*(now-t0),3));t0=now
                if now-start>=8 and j>=31:break
            med=stats.median(samples);p95=sorted(samples)[int(.95*(len(samples)-1))]
            fps=round(1000/stats.mean(samples),2)
            loc=xyz(hero.get_actor_location());cam=gs.get_player_camera_manager(w,0)
            camloc=xyz(cam.get_camera_location());rot=cam.get_camera_rotation()
            print('EDGE_FPS',self.site,key,fps,'ms',med,p95,len(samples),'end',loc)
            # Inspect resident PCG instances after timing so surveying does not bias the sample.
            b=u.Box(min=u.Vector(x-2050,y-2050,z-1280),max=u.Vector(x+2050,y+2050,z+2600))
            near=Counter()
            for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
                o=c.get_owner()
                if not o or o.get_world()!=w or not c.static_mesh or not c.get_instance_count():continue
                ids=c.get_instances_overlapping_box(b,True)
                if ids:near[c.static_mesh.get_name()]+=len(ids)
            marks[key]=dict(fps=fps,median=round(med,2),p95=p95,worst=max(samples),frames=samples,nearby=dict(near),position=loc,camera=camloc,aim=[rot.pitch,rot.yaw],startZ=z)
            marks[key]['viewport']=list(pc.get_viewport_size())
            marks[key]['loading']=times
            assert dist(loc[:2],[x,y])<141 and dist(camloc[:2],[x,y])<610
            dump('edge_perf_'+phase,dict(settings=opts,samples=marks))
            if phase=='steady':
                shotfile=src/('W06Play'+key+'.png')
                u.SystemLibrary.execute_console_command(w,'Shot -nosuffix filename='+shotfile.as_posix(),pc)
                for i in range(8):yield
        print('EDGE_FINISH',self.site,len(marks))
def cameras():
    p,r=load('edge_view')
    q=[a+94000*v for a,v in zip(p,xyz(u.Rotator(pitch=r[0],yaw=r[1]).get_forward_vector()))]
    shots=[bird('Ecumene',q,p,90)]
    for name,x,y,yaw,offset in stations:
        z,n=shot(world,x,y,34000,-6000)
        phi=radians(yaw);a=x+3330*cos(phi);b=y+3330*sin(phi)
        h,_=shot(world,a,b,z+6000,z-6000)
        if h is None:h=z
        shots.append(bird('Edge'+name,[a,b,h+115],[x,y,z+offset+70],79))
    return shots
def photos_edge(tag):
    import w06_fen as kit
    ws=test_et20.ws
    camera=ws.get_level_viewport_camera_info()
    moved=False
    try:
        for k,*args in cameras():
            v,r=kit.look(*args[:3])
            ws.set_level_viewport_camera_info(v,r)
            moved=True
            for i in range(77 if k=='Ecumene' else 49):yield
            yield from frames('',[(k+tag,*args)])
            p,t=ws.get_level_viewport_camera_info()
            if dist(xyz(p),xyz(v))>6. or abs(t.yaw-r.yaw)>.2:
                moved=False
                print('EDGE_PAUSE',k,xyz(p))
                break
    finally:
        if moved:ws.set_level_viewport_camera_info(*camera)
    print('EDGE_PHOTO',tag,dirty())


habitat=dest+'/Uplands'
def soil():
    assert not dirty(), dirty()
    if not eal.does_directory_exist(habitat):eal.make_directory(habitat)
    d=load('edge_grid')
    graph=habitat+'/BM_WestRanges'
    if not eal.does_asset_exist(graph):
        # The world builder samples existing Landscape heights and writes a *new*
        # vegetation data asset. The terrain itself stays read-only.
        grid=setprops(u.HoeLandscapeGrid(),coarse_x=d['cx'],coarse_y=d['cy'],upsample=d['upsample'],
                 quad_cm=d['step'],origin=u.Vector2D(d['ox'],d['oy']),proxy_components=4)
        n=d['cx']*d['cy']
        kinds=bytearray(n);moist=[0.]*n
        typ=(src/'edge_grid.bin').read_bytes();f=(src/'edge_moisture.bin').read_bytes()
        assert len(typ)==len(f)==d['w']*d['h']
        for j in range(d['h']):
            off=(j+d['j'])*d['cx']+d['i'];b=j*d['w'];a=b+d['w']
            kinds[off:off+d['w']]=typ[b:a]
            moist[off:off+d['w']]=[v/255. for v in f[b:a]]
        fact=setprops(u.DataAssetFactory(),data_asset_class=u.HoeBiomeMap)
        bm=u.AssetToolsHelpers.get_asset_tools().create_asset('BM_WestRanges',habitat,u.HoeBiomeMap,fact)
        print('EDGE_BIOME_BEGIN',n,sum(bool(v)for v in kinds))
        yield
        before=dirty()
        try:
            assert u.HoeWorldBuilderLibrary.fill_biome_map(world,bm,grid,moist,[],list(kinds),[-90000.]*n)
        finally:finish_read(dirty()-before)
        assert eal.save_loaded_asset(bm,False)
        del moist,kinds
    bm=u.load_asset(graph)
    checks=[]
    for name,x,y,*_ in stations:
        h,n=shot(world,x,y,34000,-6000)
        checks.append((name,n,h,round(bm.get_ground_z(x,y),2)))
    print('EDGE_BIOME_READY',checks,dirty())
    dump('edge_z',checks)
    yield


def footprints():
    from collections import Counter
    d=dirty()
    report={a.get_package().get_path_name():[a.get_actor_label(),a.get_class().get_name()]for a in actors.get_all_level_actors()if a.get_package().get_path_name() in d}
    dump('edge_foot',{k:report.get(k,[])for k in sorted(d)})
    print('EDGE_DIRT',len(d),Counter(v[1]for v in report.values()).most_common(10),len(report))
    print('EDGE_PACK',[k for k in dir(u.Package) if 'dirty' in k or 'flag'in k],[k for k in dir(u.EditorLoadingAndSavingUtils)if 'dirty'in k or 'reload'in k])
    print('EDGE_DIR', [k for k in dir(u)if 'package' in k.lower() and not k.startswith('Niagara')][:38])
    yield


def finish_read(touched):
    from sculpt_w05_basin import owner
    land,fam=owner()
    assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
    for k in (touched & set(fam) & dirty()):
        assert isinstance(fam[k],u.LandscapeStreamingProxy)
        assert assets.set_dirty_flag(fam[k],False)
    print('EDGE_READEND',len(touched),len(dirty()))


def models():
    import w06_sward as sw,build_w05_forest as core
    importlib.reload(sw)
    base=core.material(False);leaf=core.material(True)
    asset=dest+'/M_W06_Fescue'
    if not eal.does_asset_exist(asset):
        mat=eal.duplicate_asset(base.get_path_name().split('.')[0],asset)
        setprops(mat,two_sided=True)
        u.MaterialEditingLibrary.recompile_material(mat)
        assert eal.save_loaded_asset(mat,False)
        yield
    wood=core.dest;names=[]
    import itertools
    for k,m in itertools.chain(sw.meadow(),sw.smallwood()):
        try:
            core.dest=dest
            m.publish(k,{False:base if k.startswith('Mantle')else u.load_asset(asset),True:leaf},'SM_W06_')
        finally:core.dest=wood
        assert eal.does_asset_exist(dest+'/SM_W06_'+k)
        names.append(k)
        yield
    print('EDGE_MESHES',len(names),len(dirty()))


def sward_graph():
    # One small, streaming volume. No millions of permanently resident instances.
    bm=u.load_asset(habitat+'/BM_WestRanges')
    assert bm
    key='PCG_W06_Leeward'
    if eal.does_asset_exist(habitat+'/'+key):
        return u.load_asset(habitat+'/'+key)
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(key,habitat,u.PCGGraph,u.PCGGraphFactory())
    assert g
    setprops(g,use_hierarchical_generation=True,use2d_grid=True,hi_gen_grid_size=u.PCGHiGenGrid.GRID128)
    radii=g.get_editor_property('generation_radii')
    for cell,reach in [(32,67),(64,119),(128,205)]:
        rad=setprops(u.PerQualityLevelFloat(),default=float(reach*100))
        radii.set_editor_property('radius'+str(cell*100),rad)
    g.set_editor_property('generation_radii',radii)
    # Biome indices 1 heath, 2 woodland, 3 fell, 4 bor margin, 5 pasture, 6 fen.
    # Shared general ground cover prevents seams at a biome pixel boundary.
    layers=[
      ('Bentgrass',32,126,126,.66,.63,1.22,55,'ANYWHERE','Fescue0 Fescue1 Fescue1 Fescue2 Fescue2 Fescue3 Fescue4'),
      ('Wind combs',32,58,98,.74,.64,1.19,48,'FOREST','Fescue0 Fescue3 Fescue3 Fescue5 Fescue1'),
      ('Deep grass',32,68,129,.67,.67,1.12,53,'FOREST','Fescue4 Fescue4 Fescue2 Bent2'),
      ('Ling',64,30,275,.54,.73,1.34,93,'FOREST','Bell0 Bell0 Bell1 Bell2 Bell3'),
      ('Harebells',64,32,260,.44,.61,1.26,95,'ANYWHERE','Bell3 Bell3 Bell0 Fescue5'),
      ('Bracken',64,86,349,.69,.78,1.14,108,'FOREST','Billow0 Billow2 Brake Fescue1 Billow1'),
      ('Sallow and briar',128,86,772,.43,.45,.87,181,'EDGE','Coppice2 Coppice1 Coppice0 Briar0'),
      ('Gorse',128,58,512,.53,1.01,1.68,166,'FOREST','Bell2 Bell0 Bell1 Bell1 Bell3'),
      ('Fen grass',64,64,258,.58,.68,1.32,103,'ANYWHERE','Fescue4 Fescue2 Bent2 Brake')]
    for idx,(title,cell,bits,step,fill,s0,s1,reach,place,models0) in enumerate(layers):
        i,j=g.add_node_of_type(u.PCGHiGenGridSizeSettings)
        setprops(j,hi_gen_grid_size=getattr(u.PCGHiGenGrid,'GRID'+str(cell)))
        a,t=g.add_node_of_type(u.HoePlantingSettings)
        setprops(t,map=bm,place=getattr(u.HoePlantingPlace,place),step_cm=step,biomes=bits,
                 fill=fill,salt=6810+idx,min_clear_cm=165,tilt=1.32,jitter=.485,
                 min_scale=s0,max_scale=s1,follow_slope=.98 if cell<128 else .77,max_slope=.425 if cell<128 else .345)
        b,c=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        models0=models0.split()
        entries=[mesh_entry(dest+'/SM_W06_'+m,models0.count(m),reach,False) for m in sorted(set(models0))]
        setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(c,seed=13328+idx)
        for col,node in enumerate([i,a,b]):node.set_node_position(300+col*435,idx*263)
        setprops(a,node_title=title);setprops(b,node_title=title+' patches')
        assert g.add_edge(g.get_input_node(),'In',i,'In')
        assert g.add_edge(i,'Out',a,'In')
        assert g.add_edge(a,'Out',b,'In')
    g.force_notification_for_editor()
    assert len(g.get_editor_property('nodes'))==27 and eal.save_loaded_asset(g,False)
    return g
def stream():
    from place_violet import spawn
    before=dirty()
    g=sward_graph()
    assert len(g.get_editor_property('nodes'))==27
    label='W06_PCG_Leeward'
    v=current({label}).get(label)
    if not v:
        v=spawn(u.PCGVolume,label,[-848000,748800,5380])
        v.set_actor_scale3d(u.Vector(1,1,1));_,e=v.get_actor_bounds(False)
        v.set_actor_scale3d(u.Vector(528000/e.x,323200/e.y,48100/e.z))
        v.get_component_by_class(u.BrushComponent).set_visibility(False,False)
        c=v.get_editor_property('pcg_component')
        setprops(c,generation_trigger=u.PCGComponentGenerationTrigger.GENERATE_AT_RUNTIME)
        setprops(c,seed=1788,is_component_partitioned=True)
        c.set_graph(g)
        for i in range(45):yield
        commit([v],before)
    c=v.get_editor_property('pcg_component')
    assert c.get_graph()==g
    print('EDGE_ACTIVE',v.get_package().get_path_name(),len(dirty()-before))
    yield


def place():
    import w06_fen as scatterer
    before=dirty();d=load('edge_stands');data={}
    spec={'Larch':(1640,'Mantle0 Mantle1 Mantle3 Mantle2 Mantle2 Mantle1 @Pine'),
          'Skirt':(1120,'Mantle3 Scot1 Carr0 GaleOak2 Mantle0 GaleOak0'),
          'Pasture':(1270,'GaleOak0 GaleOak1 GaleOak2 Carr1'),
          'Crofters':(495,'Coppice2 Coppice1 Coppice0 Briar0 Billow2'),
          'Bank':(315,'Bell0 Bell0 Bell1 Bell2 Bell3 Fescue0 Ling2'),
          'Stone':(591,'Slate0 Slate1 @Gravel')}
    test=clear()
    trees={'Larch','Skirt','Pasture'}
    def usable(z,n):
        return z is not None and z>=-4190 and (n.startswith('Landscape') or n=='W06_Ridges')
    for k,radius in zip(spec,[595,835,962,311,182,239]):
        rows=data[k]=[]
        for j,(x,y,a,s) in enumerate(d[k]):
            if j%472==471:yield
            if test(x,y,0,radius*s+55):continue
            h,n=shot(world,x,y,33000,-4890)
            if not usable(h,n):continue
            length=min(325,radius*s*.73)
            t=radians(a);dx=length*cos(t);dy=length*sin(t)
            slopes=[]
            for sx,sy in ((dx,dy),(-dy,dx),(-.707*(dx-dy),-.707*(dx+dy))):
                z,who=shot(world,x+sx,y+sy,h+540,h-540)
                if not usable(z,who):break
                slopes.append((z-h)/length)
            if len(slopes)!=3:continue
            up,side,back=slopes
            if hypot(up,side)>(.332 if k in trees else .467) or abs((up+side)*.707+back)>.16:continue
            pitch=roll=0
            if k not in trees:
                pitch=degrees(atan(up));roll=-degrees(atan2(side,hypot(1.,up)))
            embed=12 if k in trees else 15 if k=='Stone' else 6 if k=='Crofters' else 3.2
            rows.append([x,y,round(h-embed*s,2),a,s,j,round(pitch,2),round(roll,2)])
        print('EDGE_BANK',k,len(rows),len(d[k]))
        yield
    dump('edge_placed',data)
    yield from importlib.reload(scatterer).scatter('WildExposure','edge_staked',data,spec,before,trees)


def conifers():
    # Keep the trunk/clearance branches and all non-BOR species intact.
    before=dirty();a=current({'Nature_West'})['Nature_West'];c=a.get_editor_property('pcg_component')
    old=c.get_graph();target=habitat+'/PCG_W06_Treeline'
    assert old.get_name()in ('PCG_W06_ThickAndThin','PCG_W06_Treeline') and a.get_package().get_path_name() not in before
    if not eal.does_asset_exist(target):
        h=eal.duplicate_asset(old.get_path_name().split('.')[0],target)
        nodes=list(h.get_editor_property('nodes'))
        assert len(nodes)==118
        def gate(axis,value,op,x,y):
            node,opt=h.add_node_of_type(u.PCGAttributeFilteringSettings)
            at=opt.get_editor_property('target_attribute')
            at.import_text('PCGBegin($Position.'+axis+')PCGEnd')
            assert '$Position.'+axis in at.export_text()
            t=setprops(opt.get_editor_property('attribute_types'),double_value=float(value))
            setprops(opt,operator=getattr(u.PCGAttributeFilterOperator,op),target_attribute=at,
                     use_constant_threshold=True,attribute_types=t)
            node.set_node_position(x,y)
            return node
        for i,(idx,outidx,title) in enumerate([(75,2,'Trees'),(80,8,'MidForest'),(85,11,'FarForest')]):
            west=nodes[idx];east=nodes[idx+4];base=nodes[outidx]
            assert str(west.get_editor_property('node_title'))=='W05 '+title
            assert str(base.get_editor_property('node_title'))==title+'Meshes'
            assert isinstance(east.get_settings(),u.PCGAttributeFilteringSettings)
            assert h.remove_edge(east,'OutsideFilter',base,'In')
            y=-2100+573*i
            g1=gate('X',-990000,'GREATER',2680,y+178)
            g2=gate('Y',650000,'LESSER',3060,y+178)
            base.set_node_position(3510,y+307);west.set_node_position(3510,y-54)
            local=west
            if i==0:
                local,gen=h.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
                local.set_node_position(3510,y+115)
                setprops(local,node_title='W06 mixed larch and pine')
                gen.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
                sel='mesh_selector_parameters'
                existing=west.get_settings()
                entries=list(existing.get_editor_property(sel).get_editor_property('mesh_entries'))
                assert len(entries)==4
                for j,entry in enumerate(entries[:3]):
                    m=u.load_asset(dest+'/SM_W06_Mantle'+str(j))
                    assert m
                    d=setprops(entry.get_editor_property('descriptor'),static_mesh=m)
                    setprops(entry,descriptor=d,weight=(31,27,38)[j])
                setprops(gen.get_editor_property(sel),mesh_entries=entries)
                setprops(gen,seed=existing.get_editor_property('seed'))
                first=existing.get_editor_property(sel).get_editor_property('mesh_entries')[0]
                assert first.get_editor_property('descriptor').get_editor_property('static_mesh').get_name()=='SM_W05_Rust'
            for source,pin,target_node in [(east,'OutsideFilter',g1),(g1,'OutsideFilter',base),(g1,'InsideFilter',g2),
                    (g2,'OutsideFilter',base),(g2,'InsideFilter',local)]:
                assert h.add_edge(source,pin,target_node,'In')
        h.force_notification_for_editor()
        assert len(h.get_editor_property('nodes'))==125 and eal.save_loaded_asset(h,False)
    h=u.load_asset(target)
    assert len(h.get_editor_property('nodes'))==125
    if old!=h:
        a.modify();c.modify();c.set_graph(h)
        for i in range(72):yield
        commit([a],before)
    print('EDGE_FOREST',c.get_graph().get_name(),dirty()-before)


def glint():
    # Keep both faces lit by the canopy sky; UE flips the back side of a blade.
    import dress_borpassazh_level as base
    m=u.load_asset(dest+'/M_W06_Fescue')
    assert m and m.get_package().get_path_name()not in dirty()
    mel=u.MaterialEditingLibrary;prop=u.MaterialProperty
    m.modify()
    if not mel.get_material_property_input_node(m,prop.MP_NORMAL):
        sign=base._expr(m,u.MaterialExpressionTwoSidedSign,-910,771)
        up=base._expr(m,u.MaterialExpressionConstant3Vector,-920,584,constant=u.LinearColor(0,0,1,1))
        n=base._op(m,u.MaterialExpressionMultiply,-621,692,up,sign)
        assert mel.connect_material_property(n,'',prop.MP_NORMAL)
    mel.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    print('EDGE_GRASS_LIGHT',dirty())
    for i in range(34):yield
    yield from photos_edge('Silk')


def tint_canopy():
    import dress_borpassazh_level as base
    from w06_downs import expr
    key='M_W06_AutumnVerge'
    if eal.does_asset_exist(habitat+'/'+key):return u.load_asset(habitat+'/'+key)
    remember=base.MAT_DIR
    try:
        base.MAT_DIR=habitat;m=base._new_material(key)
    finally:base.MAT_DIR=remember
    setprops(m,used_with_instanced_static_meshes=True)
    e=base._expr;prop=u.MaterialProperty;link=u.MaterialEditingLibrary.connect_material_property
    coord=e(m,u.MaterialExpressionWorldPosition,-1380,-419)
    vc=e(m,u.MaterialExpressionVertexColor,-1380,-140)
    rnd=e(m,u.MaterialExpressionPerInstanceRandom,-1380,106)
    # Position is in centimetres. The northern lip bends around the catchment.
    code="""
    float2 xy=Point.xy*.01;
    float edge=4920.+210.*smoothstep(-9300.,-8400.,xy.x)
            +770.*smoothstep(-8180.,-6200.,xy.x)+300.*smoothstep(-6290.,-5180.,xy.x);
    float eddy=78.*sin(xy.x*.024+xy.y*.037)+42.*sin(xy.y*.098-xy.x*.065);
    float mix=smoothstep(-477.,84.,xy.y-edge+eddy+116.*(Seed-.5));
    mix*=smoothstep(4900.,5080.,xy.y)*smoothstep(-9900.,-9710.,xy.x)*(1.-smoothstep(-5470.,-5230.,xy.x));
    float luma=dot(V.rgb,float3(.305,.618,.077));
    float3 olive=float3(.59,1.05,.34)*luma;
    float3 ochre=float3(1.27,.864,.381)*luma;
    float3 damp=lerp(olive,ochre,smoothstep(.04,.31,V.r-V.g)*(.34+.51*Seed));
    return lerp(V.rgb,damp,mix*.96)*lerp(.63,1.164,Seed);
    """
    col=expr(m,code,u.CustomMaterialOutputType.CMOT_FLOAT3,'Sheltered basin and dry backslopes',-923,-180,Point=coord,V=vc,Seed=rnd)
    assert link(col,'',prop.MP_BASE_COLOR)
    assert link(e(m,u.MaterialExpressionConstant,-320,390,r=.864),'',prop.MP_ROUGHNESS)
    assert link(e(m,u.MaterialExpressionConstant,-320,490,r=.134),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def fringe():
    import w06_sward as sw,build_w05_forest as core
    importlib.reload(sw)
    before=dirty();a=current({'Nature_West'})['Nature_West'];c=a.get_editor_property('pcg_component')
    old=c.get_graph();target=habitat+'/PCG_W06_Catchment'
    assert old.get_name()in ('PCG_W06_Treeline','PCG_W06_Catchment') and a.get_package().get_path_name() not in before
    mat=tint_canopy()
    prev=core.dest
    for far in [False,True]:
        for idx in range(3):
            form=sw.distant(7201+idx+108*far,far)
            try:
                core.dest=habitat
                form.publish(('Horizon' if far else 'Slope')+str(idx),{False:mat},'SM_W06_')
            finally:core.dest=prev
            yield
    if not eal.does_asset_exist(target):
        h=eal.duplicate_asset(old.get_path_name().split('.')[0],target)
        nodes=list(h.get_editor_property('nodes'))
        assert len(nodes)==125
        for idx,(prefix,slot)in enumerate([('Slope',80),('Horizon',85)]):
            g2=nodes[122+2*idx];west=nodes[slot]
            assert isinstance(g2.get_settings(),u.PCGAttributeFilteringSettings)
            assert h.remove_edge(g2,'InsideFilter',west,'In')
            local,gen=h.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
            local.set_node_position(3510,-1985+573*(idx+1))
            setprops(local,node_title='W06 '+prefix+' crowns')
            gen.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
            sel='mesh_selector_parameters'
            original=west.get_settings()
            entries=[]
            for j in range(3):
                d=original.get_editor_property(sel).get_editor_property('mesh_entries')[0].get_editor_property('descriptor')
                mesh=u.load_asset(habitat+'/SM_W06_'+prefix+str(j))
                assert mesh
                setprops(d,static_mesh=mesh,cast_shadow=False,affect_dynamic_indirect_lighting=False,affect_distance_field_lighting=False)
                entries.append(setprops(u.PCGMeshSelectorWeightedEntry(),descriptor=d,weight=1))
            setprops(gen.get_editor_property(sel),mesh_entries=entries)
            setprops(gen,seed=original.get_editor_property('seed'))
            assert h.add_edge(g2,'InsideFilter',local,'In')
            assert original.get_editor_property(sel).get_editor_property('mesh_entries')[0].get_editor_property('descriptor').get_editor_property('static_mesh').get_name().startswith('SM_W05_')
        h.force_notification_for_editor()
        assert len(h.get_editor_property('nodes'))==127 and eal.save_loaded_asset(h,False)
    h=u.load_asset(target)
    assert len(h.get_editor_property('nodes'))==127
    if old!=h:
        a.modify();c.modify();c.set_graph(h)
        for i in range(61):yield
        commit([a],before)
    print('EDGE_FRINGE',c.get_graph().get_name(),dirty()-before)
    yield from photos_edge('Verge')


def leaves():
    import dress_borpassazh_level as base
    mel=u.MaterialEditingLibrary;prop=u.MaterialProperty
    for name in ('Alder','Quercus'):
        path=dest+'/M_W06_'+name
        refs=list(map(str,eal.find_package_referencers_for_asset(path,False)))
        print('EDGE_FOLIAGE',name,refs)
        assert all(p.startswith(dest+'/SM_W06_')for p in refs),refs
        mat=u.load_asset(path)
        assert mat and mat.get_package().get_path_name() not in dirty()
        if not mel.get_material_property_input_node(mat,prop.MP_NORMAL):
            mat.modify()
            sign=base._expr(mat,u.MaterialExpressionTwoSidedSign,-910,771)
            up=base._expr(mat,u.MaterialExpressionConstant3Vector,-920,584,constant=u.LinearColor(0,0,1,1))
            n=base._op(mat,u.MaterialExpressionMultiply,-621,692,up,sign)
            assert mel.connect_material_property(n,'',prop.MP_NORMAL)
            mel.recompile_material(mat)
            assert eal.save_loaded_asset(mat,False)
        yield
    print('EDGE_FOLIAGE_DONE',dirty())


def finalcheck():
    from place_w05_detail import groups
    key='W06_PCG_WildExposure'
    near='W06_PCG_Leeward'
    actors0=current({key,near,'Nature_West'})
    report={}
    for label,expected in [(key,'PCG_W06_WildExposure'),(near,'PCG_W06_Leeward'),('Nature_West','PCG_W06_Catchment')]:
        vol=actors0[label]
        g=vol.get_editor_property('pcg_component').get_graph()
        valid={expected,'PCG_Weir_'+label.removeprefix('W06_PCG_')}
        if label==key:valid.add('PCG_W06_ViewWildExposure')
        elif label in (near,'Nature_West'):valid.add(expected+'Fields')
        assert g.get_name() in valid and eal.does_asset_exist(g.get_path_name().split('.')[0])
        report[label]=[g.get_path_name(),len(g.get_editor_property('nodes')),vol.get_package().get_path_name()]
    owner=actors0[key];totals=groups(owner)
    check_route=clear()
    bad=[];n=0;plan=load('edge_placed')
    for c in owner.get_components_by_class(u.InstancedStaticMeshComponent):
        sm=c.static_mesh
        if not sm:continue
        box=sm.get_bounding_box()
        r=max(abs(box.min.x),abs(box.max.x),abs(box.min.y),abs(box.max.y))
        tree=any(w in sm.get_name()for w in ('Mantle','Scot','Pine','GaleOak','Carr'))
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True)
            if isinstance(t,tuple):t=t[1]
            p=t.translation
            if check_route(p.x,p.y,0,t.scale3d.x*min(457.,r*(.43 if tree else .95))):
                bad.append((sm.get_name(),p.x,p.y))
            n+=1
            if n%2580==0:yield
    expected=sum(len(v)for v in plan.values())
    if report[key][0].split('.')[-1]=='PCG_Weir_WildExposure':
        expected-=load('weir_reseed')[key]
    dump('edge_verified',dict(actors=report,planned=expected,instances=n,conflicts=bad,meshes=totals))
    print('EDGE_CHECK',expected,n,sum(totals.values()),len(bad),dirty())
    assert n==expected==sum(totals.values()) and not bad
    yield


def at_feet(w,x,y,z):
    b=u.Box(min=u.Vector(x-2050,y-2050,z-1280),max=u.Vector(x+2050,y+2050,z+2600))
    totals=[0,0]
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        sm=c.static_mesh
        if not sm or not sm.get_name().startswith(('SM_W06_Fescue','SM_W06_Bell')):continue
        o=c.get_owner()
        if not o or o.get_world()!=w or not c.get_instance_count():continue
        totals[int(sm.get_name().startswith('SM_W06_Bell'))]+=len(c.get_instances_overlapping_box(b,True))
    return totals

