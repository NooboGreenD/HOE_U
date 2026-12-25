"""Only the footprint inside the Polukruzhye wall, West map."""
from w06_watch import *
C=(-496877,995104)
def survey(label='soil_live',w=world):
    data={};land={}
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        if not c.static_mesh or not c.get_owner() or c.get_owner().get_world()!=w or c.get_instance_count()<1:continue
        if w!=world and not any(s in c.static_mesh.get_name() for s in ('Shrub','Sapling','Briar','Pine','Ling','Spruce','Oak_')):continue
        mid,e,r=u.SystemLibrary.get_component_bounds(c)
        if abs(mid.x-C[0])>e.x+37600 or abs(mid.y-C[1]+16300)>e.y+25000:continue
        ids=c.get_instances_overlapping_box(u.Box(min=u.Vector(C[0]-36400,C[1]-39700,-5500),max=u.Vector(C[0]+36400,C[1]+8800,1100)),True)
        if not ids:continue
        key=c.get_owner().get_actor_label()+'__'+c.static_mesh.get_name()
        rows=data.setdefault(key,[])
        for i in ids[:12000]:
            v=c.get_instance_transform(i,True)
            if isinstance(v,tuple):v=v[1]
            rows.append([*xyz(v.translation),*xyz(v.scale3d)])
    for a in actors.get_all_level_actors() if w==world else []:
        if isinstance(a,u.LandscapeProxy):
            p,e=a.get_actor_bounds(False)
            if abs(p.x-C[0])>e.x+36500 or abs(p.y-C[1]+16000)>e.y+25000:continue
            m=a.get_editor_property('landscape_material')
            land[a.get_actor_label()]=[xyz(p),xyz(e),m.get_path_name() if m else None]
    dump(label,data)
    if land:dump('soil_land',land)
    print('WATCH_SOIL',len(data),sum(map(len,data.values())),len(land))
def chairs():
    before=dirty();boot()
    rows=[]
    for group,count in [('Tankard',6),('RoseHouse',8)]:
        keys={'W06_'+group+'Chair'+str(i)+'_'+s for i in range(count) for s in 'AB'}
        cur=current(keys)
        assert not keys-cur.keys()
        origin=pos(cur[sorted(keys)[0]])
        allchairs=Mesh(552)
        for i,k in enumerate(sorted(keys)):
            a=cur[k]
            m=Mesh(i+14)
            seat(m,0,0,0)
            shoe(m,'Wine' if group=='RoseHouse' else 'Verdigris',(2,0,53),(41,47,5),8)
            for s in (-1,1):
                m.tube('copper',(-22,21*s,106),(-22,21*s,112),5,4,8)
                beam(m,'SaltOak',(-20,21*s,19),(21,21*s,19),5)
            if group=='RoseHouse':
                m.box('Wine',(-22,0,91),(7,40,28))
                ring(m,'gold',(-27,0,91),9,1.3,12,'x')
            x,y,z=[v-o for v,o in zip(pos(a),origin)]
            merge(allchairs,m,(x,y,z-4),a.get_actor_rotation().yaw)
        name=group+'Seatwork'
        forge(name,allchairs)
        rows.append((name,name,origin,0,True))
        yield
    yield from make(rows,before,'chairs')
class Flora(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<8:return
            i,j=divmod(self.frame-8,43)
            route=[(-290,-87),(-213,-226),(-64,-305),(106,-286),(251,-192),(295,-38)]
            if j==0:
                x,y=route[i]
                hero=u.GameplayStatics.get_player_pawn(w,0)
                hero.set_actor_location(u.Vector(C[0]+x*100,C[1]+y*100,height('harbour',x,y)+230),False,True)
            if j==42:survey('soil_play'+str(i),w)
            if i<len(route)-1 or j<42:return
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
def run(cmd):
    if cmd=='sprigs':yield from sprigs()
    if cmd=='shade':
        before=dirty()
        names={'W06_RootBasins'}
        cur=current(names)
        check(cur,names,before)
        batch=[]
        for k in sorted(names):
            a=cur[k]
            c=a.static_mesh_component
            assert c.static_mesh.get_name()=='SM_'+k
            a.modify();c.modify()
            c.set_cast_shadow(False)
            c.set_editor_property('affect_distance_field_lighting',False)
            batch.append(a)
        commit(batch,before)
        print('WATCH_NOSHADOW',len(batch),dirty()-before)
    if cmd=='apply':yield from earth()
    if cmd=='pcg':yield from replant()
    if cmd=='flora':
        t=Flora()
        while not t.done:yield
    if cmd=='sweep':
        ws=test_et20.ws
        view=ws.get_level_viewport_camera_info()
        try:
            for i,(x,y) in enumerate([(-288,-68),(-292,-218),(-164,-290),(0,-307),(158,-302),(277,-211),(302,-75)]):
                ws.set_level_viewport_camera_info(u.Vector(C[0]+x*100,C[1]+y*100,-2675),u.Rotator(pitch=-38,yaw=90))
                for j in range(32):yield
                survey('soil_at'+str(i))
        finally:ws.set_level_viewport_camera_info(*view)
    if cmd=='scan':survey()
    if cmd=='seats':yield from chairs()
    yield

def mud():
    import dress_borpassazh_level as base
    name='M_W06_BasinClay'
    path=dest+'/'+name
    if u.EditorAssetLibrary.does_asset_exist(path):return u.load_asset(path)
    old=base.MAT_DIR
    try:
        base.MAT_DIR=dest
        m=base._new_material(name)
    finally:base.MAT_DIR=old
    e=base._expr
    wp=e(m,u.MaterialExpressionWorldPosition,-1550,-270)
    uv=e(m,u.MaterialExpressionComponentMask,-1350,80,r=True,g=True,b=False,a=False)
    base._link(wp,uv,'')
    tex=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
    def layer(y,scale):
        xy=base._op(m,u.MaterialExpressionDivide,-1130,y,uv,None,const_b=scale)
        t=e(m,u.MaterialExpressionTextureSample,-926,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(xy,t,'UVs')
        return t
    fine,coarse,weather=[layer(y,scale)for y,scale in [(0,91.),(316,472.),(618,2177.)]]
    def expr(y,tail,prop):
        code='float grit=saturate(.38*Fine.r+.42*Soil.g+.20*Macro.r); float wet=smoothstep(.35,.68,Macro.b*.52+Soil.r*.48); '+tail
        node=e(m,u.MaterialExpressionCustom,-518,y,code=code,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description='W06 dock clay')
        pins=[]
        for key in ['Fine','Soil','Macro']:
            p=u.CustomInput();p.set_editor_property('input_name',key);pins.append(p)
        node.set_editor_property('inputs',pins)
        for t,k in zip([fine,coarse,weather],['Fine','Soil','Macro']):base._link(t,node,k)
        assert u.MaterialEditingLibrary.connect_material_property(node,'',prop)
    expr(-135,'return lerp(float3(.038,.023,.014),float3(.142,.094,.056),smoothstep(.24,.76,grit))*(1.-wet*.41);',u.MaterialProperty.MP_BASE_COLOR)
    expr(120,'return normalize(float3((Fine.gb-.5)*.24+(Soil.gr-.5)*.13,1.));',u.MaterialProperty.MP_NORMAL)
    expr(451,'return float3(1.,1.,1.)*(.92-wet*.38);',u.MaterialProperty.MP_ROUGHNESS)
    u.MaterialEditingLibrary.recompile_material(m)
    assert u.EditorAssetLibrary.save_loaded_asset(m,False)
    return m

def earth():
    boot();before=dirty()
    art.pal['Silt']=mud()
    yield
    rows=[]
    def facet(m,t):
        x,y,h=t[0]
        m.face('Silt',t,(x,y,h-60))
    plots={}
    for tri in load('soil_town'):
        x,y,_=tri[0]
        k='QuayEarth%d_%d'%(int((x+50000)//16800),int((y+50000)//16800))
        if k not in plots:plots[k]=Mesh(706)
        facet(plots[k],tri)
    for k,m in plots.items():
        forge(k,m);rows.append((k,k,[*C,0],0,False))
        yield
    m=Mesh(1643)
    for tri in load('soil_beds'):facet(m,tri)
    for loop in load('soil_rings'):
        for (x,y,z),(X,Y,Z) in zip(loop,loop[1:]+loop[:1]):
            size=hypot(X-x,Y-y,Z-z)
            if size<1:continue
            yaw=degrees(atan2(Y-y,X-x))
            pitch=degrees(atan2(Z-z,hypot(X-x,Y-y)))
            def course(material,h,w,d,l):
                m.box(material,((x+X)*.5,(y+Y)*.5,(z+Z)*.5+h),(size+l,w,d),yaw,pitch)
            course('PortDampStone',-6,23,48,5)
            course(m.rng.choice(['PortCobble','PortCobble','Marl','PortDun']),19,27,12,-.44)
    forge('RootBasins',m)
    rows.append(('RootBasins','RootBasins', [*C,0],0,True))
    yield from make(rows,before,'earth')
    print('WATCH_CLAY',len(plots),len(load('soil_rings')),dirty()-before)


def replant():
    import build_w06_relief
    from place_violet_detail import banks
    before=dirty()
    key='W06_PCG_Cliffs'
    cur=current({key,'Nature_West'})
    check(cur,{key,'Nature_West'},before)
    build_w06_relief.plants('PCG_W06_KeepGardens','soil_mask')
    yield from banks(cur,before,key,'soil_mask','PCG_W06_KeepGardens',2,'soilplants_saved')
    print('WATCH_PCG_COURT',dirty()-before)
    a=cur['Nature_West']
    c=a.get_editor_property('pcg_component')
    orig=c.get_graph()
    if orig.get_name()=='PCG_W06_RootBeds':return
    assert orig.get_name()=='PCG_W06_Courts'
    folder=dest+'/Pass/'
    eal=u.EditorAssetLibrary
    def oak(g):
        candidates=[node.get_settings() for node in g.get_editor_property('nodes') if isinstance(node.get_settings(),u.HoePlantingSettings) and str(node.get_editor_property('node_title'))=='OakEdge']
        assert len(candidates)==1,len(candidates)
        return candidates[0]
    source=oak(orig).get_editor_property('map')
    print('WATCH_OAK',source.get_path_name())
    assert source.get_name()=='BM_WestRanges'
    path=folder+'BM_W06_RootBeds'
    if not eal.does_asset_exist(path):
        bm=eal.duplicate_asset(folder+'BM_WestRanges',path)
        for x,y in load('soil_blocked'):
            assert bm.clear_around(u.Vector2D(x,y),740.)
        assert eal.save_loaded_asset(bm,False)
        yield
    graph=folder+'PCG_W06_RootBeds'
    if not eal.does_asset_exist(graph):
        g=eal.duplicate_asset(folder+'PCG_W06_Courts',graph)
        oak(g).set_editor_property('map',u.load_asset(path))
        g.force_notification_for_editor()
        assert eal.save_loaded_asset(g,False)
        yield
    g=u.load_asset(graph)
    assert oak(g).get_editor_property('map')==u.load_asset(path)
    assert oak(orig).get_editor_property('map')==source
    a.modify();c.modify();c.set_graph(g)
    for _ in range(12):yield
    commit([a],before)
    print('WATCH_ROOTS',dirty()-before)


def sprigs():
    import random
    from build_w06_relief import setprops,mesh_entry
    from place_violet_detail import banks
    before=dirty()
    name='PCG_W06_WalledHeather'
    key='W06_PCG_RootHeather'
    q=random.Random(16343)
    pts=[];locs=[]
    for x,y,r,kind in load('soil_roots'):
        n=8 if kind=='Conifers' else 5 if kind=='runtime' else 3
        phase=q.uniform(0,6.28)
        for i in range(n):
            angle=phase+i*2*pi/n
            d=q.uniform(.21,.49)*r
            X=x+d*cos(angle);Y=y+d*sin(angle)
            h=height('harbour',X,Y)+6
            if abs(h-height('harbour',x,y))>27:continue
            t=q.uniform(.31,.50)
            p=u.PCGPoint()
            L=[C[0]+X*100,C[1]+Y*100,h]
            p.transform=u.Transform(location=u.Vector(*L),rotation=u.Rotator(yaw=q.uniform(-179,179)),scale=u.Vector(t,t,t))
            p.seed=2093+len(pts)*6431;p.density=1.
            locs.append(L);pts.append(p)
    dump('soil_sprigs',{'Roots':dict(count=len(pts),lo=list(map(min,zip(*locs))),hi=list(map(max,zip(*locs))))})
    lib=u.EditorAssetLibrary
    if not lib.does_asset_exist(dest+'/'+name):
        g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
        setprops(g,use_hierarchical_generation=False)
        a,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        b,c=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        entries=[mesh_entry(dest+'/SM_W06_Ling'+str(j),w,290,False)for j,w in enumerate([3,5])]
        setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(c,seed=8607)
        b.set_node_position(600,0)
        assert g.add_edge(a,'Out',b,'In')
        g.force_notification_for_editor();assert lib.save_loaded_asset(g,False)
        yield
    yield from banks(current({key}),before,key,'soil_sprigs',name,2,'soil_sprigs_saved')
    print('WATCH_SPRIGS',len(pts),dirty()-before)


