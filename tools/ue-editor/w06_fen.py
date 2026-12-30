"""W06 lowlands only. Two western stilt settlements and their river margins."""
from w06_watch import boot,forge,make,lights,pt,turn,move,swap,commit,dirty,current,check,xyz,pos,load,dump,Trial,test_et20,world,actors,editor
from violet_core import *
from place_violet import spawn
import random,traceback
villages={'marsh':-3410.,'eastbank':-4090.}
def run(cmd):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if cmd.startswith('cape'):
        import importlib,w06_cape
        yield from importlib.reload(w06_cape).run(cmd[4:])
    if cmd.startswith('wild'):
        import importlib,w06_wild
        yield from importlib.reload(w06_wild).run(cmd[4:])
    if cmd=='survey':
        scan()
        yield from frames('Before')
    if cmd=='photo':yield from frames('')
    if cmd=='focus':
        p,r=look('marsh',(15,51,13),(-36,-6,3))
        test_et20.ws.set_level_viewport_camera_info(p,r)
    if cmd=='homes':
        yield from build()
        yield
        probe(world,'edit')
        test_et20.ws.set_level_viewport_camera_info(*look('marsh',(15,51,13),(-36,-6,3)))
        yield from frames('')
    if cmd=='forest':yield from forest()
    if cmd=='coast':yield from coast()
    if cmd=='check':probe(world,'edit')
    if cmd in ('play','playmarsh','playeastbank'):
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            import importlib,w06_wild
            for site in ([cmd[4:]] if cmd[4:] else villages):
                t=importlib.reload(w06_wild).Visit(site)
                while not t.done:yield
                for _ in range(10):yield
        finally:test_et20.ws.set_level_viewport_camera_info(*view)
    yield
def scan():
    data={}
    cur=current(set(load('fen')))
    for k in villages:
        a,b,*_=sites[k]
        data[k]={}
        for name,obj in cur.items():
            p=pos(obj);x=(p[0]-a)/100;y=(p[1]-b)/100
            if abs(x)>295 or abs(y)>300:continue
            c=obj.get_component_by_class(u.StaticMeshComponent)
            data[k][name]=[round(x,2),round(y,2),round(p[2],2),round(obj.get_actor_rotation().yaw,2),c.static_mesh.get_name()if c and c.static_mesh else obj.get_class().get_name()]
        print('FEN_LIVE',k,len(data[k]),dirty())
    dump('fen_survey',data)
def look(k,eye,target):
    x,y,z=eye;X,Y,Z=target
    return u.Vector(*xy(k,x,y),villages[k]+100*z),u.Rotator(pitch=math.degrees(math.atan2(Z-z,math.hypot(X-x,Y-y))),yaw=math.degrees(math.atan2(Y-y,X-x)))
def frames(prefix,shots=None):
    plans=[('Stilts','marsh',(15,51,13),(-36,-6,3),78),('Channel','marsh',(8,82,10),(-1,-33,2),87),('Stillwater','eastbank',(9,45,11),(-56,6,2),80),('Huts','eastbank',(-28,7,3),(-58,13,3),84),('Flats','marsh',(61,125,72),(-22,-45,3),81),('Reach','eastbank',(-15,135,49),(-25,-22,2),80)]
    if shots:plans=shots
    before=dirty()
    rt=u.RenderingLibrary.create_render_target2d(world,1617,793,u.TextureRenderTargetFormat.RTF_RGBA8)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,look(*plans[0][1:4])[0],transient=True)
    try:
        cap=cam.capture_component2d
        for key,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True).items():cap.set_editor_property(key,v)
        pp=cap.get_editor_property('post_process_settings')
        pp.set_editor_property('override_auto_exposure_bias',True)
        pp.set_editor_property('auto_exposure_bias',1.64)
        cap.set_editor_property('post_process_settings',pp)
        cap.set_editor_property('post_process_blend_weight',1.)
        for name,k,p,q,fov in plans:
            cap.set_editor_property('fov_angle',fov)
            cam.set_actor_location_and_rotation(*look(k,p,q),False,True)
            for _ in range(13):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(src),'W06'+prefix+name+'.png')
            print('FEN_CAPTURE',name)
    finally:
        actors.destroy_actor(cam)
        print('FEN_CAP_END',dirty()-before)


from build_violet_biome import shell,organ,Model,wood,mesh_entry,setprops,rgb,scaled,add,times,diff
from place_violet_detail import banks
from math import *
# Broad, undercut bracket caps on a twisted, buttressed bole. Distinct from the isolated old crowns.
def tiers(seed,H,N):
    m=Model(seed);q=m.r
    bark=rgb(64,54,43);black=rgb(41,36,32)
    moss=rgb(*q.choice([(87,91,43),(105,103,54),(114,87,48),(78,80,46)]))
    edge=rgb(168,133,81)
    def base(t):return H*.058*sin(t*5+seed)*t,H*.107*t*t,H*t
    def at(a,t,d):return add(base(t),(H*d*cos(a),H*d*sin(a),0))
    def rad(t):return .049+.048*(1-t)+.099*max(0,1-t*3.1)**2
    rings=[]
    for j in range(10):
        t=-.1+.112*j
        ringpts=[]
        for i in range(20):
            a=i*pi/10
            ringpts.append(at(a+t*.59,t,rad(t)*(1+.12*sin(5*a+seed)+.09*sin(9*a))))
        rings.append(ringpts)
        if j:
            for i in range(20):
                m.face([rings[-2][i-1],rings[-2][i],ringpts[i],ringpts[i-1]],scaled(bark,.85+.3*cos(i*2.9)+q.random()*.24),base(t))
    for j in range(11):
        a=j*2.399
        ps=[at(a+.56*t+q.uniform(-.08,.08),t,r) for t,r in [(-.076,q.uniform(.32,.44)),(.032,.26),(.12,.137),(.29,.089),(.48,.073),(.74,.055)]]
        organ(m,ps,[H*r for r in [.016,.048,.052,.045,.032,.014]],scaled(bark,q.uniform(.67,1.3)),6)
        for i in range(2 if H>1200 else 1):
            t=a+.03*i
            line=[add(p,(r*H*cos(t),r*H*sin(t),0))for p,r in zip(ps,[.012,.041,.046,.039,.028,.012])]
            organ(m,line,[H*r for r in [.003,.009,.012,.009,.006,.003]],moss if i else black,4)
        if j%4==0:
            vein=[add(p,(H*.004*cos(a),H*.004*sin(a),0))for p in line[1:5]]
            organ(m,vein,[.6,H*.0015,H*.0011,.36],rgb(82,176,154),3,True)
    for i in range(N+1):
        a=i*2.399+seed
        f=i/N
        h=.46+.427*f+q.uniform(-.04,.04)
        r=H*q.uniform(.19,.275)*(1-.24*f)
        d=q.uniform(.22,.37)*(1-.39*f)
        if i==N:h=.922;r=.298*H;d=0
        center=at(a,h,d)
        line=[at(a,h-.213,.013),at(a-.1,h-.071,d*.38),at(a,h-.023,d*.69),center]
        organ(m,line,[r*.23,r*.22,r*.21,r*.125],bark,7)
        top=scaled(moss,q.uniform(.67,1.31))
        profile=[(.04,-.211,black),(.35,-.056,bark),(.73,.006,scaled(edge,.61)),(.982,.091,edge),(1,.123,edge),(.91,.147,top),(.59,.16,scaled(top,.78)),(.13,.129,top)]
        shell(m,center,r,a,profile,24 if H>1500 else 16,.86,q.uniform(.08,.27) if i<N else .02,a,21 if H>1500 else 9)
        for j in range(7 if H>1500 else 3):
            t=a+q.uniform(-1.39,1.39)
            P=add(center,(r*.68*cos(t),r*.68*sin(t),r*.026))
            length=r*q.uniform(.12,.58)
            Q=add(P,(9,-3,-length*.58));R=add(P,(5,6,-length))
            organ(m,[P,Q,R],[.013*r,.009*r,.75],scaled(moss,.45),4)
    return m

def cushion(seed):
    m=Model(seed);q=m.r
    for j in range(8):
        x,y=q.gauss(0,59),q.gauss(0,52)
        r=q.uniform(31,83)
        c=q.choice([rgb(74,76,41),rgb(83,83,38),rgb(54,58,33),rgb(106,84,42)])
        shell(m,(x,y,4),r,j,[(.62,-.51,rgb(47,39,29)),(1,-.12,scaled(c,.58)),(.83,.23,c),(.35,.34,scaled(c,1.25)),(.13,.35,c)],9,.81,.11,j)
    return m
def fern(seed):
    m=Model(seed);q=m.r
    for j in range(4):
        x=q.gauss(0,43);y=q.gauss(0,37)
        c=q.choice([rgb(129,94,46),rgb(103,106,52),rgb(110,75,38)])
        for i in range(9):
            a=i*2.399+j;r=q.uniform(32,83)
            def p(t,w):
                return x+cos(a)*r*t-sin(a)*w,y+sin(a)*r*t+cos(a)*w,-7+r*(1.72*t-1.22*t*t)
            for s in (-1,1):
                for h in range(4):
                    f=h/4;g=f+.25
                    u=[p(f,0),p(f+.083,s*(3+7*sin(f*pi))),p(g,s*2),p(g,0)]
                    for v in [u,u[::-1]]:m.face(v,scaled(c,q.uniform(.72,1.34)))
    return m

def harvest():
    mats={False:u.load_asset('/Game/HOE/World/West/Ashwood/M_W05_Timber'),True:u.load_asset('/Game/HOE/Art/Kit/Materials/MI_Kit_VeinGlow')}
    assert all(mats.values())
    for name,args in [('Nurse',(354,3120,10)),('Chalice',(447,2376,8)),('Clasp',(323,1380,6)),('Saddle',(342,912,5)),('Knee',(142,493,4)),('Felt',(486,)),('Brake',(451,))]:
        if u.EditorAssetLibrary.does_asset_exist(dest+'/SM_W06_'+name):continue
        model=cushion(*args) if name=='Felt' else fern(*args) if name=='Brake' else tiers(*args)
        old=wood.dest
        try:
            wood.dest=dest
            model.publish(name,mats,'SM_W06_')
        finally:wood.dest=old
        print('FEN_MESH',name)
        yield

def forest():
    before=dirty()
    yield from harvest()
    data=load('fen_seeds')
    spec={'Thrones':(1680,'Nurse Chalice Nurse'),'Shelves':(960,'Clasp Saddle FanHigh Clasp'),'Fans':(535,'Knee Knee FanLow'),
          'Tuft':(245,'@Sedge @Cattails @Sedge Ling1'),'Fronds':(239,'Brake Brake Ling0'),'Moss':(315,'Felt Felt Felt Slate0'),
          'Rock':(369,'Slate1 Slate0 @Gravel'),'Rot':(194,'Buttons Buttons Ling1'),'Snag':(470,'BogPine0 BogPine1')}
    yield from scatter('AmberVales','fen_vales',data,spec,before,set(list(spec)[:3]))

def scatter(label,filename,data,spec,before,shadows,existing_label=None,bark=None):
    name='PCG_W06_'+label;key='W06_PCG_'+(existing_label or label)
    manifest={}
    lib=u.EditorAssetLibrary
    new=not lib.does_asset_exist(dest+'/'+name)
    if new:
        g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
        setprops(g,use_hierarchical_generation=False)
    for i,(k,(end,types)) in enumerate(spec.items()):
        locs=[row[:3]for row in data[k]]
        manifest[k]=dict(count=len(locs),lo=list(map(min,zip(*locs))),hi=list(map(max,zip(*locs))))
        if not new:continue
        pts=[]
        for j,(x,y,z,az,t,*original) in enumerate(data[k]):
            # Filtering a road reserve must not reroll the unaffected instances.
            if original:j=original[0]
            p=u.PCGPoint()
            # A surveyed tangent plane is optional for wide W06 ground-cover patches.
            rot=u.Rotator(yaw=az,pitch=original[1],roll=original[2]) if label in ('WildFloor','WildExposure','FarmRows') and len(original)==3 else u.Rotator(yaw=az)
            p.transform=u.Transform(location=u.Vector(x,y,z),rotation=rot,scale=u.Vector(t,t,t))
            p.density=1.;p.seed=76341+i*47+j*32891
            pts.append(p)
        a,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        b,c=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        assets=types.split()
        entries=[]
        for s in sorted(set(assets)):
            path='/Game/HOE/World/West/Ashwood/SM_W05_'+s[1:] if s.startswith('@') else dest+'/SM_W06_'+s
            if s.startswith('#'):path='/Game/HOE/World/West/Ashwood/SM_West_Range_'+s[1:]
            entry=mesh_entry(path,assets.count(s),end,k in shadows)
            if bark:
                desc=entry.get_editor_property('descriptor')
                assert desc.get_editor_property('static_mesh').get_material(0).get_name()=='M_W05_Timber'
                setprops(desc,override_materials=[bark])
                setprops(entry,descriptor=desc)
            entries.append(entry)
        setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(c,seed=7017+i)
        for j,node in enumerate([a,b]):
            node.set_node_position(171+440*j,i*251)
            setprops(node,node_title=k+[' origins',' canopy'][j])
        assert g.add_edge(a,'Out',b,'In')
        print('FEN_POINTS',k,len(pts))
        yield
    if new:
        g.force_notification_for_editor();assert lib.save_loaded_asset(g,False)
    dump(filename,manifest)
    yield from banks(current({key}),before,key,filename,name,2,filename+'_saved')
    print('FEN_VALLEY_DONE',label,dirty()-before)


def mire():
    import dress_borpassazh_level as base
    name='M_W06_FenLoam'
    if eal.does_asset_exist(dest+'/'+name):return u.load_asset(dest+'/'+name)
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
    fine,coarse,weather=[layer(y,scale)for y,scale in [(0,91.),(316,562.),(618,2890.)]]
    def expr(y,tail,prop):
        code='float grain=saturate(.38*Fine.r+.42*Soil.g+.2*Broad.r); float moss=smoothstep(.35,.68,Broad.b*.57+Soil.r*.43); '+tail
        node=e(m,u.MaterialExpressionCustom,-518,y,code=code,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description='Bog and moss')
        pins=[]
        for key in ['Fine','Soil','Broad']:
            p=u.CustomInput();p.set_editor_property('input_name',key);pins.append(p)
        node.set_editor_property('inputs',pins)
        for t,k in zip([fine,coarse,weather],['Fine','Soil','Broad']):base._link(t,node,k)
        assert u.MaterialEditingLibrary.connect_material_property(node,'',prop)
    expr(-135,'return lerp(float3(.060,.037,.023),float3(.073,.080,.027),moss)*(.35+1.32*smoothstep(.28,.65,grain));',u.MaterialProperty.MP_BASE_COLOR)
    expr(120,'return normalize(float3((Fine.gb-.5)*.44+(Soil.gr-.5)*.31,1.));',u.MaterialProperty.MP_NORMAL)
    expr(451,'return float3(1.,1.,1.)*(.44+moss*.39);',u.MaterialProperty.MP_ROUGHNESS)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m
def coast():
    boot();before=dirty()
    art.pal['Mire']=mire()
    yield
    rows=[]
    for k,tris in load('fen_ground').items():
        m=Mesh(5791)
        for tri in tris:
            a,b,c=tri[0]
            m.face('Mire',tri,(a,b,c-49))
        key=k+'Turf'
        forge(key,m);rows.append((key,key,[*xy(k,0,0),0],0,False))
        yield
    yield from make(rows,before,'fenturf')
    names={'W06_'+k+'Turf' for k in villages}
    cur=current(names)
    batch=[]
    for key in names:
        a=cur[key];c=a.static_mesh_component
        a.modify();c.modify();c.set_cast_shadow(False);c.set_editor_property('affect_distance_field_lighting',False)
        c.set_editor_property('ld_max_draw_distance',175000.)
        batch.append(a)
    commit(batch,before)
    yield from mist(before)
    print('FEN_MIRE',dirty()-before)
def mist(before):
    specs={}
    for k in villages:
        for i,(x,y,r,dz)in enumerate([(-38,-81,68,335),(69,-42,51,329),(-83,30,61,296),(54,88,68,431),(-52,131,57,351),(-126,-115,75,651),(13,-158,91,386),(-109,106,52,531)]):
            if k=='eastbank':x-=y*.22
            h=height(k,x,y)
            specs['W06_FenDrift_'+k+str(i)]=(k,x,y,h+dz,r)
    cur=current(set(specs));batch=[]
    for i,(key,(k,x,y,z,r))in enumerate(specs.items()):
        if key in cur:continue
        a=spawn(u.LocalFogVolume,key,(*xy(k,x,y),z))
        a.set_actor_scale3d(u.Vector(r/5,r/5,r/5))
        c=a.get_component_by_class(u.LocalFogVolumeComponent)
        for prop,v in dict(radial_fog_extinction=.18,height_fog_extinction=.69,height_fog_falloff=790.,height_fog_offset=-.047,
            fog_albedo=u.LinearColor(.49,.51,.31,1),fog_emissive=u.LinearColor(.014,.017,.007,1)).items():
            c.set_editor_property(prop,v)
        batch.append(a)
    commit(batch,before)
    print('FEN_DRIFTS',len(batch))
    yield


from build_w06_rooms import bed,range_stove,seat
def lodge(i):
    m=Mesh(630+i);q=m.rng
    R=420+22*(i%3);H=327+13*i
    m.tube('PortTarOak',(0,0,-52),(0,0,0),R+78,R+78,24,'SaltOak')
    def at(a,r,z):return r*sin(a),r*cos(a),z
    for j in range(12):
        t=j*pi/6;w=R*.527
        a=t+pi/12
        m.tube('PortTarOak',at(a,R,-604),at(a,R,H),17,14,9)
        for z in [-68,22,H-37]:m.tube('iron',at(a,R,z),at(a,R,z+10),19,19,9)
        if j==0:
            m.box('SaltOak',at(t,R*.966,(H+250)/2),(w,32,H-250))
            for s in [-1,1]:
                art.lantern(m,s*127,R+13,164)
                beam(m,'SaltOak',(s*116,R,188),(s*116,R+111,287),15)
            m.box('PortTarOak',(0,R+48,288),(316,171,18),0,0)
            continue
        win=(j+i)%3!=0
        for l in range(10):
            if win and l in range(3,7):continue
            m.box(q.choice(['PortUmber','SaltOak','PortShipwood']),at(t,.966*R,H*(l+.5)/10),(w,21,H/10+.2),-j*30)
        if win:
            m.box('PortGlow1',at(t,.966*R,H*.5),(w,9,H*.4),-j*30)
            for f in [-1,0,1]:
                m.box('Pitch',at(t,.966*R,H*(.5+.2*f)),(w,36,11),-30*j)
                x,y,z=at(t,.966*R,H*.5)
                m.box('PortTarOak',(x+f*72*cos(t),y-f*72*sin(t),z),(10,32,H*.42),-30*j)
        else:
            for s in [-1,1]:beam(m,'Pitch',at(t-s*.237,R,16),at(t+s*.237,R,H-14),12)
    levels=3+i%2
    for l in range(levels):
        r=(R+156)*(1-l*.72/(levels-1));z=H+l*149
        m.tube('Pitch',(0,0,z),(0,0,z+191),r,r-144,32,'PortTarOak')
        for j in range(52):
            t=j*pi/26+l*.072
            beam(m,q.choice(['Pitch','PortTarOak','PortUmber','SaltOak']),at(t,r+q.uniform(8,38),z-q.uniform(7,28)),at(t,r-126,z+192),r*.126,24)
        ring(m,'PortGreenCopper',(0,0,z+130),r-77,8,32)
    m.tube('HarbourBrick',(0,0,z+168),(0,0,z+277),68,61,12)
    m.tube('PortGreenCopper',(0,0,z+261),(0,0,z+350),99,4,12)
    bed(m,-217,-89,0,['Wine','Woad','Verdigris'][i%3])
    range_stove(m,259,-112,0)
    beam(m,'iron',(259,-112,311),(0,0,479),27)
    shoe(m,'SaltOak',(0,-239,87),(213,95,13),13)
    for x in [-86,86]:
        for y in [-270,-208]:beam(m,'Pitch',(x,y,0),(x,y,86),11)
    art.lantern(m,51,-241,94)
    butt(m,237,123,0,46)
    return m
def build():
    boot();before=dirty()
    for i in range(5):
        forge('BogHall'+str(i),lodge(i));yield
    data=load('fen');cur=current(set(data));check(cur,set(data),before)
    edits={};lamps={};samples={}
    fog=[]
    for key,obj in cur.items():
        if key.startswith('W06_FenDrift_'):
            c=obj.get_component_by_class(u.LocalFogVolumeComponent);obj.modify();c.modify()
            c.set_editor_property('height_fog_extinction',.197);c.set_editor_property('radial_fog_extinction',.067)
            fog.append(obj)
    commit(fog,before)
    for k,h in villages.items():
        first=k=='marsh'
        m=Mesh(82)
        def shore(y):return ((-2080+y*.068 if first else -3080-y*.328),y,h)
        def walk(a,b,w=261):
            plankway(m,[a,b],w,True,False)
            beam(m,'Pitch',(*a[:2],a[2]-16),(*b[:2],b[2]-16),w-14,12)
            samples.setdefault(k,[]).append([a,b])
        walk(shore(-3800),shore(3920),331)
        if first:
            walk((-5040,-2800,h+75),(-5040,1760,h+75))
            for y in [-440,1650]:walk((-5040,y,h+75),shore(y))
            walk(shore(3880),(-1660,5260,-3550))
        else:
            walk((-7070,300,h+75),shore(300))
            walk((-7070,300,h+75),(-7070,-610,h+50))
            walk((-7070,-610,h+50),(-10200,-680,-4170))
        for i in range(7 if first else 4):
            key='W06_'+k+'_Lodge'+str(i)
            p=data[key][1];x,y=[p[j]-sites[k][j] for j in range(2)]
            back=i>=4 if first else i==3
            Y=y+([239,336,-208,-359,-319,281,165] if first else [-421,391,-506,0])[i]
            a=((-5040 if first else -7070),Y,h+75) if back else shore(Y)
            ang=atan2(Y-y,a[0]-x);yaw=degrees(ang)-90
            n=(i+(0 if first else 2))%5
            edits[key]=('BogHall'+str(n),p,yaw)
            r=468+22*(n%3)
            b=(x+r*cos(ang),y+r*sin(ang),p[2]-3)
            walk(b,a)
            samples[k].append([(x,y,p[2]),b])
            lamps['W06_Wick'+k+str(i)]=(pt(0,83,p[2]+192,p,yaw),72,686)
        for j,y in enumerate([-1950,1130,2840]):
            a=shore(y);X=([-703,-601,-410] if first else [-268,-1060,-1521])[j]
            b=(X,y,h-140)
            walk(a,b,363)
            for s in [-1,1]:
                art.post(m,X,y+s*164,b[2]+85,b[2]-711)
                ring(m,'copper',(X,y+s*164,b[2]+51),22,5)
            butt(m,X-112,y+119,b[2],34)
            lamp(m,a[0]+219,y-186,h-26,1,'rust')
            lamps['W06_Jetty'+k+str(j)]=(pt(a[0]+302,y-186,h+201,sites[k],0),56,860)
        x,y,z=shore(1130)
        walk((x-20,y+391,z),(x+819,y+391,z),417)
        for X in (x+51,x+789):
            for Y in (1345,1693):art.post(m,X,Y,h+434,h-470)
        for s in (-1,1):
            for j in range(25):
                X=x+29+j*33
                beam(m,'PortTarOak' if j%3 else 'SaltOak',(X,1520,h+577),(X,1520+s*276,h+393),34,18)
        for y in ([-702,2024,3570] if first else [-3320,-702,2024,3570]):
            X,Y,z=shore(y)
            for j in range(3):crate(m,X-209-j*87,Y+277,z-4,'PortShipwood')
            walk((X,Y+277,z-7),(X-571,Y+277,z-7),259)
        name='FenWharfMarsh' if first else 'FenTrestle'+k
        forge(name,m);yield
        edits['W06_'+k+'Walk']=(name,[*xy(k,0,0),0],0)
    pending=[]
    for key,(n,p,yaw) in edits.items():
        a=cur[key]
        assert math.dist(pos(a),p)<.5 and a.static_mesh_component.static_mesh.get_name() in ('SM_W06_'+data[key][0],'SM_W06_'+n,'SM_W06_FenQuay'+key[4:-4],'SM_W06_FenTrestle'+key[4:-4]),key
    for key,(n,p,yaw)in edits.items():
        a=cur[key];swap(a,n,pending)
        if a in pending:move(a,p,yaw)
    commit(pending,before)
    lights(lamps,before)
    dump('fen_walks',samples)
    print('FEN_BUILT',len(edits),len(lamps),dirty()-before)


def probe(w,name):
    n=0;bad=[]
    for k,lines in load('fen_walks').items():
        for j,(a,b)in enumerate(lines):
            count=ceil(dist(a,b)/24)
            for i in range(count+1):
                x,y,z=[p+(q-p)*i/count for p,q in zip(a,b)]
                p=u.Vector(*pt(x,y,z,sites[k],0))
                hit=u.SystemLibrary.line_trace_single(w,p+u.Vector(0,0,49),p-u.Vector(0,0,48),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
                if isinstance(hit,tuple):hit=hit[1]
                if not hit or abs(hit.to_tuple()[4].z-z)>30:bad.append([k,j,i])
                n+=1
    print('FEN_TEST',name,n,len(bad),bad[:4])
    dump('fen_'+name,dict(count=n,errors=bad))



