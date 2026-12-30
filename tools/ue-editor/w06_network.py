"""Fittings and inspection of W06 routes, UE editor only."""
from w06_way import *
def active_routes(layer):
    # Keep raw surveys for reprojection and rollbacks. The two discarded
    # spans must never be reinstated by a later regeneration or walk test.
    data=load(layer)
    if (src/'rove_return.json').is_file():
        if layer=='way_beds':data.pop('Cross26_39_0',None)
        if layer=='way_courses':
            data.pop('26_0',None)
            data['SaltReturn']=load('rove_return')
        if layer=='way_details':data['joins'].pop('Cross26_39_00',None)
    return data
def run(tag):
    if tag.startswith('woods'):
        import w06_roves
        yield from importlib.reload(w06_roves).run(tag[5:])
        return
    if tag=='bounds':yield from bounds()
    if tag=='posts':yield from posts()
    if tag=='endview':yield from showcase()
    if tag=='report':yield from report()
    if tag=='local':yield from inspect_local()
    if tag=='heath':yield from heath()
    if tag=='primary':yield from primary()
    if tag=='finish':yield from finishroads()
    if tag=='look':yield from lookroad()
    if tag=='fix':yield from mend()
    if tag=='land':yield from localhill()
    if tag=='rest':yield from rest()
    if tag in ('game','test'):
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            beds=active_routes('way_beds')
            for name in ['Mire','Winch','Cross30_38_0','Castle','Q19'] if tag=='test' else [n for n,b in beds.items() if 'span'in b]:
                if (src/'way_march.json').exists() and load('way_march').get(name,{}).get('success'):continue
                print('WAY_LAUNCH',name)
                t=March(name)
                while not t.done:yield
                for i in range(10):yield
                if (src/'rooms.go').exists():break
        finally:test_et20.ws.set_level_viewport_camera_info(*view)

    if tag=='cove':yield from cove()
    if tag=='survey':yield from inspect()
    if tag=='reserve':yield from cover()
    if tag=='build':yield from fit()
    if tag=='view':yield from show()
    if tag=='check':yield from checkroads()
    if tag=='plants':yield from plants()
    if tag=='probe':yield from probe()
    yield
def inspect():
    result={}
    for k,data in load('way_network').items():
        pts=data['xy'];w=100*data['width']
        rows=[]
        for i,(x,y) in enumerate(pts):
            a,b=pts[max(0,i-1)];c,d=pts[min(i+1,len(pts)-1)]
            phi=atan2(d-b,c-a)
            rows.append([shot(world,x-v*sin(phi),y+v*cos(phi),40000,-12800)for v in [0,-w,w]])
        result[k]=rows
        yield
    dump('way_measured',result)
    path=axle();x,y,z,_=path[0];a,b=path[1][:2];phi=atan2(b-y,a-x)
    for t in [-366,-1,0,1,100]:
        print('WAY_START',z,t,[shot(world,x-v*sin(phi)+t*cos(phi),y+v*cos(phi)+t*sin(phi),z+300,z-880)for v in (-236,0,236)])
    print('WAY_MEASURE',len(result))
    yield


def probe():
    gr=current({'Nature_West'})['Nature_West'].get_editor_property('pcg_component').get_graph()
    print('WAY_GRAPH',gr.get_name(),[a for a in dir(gr)if 'edge'in a or 'link'in a])
    nodes=list(gr.get_editor_property('nodes'))
    result=[]
    for n in nodes:
        s=n.get_settings()
        result.append([str(n.get_editor_property('node_title')),s.get_class().get_name(),s.get_editor_property('biomes') if isinstance(s,u.HoePlantingSettings)else 0])
    dump('way_graph',result)
    for n in nodes:
        if isinstance(n.get_settings(),u.HoePlantingSettings):
            print('WAY_NODE',[a for a in dir(n) if 'connect' in a or 'pin' in a])
            try:
                p=n.get_editor_property('output_pins')[0]
                print('WAY_PIN',[a for a in dir(p) if 'edge'in a or 'connect'in a])
                print('WAY_EDGE',p.get_editor_property('edges'))
            except Exception as e:print('WAY_GR',e)
            break
    yield


def cove():
    gr=current({'Nature_West'})['Nature_West'].get_editor_property('pcg_component').get_graph()
    n=gr.get_editor_property('nodes')[22]
    e=n.output_pins[0].edges[0]
    print('WAY_EDGE',[a for a in dir(e) if 'pin'in a],dir(u.PCGDifferenceMode)[:9],u.PCGDifferenceDensityFunction.BINARY)
    rows=[]
    for y in range(938000,955601,320):
        rows.append([shot(world,x,y,20000,-9800) for x in range(-996000,-977999,320)])
        if len(rows)%16==0:yield
    dump('way_cove',rows)
    f=axle()[0]
    yield from frames('',[bird('GateSlip',f[:3],[f[0]+1226,f[1]+1720,f[2]+981],77),bird('WinchEye',[-989500,948400,-4076],[-977500,955200,3820],79)])


def fit():
    import w06_waykit as wk
    library();k=importlib.reload(wk);before=dirty()
    items=[];lanterns={}
    for i,(name,info) in enumerate(load('way_beds').items()):
        if name=='Cross26_39_0' and (src/'rove_return.json').is_file():continue
        mid=info['path'][len(info['path'])//2][:3]
        label='Bridle'+name
        m=Mesh(30811+i)
        lamps=k.trail(m,name,info,mid)
        for j,p in enumerate(lamps):lanterns['W06_FerryLamp%s_%d'%(name,j)]=(p,164.,827.)
        forge(label,m);yield
        items.append((label,label,mid,0,True))
    yield from make(items,before,'bridle')
    lights(lanterns,before)
    print('WAY_LANES',len(items),len(lanterns),dirty()-before)
    yield from checkroads()
    yield from show()
def checkroads():
    errors=[];n=0
    for name,info in active_routes('way_beds').items():
        pts=[p[:3]for p in info['path']]
        if name=='Slip':
            for i,p in enumerate(pts[:8]):
                h=info['path'][i][3]
                p[2]-=max(0,p[2]-h-8.4)*(1-i/8)
        q=inspect_route(world,{name:pts},step=41)
        errors.extend(q['errors']);n+=q['count']
        yield
    dump('way_fieldcheck',dict(count=n,errors=errors))
    print('WAY_ROADS',n,len(errors),errors[:2])
    scan(world)
def show():
    w=load('way_beds')
    def cam(title,k,i,forward,offset,h,f=74):
        path=w[k]['path'];p=path[i][:3]
        a,b=path[i-1][:2];c,d=path[i+1][:2]
        t=atan2(d-b,c-a)
        return bird(title,p,[p[0]+100*(forward*cos(t)-offset*sin(t)),p[1]+100*(forward*sin(t)+offset*cos(t)),p[2]+100*h],f)
    yield from frames('',[cam('Span','Cross30_38_0',42,-30,37,16),cam('MireWay','Mire',314,-29,12,16),cam('Dale','Wax',273,-56,46,43),cam('Quarry','Q10',241,82,50,53),cam('Launch','Winch',232,-37,24,21),cam('Planks','Cross27_40_0',42,-30,1,3.8,80),cam('SaltArch','Castle',13,17,33,12),cam('Slip','Slip',16,-19,10,9)])


def paths():
    return [axle()]+[[[*p[:3],100*b['width']+54.]for p in b['path']]for b in active_routes('way_beds').values()]
def cover():
    # Keep one shared, cached point set in world space. Only W06 paths are in it.
    v=current({'Nature_West'})['Nature_West']
    c=v.get_editor_property('pcg_component');base=c.get_graph()
    if base.get_name()=='PCG_W06_Travel':return
    assert base.get_name()=='PCG_W06_Hollows'
    pts=[]
    for route in paths():
        for i in range(0,len(route)-1,4):
            a=route[i];b=route[min(i+4,len(route)-1)]
            p=u.PCGPoint()
            t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
            w=max(v[3]for v in route[i:i+5])+153.
            l=dist(a[:2],b[:2])*.5+116.
            p.transform=u.Transform(location=u.Vector(*[(u0+v)*.5 for u0,v in zip(a[:3],b[:3])]),rotation=u.Rotator(yaw=t),scale=u.Vector(l/50,w/50,32.))
            p.density=1.;p.steepness=1.;p.seed=770011+len(pts)
            pts.append(p)
    before=dirty();path=dest+'/Lanes/PCG_W06_Travel'
    assert v.get_package().get_path_name() not in before
    if not eal.does_asset_exist(path):
        h=eal.duplicate_asset(base.get_path_name().split('.')[0],path)
        nodes=list(h.get_editor_property('nodes'))
        a,s=h.add_node_of_type(u.PCGCreatePointsSettings)
        a.set_node_position(-385,-352);setprops(a,node_title='W06 road reserve')
        setprops(s,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        count=0
        for i,node in enumerate(nodes):
            opt=node.get_settings()
            if not isinstance(opt,u.HoePlantingSettings)or not opt.get_editor_property('biomes') & 6:continue
            nxt=nodes[i+1];assert isinstance(nxt.get_settings(),u.PCGStaticMeshSpawnerSettings)
            assert len(node.output_pins[0].edges)==1
            assert h.remove_edge(node,'Out',nxt,'In'),i
            diff,s=h.add_node_of_type(u.PCGDifferenceSettings)
            setprops(s,density_function=u.PCGDifferenceDensityFunction.BINARY,mode=u.PCGDifferenceMode.DISCRETE,diff_metadata=False,keep_zero_density_points=False)
            diff.set_node_position(891,226*i//3);setprops(diff,node_title='W06 verges '+str(node.get_editor_property('node_title')))
            assert h.add_edge(node,'Out',diff,'Source') and h.add_edge(a,'Out',diff,'Differences') and h.add_edge(diff,'Out',nxt,'In')
            count+=1
        assert count==11
        h.force_notification_for_editor();assert eal.save_loaded_asset(h,False)
    h=u.load_asset(path)
    assert len(h.get_editor_property('nodes'))==117
    v.modify();c.modify();c.set_graph(h)
    for i in range(23):yield
    commit([v],before)
    print('WAY_MASK',len(pts),h.get_name(),dirty()-before)
def plants():
    from place_w05_detail import groups
    before=dirty()
    test=reserve(paths())
    data=load('downs_pcgs')
    for group in ('Canopy','Fells'):
        sizes=dict(DownOak=586,FellPine=303,Spore=557,Thorn=312,Shale=227,Heath=358,Brake=286,Ling=153)
        data['W06_PCG_Wild'+group]=[[x,y,z,s*sizes[g]]for g,rows in load('downs_safe_'+group).items()for x,y,z,t,s,*_ in rows]
    labels={k for k,rows in data.items() if any(test(x,y,z,min(680,r))for x,y,z,r in rows)}
    now=current(labels)
    for label in sorted(labels):
        v=now[label];g=v.get_editor_property('pcg_component').get_graph()
        count=sum(groups(v).values())
        expected=sum(len(s.get_editor_property('points_to_create'))for node in g.get_editor_property('nodes')if isinstance((s:=node.get_settings()),u.PCGCreatePointsSettings))
        points={(round(x/4),round(y/4))for x,y,z,r in data[label] if test(x,y,z,min(680,r))}
        print('WAY_PATCH',label,len(points),count,expected)
        if count!=expected:continue
        def drop(t):
            p=t.translation
            return (round(p.x/4),round(p.y/4))in points or test(p.x,p.y,p.z,min(513.,t.scale3d.x*241))
        yield from prune(label,'Ways'+label[8:],drop,before)
    print('WAY_WILD',dirty()-before)


def lookroad():
    d=load('way_beds')
    a=current({'W06_Ridges'})['W06_Ridges']
    print('WAY_RIDGE',a.static_mesh_component.get_material(0).get_path_name(),a.static_mesh_component.get_num_materials())
    for name in ['Q17','Ford']:
        label='W06_Bridle'+name
        a=current({label})[label];c=a.static_mesh_component
        print('WAY_HIT',label,pos(a),c.get_collision_profile_name(),c.get_collision_enabled(),xyz(a.get_actor_bounds(False)[1]))
        for x,y,z,*_ in (d[name]['path'][7:11] if name=='Q17'else d[name]['path'][-3:]):
            print('WAY_POS',x,y,z,shot(world,x+3,y,z+60,z-111),shot(world,x-3,y,z+60,z-111))
    yield from checkroads()
    yield from show()


def mend():
    import w06_waykit as wk
    library();k=importlib.reload(wk);before=dirty()
    data=load('way_beds')
    changes={}
    for name in ['Ford']:
        info=data[name];mid=info['path'][len(info['path'])//2][:3]
        m=Mesh(30811+list(data).index(name));k.trail(m,name,info,mid)
        label='Bridle'+name
        forge(label+'Rake',m);yield
        changes['W06_'+label]=(label+'Rake',mid,0)
    retrofit(changes,before)
    print('WAY_MEND',dirty()-before)
    yield from checkroads()


class March(Visit):
    def walk(self,w):
        for i in range(18):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        v=hero.character_movement
        data=load('way_beds')
        out=load('way_march') if (src/'way_march.json').exists()else {}
        for name in [self.site]:
            info=data[name];a,b=info['span']
            pts=[p[:3]for p in info['path'][max(0,a-3):b+4]]
            v.stop_movement_immediately()
            hero.set_actor_location(u.Vector(*pts[0])+u.Vector(0,0,h+25),False,True)
            v.set_movement_mode(u.MovementMode.MOVE_FALLING)
            for i in range(26):yield
            if hero.get_actor_location().z<pts[0][2]-60:
                for i in range(26):yield
                hero.set_actor_location(u.Vector(*pts[0])+u.Vector(0,0,h+25),False,True)
                v.stop_movement_immediately()
                for i in range(18):yield
            report=inspect_route(w,{name:pts},hero)
            since=0;n=1;length=0;falls=0
            for i in range(2600):
                p=hero.get_actor_location()
                while n<len(pts)and hypot(pts[n][0]-p.x,pts[n][1]-p.y)<76:
                    length+=dist(pts[n-1],pts[n]);n+=1;since=i
                if n==len(pts):break
                dx,dy=pts[n][0]-p.x,pts[n][1]-p.y;d=hypot(dx,dy)
                if v.movement_mode==u.MovementMode.MOVE_FALLING:falls+=1
                if i-since>60 or d>410 or abs(pts[n][2]-p.z+h)>200:break
                hero.add_movement_input(u.Vector(dx/d,dy/d,0),1.,True)
                yield
            v.stop_movement_immediately()
            out[name]=dict(success=n==len(pts),node=n,goal=len(pts),length=round(length/100,1),end=xyz(p),errors=report['errors'],fallFrames=falls)
            dump('way_march',out)
            print('WAY_WALK',name,n,len(pts),round(length/100,1),falls,len(report['errors']))
        print('WAY_MARCH',sum(int(r['success'])for r in out.values()),len(out))


def localhill():
    import w06_downs as downs,dress_borpassazh_level as base
    before=dirty();library()
    key='W06_Ridges';a=current({key})[key]
    assert a.get_package().get_path_name()not in before
    c=a.static_mesh_component
    target=dest+'/M_W06_Moraine'
    if eal.does_asset_exist(target):m=u.load_asset(target)
    else:
        m=eal.duplicate_asset(art.pal['CapeGris'].get_path_name().split('.')[0],target)
        E=base._expr
        tex=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
        grit=E(m,u.MaterialExpressionTextureObject,-1070,1410,texture=tex,sampler_type=base._sampler(tex))
        p=E(m,u.MaterialExpressionWorldPosition,-1070,1100)
        n=E(m,u.MaterialExpressionPixelNormalWS,-1070,1710)
        code="""
        float3 w=P*.01;
        float2 t=w.xy+float2(.21,-.46)*w.z;
        float2 rot=mul(float2x2(.759,-.651,.651,.759),t);
        float2 crust=Texture2DSample(Grit,GritSampler,t/101.).rg;
        float2 organic=Texture2DSample(Grit,GritSampler,rot/27.+crust*.51).rg;
        float2 chips=Texture2DSample(Grit,GritSampler,t/4.83+organic*.27).rg;
        float speck=Texture2DSample(Grit,GritSampler,rot/.59).b;
        float strata=w.z*.61+dot(w.xy,float2(.042,-.067))+crust.x*2.+organic.y*.45+chips.g*.098;
        float bedding=1.-smoothstep(.007,.062,abs(frac(strata+.36)-.5));
        float bare=smoothstep(.03,.219,1.-abs(N.z)+.27*(organic.x-.37)+.15*(crust.g-.41));
        float turf=smoothstep(.25,.62,.47*crust.g+.26*organic.g+.27*chips.r+.066*sin(t.x*.053+t.y*.02));
        float3 grass=lerp(float3(.061,.046,.023),float3(.118,.118,.043),turf);
        float3 ling=lerp(grass,float3(.165,.049,.062),smoothstep(.41,.72,crust.x*.46+chips.y*.32+organic.x*.29));
        float3 slate=lerp(float3(.073,.064,.052),float3(.186,.158,.128),organic.g)*(1.-.33*bedding);
        float light=dot(float4(crust.y,organic.y,chips.x,speck),float4(.16,.33,.32,.19));
        return lerp(ling,slate,bare)*(.44+1.32*smoothstep(.15,.83,light));
        """
        color=downs.expr(m,code,u.CustomMaterialOutputType.CMOT_FLOAT3,'W06 heath and shale',-384,1390,P=p,N=n,Grit=grit)
        assert u.MaterialEditingLibrary.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
        u.MaterialEditingLibrary.recompile_material(m)
        assert eal.save_loaded_asset(m,False)
        yield
    if c.get_material(0)!=m:
        a.modify();c.modify();c.set_material(0,m);commit([a],before)
    print('WAY_LAND',c.get_material(0).get_name(),dirty()-before)
    yield from downs.outlook()
def rest():
    data=load('way_primary')
    report={}
    for k,rec in data.items():
        skip=set(rec['skip']);rows=[]
        path=rec['xy'];w=100*rec['width']
        for i,(x,y)in enumerate(path):
            if i in skip:rows.append(None);continue
            a,b=path[max(0,i-1)];c,d=path[min(len(path)-1,i+1)]
            t=atan2(d-b,c-a)
            rows.append([shot(world,x-v*sin(t),y+v*cos(t),34500,-7100)for v in [0,-w,w]])
            if i%351==0:yield
        report[k]=rows
        yield
    dump('way_primary_scan',report);print('WAY_MAIN',len(report))
    yield from localhill()
def heath():
    import w06_downs as downs
    spec={'Heather':(518,'Ling2 Ling3 @Heather Ling2'),'Ling':(285,'Ling0 Ling1 @Wildflower @Heather'),'Thorn':(501,'Briar0 Briar1 @Briar'),'Shale':(693,'Slate0 Slate1 Felt @Gravel'),'Pine':(2100,'@Pine @Pinelet @Pine'),'Rush':(353,'@Sedge @Cattails Brake')}
    sizes=dict(Pine=465,Thorn=312,Shale=227,Heather=358,Ling=153,Rush=258)
    before=dirty();d=load('way_native');safe={}
    road=reserve(paths()+[[[x,y,0,r['width']*100+80]for x,y in r['xy']] for r in load('way_primary').values()])
    for k in spec:
        rows=[]
        for i,(x,y,t,s,hill) in enumerate(d[k]):
            if i%263==0:yield
            r=sizes[k]*s
            if road(x,y,0,r):continue
            z,hit=shot(world,x,y,34000,-5500)
            if hit!='W06_Ridges'and (hill or not hit.startswith('Landscape')):continue
            if z<-4250:continue
            good=True
            for u0,v in [(r,0),(-r,0),(0,r),(0,-r)]:
                h,n=shot(world,x+u0,y+v,z+560,z-548)
                if (n!='W06_Ridges' and not n.startswith('Landscape'))or h is None or abs(h-z)>max(25.,r*(.43 if k in ('Shale','Pine')else .31)):
                    good=False;break
            if good:rows.append([x,y,round(z-s*(9 if k=='Pine' else 5.2),2),t,s,i])
        safe[k]=rows;print('WAY_HEATH',k,len(rows),len(d[k]))
        assert rows
    dump('way_heath',safe)
    yield from scatter('WaysideScree','way_scree',safe,spec,before,{'Pine','Thorn'})
    yield from downs.outlook()
    yield from show()


def inspect_local():
    report={}
    for k,data in load('way_local').items():
        rows=[];path=data['xy'];w=100*data['width']
        for i,(x,y)in enumerate(path):
            a,b=path[max(0,i-1)];c,d=path[min(len(path)-1,i+1)]
            t=atan2(d-b,c-a)
            rows.append([shot(world,x-v*sin(t),y+v*cos(t),34500,-7100)for v in [0,-w,w]])
        report[k]=rows
        yield
    dump('way_local_scan',report);print('WAY_EXTRA',len(report))


def primary():
    import w06_waykit as wk
    library();k=importlib.reload(wk);before=dirty()
    items=[];data=load('way_courses')
    for i,(name,info) in enumerate(data.items()):
        if name=='26_0' and (src/'rove_return.json').is_file():continue
        pts=info['path'];mid=pts[len(pts)//2][:3]
        label='Coach'+name
        m=Mesh(44130+i)
        if name=='Cutoff_0':
            # Match the sloping deck apron first, then bleed onto the hollow.
            for j,h in enumerate([-2662.,-2657.,-2688.,-2707.,-2700.]):
                pts[j][2]=h
            k.trail(m,name,dict(width=2.12,style='cart',path=[p[:3]+[p[2] if j<2 else p[2]-14]+p[3:]for j,p in enumerate(pts)]),mid)
        else:k.highroad(m,name,info,mid)
        forge(label,m);yield
        items.append((label,label,mid,0,True))
    yield from make(items,before,'coach')
    print('WAY_MAIN_DONE',len(items),dirty()-before)
    yield from finishroads()
def finishroads():
    errors=[];n=0;worst=0
    data=active_routes('way_courses')
    for name,info in data.items():
        path=[r[:3]for r in info['path']]
        if name=='Cutoff_0':
            for j,h in enumerate([-2662.,-2657.,-2688.,-2707.,-2700.]):path[j][2]=h
        q=inspect_route(world,{name:path},step=64.)
        n+=q['count'];worst=max(worst,q['maxStep'])
        errors.extend(q['errors']);yield
    dump('way_coachcheck',dict(count=n,errors=errors,maxStep=worst))
    print('WAY_COACH',n,len(errors),worst,errors[:2])
    yield from checkroads()
    def side(k,i,az,el,h):return tuple(j+u for j,u in zip(data[k]['path'][i][:3],(az*100,el*100,h*100)))
    yield from frames('',[bird(k,side(n,i,0,0,1.3),side(n,i,*p),f)for k,n,i,p,f in [
        ('Crossroads','25_6',61,(-41,64,59),72),('Pilgrims','29_0',601,(61,123,54),75),('SaltRoad','27_0',887,(85,-52,32),78),
        ('ForkBridge','Cutoff_0',3,(-54,34,32),84),('Moorroad','25_2',109,(60,-52,34),77),('WayFields','30_1',114,(-165,-163,88),83)]])


def posts():
    import w06_waykit as wk
    library();k=importlib.reload(wk);before=dirty()
    d=load('way_details')
    rows=[];live={}
    for i,(name,(x,y,z,t,kind)) in enumerate(d['signs'].items()):
        v,hit=shot(world,x,y,z+671,z-881)
        if not v or not (hit.startswith('Landscape')or hit=='W06_Ridges'):
            print('WAY_AVOID',name,hit)
            continue
        model='Blade'+kind.capitalize()
        if not eal.does_asset_exist(dest+'/SM_W06_'+model):
            forge(model,k.finger(Mesh(1835+i),0,kind));yield
        rows.append(('Sign'+name,model,[x,y,v],t,True))
        live[name]=[x,y,v,t,kind]
    dump('way_posts',live)
    for i,(name,(x,y,z,r)) in enumerate(d['joins'].items()):
        if name=='Cross26_39_00' and (src/'rove_return.json').is_file():continue
        h,hit=shot(world,x,y,z+152,z-196)
        if h is None or 'Toll' in hit:continue
        model='FanApron'+name
        m=Mesh(20270+i);q=m.rng
        n=22;ph=[(j+q.uniform(-.135,.135))*pi*2/n for j in range(n)]
        widths=[q.uniform(.866,1.128)for j in range(n)]
        last=None
        for depth in (.243,.532,.821,1.,1.16):
            band=[]
            for j,a in enumerate(ph):
                u0,v=r*depth*widths[j]*cos(a),r*depth*widths[j]*sin(a)
                H,nm=shot(world,x+u0,y+v,h+216,h-306)
                if H is None or not nm.startswith(('Landscape','W06_Bridle','W06_Coach','W06_SaddleLane','W06_Ridges')):H=h
                band.append((u0/100,v/100,(H-h+(3.8 if depth<1 else (1.79 if depth==1 else -15)))/100))
            mat='FenLoam'if depth>=1 else 'Reef'
            for j in range(n):
                if not last:k.facet(m,mat,[(0,0,.033),band[j-1],band[j]],(0,0,-1.28))
                else:k.panel(m,mat,last[j-1],last[j],band[j],band[j-1])
            last=band
        forge(model,m);yield
        rows.append((model,model,[x,y,h],0,False))
    yield from make(rows,before,'waysigns')
    print('WAY_SIGNS',len(live),len(rows)-len(live),dirty()-before)
    yield from finishroads()
    yield from showcase()
def showcase():
    marked=load('way_posts')
    views=[]
    for name in ['30_0','Mire','Cove','Q10','Wax','Q19']:
        if name not in marked:continue
        x,y,z,t,_=marked[name]
        dx,dy=turn((116,474),t)
        views.append(bird('Sign'+name,[x,y,z+155],[x+dx,y+dy,z+184],61))
    f=waypoint
    views.extend([bird('TunnelWest',f(-13,-52,-29.4),f(-7,-84,-31.2),76),bird('GateApproach',f(-26,62,-31),f(-57,-167,96),79),bird('LanternWay',f(-13,19,-32.59),f(-11,-28,-33.1),85),bird('GatePlan',f(-28,3,-17),f(-12,176,333),78)])
    yield from frames('',views)
    yield from show()


def report():
    before=dirty()
    allpaths=paths()+[[[x,y,z,info['width']*100+61]for x,y,z,*_ in info['path']]for info in active_routes('way_courses').values()]
    allpaths+=[[[x,y,z,r]for x,y,z,r in active_routes('way_details')['joins'].values()]]
    for x,y,z,*_ in load('way_posts').values():allpaths.append([[x,y,z,76.]])
    test=reserve(allpaths)
    names=set(load('downs_pcgs'))|{'W06_PCG_WildCanopy','W06_PCG_WildFells','W06_PCG_WaysideScree','W06_PCG_Embankment','W06_PCG_StationHeather'}
    cur=current(names)
    report={}
    for k in sorted(names):
        a=cur[k];bad=[]
        if a.get_editor_property('pcg_component').get_graph().get_name().startswith('PCG_W06_Through'):continue
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            sm=c.static_mesh
            if not sm:continue
            box=sm.get_bounding_box()
            rr=max(abs(box.min.x),abs(box.max.x),abs(box.min.y),abs(box.max.y))
            tree=any(s in sm.get_name()for s in ('Oak','Saddle','Chalice','Pine','Clasp','Nurse','FanHigh'))
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True)
                if isinstance(t,tuple):t=t[1]
                v=t.translation
                r=abs(t.scale3d.x)*min(445.,rr*(.36 if tree else .93))
                if test(v.x,v.y,v.z,r):bad.append((v.x,v.y))
                if i%4890==4889:yield
        if bad:
            points={(round(x/4),round(y/4))for x,y in bad}
            report[k]=len(points)
            def near(t):return (round(t.translation.x/4),round(t.translation.y/4))in points
            yield from prune(k,'Through'+k[8:],near,before)
        yield
    print('WAY_REPORT',report,dirty()-before)
    dump('way_trim',report)
    yield from obstacles()
    yield from showcase()


def bounds():
    # FPCGPoint's default extent is 1 cm. Store unscaled world centimetres
    # explicitly; different branches of the generator use different point scales.
    v=current({'Nature_West'})['Nature_West']
    c=v.get_editor_property('pcg_component');base=c.get_graph()
    if base.get_name()=='PCG_W06_TravelBounds':return
    assert base.get_name()=='PCG_W06_Travel'
    data=paths()+[[[x,y,z,info['width']*100+61]for x,y,z,*_ in info['path']]for info in active_routes('way_courses').values()]
    data+=[[[x,y,z,r],[x+2,y,z,r]]for x,y,z,r in active_routes('way_details')['joins'].values()]
    data+=[[[x,y,z,76.],[x+2,y,z,76.]]for x,y,z,*_ in load('way_posts').values()]
    pts=[]
    for route in data:
        i=0
        while i<len(route)-1:
            j=min(i+9,len(route)-1)
            a=route[i]
            while True:
                b=route[j];t=atan2(b[1]-a[1],b[0]-a[0])
                bow=max(abs((p[0]-a[0])*sin(t)-(p[1]-a[1])*cos(t)) for p in route[i:j+1])
                if bow<76 or j==i+1:break
                j-=1
            w=max(p[3]for p in route[i:j+1])+182.+bow
            l=dist(a[:2],b[:2])*.5+157.
            p=u.PCGPoint()
            p.bounds_min=u.Vector(-l,-w,-1790.);p.bounds_max=u.Vector(l,w,1790.)
            p.transform=u.Transform(location=u.Vector(*[(u0+v)*.5 for u0,v in zip(a[:3],b[:3])]),rotation=u.Rotator(yaw=degrees(t)),scale=u.Vector(1,1,1))
            p.density=1.;p.steepness=1.;p.seed=770011+len(pts)
            pts.append(p);i=j
    before=dirty();path=dest+'/Lanes/PCG_W06_TravelBounds'
    assert v.get_package().get_path_name()not in before
    if not eal.does_asset_exist(path):
        h=eal.duplicate_asset(base.get_path_name().split('.')[0],path)
        grid,=[n.get_settings()for n in h.get_editor_property('nodes')if str(n.get_editor_property('node_title'))=='W06 road reserve']
        old=grid.get_editor_property('points_to_create')[0]
        print('WAY_DIMENSIONS',old.bounds_min,old.transform.scale3d,pts[0].bounds_min)
        grid.set_editor_property('points_to_create',pts)
        h.force_notification_for_editor();assert eal.save_loaded_asset(h,False)
    h=u.load_asset(path)
    grid,=[n.get_settings()for n in h.get_editor_property('nodes')if str(n.get_editor_property('node_title'))=='W06 road reserve']
    boxes=grid.get_editor_property('points_to_create')
    assert len(boxes)==len(pts) and boxes[0].bounds_max.z==1790.
    v.modify();c.modify();c.set_graph(h)
    for i in range(75):yield
    commit([v],before)
    print('WAY_BOUNDS',len(pts),h.get_name(),dirty()-before)
    yield from report()


