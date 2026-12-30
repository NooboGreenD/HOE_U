"""Only W06 land outside the Polukruzhye wall and permanent way."""
from w06_ecotone import *
def run(tag):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if tag=='survey':yield from survey_land()
    if tag=='report':yield from report()
    if tag=='masks':yield from farmland()
    if tag=='samples':yield from samples()
    if tag=='heights':yield from heights()
    if tag=='cover':yield from cover()
    if tag=='horizon':yield from horizon()
    if tag=='details':yield from details()
    if tag=='audit':yield from audit()
    if tag=='arc':yield from arc()
    if tag=='turn':yield from turning()
    if tag=='finish':yield from finish_yards()
    if tag in ('play','playridge','playinlet'):
        # Loading one farm per PIE session avoids the game's long-distance relocation reset.
        for site in ('Ridge','Inlet'):
            if tag in ('play','play'+site.lower()):
                yield from play(site)
                for _ in range(14):yield
    if tag=='look':yield from final_views()
    if tag=='trees':yield from trees()
    if tag=='build':yield from build()
    if tag=='views':yield from views()
    if tag=='sow':yield from sow()
    yield

def survey_land():
    ws=test_et20.ws;p,r=ws.get_level_viewport_camera_info()
    eye=xyz(p);d=[eye,[r.pitch,r.yaw,r.roll]]
    print('FIELD_VIEW',d,dirty())
    dump('farm_cam',d)
    yield
    rows={}
    for a in actors.get_all_level_actors():
        k=a.get_actor_label()
        c,e=a.get_actor_bounds(False)
        if c.x+e.x<=-754000 or c.x-e.x>=-280000 or c.y+e.y<=714000 or c.y-e.y>=1090000:continue
        if k.startswith(('Landscape','PCGPartition','WorldPartition','InstancedFoliage')):continue
        rows[k]=[a.get_class().get_name(),xyz(c),xyz(e),xyz(a.get_actor_location()),a.get_actor_rotation().yaw]
    dump('farm_bounds',rows)
    print('FIELD_REGION',len(rows),dirty())

def heights():
    from w06_way import shot
    z={}; other={}
    for i in range(-760,-410):
        for j in range(1040,1255):
            if (i<-681 and j<1130) or (i>-638 and i<-577 and j>1165):continue
            v,k=shot(world,i*800.,j*800.,45000.,-14000.)
            if not k.startswith('Landscape'):other.setdefault(k,[]).append((i,j))
            z[f'{i},{j}']=v
        if i%5==1:yield
    dump('farm_h',{'z':z,'other':other})
    print('FIELD_H',len(z),len(other),sorted((len(t),k)for k,t in other.items())[-12:])


def report():
    cur=current({'Nature_West'})
    print('FIELD_PCG',cur['Nature_West'].get_editor_property('pcg_component').get_graph().get_path_name())
    for k in ('Mantle0','Mantle1','Scot0','Scot1','GaleOak1','Carr1','GaleOak0'):
        m=u.load_asset(dest+'/SM_W06_'+k)
        if m:
            b=m.get_bounding_box()
            print('FIELD_SM',k,xyz(b.min),xyz(b.max),m.get_material(0).get_name())
    for k in ('W06_PCG_WildBower','W06_PCG_WildExposure','W06_PCG_Leeward'):
        if k not in cur:continue
        g=cur[k].get_editor_property('pcg_component').get_graph()
        print('FIELD_EXIST',k,g.get_path_name())
    yield


def trees():
    import w06_fen as kit
    importlib.reload(kit)
    spec={'Spire':(3350,'Mantle1'),'Amber':(3200,'Mantle0'),'Dark':(3000,'Scot0'),'Oak':(2900,'GaleOak1'),'Outer':(2600,'Scot1 Mantle3')}
    bark=u.load_asset(dest+'/Uplands/Sight/M_W06_SightBark')
    assert bark
    yield from kit.scatter('HighCopse','farm_wood',load('farm_stands'),spec,dirty(),set(spec),bark=bark)
    print('FIELD_COPSE',load('farm_woodcheck'),dirty())


def samples():
    from w06_way import shot
    data=load('farm_h')
    for i in range(-638,-594):
        for j in range(1166,1208):
            v,k=shot(world,i*800.,j*800.,45000.,-14000.)
            if not k.startswith('Landscape'):data['other'].setdefault(k,[]).append((i,j))
            data['z'][f'{i},{j}']=v
        if i%10==1:yield
    dump('farm_h',data)
    print('FIELD_EXTENDED',len(data['z']))
    yield from frames('',[bird('Groves',[-410200,950000,-1400],[-438000,1023000,57200],74)])


def farmland():
    before=dirty()
    labels=['Nature_West','W06_PCG_Leeward']
    cur=current(set(labels));check(cur,set(labels),before)
    pts=[]
    for i,(x,y,l,w) in enumerate(load('farm_masks')):
        p=u.PCGPoint()
        p.bounds_min=u.Vector(-l,-w,-16000);p.bounds_max=u.Vector(l,w,16000)
        p.transform=u.Transform(location=u.Vector(x,y,0.))
        p.density=1.;p.steepness=1.;p.seed=251889+i
        pts.append(p)
    pending=[]
    for idx,label in enumerate(labels):
        a=cur[label];c=a.get_editor_property('pcg_component');base=c.get_graph()
        old=['PCG_W06_Catchment','PCG_W06_Leeward'][idx]
        target=dest+'/Uplands/'+old+'Fields'
        assert base.get_name() in (old,old+'Fields')
        if not eal.does_asset_exist(target):
            h=eal.duplicate_asset(base.get_path_name().split('.')[0],target)
            nodes=list(h.get_editor_property('nodes'))
            gap,s=h.add_node_of_type(u.PCGCreatePointsSettings)
            gap.set_node_position(-385,-942);setprops(gap,node_title='W06 worked land and cartways')
            setprops(s,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
            count=0
            for i,n in enumerate(nodes):
                if idx==0:
                    if not str(n.get_editor_property('node_title')).startswith('W06 verges '):continue
                    assert h.add_edge(gap,'Out',n,'Differences');count+=1
                elif isinstance(n.get_settings(),u.HoePlantingSettings):
                    sp=nodes[i+1];assert isinstance(sp.get_settings(),u.PCGStaticMeshSpawnerSettings)
                    assert h.remove_edge(n,'Out',sp,'In')
                    diff,s=h.add_node_of_type(u.PCGDifferenceSettings)
                    setprops(s,density_function=u.PCGDifferenceDensityFunction.BINARY,mode=u.PCGDifferenceMode.DISCRETE,diff_metadata=False,keep_zero_density_points=False)
                    diff.set_node_position(1160,263*count);sp.set_node_position(1610,263*count)
                    setprops(diff,node_title='W06 headlands '+str(n.get_editor_property('node_title')))
                    assert h.add_edge(n,'Out',diff,'Source') and h.add_edge(gap,'Out',diff,'Differences') and h.add_edge(diff,'Out',sp,'In')
                    count+=1
            print('FIELD_MASKS',label,len(pts),count)
            assert count==[11,9][idx]
            h.force_notification_for_editor();assert eal.save_loaded_asset(h,False)
        h=u.load_asset(target)
        assert any(str(n.get_editor_property('node_title'))=='W06 worked land and cartways' for n in h.get_editor_property('nodes'))
        if h!=base:pending.append((a,c,h))
        yield
    for a,c,h in pending:
        a.modify();c.modify();c.set_graph(h)
    for i in range(50):yield
    if pending:commit([a for a,c,h in pending],before)
    print('FIELD_CLEAR',dirty()-before)


palette_farm={
    'Wheat':((.356,.222,.065),13,42),
    'Oats':((.178,.166,.05),-18,39),
    'Rye':((.213,.124,.044),98,48),
    'Plough':((.071,.037,.021),24,82),
    'Stubble':((.20,.12,.056),78,63),
    'Cart':((.182,.118,.074),0,0),
    'Rut':((.10,.058,.031),0,0)}
def tilth(k):
    import dress_borpassazh_level as base
    name='M_W06_Croft'+k
    if eal.does_asset_exist(dest+'/'+name):return u.load_asset(dest+'/'+name)
    rgb,deg,spacing=palette_farm[k];t=radians(deg)
    old=base.MAT_DIR
    try:
        base.MAT_DIR=dest;m=base._new_material(name)
    finally:base.MAT_DIR=old
    e=base._expr
    wp=e(m,u.MaterialExpressionWorldPosition,-1570,-270)
    uv=e(m,u.MaterialExpressionComponentMask,-1350,80,r=True,g=True,b=False,a=False)
    base._link(wp,uv,'')
    tex=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
    def layer(y,scale):
        xy=base._op(m,u.MaterialExpressionDivide,-1130,y,uv,None,const_b=scale)
        t=e(m,u.MaterialExpressionTextureSample,-926,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(xy,t,'UVs')
        return t
    fine,coarse,weather=[layer(y,scale)for y,scale in [(0,112.),(316,813.),(618,4417.)]]
    code=f"""
    float along = dot(Place.xy,float2({cos(t):.7f},{sin(t):.7f}));
    float crossRow = dot(Place.xy,float2({-sin(t):.7f},{cos(t):.7f}));
    float q = (crossRow + 16.*sin(along*.0011) + 22.*(Broad.g-.5) + 3.*Soil.g) / {max(1,spacing)}.;
    float fadeRow = 1.-smoothstep(.19,.62,fwidth(q));
    float bed = .5+.5*cos(q*6.283185);
    float row = .5 + (bed-.5)*fadeRow;
    float band = .5+.5*cos(.1496*q + .26*Soil.g);
    float grain = saturate(.35*Fine.r+.39*Soil.g+.26*Broad.r);
    float season = smoothstep(.33,.69,grain);
    float slopeRow = sin(6.283185*q)*fadeRow;
    """ if spacing else 'float grain = saturate(.48*Fine.r+.37*Soil.g+.15*Broad.r); float season=smoothstep(.32,.68,grain);float band=.5;float row=.5;float slopeRow=0.;'
    def expr(y,tail,prop):
        node=e(m,u.MaterialExpressionCustom,-518,y,code=code+tail,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description='Fallow and furrows')
        pins=[]
        for key in ['Place','Fine','Soil','Broad']:
            p=u.CustomInput();p.set_editor_property('input_name',key);pins.append(p)
        node.set_editor_property('inputs',pins)
        for obj,pin in zip([uv,fine,coarse,weather],['Place','Fine','Soil','Broad']):base._link(obj,node,pin)
        assert u.MaterialEditingLibrary.connect_material_property(node,'',prop)
    expr(-135,'return float3'+str(rgb)+'*(.29+.59*season+.27*row+.112*band)*(.76+.41*Fine.b);',u.MaterialProperty.MP_BASE_COLOR)
    expr(120,'return normalize(float3((Fine.gb-.5)*.64+(Soil.gr-.5)*.31+float2(.075,.20)*slopeRow,1.));',u.MaterialProperty.MP_NORMAL)
    expr(451,'return float3(1.,1.,1.)*(.55+grain*.36);',u.MaterialProperty.MP_ROUGHNESS)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def extended(rows,before,batch,reach):
    yield from make(rows,before,batch)
    labels={'W06_'+k for k,*_ in rows}
    cur=current(labels);items=[]
    for k in labels:
        a=cur[k];c=a.static_mesh_component
        if abs(c.get_editor_property('ld_max_draw_distance')-reach)<1:continue
        a.modify();c.modify();c.set_editor_property('ld_max_draw_distance',float(reach))
        items.append(a)
    if items:commit(items,before)
    yield

def cover():
    boot();before=dirty()
    for k in palette_farm:
        art.pal[k]=tilth(k)
        yield
    rows=[]
    for (farm,groups0),(org,_) in zip(load('farm_surface').items(),load('farm_yards')):
        for layer in ('Acre','Cartroad'):
            m=Mesh(6694)
            for k,tris in groups0.items():
                if (k in ('Cart','Rut'))!=(layer=='Cartroad'):continue
                for a in tris:
                    tri=[(x-org[0],y-org[1],z)for x,y,z in a]
                    x,y,z=tri[0];m.face(k,tri,(x,y,z-15),.95)
                yield
            name=farm+layer
            forge(name,m);rows.append((name,name,[*org,0],0,False))
            yield
    yield from extended(rows,before,'cropsoil',435000.)
    print('FIELD_COVER',len(rows),dirty()-before)


def build():
    import w06_millkit as mk
    importlib.reload(mk)
    from w06_way import shot
    before=dirty();mk.init()
    for k in ('Stubble','Wheat'):art.pal[k]=tilth(k)
    for k,fn in [('Crofter',mk.cottage),('CerealCart',mk.wagon),('HayRick',mk.straw)]:
        forge(k,fn())
        yield
    rows=[];inspect=[]
    for i,((org,t),label)in enumerate(zip(load('farm_yards'),['Ridge','Inlet'])):
        forge(label+'Mill',mk.windmill(i))
        yield
        forge(label+'Barn',mk.barn(i))
        yield
        def position(x,y):
            a,b=turn((x,y),t)
            X=org[0]+100*a;Y=org[1]+100*b
            z,k=shot(world,X,Y,12500.,-7000.)
            assert k.startswith(('Landscape','W06_Ridge','W06_Inlet')),k
            return [X,Y,z]
        def place(code,name,x,y,az,h):
            p=position(x,y);p[2]+=h
            rows.append((label+code,name,p,t+az,True));inspect.append([label+code,*p,t+az])
        if i==0:
            place('Fan',label+'Mill',-16,11,16,5)
            place('Grange',label+'Barn',4,-13,4,29)
            place('Stead','Crofter',-21,-12,-12,47)
            place('Wain','CerealCart',-6,-6,77,8)
            straw=[(17,-14),(22,-14),(19.5,-9.6),(-28,9)]
        else:
            place('Fan',label+'Mill',-14,10,31,9)
            place('Grange',label+'Barn',16,-11,-6,18)
            place('Stead','Crofter',-16,-15,-15,33)
            place('Wain','CerealCart',9,8,121,7)
            straw=[(19,13),(13,14),(24,10),(-27,4)]
        for j,(x,y) in enumerate(straw):place('Straw'+str(j),'HayRick',x,y,j*73,1)
    dump('farm_structures',inspect)
    yield from make(rows,before,'farmstead')
    print('FIELD_FARMS',len(rows),dirty()-before)


def barley(core,seed,k):
    m=core.Model(seed);q=m.r
    reeds,ripe,H,n={'Wheat':((132,106,38),(217,175,87),88,17),'Rye':((119,92,41),(181,128,64),114,15),'Oats':((94,105,43),(174,158,78),74,18)}[k]
    for j in range(n):
        for i in range(10):
            x=(i-4.5)*72.4+q.uniform(-26,26);y=(j-(n-1)*.5)*724/n+q.uniform(-7,7)
            h=H*q.uniform(.73,1.15);dx=q.uniform(2,25);dy=q.uniform(-12,10)
            shade=q.uniform(.78,1.13)
            for a in range(4):
                t=a*1.737+q.uniform(-.35,.35)
                z=h*q.uniform(.65,1.12)
                X=x+cos(t)*q.uniform(5,32);Y=y+sin(t)*q.uniform(2,14)
                w=q.uniform(2.4,6.1)
                def leaf(f,r=0,d=0):
                    return (X+f*dx+cos(t)*r+sin(t)*d,Y+f*dy+sin(t)*r-cos(t)*d,z*f)
                norm=(.12*cos(t),.12*sin(t),.99)
                m.face([leaf(-.29,-w),leaf(-.29,w),leaf(.94,1.13),leaf(.94,-.96)],core.scaled(core.rgb(*reeds),shade),normal=norm)
                if a<2:
                    m.face([leaf(.26,-2),leaf(.29,3),leaf(.65,8,24)],core.scaled(core.rgb(*reeds),1.34*shade),normal=norm)
                    m.face([leaf(.81,-2.14),leaf(.85,2.14),leaf(1.11,1.04,3),leaf(1.14,-1.13,3)],core.scaled(core.rgb(*ripe),shade),normal=norm)
    return m

def sow():
    import build_w05_forest as core,w06_fen as kit
    importlib.reload(kit)
    mat=u.load_asset(dest+'/M_W06_Fescue');assert mat
    data=load('farm_crops');spec={}
    for i,k in enumerate(data):
        names=[]
        for j in range(2):
            name='Croft'+k+str(j);names.append(name)
            old=core.dest
            try:
                core.dest=dest
                barley(core,381305+2*i+j,k).publish(name,{False:mat},'SM_W06_')
            finally:core.dest=old
            yield
        spec[k]=(166,' '.join(names))
    yield from kit.scatter('FarmRows','farm_grain',data,spec,dirty(),set())
    print('FIELD_GRAIN',sum(map(len,data.values())),dirty())


def cameras_farm():
    p,r=load('farm_cam')
    a,b=map(radians,r[:2]);X,Y,Z=p
    target=[X+10000*cos(a)*cos(b),Y+10000*cos(a)*sin(b),Z+10000*sin(a)]
    yield bird('Fields',target,p,94)
    yield bird('Hillside',[-465000,895500,1500],[-489550,963300,57150],89)
    yield bird('InletLand',[-559000,952600,-3150],[-552000,1001150,34800],77)
    for i,((x,y),t)in enumerate(load('farm_yards')):
        z=[3826,-2943][i]
        def o(a,b,h):
            u,v=turn((a,b),t)
            return [x+100*u,y+100*v,z+100*h]
        yield bird(['Farmyard','InletFarm'][i],o(-2,0,6),o(22 if i else -29,49,21),77)
        yield bird(['MillLane','InletLane'][i],o(-12,4,8),o(29,1,2.4),82)

def views():
    yield from frames('',list(cameras_farm()))
    print('FIELD_VIEW_END',dirty())


def horizon():
    # Match the coarse, distant landscape mip without lifting the playable surface.
    import dress_borpassazh_level as base
    e=base._expr
    for k in palette_farm:
        m=u.load_asset(dest+'/M_W06_Croft'+k)
        if not eal.does_asset_exist(dest+'/M_W06_Croft'+k):continue
        if not u.find_object(m,'MaterialExpressionCameraPositionWS_0'):
            a=e(m,u.MaterialExpressionCameraPositionWS,-1450,1370)
            b=e(m,u.MaterialExpressionWorldPosition,-1450,1570)
            x=e(m,u.MaterialExpressionCustom,-835,1450,code='float r=distance(Eye.xyz,Site.xyz); return float3(0.,0.,smoothstep(23000.,200000.,r)*127.+smoothstep(115000.,257000.,r)*103.);',output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description='Compensate for landscape mip at flight distance')
            pins=[]
            for key in ['Eye','Site']:
                p=u.CustomInput();p.set_editor_property('input_name',key);pins.append(p)
            setprops(x,inputs=pins)
            base._link(a,x,'Eye');base._link(b,x,'Site')
            assert u.MaterialEditingLibrary.connect_material_property(x,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
            u.MaterialEditingLibrary.recompile_material(m)
            assert eal.save_loaded_asset(m,False)
        print('FIELD_DISTANCE',k)
        yield
    print('FIELD_HIGH',dirty())


def details():
    import w06_fen as kit,w06_cliffkit as mk
    boot();mk.init();before=dirty()
    spec={'Quickset':(297,'Briar0 Briar1 Bell1 Bell0 Billow0 Billow2'),'Coppice':(700,'Coppice0 Coppice2 Coppice1'),'Grasses':(130,'Bent2 Fescue1 Fescue5 Fescue0')}
    yield from kit.scatter('Headlands','farm_breaks',load('farm_hedge'),spec,before,{'Coppice'})
    records=[]
    for name,runs in load('farm_fence').items():
        for i in range(0,len(runs),14):
            m=Mesh(13384+i);q=m.rng
            X,Y,Z=runs[i][0]
            key=name+'Wattle'+str(i)
            for run in runs[i:i+14]:
                last=None
                for j,(x,y,z) in enumerate(run):
                    x-=X;y-=Y;z-=Z
                    edge=(j==0 or j+1==len(run))
                    a,b=run[max(0,j-1)],run[min(len(run)-1,j+1)]
                    t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
                    H=q.uniform(103,121)+(13 if edge else 0)
                    w=21 if edge else 14
                    m.box(q.choice(['SmokeLarch','WaterOak','PortTarOak']),(x,y,z+.5*H-22),(w,w,H+44),t+q.uniform(-8,8),q.uniform(-3,3))
                    if edge:m.box('iron',(x,y,z+H-16),(w+2,w+2,6),t)
                    if last:
                        u0,v,h=last
                        for z1 in [41,88]:
                            beam(m,q.choice(['WaterOak','SplitAlder','PortShipwood']),(u0,v,h+z1),(x,y,z+z1),10,14)
                        if j==1 or edge:
                            beam(m,'SmokeLarch',(u0,v,h+13),(x,y,z+94),12,11)
                    last=x,y,z
            forge(key,m);records.append((key,key,[X,Y,Z],0,True))
            yield
    yield from make(records,before,'fieldrails')
    print('FIELD_FENCES',len(records),dirty()-before)


def audit():
    from w06_way import shot
    paths=load('farm_routes');miss=[];taken={};terrain=[];n=0
    for i,coords in enumerate(paths):
        for j,(x,y,z)in enumerate(coords):
            z0,k=shot(world,x,y,10700.,-5900.)
            taken[k]=taken.get(k,0)+1
            if not k.startswith(('Landscape','W06_Saddle','W06_Coach','W06_Bridle','W06_FanApron','W06_Talus')):miss.append((i,j,k))
            if k.startswith(('Landscape','W06_Talus')):terrain.append(abs(z0-z))
            n+=1
        yield
    print('FIELD_VERIFY',n,len(miss),miss[:8],round(max(terrain),1),max(taken.values()))
    dump('farm_walkcheck',dict(miss=miss,surface=taken,samples=n,maxDiff=max(terrain)))
    res={}
    for idx in [21,23,25,27]:
        x,y,z=paths[15][0];u0,v,w=load('clear_entry')['road'][idx][:3]
        dx=u0-x;dy=v-y;l=hypot(dx,dy)
        coords=[]
        for j in range(151):
            X=x+dx*j/150;Y=y+dy*j/150
            val=[shot(world,X-s*dy/l,Y+s*dx/l,6300,-6400)for s in (-242,-149,0,149,242)]
            coords.append([X,Y,val])
        res[idx]=coords
        yield
    dump('farm_link',res)
    yield from frames('',[list(cameras_farm())[0],bird('FerryPath',[-515950,941000,-2440],[-520200,951400,7234],74)])
    print('FIELD_AUDIT_END',dirty())


def arc():
    data=[]
    for a in actors.get_all_level_actors():
        k=a.get_actor_label()
        if 'PCG_' not in k:continue
        p,e=a.get_actor_bounds(False)
        if abs(p.x+516100)>e.x+10800 or abs(p.y-941500)>e.y+5300:continue
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            sm=c.static_mesh
            if not sm:continue
            b=sm.get_bounding_box()
            if b.max.z<85:continue
            for i in c.get_instances_overlapping_box(u.Box(min=u.Vector(-524000,934500,-7200),max=u.Vector(-507800,945600,6500)),True):
                t=c.get_instance_transform(i,True)
                if isinstance(t,tuple):t=t[1]
                x,y,z=xyz(t.translation);r=max(abs(b.max.x),abs(b.max.y),abs(b.min.x),abs(b.min.y))*t.scale3d.x
                data.append((k,sm.get_name(),x,y,z,r,b.max.z*t.scale3d.z))
        yield
    dump('farm_arc',data);print('FIELD_ARC',len(data))


def turning():
    from w06_way import shot
    import w06_cliffkit as mk
    before=dirty();mk.init();art.pal['Cart']=tilth('Cart')
    tri,extra=load('farm_turn')
    x,y,z=load('farm_routes')[15][0]
    m=Mesh(321)
    for ps in tri:
        a=[(u0-x,v-y,w-z) for u0,v,w in ps]
        X,Y,Z=a[0];m.face('Cart',a,(X,Y,Z-18),.94)
    forge('InletSweep',m);yield
    m=Mesh(9007)
    def grade(i,j):return shot(world,x+i,y+j,5200,-7600)[0]-z
    # Open-sided loading shelter. Wheels and sacks stay clear of turning space.
    for i in [-756,-442,-128]:
        for j in [-988,-642]:
            g=grade(i,j)
            m.box('PortTarOak',(i,j,107),(24,24,342))
            beam(m,'SplitAlder',(i,j,204),(i+(-81 if i>-442 else 81),j,289),17)
        beam(m,'WaterOak',(i,-1063,235),(i,-591,315),21)
    for j in [-994,-634]:
        beam(m,'WaterOak',(-804,j,255 if j<-900 else 286),(-92,j,255 if j<-900 else 286),22)
    for i in range(32):
        X=-812+i*23.6
        beam(m,m.rng.choice(['LichenTiles','SmokeLarch','WaxShakes']),(X,-1080,244),(X,-566,334),24.2,12)
        m.box('PortShipwood',(X,-825,30),(23.6,420,21))
    for j in range(3):
        for i in range(6):
            X=-681+86*i;Y=-937+85*j
            if (i+j)%3!=0:
                m.tube('WaterOak',(X,Y,39),(X,Y,151),38,37,12,'SplitAlder')
                for Z in [54,132]:m.tube('iron',(X,Y,Z),(X,Y,Z+6),40,40,12,'WaterOak')
    for s in [-1,1]:
        X,Y=(86,488) if s==1 else (-1061,-442)
        h=grade(X,Y);m.box('WaterOak',(X,Y,h+124),(19,19,314))
        m.box('Pitch',(X,Y,h+288),(51,53,13))
        m.box('PortGlow1',(X,Y,h+311),(27,27,41))
        m.tube('PortGreenCopper',(X,Y,h+333),(X,Y,h+360),37,5,8,'PortGreenCopper')
    forge('InletCartStop',m)
    yield from extended([('InletSweep','InletSweep',[x,y,z],0,False)],before,'sweep',415000.)
    yield from make([('InletCartStop','InletCartStop',[x,y,z],0,True),('InletParked','CerealCart',[x-580,y+567,z+grade(-580,567)+11],82,True)],before,'stop')
    labels=['Nature_West','W06_PCG_Leeward'];cur=current(set(labels))
    for label in labels:
        g=cur[label].get_editor_property('pcg_component').get_graph()
        assert g.get_name().endswith('Fields')
        n,=[n for n in g.get_editor_property('nodes')if str(n.get_editor_property('node_title'))=='W06 worked land and cartways']
        s=n.get_settings();pts=list(s.get_editor_property('points_to_create'))
        if len(pts)==len(load('farm_masks')):
            for a,b,l,w in extra+[[x-470,y-809,460,316]]:
                p=u.PCGPoint()
                p.bounds_min=u.Vector(-l,-w,-16000);p.bounds_max=u.Vector(l,w,16000)
                p.transform=u.Transform(location=u.Vector(a,b,0.))
                p.density=1.;p.steepness=1.;p.seed=291899+len(pts)
                pts.append(p)
            s.set_editor_property('points_to_create',pts)
            g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
        yield
    print('FIELD_TURN',len(pts),dirty()-before)


class HarvestWalk(Visit):
    def walk(self,w):
        from w06_way import shot
        for i in range(25):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        report=load('farm_pie') if self.site and (src/'farm_pie.json').is_file() else {}
        paths=load('farm_routes');v=hero.character_movement
        for name,(center,t),idx in zip(('Ridge','Inlet'),load('farm_yards'),(0,15)):
            if self.site and name!=self.site:continue
            line=paths[idx];j=min(range(len(line)),key=lambda i:dist(center,line[i][:2]))
            pts=line[j-7:j+8]
            v.stop_movement_immediately()
            hero.set_actor_location(u.Vector(*pts[0])+u.Vector(0,0,h+55),False,True)
            v.set_movement_mode(u.MovementMode.MOVE_FALLING)
            for i in range(67):yield
            if (hero.get_actor_location()-u.Vector(*pts[0])).length()>160:
                hero.set_actor_location(u.Vector(*pts[0])+u.Vector(0,0,h+15),False,True)
                for i in range(18):yield
            misses=[]
            for j,(x,y,z) in enumerate(pts):
                for sign in (-1,1):
                    _,k=shot(w,x,y+sign*118,z+197,z-85)
                    if not k.startswith('Landscape')and k not in ('?','-')and not 'Character' in k:misses.append([j,k])
            n=1;since=0;length=0;fall=0
            start=u.GameplayStatics.get_time_seconds(w);clock=time.monotonic()
            for i in range(2800):
                p=hero.get_actor_location()
                while n<len(pts)and hypot(pts[n][0]-p.x,pts[n][1]-p.y)<114:
                    length+=dist(pts[n-1],pts[n]);n+=1;since=i
                if n==len(pts):break
                dx,dy=pts[n][0]-p.x,pts[n][1]-p.y;d=hypot(dx,dy)
                if v.movement_mode==u.MovementMode.MOVE_FALLING:fall+=1
                if i-since>124 or d>1440 or time.monotonic()-clock>53:break
                hero.add_movement_input(u.Vector(dx/d,dy/d,0),1.,True)
                yield
            v.stop_movement_immediately()
            report[name]=dict(success=n==len(pts),node=n,goal=len(pts),length=round(length/100,1),end=xyz(p),obstacles=misses,fallFrames=fall,frames=i,duration=round(time.monotonic()-clock,2))
            dump('farm_pie',report)
            print('FIELD_WALK',name,report[name])
def play(site=None):
    view=test_et20.ws.get_level_viewport_camera_info()
    try:
        trial=HarvestWalk(site)
        while not trial.done:yield
    finally:test_et20.ws.set_level_viewport_camera_info(*view)
    print('FIELD_PLAY_END',dirty())


def final_views():
    import w06_fen as kit
    from place_w05_detail import groups
    shots=list(cameras_farm())
    for i,((x,y),t)in enumerate(load('farm_yards')):
        z=[3826,-2943][i]
        def o(a,b,h):
            u,v=turn((a,b),t)
            return [x+100*u,y+100*v,z+100*h]
        shots.append(bird(['Harvest','Harvester'][i],o(-2,0,9),o(29 if i==0 else -35,66,23),72))
        shots.append(bird(['Leeward','Furrow'][i],o(-5,0,8),o(-38 if not i else -49,35,7),68))
    shots.extend([bird('FieldsEnd',[-522169,939441,-3700],[-524233,940512,-2850],71),
                  bird('Groves',[-410200,950000,-1400],[-438000,1023000,57200],74)])
    yield from frames('',shots)
    lookup={'W06_PCG_HighCopse':'farm_wood_saved','W06_PCG_Headlands':'farm_breaks_saved','W06_PCG_FarmRows':'farm_grain_saved'}
    cur=current(set(lookup));d={}
    for k,file in lookup.items():
        cc=groups(cur[k]);d[k]=sum(cc.values())
        assert dict(cc)==load(file)['counts']
    for k in ('Nature_West','W06_PCG_Leeward'):
        g=cur[k].get_editor_property('pcg_component').get_graph();d[k]=g.get_name()
        assert d[k].endswith('Fields')
    for key in ('cropsoil','farmstead','fieldrails','stop','sweep'):
        labels=load('watch_'+key+'_actors')
        assert all(k in cur and cur[k].get_package().get_path_name()==v for k,v in labels.items())
        d[key]=len(labels)
    p,r=test_et20.ws.get_level_viewport_camera_info()
    d['camera']=[xyz(p),[r.pitch,r.yaw,r.roll]]
    print('FIELD_FINAL',d,dirty())
    dump('farm_final',d)


def finish_yards():
    from w06_way import shot
    import w06_cliffkit as mk
    before=dirty();mk.init()
    # Ground already receives the landscape's shadows. Do not have a second set of
    # large, displaced caster surfaces or force fence detail at map scale.
    labels=set(load('watch_cropsoil_actors'))|set(load('watch_sweep_actors'))
    fences=set(load('watch_fieldrails_actors'))
    cur=current(labels|fences);check(cur,labels|fences,before)
    batch=[]
    for k in labels|fences:
        a=cur[k];c=a.static_mesh_component
        a.modify();c.modify()
        if k in labels:c.set_cast_shadow(False)
        else:c.set_editor_property('ld_max_draw_distance',105000.)
        batch.append(a)
    commit(batch,before)
    yield
    records=[]
    for i,((org,t),label)in enumerate(zip(load('farm_yards'),['Ridge','Inlet'])):
        m=Mesh(44163+i)
        def base(x,y):
            a,b=turn((x,y),t)
            z,k=shot(world,org[0]+100*a,org[1]+100*b,14400.,-7000.)
            assert k.startswith('Landscape'),(x,y,k)
            return z/100+.047
        def B(k,x,y,z,u0,v,h,t=0):mk.box(m,k,(x,y,z),(u0,v,h),t)
        def L(k,a,b,r):mk.line(m,k,a,b,r,n=10)
        # Masonry draw-well, pegged supports, winding drum and covered trough.
        x,y=(4.5,13.2)if not i else (0,12.)
        z=base(x,y)
        for j in range(6):
            for l in range(14):
                a=(l+.5*(j%2))*pi/7
                B(m.rng.choice(['Marl','PortPewter','Reef']),x+1.23*cos(a),y+1.23*sin(a),z-.23+j*.239,.53 if j==5 else .41,.563,.243,degrees(a))
        L('Pitch',(x,y,z-.32),(x,y,z+.25),1.09)
        L('SmokeLarch',(x-1.91,y,z+1.8),(x+1.86,y,z+1.8),.142)
        L('PortTarOak',(x,y,z+.31),(x,y,z+1.81),.027)
        L('iron',(x+1.78,y,z+1.8),(x+1.78,y,z+1.37),.061)
        L('WaterOak',(x+1.78,y,z+1.37),(x+2.044,y,z+1.37),.061)
        for s in (-1,1):
            B('WaterOak',x+1.55*s,y,z+1.44,.22,.21,3.54)
            for j in range(19):
                a=x-2.07+j*.23
                mk.stick(m,m.rng.choice(['WaxShakes','SmokeLarch','WaterOak']),(a,y,z+3.46),(a,y+s*1.651,z+2.69),.23,.143)
            B('PortTarOak',x,y-2.39+.32*s,z+.46,3.01,.115,.52)
            B('SplitAlder',x+1.46*s,y-2.39,z+.46,.12,.58,.52)
            B('Reef',x+s*.94,y-2.39,z+.075,.34,.82,.39)
        B('WaterOak',x,y-2.39,z+.235,3.02,.7,.14)
        # A cord of firewood under a shingled lean-to near the croft.
        x,y=(-30,-7)if not i else (-23,-14)
        z=base(x,y)
        for j in range(7):
            for r in range(11-j//2):
                v=y+(r-5+.23*j)*.305
                h=z+.112+.244*j
                mk.line(m,m.rng.choice(['SmokeLarch','PortShipwood','SplitAlder']),(x-1.18,v,h),(x+m.rng.uniform(.91,1.27),v,h),.156,.136,7)
        for s in (-1,1):
            for l in (-1,1):B('PortTarOak',x+s*1.12,y+1.88*l,z+.91,.17,.17,2.74)
        for r in range(16):
            v=y+(r-7.5)*.298
            mk.stick(m,'LichenTiles',(x-1.63,v,z+2.51),(x+1.69,v,z+2.09),.303,.14)
        # Grain sacks and coopered measures, away from thresholds.
        for x,y in ([(-12,-10),(10,-7),(-8,11)] if not i else [(22,-5),(3,-10),(-6,13)]):
            z=base(x,y)
            B('WaterOak',x,y,z+.067,2.37,1.96,.21)
            for j in range(3):
                for l in range(2):
                    a=x+(j-1)*.753;b=y+(l-.5)*.779
                    if j==1:
                        L('WaterOak',(a,b,z+.17),(a,b,z+1.34),.355)
                        for s in (.31,1.17):L('iron',(a,b,z+s),(a,b,z+s+.077),.369)
                    else:
                        mk.line(m,'Sailcloth',(a,b,z+.17),(a,b,z+.753),.317,.39,8)
                        mk.line(m,'Sailcloth',(a,b,z+.753),(a,b,z+1.046),.39,.116,8)
                        L('Pitch',(a,b,z+1.01),(a,b,z+1.076),.142)
        key=label+'CroftTools'
        forge(key,m);records.append((key,key,[*org,0],t,True))
        yield
    yield from make(records,before,'farmtools')
    print('FIELD_TOOLS',dirty()-before)
    yield from audit()
    yield from final_views()

