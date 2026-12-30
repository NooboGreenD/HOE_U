"""West cape turnoff and woodland succession, W06."""
from w06_network import *
def run(tag):
    if tag.startswith('weir'):
        import w06_weir
        yield from importlib.reload(w06_weir).run(tag[4:])
        return
    if tag.startswith('farm'):
        import w06_farm
        yield from importlib.reload(w06_farm).run(tag[4:])
        return
    if tag.startswith('ec'):
        import w06_ecotone
        yield from importlib.reload(w06_ecotone).run(tag[2:])
        return
    if tag=='lip':yield from lip()
    if tag=='types':yield from types()
    if tag=='braids':yield from braids()
    if tag=='audit':yield from audit()
    if tag=='canopy':yield from canopy()
    if tag=='savecrowns':savecrowns(set())
    if tag=='floor':yield from floorcover()
    if tag=='borders':yield from borders()
    if tag=='portraits':yield from portraits()
    if tag=='materials':yield from inspect_mats()
    if tag=='openbend':yield from openbend()
    if tag=='grit':yield from grit()
    if tag=='woodland':yield from woodland()
    if tag=='check':yield from inspect_forest()
    if tag=='survey':yield from survey_turn()
    if tag=='bend':yield from bend()
    if tag=='retake':yield from photos('Now')
    if tag=='masks':yield from masks()
    if tag=='plant':yield from plant()
    if tag=='walk':
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            t=CapeTrip('green')
            while not t.done:yield
        finally:test_et20.ws.set_level_viewport_camera_info(*view)
    yield
def stale(k):
    return k in ['W06_BridleCross26_39_0','W06_Coach26_0','W06_FanApronCross26_39_00']or k.startswith('W06_FerryLampCross26_39_0_')
def survey_turn():
    prev={}
    for a in actors.get_all_level_actors():
        k=a.get_actor_label()
        if stale(k):prev[k]=[pos(a),a.get_package().get_path_name(),a.get_class().get_name()]
    print('ROVE_OLD',list(prev),dirty())
    p,r=test_et20.ws.get_level_viewport_camera_info()
    dump('rove_view',[xyz(p),[r.pitch,r.yaw,r.roll]])
    dump('rove_old',prev)
    yield from photos('Old')
def photos(s):
    v=load('rove_view')
    p,r=v
    q=tuple(a+120000*b for a,b in zip(p,xyz(u.Rotator(pitch=r[0],yaw=r[1]).get_forward_vector())))
    cams=[bird('Turn'+s,[-1323577,639700,-4045],[-1340400,654670,23210],66),bird('CapeMouth'+s,[-1326200,634200,-4230],[-1340600,640000,2200],78),bird('Lowland'+s,q,p,90)]
    yield from frames('',cams)


def bend():
    import w06_waykit as wk
    library();k=importlib.reload(wk);before=dirty()
    old=load('rove_old')
    assert len(old)==4 and all(stale(n)for n in old)
    cur=current(set(old));batch=[]
    for n,(p,package,cl) in old.items():
        a=cur[n]
        assert a.get_package().get_path_name()==package and package not in before and dist(pos(a),p)<.1
    # Keep the original packages reversible but remove both their render and
    # physics state. Only the transverse bridge to the castle stays in use.
    for n in old:
        a=cur[n];a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
        for c in a.get_components_by_class(u.SceneComponent):
            c.modify();c.set_visibility(False,True)
            if isinstance(c,u.PrimitiveComponent):c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            if isinstance(c,u.LightComponent):c.set_intensity(0.)
        batch.append(a)
    commit(batch,before)
    yield
    points=load('rove_turn');path=[]
    for i,(x,y) in enumerate(points):
        a,b=points[max(0,i-1)];c,d=points[min(i+1,len(points)-1)]
        phi=atan2(d-b,c-a)
        vals=[shot(world,x-v*sin(phi),y+v*cos(phi),-3300,-5200)for v in [0,-217,217]]
        assert all(v is not None and (n.startswith(('Landscape','W06_Coach','W06_Bridle','W06_FanApron','W06_SaltReturn')))for v,n in vals),vals
        h,l,r=[v for v,n in vals]
        path.append([x,y,h,l,r])
    row=dict(width=2.17,path=path)
    dump('rove_return',row)
    center=path[len(path)//2][:3]
    forge('SaltReturn',k.highroad(Mesh(17429),'26bend',row,center));yield
    yield from make([('SaltReturn','SaltReturn',center,0,True)],before,'saltreturn')
    print('ROVE_TURN',len(path),dirty()-before)
    yield from auditbend()
    yield from photos('Now')
def auditbend():
    paths0={'SaltReturn':[p[:3]for p in load('rove_return')['path']]}
    paths0['Castle']=[p[:3]for p in load('way_beds')['Castle']['path']]
    q=inspect_route(world,paths0,step=34.)
    cnt=0
    for p in load('way_beds')['Cross26_39_0']['path']:
        z,who=shot(world,*p[:2],-2800,-5600)
        if stale(who):cnt+=1
    assert cnt==0
    dump('rove_check',q)
    print('ROVE_VERIFY',q['count'],len(q['errors']),cnt)
    yield


def lip():
    import w06_waykit as wk
    library();k=importlib.reload(wk);before=dirty()
    row=load('rove_return')
    d=row['path'];center=d[len(d)//2][:3]
    for i,h in enumerate([-4108,-4110,-4102,-4091,-4087,-4091,-4104,-4118,-4126]):
        d[i][2]=h
        d[i][3]=min(h+6,max(h-27,d[i][3]))
        d[i][4]=min(h+14,max(h-19,d[i][4]))
    m=k.highroad(Mesh(17429),'26bend',row,center)
    forge('SaltRake',m)
    yield
    retrofit({'W06_SaltReturn':('SaltRake',center,0)},before)
    dump('rove_return',row)
    yield from auditbend()
    yield from photos('Now')
class CapeTrip(Visit):
    def walk(self,w):
        for i in range(24):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size();v=hero.character_movement
        path=[p[:3]for p in reversed(load('way_beds')['Castle']['path'][:36])]+[p[:3] for p in load('rove_return')['path'][5:]]+[p[:3]for p in load('way_courses')['27_0']['path'][1:10]]
        v.stop_movement_immediately()
        hero.set_actor_location(u.Vector(*path[0])+u.Vector(0,0,h+31),False,True)
        v.set_movement_mode(u.MovementMode.MOVE_FALLING)
        for i in range(64):yield
        result=inspect_route(w,{'CapeSalt':path},hero)
        n=1;since=0;length=0;falls=0
        transects=[]
        for i in range(7600):
            p=hero.get_actor_location()
            while n<len(path) and hypot(path[n][0]-p.x,path[n][1]-p.y)<79:
                length+=dist(path[n-1],path[n]);n+=1;since=i
                if n in (41,84,126):
                    transects.append(roadside(w,path,n))
                if n%60==0:print('ROVE_MARCH',n,length/100)
            if n==len(path):break
            dx,dy=path[n][0]-p.x,path[n][1]-p.y;d=hypot(dx,dy)
            if v.movement_mode==u.MovementMode.MOVE_FALLING:falls+=1
            if i-since>93 or d>440:break
            hero.add_movement_input(u.Vector(dx/d,dy/d,0),1.,True);yield
        v.stop_movement_immediately()
        result.update(success=n==len(path),node=n,goal=len(path),distance=round(length/100,2),fallFrames=falls,end=xyz(p))
        dump('rove_play',result)
        dump('rove_stems',transects)
        print('ROVE_TRIP',n,len(path),falls,len(result['errors']),round(length/100,2))


def types():
    import w06_thicket as trees,build_w05_forest as core
    old=core.dest;specimens={}
    assert all(eal.does_asset_exist(old+'/'+n)for n in ('M_West_Oak','M_W05_Bough','M_W05_Timber'))
    wood=core.material(False)
    leaf={n:core.material(True,n) for n in ('West_Oak','W05_Bough')}
    for name,m,atlas in importlib.reload(trees).models():
        try:
            core.dest=dest
            m.publish(name,{False:wood,True:leaf.get(atlas)},'SM_W06_')
        finally:core.dest=old
        sm=u.load_asset(dest+'/SM_W06_'+name);b=sm.get_bounding_box()
        specimens[name]=[xyz(b.min),xyz(b.max)]
        yield
    dump('rove_types',specimens)
    print('ROVE_TYPES',len(specimens),dirty())


def used():
    d=active_routes('way_courses')
    d.update(active_routes('way_beds'))
    return d
def clear():
    stops=[[[v[0],v[1],0,info['width']*100+57]for v in info['path']]for info in used().values()]
    stops.append([[x,y,0,r] for x,y,z,r in active_routes('way_details')['joins'].values()])
    stops.append([[x,y,0,124]for x,y,*_ in load('way_posts').values()])
    stops.append([[x,y,0,r]for x,y,z,r in axle()])
    for k in ('marsh','eastbank','synod','weigh','heath'):
        A,B=sites[k][:2]
        if k in ('marsh','eastbank'):
            for a,b in load('wild_walks')[k]:
                n=ceil(dist(a,b)/180)
                stops.append([[A+a[0]+(b[0]-a[0])*i/n,B+a[1]+(b[1]-a[1])*i/n,0,246]for i in range(n+1)])
    return reserve(stops)
def plant():
    before=dirty();d=load('rove_seed')
    groups=[
    ('Bower',{'Oak':(1560,'GaleOak0 GaleOak1 GaleOak1 GaleOak2 #Oak_C'),'Scot':(1550,'Scot0 Scot1 Scot1 @Pine'),'Alder':(1310,'Carr0 Carr1 Carr2 Carr1'),'Nursery':(875,'Carr0 Carr2 GaleOak2 GaleOak0 Scot1'),'Fungi':(1260,'Nurse Chalice Clasp Saddle')}),
    ('Sward',{'Rot':(435,'Snag0 Snag0 Snag1'),'Brush':(390,'Coppice0 Coppice0 Coppice1 Coppice2 Briar0'),'Heather':(332,'Ling2 Ling3 @Heather Ling0 @Wildflower'),'Bog':(289,'Brake Bent2 @Sedge Bent3 @Cattails')}),
    ('Tufts',{'Ferns':(239,'Bent2 Bent2 Bent3 Brake'),'Grass':(172,'Bent0 Bent1 Bent1 Bent2 @Sedge')})]
    test=clear()
    sizes=dict(Oak=965,Scot=545,Alder=629,Nursery=656,Fungi=1530,Rot=535,Brush=347,Heather=321,Bog=267,Ferns=193,Grass=134)
    trees=set(groups[0][1])
    rng=__import__('random').Random(693771)
    for name,spec in groups:
        data={}
        for k in spec:
            rows=[]
            for j,(x,y,a,s) in enumerate(d[k]):
                if j%413==412:yield
                r=sizes[k]*s
                if test(x,y,0,r):continue
                h,label=shot(world,x,y,33000,-4890)
                if h is None or h< -4190 or not(label.startswith('Landscape')or label=='W06_Ridges'):continue
                if k in trees or k in ('Brush','Rot')or label=='W06_Ridges':
                    # Reject ledges, abrupt seams, overhangs and ground that cuts through the crowns.
                    good=True
                    for t in (a,a+122,a+243):
                        rad=min(r,353 if k in trees else 193)
                        v,n=shot(world,x+cos(radians(t))*rad,y+sin(radians(t))*rad,h+514,h-536)
                        if v is None or not(n.startswith('Landscape')or n=='W06_Ridges')or abs(v-h)>max(25,rad*(.21 if k=='Rot'else .396)):
                            good=False;break
                    if not good:continue
                embed=11 if k in trees else (5.7 if k in ('Brush','Rot','Heather')else 2.95)
                rows.append([x,y,round(h-embed*s,2),a,s,j])
            print('ROVE_SURVIVE',k,len(rows),len(d[k]))
            data[k]=rows
        dump('rove_valid_'+name,data)
        yield from scatter('Wild'+name,'rove_pcg_'+name,data,spec,before,{'Oak','Scot','Alder','Fungi','Nursery','Rot'})
    print('ROVE_GROWN',dirty()-before)
    yield from photos('New')


def masks():
    before=dirty();a=current({'Nature_West'})['Nature_West'];c=a.get_editor_property('pcg_component')
    old=c.get_graph();target=dest+'/Lanes/PCG_W06_ThickAndThin'
    assert old.get_name()in ('PCG_W06_TravelBounds','PCG_W06_ThickAndThin')and a.get_package().get_path_name()not in before
    def boxpt(x,y,z,l,w,deg,seed):
        p=u.PCGPoint()
        p.bounds_min=u.Vector(-l,-w,-19670.);p.bounds_max=u.Vector(l,w,19670.)
        p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=deg),scale=u.Vector(1,1,1))
        p.density=1.;p.steepness=1.;p.seed=seed
        return p
    if not eal.does_asset_exist(target):
        h=eal.duplicate_asset(old.get_path_name().split('.')[0],target)
        nodes=list(h.get_editor_property('nodes'))
        srcnode,=[n for n in nodes if str(n.get_editor_property('node_title'))=='W06 road reserve']
        base=srcnode.get_settings();pc=base.get_editor_property('points_to_create')
        pts=[]
        abandoned=load('way_beds')['Cross26_39_0']['path']+load('way_courses')['26_0']['path']
        for p in pc:
            x,y,z=xyz(p.transform.translation)
            if x<-1319100 and y>633173 and any(hypot(x-v[0],y-v[1])<290 for v in abandoned):continue
            pts.append(p)
        lane=load('rove_return')['path']
        for i in range(0,len(lane)-1,5):
            p,q=lane[i],lane[min(i+5,len(lane)-1)]
            x,y,z=[(v+t)/2 for v,t in zip(p[:3],q[:3])]
            pts.append(boxpt(x,y,z,.5*dist(p[:2],q[:2])+126,479,degrees(atan2(q[1]-p[1],q[0]-p[0])),41500+i))
        base.set_editor_property('points_to_create',pts)
        # Apply the open patches equally to crown meshes AND their invisible trunks,
        # without touching field grasses or understorey in the clearings.
        glades=[boxpt(x,y,0,l,w,t,43000+i)for i,(x,y,l,w,t)in enumerate(load('rove_glades'))]
        gap,s=h.add_node_of_type(u.PCGCreatePointsSettings)
        gap.set_node_position(-385,-624);setprops(gap,node_title='W06 glades and windthrow')
        setprops(s,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=glades)
        count=0
        for n in nodes:
            if str(n.get_editor_property('node_title'))in ['W06 verges '+k for k in ('Oaks','OakTrunks','MidOaks','FarOaks')]:
                assert h.add_edge(gap,'Out',n,'Differences');count+=1
        assert count==4
        h.force_notification_for_editor();assert eal.save_loaded_asset(h,False)
        print('ROVE_CLEAR',len(pc),len(pts),len(glades),count)
    h=u.load_asset(target)
    assert len(h.get_editor_property('nodes'))==118
    if old!=h:
        a.modify();c.modify();c.set_graph(h)
        for i in range(78):yield
        commit([a],before)
    holes={}
    for x,y,l,w,t in load('rove_glades'):
        i,j=floor(x/7700),floor(y/7700)
        for u0 in range(i-1,i+2):
            for v in range(j-1,j+2):holes.setdefault((u0,v),[]).append((x,y,l,w,t))
    road=reserve([[[x,y,z,281]for x,y,z,*_ in load('rove_return')['path']]])
    for group in ('WildCanopy','WildFells','WaysideScree','SaltReaches','GaleHeath','NorthBraes','TideLine','TidalMargins'):
        def thin(t):
            p=t.translation
            if road(p.x,p.y,p.z,min(541,t.scale3d.x*291)):return True
            if group!='WildCanopy':return False
            for x,y,l,w,deg in holes.get((floor(p.x/7700),floor(p.y/7700)),[]):
                a,b=turn((p.x-x,p.y-y),-deg)
                if (a/l)**2+(b/w)**2<1:return True
            return False
        yield from prune('W06_PCG_'+group,'Grove'+group,thin,before)
    print('ROVE_MASK',dirty()-before)
    yield from photos('Open')


def inspect_forest():
    from place_w05_detail import groups
    shots=[]
    for name in ['Bower','Sward','Tufts']:
        key='W06_PCG_Wild'+name
        v=current({key})[key]
        print('ROVE_GROUP',name,dict(groups(v)))
    for name,x,y,dx,dy,h,t in [
        ('OakVale',-983250,698250,45,75,31,6),('OakCrag',-441750,802750,36,-69,23,7),
        ('FirVale',-612750,622250,-42,69,34,8),('Carr',-669750,745750,-65,53,24,4),
        ('Knee',-897750,812250,36,64,15,4),('DeltaTrees',-831250,945250,15,-97,50,5),
        ('Foothills',-980000,682000,232,133,98,5),('SpurPines',-630000,621000,331,-211,176,3),
        ('NewBend',-1325260,638420,-133,154,85,0)]:
        z,n=shot(world,x,y,30000,-4900);eh,_=shot(world,x+100*dx,y+100*dy,30000,-4900)
        if z is None or eh is None:continue
        shots.append(bird(name,[x,y,z+100*t],[x+100*dx,y+100*dy,eh+h*100],76))
    yield from frames('',shots)
    yield from photos('Final')
    print('ROVE_PHOTOS',len(shots),dirty())


def braids():
    before=dirty();test=clear();data={}
    spec={'Osier':(1230,'Carr0 Carr1 Carr2 Carr2'),'Pine':(1430,'Scot1 Scot0 GaleOak1 GaleOak2'),
          'Limb':(424,'Snag1 Snag0'),'Thorn':(445,'Coppice1 Coppice2 Coppice2 Briar0'),
          'Shale':(519,'Slate1 @Gravel @Gravel Slate0'),'Rush':(337,'@Cattails @Cattails @Sedge Bent2'),
          'Marsh':(293,'@Sedge Bent2 Brake Bent3'),'Bracken':(241,'Bent1 Bent3 Ling2 Ling0')}
    limits={'Osier':(45,660,594),'Pine':(142,3490,895),'Limb':(115,511,551),'Thorn':(64,2118,317),
            'Shale':(-28,151,172),'Rush':(4,115,143),'Marsh':(68,297,138),'Bracken':(96,2640,187)}
    stems={}
    for key,rows in load('rove_valid_Bower').items():
        for x,y,z,a,s,*_ in rows:stems.setdefault((floor(x/1280),floor(y/1280)),[]).append((x,y,337*s))
    plan=load('rove_alluvial')
    for k in spec:
        lo,hi,r=limits[k]
        data[k]=[]
        for j,(x,y,water,a,s,id0)in enumerate(plan[k]):
            if j%348==347:yield
            if test(x,y,0,r*s+70):continue
            if k in ['Osier','Pine','Limb']:
                ix,iy=floor(x/1280),floor(y/1280)
                if any(hypot(p-x,q-y)<w+.38*s*r for i in range(ix-1,ix+2)for l in range(iy-1,iy+2)for p,q,w in stems.get((i,l),())):continue
            h,n=shot(world,x,y,20200,-5710)
            if h is None or not n.startswith('Landscape') or not lo<=h-water<=hi:continue
            if k in ('Osier','Pine','Limb','Thorn'):
                rad=min(310,r*s*.75)
                def solid(theta):
                    v,n=shot(world,x+cos(theta)*rad,y+sin(theta)*rad,h+575,h-572)
                    return v is not None and n.startswith('Landscape') and abs(h-v)<rad*(.18 if k=='Limb' else .36) and v>water+13
                if not all(solid(radians(a)+2.094*b)for b in range(3)):continue
            if k in ('Osier','Pine','Limb'):stems.setdefault((ix,iy),[]).append((x,y,.38*s*r))
            sink=11 if k in ('Osier','Pine','Shale')else 4
            data[k].append([x,y,round(h-sink*s,2),a,s,j])
        print('ROVE_SHORE',k,len(data[k]))
    dump('rove_valid_Braids',data)
    yield from scatter('WildBraids','rove_pcg_Braids',data,spec,before,{'Osier','Pine','Limb'})
    yield from auditbend()
    yield from photos('Willow')
    print('ROVE_BRAIDS',sum(map(len,data.values())),dirty()-before)


def woodland():
    # Identify source and size of distant stands without changing any other biomes.
    from collections import Counter
    clouds=Counter()
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        o=c.get_owner()
        if not o or o.get_world()!=world or not c.static_mesh or not c.get_instance_count():continue
        model=c.static_mesh.get_name()
        b=c.static_mesh.get_bounding_box()
        if b.max.z<540:continue
        area=u.Box(min=u.Vector(-671000,623000,-4700),max=u.Vector(-555000,708000,21600))
        ids=c.get_instances_overlapping_box(area,True)
        if ids:clouds[model]+=len(ids)
    print('ROVE_SAMPLES',len(clouds),clouds.most_common(7))
    dump('rove_census',dict(clouds))
    yield from frames('',[bird('WoodlandA',[-626000,654000,500],[-629400,636000,47200],72),bird('WoodlandB',[-608000,662000,600],[-601400,643000,7900],69),
           bird('LeafBefore',[-983368,698341,210],[-982330,700123,40],69),bird('OakBefore',[-983250,698250,181],[-978750,705750,2873],76)])


def frond(name):
    import dress_borpassazh_level as base
    from w06_downs import expr
    texname='T_W06_'+name
    path=dest+'/'+texname
    if not eal.does_asset_exist(path):
        task=setprops(u.AssetImportTask(),filename=str(src/(texname+'.tga')),destination_path=dest,automated=True,replace_existing=False,save=False)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex=u.load_asset(path)
        assert tex
        setprops(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS,
                 address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP)
        assert eal.save_loaded_asset(tex,False)
    tex=u.load_asset(path)
    label='M_W06_'+name
    if eal.does_asset_exist(dest+'/'+label):return u.load_asset(dest+'/'+label)
    prev=base.MAT_DIR
    try:
        base.MAT_DIR=dest;m=base._new_material(label)
    finally:base.MAT_DIR=prev
    setprops(m,used_with_instanced_static_meshes=True,blend_mode=u.BlendMode.BLEND_MASKED,two_sided=True,opacity_mask_clip_value=.368)
    e=base._expr;prop=u.MaterialProperty;link=u.MaterialEditingLibrary.connect_material_property
    t=e(m,u.MaterialExpressionTextureSample,-1120,197,texture=tex,sampler_type=base._sampler(tex))
    vc=e(m,u.MaterialExpressionVertexColor,-1130,-427)
    rnd=e(m,u.MaterialExpressionPerInstanceRandom,-1130,-105)
    code="""
    float3 leaf = lerp(float3(0.61,0.84,1.10),float3(1.09,0.92,0.86),Rng);
    float3 light = V.rgb*leaf*(0.62+0.58*Tex.r)*lerp(0.73,1.21,frac(Rng*4.83));
    return lerp(float3(0.069,0.043,0.021), light, smoothstep(0.18,0.68,Tex.b));
    """
    basecolor=expr(m,code,u.CustomMaterialOutputType.CMOT_FLOAT3,'Wood, young leaf, autumn leaf',-726,-229,V=vc,Rng=rnd,Tex=t)
    assert link(basecolor,'',prop.MP_BASE_COLOR)
    assert link(t,'G',prop.MP_OPACITY_MASK)
    assert link(e(m,u.MaterialExpressionConstant,-320,390,r=.713),'',prop.MP_ROUGHNESS)
    assert link(e(m,u.MaterialExpressionConstant,-320,490,r=.168),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def canopy():
    import w06_thicket as trees,build_w05_forest as core
    before=dirty()
    leaf=[frond(n) for n in ('Quercus','Alder')]
    for j in range(52):yield
    wood=core.material(False)
    from w06_downs import expr
    record=load('rove_types')
    for name,m,atlas in importlib.reload(trees).models():
        if atlas!='West_Oak':continue
        assert name in record
        mesh=u.load_asset(dest+'/SM_W06_'+name)
        assert mesh and mesh.get_package().get_path_name()not in before
        # Update only W06's new deciduous meshes. PCG points and trunk origins are stable.
        dyn=u.new_object(u.DynamicMesh)
        for card in (False,True):
            pts,nrm,col,uvs,idx=m.parts[card]
            b=u.GeometryScriptSimpleMeshBuffers()
            b.vertices=[u.Vector(*p) for p in pts];b.normals=[u.Vector(*p) for p in nrm]
            b.vertex_colors=[u.LinearColor(*c,1) for c in col];b.uv0=[u.Vector2D(*p)for p in uvs]
            b.triangles=[u.IntVector(*q)for q in idx]
            dyn.append_buffers_to_mesh(b,int(card))
        mat=leaf[int(name.startswith('Carr')or name=='Coppice2')]
        opts=setprops(u.GeometryScriptCopyMeshToAssetOptions(),replace_materials=True,new_materials=[wood,mat],
                      new_material_slot_names=['Wood','Needles'],enable_recompute_normals=False,enable_recompute_tangents=True,emit_transaction=False)
        u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opts,u.GeometryScriptMeshWriteLOD())
        assert mesh.get_material(1)==mat
        assert eal.save_loaded_asset(mesh,False)
        b=mesh.get_bounding_box();record[name]=[xyz(b.min),xyz(b.max)]
        print('ROVE_SPRAY',name,mat.get_name(),dyn.get_triangle_count())
        yield
    dump('rove_types',record)
    savecrowns(before)
    print('ROVE_BREAK',dirty()-before)
    for i in range(40):yield
    yield from frames('',[bird('LeafAfter',[-983368,698341,210],[-982330,700123,40],69),bird('OakAfter',[-983250,698250,181],[-978750,705750,2873],76)])
    yield from photos('Carr')


def audit():
    from place_w05_detail import groups
    test=clear()
    report={}
    for layer in ('Bower','Sward','Tufts','Braids','Floor'):
        k='W06_PCG_Wild'+layer
        a=current({k})[k]
        count=sum(groups(a).values())
        expected=sum(map(len,load('rove_valid_'+layer).values()))
        if (src/'rove_edges.json').is_file():expected-=load('rove_edges').get(layer,0)
        assert count==expected
        checked=0;bad=[]
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            sm=c.static_mesh
            if not sm:continue
            box=sm.get_bounding_box()
            rr=max(abs(box.min.x),abs(box.max.x),abs(box.min.y),abs(box.max.y))
            tree=any(s in sm.get_name()for s in ('Oak','Saddle','Chalice','Pine','Clasp','Nurse','Carr','Scot'))
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True)
                if isinstance(t,tuple):t=t[1]
                pos0=t.translation
                r=abs(t.scale3d.x)*min(445.,rr*(.36 if tree else .93))
                if test(pos0.x,pos0.y,0,r):bad.append([sm.get_name(),pos0.x,pos0.y,r])
                checked+=1
                if checked%3284==0:yield
        report[layer]=dict(count=count,inspected=checked,conflicts=bad)
        print('ROVE_AUDIT',k,count,checked,len(bad))
    dump('rove_audit',report)
    for k in load('rove_old'):
        a=current({k})[k]
        assert not a.get_actor_enable_collision()
        assert all(not c.is_visible() for c in a.get_components_by_class(u.PrimitiveComponent))
    yield from auditbend()
    print('ROVE_SAVED',dirty())


def savecrowns(before):
    # Rebuilding a mesh invalidates bounds on the three local PCG owners.
    names=['Bower','Sward','Braids']
    owners=current({'W06_PCG_Wild'+k for k in names})
    saved=[]
    pending=dirty()-before
    for k in names:
        a=owners['W06_PCG_Wild'+k]
        package=load('rove_pcg_'+k+'_saved')['package']
        assert package==a.get_package().get_path_name()
        if package in pending:saved.append(a)
    commit(saved,before)
    print('ROVE_OWNERS',len(saved),dirty())


def floorcover():
    import w06_thicket as trees,build_w05_forest as core,w06_fen as scatterer
    before=dirty();t=importlib.reload(trees)
    leaf=frond('Alder')
    mats={False:core.material(False),True:leaf}
    for model,form in [
        ('Duff0',t.nest(7011,False)),('Duff1',t.nest(7045,True)),('Duff2',t.nest(7836,True)),
        ('Billow0',t.bilberry(7116,t.rgb(88,123,58))),('Billow1',t.bilberry(7317,t.rgb(109,91,46))),
        ('Billow2',t.bilberry(7206,t.rgb(65,93,42)))]:
        old=core.dest
        try:
            core.dest=dest
            form.publish(model,mats,'SM_W06_')
        finally:core.dest=old
        yield
    q=__import__('random').Random(239366)
    test=clear()
    spec={'Humus':(191,'Duff0 Duff0 Duff1 Duff2'),'Moss':(238,'Duff1 Duff1 Duff2 Felt'),
          'Berry':(303,'Billow0 Billow1 Billow2 Billow2'),'Veil':(203,'Bent1 Bent2 Brake Ling0')}
    table={k:[]for k in spec}
    count=0
    roots=load('rove_valid_Bower')
    roots.update(load('downs_safe_Canopy'))
    roots['Osier']=load('rove_valid_Braids')['Osier']
    for kind,trees0 in roots.items():
        wet=kind in ('Alder','Fungi','Spore','Osier')
        for index,(x,y,z,deg,scale,*_)in enumerate(trees0):
            if index%135==134:yield
            if q.random()<(.47 if kind=='Nursery' else .17):continue
            base=q.random()*tau
            thick=sin(x/3816+y/2671)+.57*sin(y/1117)+.62*cos(y/3943-x/2841)
            for i in range(2+int(thick>-.55)+int(thick>.51)+int(wet)):
                v=base+2.4*i+q.uniform(-.476,.471)
                radius=q.uniform(147,296) if i==0 else q.uniform(259,735)*min(1.05,max(.73,scale))
                a,b=x+radius*cos(v),y+radius*sin(v)
                k=('Moss' if wet else 'Humus')if not i else ('Berry' if i==1 or (i>2 and q.random()<.57)else 'Veil')
                size=q.uniform(.68,1.21)if k!='Berry' else q.uniform(.66,1.34)
                r=(338 if k=='Berry' else 265 if k in ('Moss','Humus') else 186)*size
                if test(a,b,0,r+43):continue
                h,n=shot(world,a,b,z+1416,z-733)
                if h is None or h< -4191 or abs(h-z)>radius*.35+24 or not(n.startswith('Landscape')or n=='W06_Ridges'):continue
                # Fit a tangent plane from three ground samples. Reject ledges and
                # props even when the centre falls on an unobstructed landscape.
                f=q.uniform(-pi,pi);d=.682*r;u0=cos(f)*d;v0=sin(f)*d
                hits=[shot(world,a+dx,b+dy,h+223,h-217)for dx,dy in [(u0,v0),(-v0,u0),(-.666*(u0-v0),-.666*(u0+v0))]]
                if any(H is None or N!=n or abs(H-h)>.322*d+1 for H,N in hits):continue
                rise,side,back=[H-h for H,N in hits]
                if abs(back+.666*(rise+side))>(11.3 if k in ('Berry','Veil')else 6.7):continue
                pitch=degrees(atan2(rise,d));roll=-degrees(atan2(side,hypot(d,rise)))
                sink=3.1 if k!='Berry' else 4.7
                table[k].append([round(a,2),round(b,2),round(h-sink*size,2),round(degrees(f),1),round(size,3),count,round(pitch,2),round(roll,2)])
                count+=1
        print('ROVE_FLOOR',kind,count)
    dump('rove_valid_Floor',table)
    yield from importlib.reload(scatterer).scatter('WildFloor','rove_pcg_Floor',table,spec,before,set())
    print('ROVE_NEST',count,dirty()-before)
    yield from portraits()

def portraits():
    shots=[bird('Thickets',[-983368,698341,210],[-982330,700123,40],69),bird('Grove',[-983250,698250,181],[-978750,705750,2873],76)]
    for name,x,y,dx,dy,h,t in [
           ('WildOak',-983250,698250,23,34,10,3),
           ('WetWood',-669750,745750,-65,53,24,4),('GroveFord',-980000,682000,232,133,98,5),
           ('Woodway',-1325260,638420,-133,154,85,0),('Spire',-897750,812250,36,64,15,4),
           ('AlderBend',-1324747,638750,-55,19,7,1),('Wold',-699250,728250,-84,47,24,5)]:
        z,n=shot(world,x,y,30000,-4900);eh,_=shot(world,x+100*dx,y+100*dy,30000,-4900)
        if z is None or eh is None:continue
        shots.append(bird(name,[x,y,z+100*t],[x+100*dx,y+100*dy,eh+h*100],76))
    yield from frames('',shots)
    yield from photos('FinalWood')
    print('ROVE_LANDSCAPES',dirty())


def borders():
    # Test the final jittered coordinates, not only the parent grid cell.
    from place_w05_detail import groups
    root=src.parent/'WestSurface'
    size=json.loads((root/'lines.json').read_text())['cm']
    mask=(root/'zone.bin').read_bytes()
    assert len(mask)==1925*2156
    def outside(x,y):
        return mask[(round(y/size)+1442)*2156+1463+round(x/size)]!=2
    before=dirty();report={}
    for layer in ('Bower','Sward','Tufts','Braids','Floor'):
        raw=load('rove_valid_'+layer)
        n=sum(map(len,raw.values()))
        count=sum(outside(x,y) for row in raw.values()for x,y,*_ in row)
        key='W06_PCG_Wild'+layer
        if count:
            yield from prune(key,'Verge'+layer,lambda t:outside(t.translation.x,t.translation.y),before)
        a=current({key})[key]
        assert sum(groups(a).values())==n-count
        report[layer]=count
        print('ROVE_BOUNDARY',layer,n,count)
        yield
    dump('rove_edges',report)
    yield from audit()


def roadside(w,path,index):
    from collections import Counter
    p=path[index];blocks=[];near=Counter()
    b=u.Box(min=u.Vector(p[0]-3310,p[1]-3310,p[2]-710),max=u.Vector(p[0]+3310,p[1]+3310,p[2]+1630))
    line=path[max(0,index-32):index+32]
    def distance(x,y):
        best=1.e12
        for a,z in zip(line,line[1:]):
            dx,dy=z[0]-a[0],z[1]-a[1]
            t=max(0.,min(1.,((x-a[0])*dx+(y-a[1])*dy)/max(1.,dx*dx+dy*dy)))
            best=min(best,hypot(x-a[0]-t*dx,y-a[1]-t*dy))
        return best
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        o=c.get_owner()
        if not o or o.get_world()!=w or not c.static_mesh or not c.get_instance_count():continue
        model=c.static_mesh.get_name()
        ids=c.get_instances_overlapping_box(b,True)
        if not ids:continue
        for j in ids:
            t=c.get_instance_transform(j,True)
            if isinstance(t,tuple):t=t[1]
            v=t.translation
            if abs(v.z-p[2])>360 or hypot(v.x-p[0],v.y-p[1])>3040:continue
            near[model]+=1
            if distance(v.x,v.y)<180:blocks.append([model,o.get_actor_label(),xyz(v)])
    print('ROVE_RIGHT_OF_WAY',index,sum(near.values()),len(blocks))
    return dict(sample=index,nearby=dict(near),overlaps=blocks)


def inspect_mats():
    before=dirty();mel=u.MaterialEditingLibrary
    for name in ('BrokenHeath','Quercus','Alder'):
        mat=u.load_asset(dest+'/M_W06_'+name)
        assert mat and mat.get_package().get_path_name() not in before
        domain=mat.get_editor_property('material_domain')
        mode=mat.get_editor_property('blend_mode')
        print('ROVE_SURFACE',name,domain,mode)
        if name=='BrokenHeath':
            assert domain==u.MaterialDomain.MD_DEFERRED_DECAL
            assert mode==u.BlendMode.BLEND_TRANSLUCENT
            mel.recompile_material(mat)
            if mat.get_package().get_path_name() in dirty():assert eal.save_loaded_asset(mat,False)
        if hasattr(mel,'get_statistics'):
            stats=mel.get_statistics(mat)
            print('ROVE_STATS',name,str(stats)[:390])
        yield
    print('ROVE_MATERIALS',dirty()-before)


def openbend():
    import w06_fen as kit
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    p,r=load('rove_view')
    cam=bird('TurnLoaded',[-1323577,639700,-4045],[-1340400,654670,23210],66)
    moved=False
    if dist(xyz(loc),p)<3.0 and abs(rot.pitch-r[0])<.2 and abs(rot.yaw-r[1])<.2:
        ws.set_level_viewport_camera_info(*kit.look(*cam[1:4]))
        moved=True
        for i in range(49):yield
    print('ROVE_AT_BEND',moved,xyz(ws.get_level_viewport_camera_info()[0]))
    q=load('rove_return')['path']
    eye=q[52][:3];eye[2]+=174
    end=q[23][:3];end[2]+=120
    yield from frames('',[cam,bird('SaltView',end,eye,80),
        bird('SaltMeadow',[-1325260,638420,-3990],[-1335788,652950,4870],74)])
    print('ROVE_READY',dirty())


def grit():
    # Keep wetland specular response off the compacted road. The borrowed
    # river mud is shared with the stilt villages; only override this actor.
    import dress_borpassazh_level as base
    before=dirty()
    a=current({'W06_SaltReturn'})['W06_SaltReturn']
    assert a.get_package().get_path_name()not in before
    c=a.static_mesh_component
    print('ROVE_ROAD_MATS',[(i,m.get_name())for i,m in enumerate(c.get_materials())])
    target=dest+'/M_W06_SaltLoam'
    indices=[i for i,m in enumerate(c.get_materials())if m.get_name()in ('M_W06_FenLoam','M_W06_SaltLoam')]
    assert indices
    if not eal.does_asset_exist(target):
        mat=eal.duplicate_asset(dest+'/M_W06_FenLoam',target)
        for prop,value,y in [(u.MaterialProperty.MP_SPECULAR,.061,693),(u.MaterialProperty.MP_ROUGHNESS,.896,792)]:
            p=base._expr(mat,u.MaterialExpressionConstant,-173,y,r=value)
            assert u.MaterialEditingLibrary.connect_material_property(p,'',prop)
        u.MaterialEditingLibrary.recompile_material(mat)
        assert eal.save_loaded_asset(mat,False)
    mat=u.load_asset(target)
    assert mat
    ruts=dest+'/M_W06_SaltTracks'
    if not eal.does_asset_exist(ruts):
        track=eal.duplicate_asset(target,ruts)
        prop=u.MaterialProperty.MP_BASE_COLOR
        albedo=u.MaterialEditingLibrary.get_material_property_input_node(track,prop)
        assert albedo
        dark=base._op(track,u.MaterialExpressionMultiply,-208,-168,albedo,None,const_b=.682)
        assert u.MaterialEditingLibrary.connect_material_property(dark,'',prop)
        u.MaterialEditingLibrary.recompile_material(track)
        assert eal.save_loaded_asset(track,False)
    track=u.load_asset(ruts)
    assert track
    a.modify();c.modify()
    for i,m in enumerate(c.get_materials()):
        if m.get_name()=='M_W06_PortDampStone':c.set_material(i,track)
    for i in indices:c.set_material(i,mat)
    commit([a],before)
    yield from auditbend()
    for j in range(26):yield
    q=load('rove_return')['path']
    eye=q[52][:3];eye[2]+=174
    end=q[23][:3];end[2]+=120
    yield from frames('',[bird('SaltGrit',end,eye,80),
        bird('SaltMeadowDry',[-1325260,638420,-3990],[-1335788,652950,4870],74),
        bird('TurnDry',[-1323577,639700,-4045],[-1340400,654670,23210],66)])
    print('ROVE_READY',dirty())

