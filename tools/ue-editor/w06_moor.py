"""W06. Western headland, shrine, apiary and roadside toll."""
from w06_cape import *
from math import *
def anchor(k,x=0,y=0,z=0):
    return [*xy(k,x,y),height(k,0,0)+100*z]
def run(tag):
    if tag.startswith('downs'):
        import w06_downs
        yield from importlib.reload(w06_downs).run(tag[5:])
        return
    if tag=='review':yield from review()
    if tag=='ruts':yield from worn()
    if tag=='lanes':
        span_plan()
        route_geo(world)
        yield from patina()
    if tag=='haul':yield from ropeyard()
    if tag=='reconcile':yield from reconcile()
    if tag=='early':
        names={k for k in load('actors')if k.startswith('Y1_')}
        cur=current(names)
        out={}
        for key in sorted(names):
            a=cur[key]
            out[key]=[a.get_class().get_name(),pos(a),a.get_actor_rotation().yaw,[str(t) for t in a.tags],a.get_package().get_path_name(),a.is_hidden_ed(),[c.get_name()for c in a.get_components_by_class(u.SceneComponent)][:12]]
        dump('moor_early',out)
        print('MOOR_EARLY',len(out),dirty())
        route_geo(world)
        yield from frames('',[bird('Double',anchor('synod',0,0,9),anchor('synod',-17,87,38),83)])
    if tag=='turnout':
        before=dirty();k=moorkit()
        forge('DaleTurnout',k.well(load('moor_paths')));yield
        retrofit({'W06_DaleTrack':('DaleTurnout',anchor('heath'),0)},before)
        route_geo(world)
        print('MOOR_JOIN',dirty()-before)
        yield from toll_survey()
    if tag=='certify':
        audit()
        route_geo(world);checkway(world)
        yield from survey_plants()
        print('MOOR_VERIFIED',dirty())
    if tag=='edges':yield from weed(True)
    if tag=='verify':route_geo(world)
    if tag in ('synod','heath','approach','weigh'):
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            trial=FieldWalk(tag)
            while not trial.done:yield
        finally:test_et20.ws.set_level_viewport_camera_info(*view)
    if tag=='bloom':yield from bloom()
    if tag=='reserve':yield from reserve()
    if tag=='sizes':sizes()
    if tag=='plants':yield from survey_plants()
    if tag=='weed':yield from weed()
    if tag=='bench':
        u.SystemLibrary.execute_console_command(world,'DEFER py '+(Path(__file__).parent/'raise_w06_bends.py').as_posix())
    if tag=='mineral':yield from pigments()
    if tag=='survey':yield from survey_moor()
    if tag=='shell':yield from shell()
    if tag=='surface':yield from surface()
    if tag=='shrine':yield from shrine()
    if tag=='pasture':yield from pasture()
    if tag=='show':yield from show()
    yield
def survey_moor():
    cur=current({'W06_ClosedEye','W06_Croft','W06_CapeHeath','W06_PCG_GaleHeath','W06_PCG_NorthBraes','W06_Shepherd','Place_Shard_16'})
    for k in ['synod','heath','weigh']:
        records={}
        A,B,H=anchor(k)
        for key,a in cur.items():
            x,y,z=pos(a)
            if hypot(x-A,y-B)>27000:continue
            c=a.get_component_by_class(u.StaticMeshComponent)
            center,e=a.get_actor_bounds(False)
            records[key]=[[(x-A)/100,(y-B)/100,(z-H)/100],a.get_actor_rotation().yaw,c.static_mesh.get_name()if c and c.static_mesh else a.get_class().get_name(),xyz(center),xyz(e)]
        dump('moor_'+k,records)
        print('MOOR_SITE',k,len(records),list(records)[:11])
    print('MOOR_INIT',dirty(),[i for i in cur if 'Cape' in i])
    shots=[bird('SealBefore',anchor('synod',0,1,3),anchor('synod',21,67,26)),bird('BraeBefore',anchor('heath',0,1,2),anchor('heath',74,96,39)),bird('WeighBefore',anchor('weigh',12,0,1),anchor('weigh',57,62,18)),bird('GradeBefore',at(75,21,-12),at(158,45,46),82),bird('TowerBefore',at(-8,0,6),at(-4,19,3),82)]
    yield from frames('',shots)

def pigments():
    import w06_cape as home
    kit()
    # World-space bedding crosses meshes and joints. Waterline is the saved western sea datum.
    code="""
    float3 p=Place*.01;
    float3 q=p-float3(-13560.,6176.,-12.6);
    float2 uv=abs(N.x)>abs(N.y)?q.yz:q.xz;
    float2 b=uv+float2(0.13*q.z,0.062*q.x-0.084*q.y);
    float a=0.; float w=.56;
    for(int k=0;k<5;k++){
       float2 i=floor(b); float2 f=frac(b);f=f*f*(3.-2.*f);
       float4 v=dot(i,float2(53.41,19.37))+float4(0.,53.41,19.37,72.78);
       float4 g=frac(sin(v)*11713.3);
       a+=w*lerp(lerp(g.x,g.y,f.x),lerp(g.z,g.w,f.x),f.y);
       b=mul(float2x2(1.63,-1.34,1.34,1.63),b); w*=.48;
    }
    float beds=(q.z+.135*q.x-.092*q.y+sin(q.y*.65)*.12+a*.33);
    float crack=1.-smoothstep(.006,.041,abs(frac(beds*1.57)-.5));
    float thin=pow(abs(cos(beds*23.)),8.);
    float iron=smoothstep(.22,.8,.36*a+.29*sin(.98*beds)+.28);
    float wet=smoothstep(-45.15,-41.6,p.z+a);
    float3 rock=lerp(float3(.080,.077,.074),float3(.254,.168,.104),iron);
    float3 tint=lerp(rock,float3(.118,.107,.049),saturate(N.z*.78+a*.4-.32));
    return tint*(.6+.75*Tint.r)*(.23+1.23*a)*(.51+.49*wet)*(1.-.39*crack-.16*thin);
    """
    home.material('BeddedCape','CapeMarl',code,u.MaterialProperty.MP_BASE_COLOR,dict(Place=u.MaterialExpressionWorldPosition,N=u.MaterialExpressionPixelNormalWS,Tint=u.MaterialExpressionVertexColor));yield
    stone=code.split('float beds=')[0]+"""
    float salt=smoothstep(.31,.77,a+.14*sin(.91*q.z+q.x*.47));
    float stain=smoothstep(.15,.55,a+.28*N.z-.23);
    float3 mineral=lerp(float3(.124,.109,.089),float3(.302,.281,.244),salt);
    mineral=lerp(mineral,float3(.112,.118,.053),.52*stain);
    return mineral*(.51+.91*a)*(.22+Tint.r*.89);
    """
    home.material('CapeLime','CapeGris',stone,u.MaterialProperty.MP_BASE_COLOR,dict(Place=u.MaterialExpressionWorldPosition,N=u.MaterialExpressionPixelNormalWS,Tint=u.MaterialExpressionVertexColor));yield
    print('MOOR_MATERIALS',dirty())


def library():
    k=kit()
    for name in ['BeddedCape','CapeLime']:
        art.pal[name]=u.load_asset(dest+'/M_W06_'+name)
        assert art.pal[name]
    return k
def shell():
    k=library();before=dirty()
    for name,fn in [('CapeGateLime',lambda:k.gate(True)),('CapeWardLime',lambda:k.highcourt(True,True))]:
        forge(name,fn());yield
    retrofit({'W06_Headland':('CapeGateLime',C,0),'W06_CapeCourt':('CapeWardLime',C,0)},before)
    keys={'W06_CapeGneiss','W06_CapeTalus','W06_CapeWay','W06_CapeEbb'}
    cur=current(keys);check(cur,keys,before)
    saving=[]
    for key in keys:
        a=cur[key];c=a.static_mesh_component
        for i,s in enumerate(c.get_material_slot_names()):
            if str(s) not in ('Reef','PortDampStone','PortCinder','PortLichen','PortPewter','PortSmoke','PortGalena','CapeGris'):continue
            mat=art.pal['BeddedCape' if key in ['W06_CapeGneiss','W06_CapeTalus'] else 'CapeLime']
            if c.get_material(i)==mat:continue
            if a not in saving:a.modify();c.modify();saving.append(a)
            c.set_material(i,mat)
    commit(saving,before)
    print('MOOR_LIME',dirty()-before)
    checkway(world)
    yield from frames('',[bird('GateLime',at(-3,0,6),at(-5,25,4),82),bird('CapeFall',at(-19,4,-10),at(-71,51,2),77)])


def bends(k,data):
    m=Mesh(470620);q=m.rng
    for name in ['trail','foot']:
        rows=data[name]
        for i,(a,b) in enumerate(zip(rows,rows[1:])):
            for j in range(8):
                mat=['FenLoam','PortLichen','Reef','PortCobble','PortCobble','Reef','PortLichen','FenLoam'][j]
                if name=='foot' and j in [2,3,4,5]:mat='Reef'
                k.panel(m,mat,a[j],a[j+1],b[j+1],b[j])
            for idx,bank in [(1,0),(7,8)]:
                p=a[idx];v=b[idx]
                slope=p[2]-a[bank][2]
                if slope>.38 and i%2==0:
                    t=degrees(atan2(v[1]-p[1],v[0]-p[0]))
                    for n in range(min(6,ceil(slope/.28))):
                        k.chip(m,q.choice(['Reef','PortDampStone','PortLichen','PortPewter']),k.at(p,z=-.219-n*.278),(1.32 if name=='trail'else .988,.411,.351),t,.24,tilt=(v[2]-p[2])*1.44)
                elif q.random()<.196:
                    r=q.uniform(.057,.206)
                    k.chip(m,q.choice(['PortLichen','PortPewter','Reef']),k.at(p,z=-.049),(r*1.35,r,r*.79),q.uniform(0,177),.25)
            if name=='trail' and i in (101,173,237,309,400):
                s=1 if i in (173,309)else 7
                p=a[s]
                k.line(m,'PortTarOak',k.at(p,z=-.76),k.at(p,z=1.38),.117,.089,8)
                for z in [.51,1.08,1.26]:k.line(m,'gold',k.at(p,z=z),k.at(p,z=z+.078),.119,n=10)
    return m
def surface():
    assert (src/'moor_raised.json').exists()
    k=library();before=dirty()
    data=load('bends_site');data['soilOnly']=True
    forge('CapeBench',k.fieldskin(data));yield
    forge('CapeBends',bends(k,data));yield
    retrofit({'W06_CapeHeath':('CapeBench',C,0)},before)
    yield from make([('CapeBends','CapeBends',C,0,True)],before,'bends')
    dump('moor_bends_live',{'walk':'bends_walk'})
    spec={'Heather':(438,'Ling2 Ling3 @Heather Ling2'),'Shingle':(531,'Slate0 Slate1 @Gravel @Pebbles Felt'),'Thorn':(410,'Briar0 Briar1 @Briar'),'Tufts':(227,'Ling0 Ling1 @Heather @Wildflower'),'Sward':(201,'@Sedge @Wildflower @Sedge Felt'),'Windbreak':(1300,'@Pinelet @Pine #Oak_A #Oak_C')}
    yield from scatter('GaleBends','bends_saved',load('bends_seeds'),spec,before,{'Windbreak','Thorn'},existing_label='GaleHeath')
    print('MOOR_BENDS',dirty()-before)
    checkway(world)
    yield from frames('',[bird('Bends',at(75,21,-12),at(158,45,46),82),bird('BendsEast',at(83,12,-12),at(140,-64,51),77)])


def moorkit():
    library()
    import w06_moorkit
    return importlib.reload(w06_moorkit)
def shrine():
    before=dirty();k=moorkit()
    base=anchor('synod')
    for name,fn in [('SealBlackheart',k.darkseed),('SealPalisade',k.palings),('SealChancel',k.chantry),('SealTorn',k.drift)]:
        forge(name,fn());yield
    retrofit({'W06_ClosedEye':('SealChancel',anchor('synod',11.94,-8.41,0),36)},before)
    yield from make([('SealBlackheart','SealBlackheart',base,0,True),('SealPalisade','SealPalisade',base,0,True),('SealTorn','SealTorn',base,0,False)],before,'seal')
    lamps={}
    for i in range(11):
        if i in (2,10):continue
        lamps['W06_SealCresset%d'%i]=(anchor('synod',*k.circle(18.61,(i+1)*pi/6,1.671)),74.,542)
    lamps['W06_SealVault']=(anchor('synod',11.8,-8,3.54),113.,619.)
    lamps['W06_SealDoor']=(anchor('synod',8.4,-3.36,5.324),68.,641.)
    lights(lamps,before)
    print('MOOR_SEAL',dirty()-before)
    yield from frames('',[bird('Sanctum',anchor('synod',2,0,5),anchor('synod',6,47,14),78),bird('Rite',anchor('synod',5,-3,6.6),anchor('synod',-1,18,3),87)])


def survey_plants():
    measured=load('moor_sizes') if (src/'moor_sizes.json').exists()else {}
    boxes={'synod':(-557,-175,76,93),'heath':(-108,-80,120,112),'weigh':(-102,-94,124,91),'cape':(-52,-75,370,116)}
    for k,(x,y,X,Y) in boxes.items():
        a,b,h=anchor(k)if k!='cape' else C
        bounds=u.Box(min=u.Vector(a+100*x,b+100*y,h-5100),max=u.Vector(a+100*X,b+100*Y,h+3900))
        data={}
        for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
            o=c.get_owner()
            if not c.static_mesh or not o or o.get_world()!=world or c.get_instance_count()<1:continue
            if not o.get_actor_label().startswith(('W06_PCG_', 'PCG','Nature_West')):continue
            mid,e,r=u.SystemLibrary.get_component_bounds(c)
            if mid.x+e.x<a+100*x or mid.x-e.x>a+100*X or mid.y+e.y<b+100*y or mid.y-e.y>b+100*Y:continue
            ids=c.get_instances_overlapping_box(bounds,True)
            if not ids:continue
            key=o.get_actor_label()+'__'+c.static_mesh.get_name()
            name=c.static_mesh.get_name()
            if name not in measured:
                box=c.static_mesh.get_bounding_box()
                measured[name]=[xyz(box.min),xyz(box.max)]
            arr=data.setdefault(key,[])
            for i in ids:
                v=c.get_instance_transform(i,True)
                if isinstance(v,tuple):v=v[1]
                if k=='weigh' and name=='SM_West_OakMid_A' and abs(v.translation.x-a-6717)<4:
                    import west_meshes as wm
                    model=wm.oak_patch(206,4000,1000,7,True)
                    trees={}
                    for mat,(points,_,_,_) in model.parts.items():
                        pts=[]
                        for point in sorted(set(map(tuple,points))):
                            P=u.MathLibrary.transform_location(v,u.Vector(*point))
                            pts.append([(P.x-a)*.01,(P.y-b)*.01,(P.z-h)*.01])
                        trees[mat]=pts
                    trees['pivot']=[(v.translation.x-a)*.01,(v.translation.y-b)*.01]
                    dump('moor_oakmid',trees)
                    print('MOOR_OAK',len(trees['OakBark']))
                arr.append([round((v.translation.x-a)*.01,3),round((v.translation.y-b)*.01,3),round((v.translation.z-h)*.01,3),*[round(j,3)for j in xyz(v.scale3d)]])
        dump('moor_flora_'+k,data)
        print('MOOR_ISM',k,len(data),sum(map(len,data.values())),list(data)[:2]);yield
    dump('moor_sizes',measured)


def sizes():
    info={}
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        o=c.get_owner()
        if not c.static_mesh or not o or o.get_world()!=world or c.get_instance_count()<1:continue
        if o.get_actor_label() not in ('W06_PCG_GaleHeath','W06_PCG_Nectar','W06_PCG_NorthBraes'):continue
        sm=c.static_mesh
        b=sm.get_bounding_box()
        info[sm.get_name()]=[xyz(b.min),xyz(b.max)]
    dump('moor_sizes',info)
    print('MOOR_SIZES',len(info))


def weed(geometry=False):
    before=dirty()
    upper={'Heather':(324,'Ling2 Ling3 @Heather Ling2'),'Shingle':(570,'Slate0 Slate1 @Gravel Felt'),'Blackthorn':(319,'Briar0 Briar1 @Briar'),'Blossom':(177,'@Wildflower Ling0 @Heather'),'Oaks':(1464,'#Oak_A #Oak_B #Oak_C'),'Firs':(1500,'@Pine @Pinelet')}
    honey={'Lichen':(154,'Felt @Gravel @Pebbles'),'Nectar':(221,'Ling0 Ling1 @Heather @Wildflower @Wildflower')}
    cape={'Heather':(438,'Ling2 Ling3 @Heather Ling2'),'Shingle':(531,'Slate0 Slate1 @Gravel @Pebbles Felt'),'Thorn':(410,'Briar0 Briar1 @Briar'),'Tufts':(227,'Ling0 Ling1 @Heather @Wildflower'),'Sward':(201,'@Sedge @Wildflower @Sedge Felt'),'Windbreak':(1300,'@Pinelet @Pine #Oak_A #Oak_C')}
    for label,source,spec,shadow in [('NorthBraes','wild_hills',upper,{'Oaks','Firs'}),('Nectar','wild_honey',honey,set()),('GaleHeath','bends_seeds',cape,{'Windbreak','Thorn'})]:
        data=load('weeded_'+source);contacts={}
        if geometry:
            radii=dict(Heather=3.58,Shingle=2.27,Blackthorn=3.11,Blossom=1.53,Oaks=13.54,Firs=4.64,Lichen=2.27,Nectar=1.53,Thorn=3.11,Tufts=1.53,Sward=2.27,Windbreak=13.54)
            for kind,values in data.items():
                keep=[]
                for j,p in enumerate(values):
                    if j%550==549:yield
                    if not any(hypot(p[0]-x,p[1]-y)<r for x,y,r in [(*C[:2],15400),(*xy('ruins',0,0),23800),(*xy('heath',0,0),9000),(*xy('synod',0,0),10000),(*xy('weigh',0,0),5000)]):
                        keep.append(p);continue
                    hit=inspect_plant(p,radii[kind]*p[4])
                    if hit:contacts[hit]=contacts.get(hit,0)+1
                    else:keep.append(p)
                data[kind]=keep
            print('MOOR_CONTACTS',label,contacts)
            if not contacts:continue
        prefix='Edge' if geometry else 'Clear'
        yield from scatter(prefix+label,prefix.lower()+'_'+source,data,spec,before,shadow,existing_label=label)
    yield from survey_plants()
    print('MOOR_CLEAN',dirty()-before)


def reserve():
    import w06_wild
    key='Nature_West'
    gr=current({key})[key].get_editor_property('pcg_component').get_graph()
    print('MOOR_DENSITY',gr.get_name())
    for node in gr.get_editor_property('nodes'):
        obj=node.get_settings()
        if isinstance(obj,u.HoePlantingSettings):
            print('MOOR_LAYER',node.get_editor_property('node_title'),obj.get_editor_property('biomes'),obj.get_editor_property('map').get_name(),obj.get_editor_property('min_clear_cm'))
    paths=load('moor_paths')
    points=[]
    for k,x,y,r in [('heath',0,-2,31),('heath',21,22,12),('heath',-38,10,19),('heath',38,10,19),('synod',0,0,29),('weigh',7,-4,25)]:
        points.append((*xy(k,x,y),r*100))
    for x,y,z in paths['pilgrim']['path'][::30]:
        points.append((*xy('synod',x,y),1425))
    for x,y,z in load('bends_walk')['trail'][::30]:
        if x>126:points.append((*at(x,y,z)[:2],1425))
    yield from w06_wild.mask_region('Headland','Footings','Footings',points)
    print('MOOR_RESERVED',len(points),dirty())


def pasture():
    k=moorkit();before=dirty()
    data=load('moor_paths')
    for name,fn in [('SynodWalk',k.yardseal),('DaleTrack',k.well),('DaleWall',k.drywall)]:
        forge(name,fn(data));yield
    retrofit({'W06_Croft':('DaleWall',anchor('heath'),0)},before)
    yield from make([('SynodWalk','SynodWalk',anchor('synod'),0,True),('DaleTrack','DaleTrack',anchor('heath'),0,True)],before,'lanes')
    print('MOOR_TRACK',dirty()-before)
    yield from show()
def show():
    syn=lambda x,y,z:anchor('synod',x,y,z)
    dale=lambda x,y,z:anchor('heath',x,y,z)
    shots=[bird('SealCourt',syn(2.35,0,6.11),syn(-4,49,17),84),bird('SealEntry',syn(6,-2,6.21),syn(3.43,17,3.8),89),
        bird('SealRoad',syn(-18,10,1),syn(-72,78,41),82),
        bird('Dale',dale(2,1,-1.2),dale(25,49,19),84),bird('Honey',dale(-11,-9,4),dale(-4,4,2.4),82),
        bird('Well',dale(22,25,-2.61),dale(14,12,.87),70),
        bird('Ward',at(-1,0,5.29),at(-5.41,46.6,4.7),80),bird('Spur',at(-14,1,-7.3),at(-74,82,3.5),68)]
    test_et20.ws.set_level_viewport_camera_info(*look(*shots[0][1:4]))
    yield from frames('',shots)


def inspect_plant(p,r,ctx=world,site=None):
    x,y,z=p[:3]
    root=None
    for dx,dy in [(0,0),(.84,0),(0,.84),(-.84,0),(0,-.84)]:
        u0=x+100*r*dx;v=y+100*r*dy
        hit=u.SystemLibrary.line_trace_single(ctx,u.Vector(u0,v,z+224.),u.Vector(u0,v,z-88.),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
        if isinstance(hit,tuple):hit=hit[1]
        if not hit:continue
        info=hit.to_tuple()
        c=next((v for v in info if isinstance(v,u.PrimitiveComponent)),None)
        if not c:continue
        a=c.get_owner()
        if isinstance(a,u.LandscapeProxy) or isinstance(c,u.InstancedStaticMeshComponent):continue
        # Ridges are the exposed terrain here. The earth inside the palisade
        # is planting soil only inside the annulus reserved by the planner.
        label=a.get_actor_label()
        if (site=='heath' and label=='W06_Ridges') or (
                site=='synod' and label=='W06_SynodWalk' and
                820<hypot(u0-xy('synod',0,0)[0],v-xy('synod',0,0)[1])<1536):
            floor=info[4].z
            if dx==dy==0:
                root=floor
                if abs(root-z)>57:return 'drop'
                p[2]=round(root-3.1*max(.64,p[4]),2)
            if root is None or abs(floor-root)>max(11,37*r):return 'steep'
            continue
        if not a.get_actor_label().startswith(('W06_PCG_', 'PCG')):return a.get_actor_label()
    return None

def bloom():
    before=dirty()
    spec={'Low':(213,'Ling0 Ling1 Ling0'),'Gorse':(292,'@Heather @Heather @Wildflower'),'Heath':(342,'Ling2 Ling3 @Heather'),'Rushes':(184,'@Sedge @Sedge Ling1'),'Thicket':(414,'Briar0 Briar1 @Briar')}
    sizes=dict(Low=1.01,Gorse=1.53,Heath=3.58,Rushes=1.5,Thicket=3.11)
    for k in ['synod','heath','cape']:
        key='moor_bloom_'+k
        data=load(key);coll={}
        for g,rows in data.items():
            safe=[]
            for j,row in enumerate(rows):
                block=inspect_plant(row,sizes[g]*row[4],site=k)
                if block:coll[block]=coll.get(block,0)+1
                else:safe.append(row+[j])
                if j%188==187:yield
            data[g]=safe
        print('MOOR_GUARD',k,coll,sum(map(len,data.values())))
        dump(key+'_clear',data)
        assert all(data.get(g)for g in spec),k
        yield from scatter('Footpath'+k.capitalize(),key+'_plan',data,spec,before,{'Thicket'},existing_label='Pathside'+k.capitalize())
    yield from survey_plants()
    print('MOOR_BLOOM',dirty()-before)
    yield from show()


def paths_live():
    data=load('moor_paths')
    route={k:r['path'] for k,r in data.items() if k!='wall'}
    def door(y,z):
        x,v=turn((0,y),36)
        return [11.94+x,-8.41+v,z]
    route['aisle']+=[door(4.79+.38*i,.949-.151*i)for i in reversed(range(6))]+[door(4.1,.98),door(1,.98)]
    if (src/'moor_span.json').exists():route.update(load('moor_span'))
    return route
def route_geo(ctx,hero=None,only=None):
    rows=paths_live()
    errs=[];count=0;limit=0
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero] if hero else [],u.DrawDebugTrace.NONE,False]
    r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size() if hero else (42.,96.)
    def take(x):return x[1]if isinstance(x,tuple)else x
    def who(v):
        c=next((x for x in v.to_tuple() if isinstance(x,u.PrimitiveComponent)),None)
        return c.get_owner().get_actor_label()if c else '?'
    for k,path in rows.items():
        area='synod'if k in ('pilgrim','aisle')else ('weigh'if k.startswith('cause')else 'heath')
        if only and area!=only:continue
        prev=None
        for a,b in zip(path,path[1:]):
            n=ceil(dist(a,b)/.245)
            for i in range(n):
                x,y,z=[p+(t-p)*i/n for p,t in zip(a,b)]
                p=u.Vector(*anchor(area,x,y,z))
                hit=take(u.SystemLibrary.line_trace_single(ctx,p+u.Vector(0,0,64),p-u.Vector(0,0,71),*args));count+=1
                if not hit:errs.append([k,x,y,'hole']);prev=None;continue
                elev=hit.to_tuple()[4].z
                if abs(elev-p.z)>28:errs.append([k,x,y,'height',who(hit),elev-p.z])
                if prev:
                    limit=max(limit,abs(prev.z-elev))
                    if abs(prev.z-elev)>29:errs.append([k,x,y,'step',who(hit),prev.z-elev])
                    lift=max(prev.z,elev)+h+(29. if k=='aisle'else 19.)
                    block=take(u.SystemLibrary.capsule_trace_single(ctx,u.Vector(prev.x,prev.y,lift),u.Vector(p.x,p.y,lift),r,h,*args))
                    if block:errs.append([k,x,y,'block',who(block)])
                prev=u.Vector(p.x,p.y,elev)
    dump('moor_check_'+(only or 'edit'),dict(count=count,errors=errs,maxStep=limit))
    print('MOOR_SCAN',only,count,len(errs),round(limit,2),errs[:2])
    return len(errs)
class FieldWalk(Visit):
    def walk(self,w):
        test_name=self.site
        if self.site=='approach':self.site='synod'
        for i in range(25):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        paths=paths_live()
        if self.site=='synod':
            pts=paths['pilgrim']+paths['aisle']
            if test_name=='approach':pts=pts[726:]
        elif self.site=='heath':
            pts=list(reversed(paths['croft']))+paths['croft'][1:16]+paths['bees']
        elif self.site=='weigh':pts=paths['cause0']
        v=hero.character_movement
        v.stop_movement_immediately()
        hero.set_actor_location(u.Vector(*anchor(self.site,*pts[0]))+u.Vector(0,0,h+31),False,True)
        v.set_movement_mode(u.MovementMode.MOVE_FALLING)
        for i in range(60):yield
        err=route_geo(w,hero,self.site)
        n=1;since=0;length=0;trace=[]
        start=u.GameplayStatics.get_time_seconds(w);falls=0
        A,B,H=anchor(self.site)
        for i in range(12400):
            p=hero.get_actor_location()
            x,y,z=(p.x-A)/100,(p.y-B)/100,(p.z-H)/100
            while n<len(pts)and hypot(pts[n][0]-x,pts[n][1]-y)<.91:
                length+=dist(pts[n-1],pts[n]);n+=1;since=i
                if n%158==0:print('MOOR_MARCH',n,round(length,1),x,y,z)
            if n==len(pts):break
            dx,dy=pts[n][0]-x,pts[n][1]-y
            d=hypot(dx,dy)
            if i%7==0:trace.append([n,x,y,z,str(v.movement_mode)])
            if v.movement_mode==u.MovementMode.MOVE_FALLING:falls+=1
            if i-since in (44,115):
                ob=[getattr(u.ObjectTypeQuery,'OBJECT_TYPE_QUERY'+str(j))for j in range(1,7)]
                hits=u.SystemLibrary.capsule_trace_multi_for_objects(w,p+u.Vector(0,0,9),p+u.Vector(140*dx/d,140*dy/d,9),r,h,ob,False,[hero],u.DrawDebugTrace.NONE,False)
                if isinstance(hits,tuple):hits=hits[1]
                print('MOOR_HALT',test_name,n,x,y,z,len(hits or []),hero.get_velocity())
                for hit in hits or []:
                    c=next((x for x in hit.to_tuple() if isinstance(x,u.PrimitiveComponent)),None)
                    if c:print('MOOR_BLOCK',c.get_owner().get_actor_label(),c.get_name(),c.get_collision_profile_name(),c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN),hit.to_tuple()[5])
            if i-since>140 or d>4.5 or u.GameplayStatics.get_time_seconds(w)-start>210:break
            hero.add_movement_input(u.Vector(dx/d,dy/d,0),1.,True)
            yield
        v.stop_movement_immediately()
        stats=dict(success=n==len(pts),node=n,goal=len(pts),length=round(length,1),end=[round(v,2)for v in [x,y,z]],errors=err,fallFrames=falls)
        dump('moor_play_'+test_name,dict(stats=stats,trace=trace))
        print('MOOR_TEST',test_name,stats)


def ford_at(s,v,z=0):
    x,y=turn((s,v),52)
    return 19.7+x,.4+y,z
def toll_survey():
    out=[]
    for s in range(-164,155):
        line=[]
        for i in range(-100,101):
            x,y,z=ford_at(s*.5,i*.5)
            p=u.Vector(*anchor('weigh',x,y))
            hit=u.SystemLibrary.line_trace_single(world,p+u.Vector(0,0,3200),p-u.Vector(0,0,4000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(hit,tuple):hit=hit[1]
            if not hit:line.append([None,'']);continue
            t=hit.to_tuple();c=next((v for v in t if isinstance(v,u.PrimitiveComponent)),None)
            line.append([round((t[4].z-p.z)*.01,3),c.get_owner().get_actor_label()if c else '?'])
        out.append(line)
        if s%12==0:yield
    dump('moor_toll',out)
    print('MOOR_TOLL',len(out))


def reconcile():
    # Keep the original interactable and its persistent actor ID. Retire only
    # the decorative prototypes of this precise W06 landmark, not shared assets.
    early=load('moor_early');before=dirty()
    cur=current(set(early))
    for k,row in early.items():
        a=cur[k]
        assert k.startswith('Y1_') and a.get_package().get_path_name()==row[4] and row[4] not in before
        assert a.actor_has_tag('HoeSettlement')
        if k in ('Y1_Brazier','Y1_Fence'):
            for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                for i in range(c.get_instance_count()):
                    p=c.get_instance_transform(i,True)
                    if isinstance(p,tuple):p=p[1]
                    assert dist(xyz(p.translation),anchor('synod'))<4800
        else:assert dist(pos(a),anchor('synod'))<6700
    items=[]
    for k,row in early.items():
        if k=='Y1_ShardEgg_01_Glow':continue
        a=cur[k];a.modify();items.append(a)
        if k=='Y1_Chapel_01_Shrine':
            x,y=turn((0,-1.093),36)
            a.set_actor_location_and_rotation(u.Vector(*anchor('synod',11.94+x,-8.41+y,.977)),u.Rotator(yaw=126),False,True)
            continue
        a.set_actor_enable_collision(False)
        a.set_actor_hidden_in_game(True)
        for c in a.get_components_by_class(u.SceneComponent):
            c.modify()
            if isinstance(c,u.PrimitiveComponent):c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            c.set_visibility(False,True)
    commit(items,before)
    print('MOOR_RECONCILED',len(items),pos(cur['Y1_Chapel_01_Shrine']),dirty()-before)
    route_geo(world)
    yield from frames('',[bird('Sanctuary',anchor('synod',2,0,6.43),anchor('synod',-4,51,17),79),bird('Shrine',anchor('synod',12.46,-9.17,2.4),anchor('synod',10,-5.64,2.92),94)])


def weigh_at(s,v,z=0):return anchor('weigh',*ford_at(s,v,z))
def ropephotos():
    f=weigh_at
    yield from frames('',[bird('Toll',f(-4,7,5.4),f(40,-8,6.35),80),bird('Hoist',f(-19,18,8),f(39,-24,14.4),71),bird('Boards',f(14,.41,-.43),f(21,-4,2.1),80),bird('Scale',f(10,18,4),f(21,-2,3.8),80)])
def span_plan():
    import w06_ropeyard
    data=load('moor_toll')
    out={}
    # Keep both tyre lines directly on surveyed ground samples. Interpolating
    # beyond +2 m would include the office eave in the target street elevation.
    for i,y in enumerate((0,-2.,2.)):
        out['cause'+str(i)]=[ford_at(x*.5,y,w06_ropeyard.floor(data,x*.5,y)+(.16 if 12<=x*.5<=17.9 else 0))for x in range(-65,67)]
    dump('moor_span',out)
def ropeyard():
    import w06_ropeyard
    before=dirty();library()
    k=importlib.reload(w06_ropeyard)
    data=load('moor_toll')
    for key,fn in [('CopperHaul',k.haul),('VeinStop',k.toll)]:
        forge(key,fn(data));yield
    yield from make([(n,n,weigh_at(0,0),52,True)for n in ('CopperHaul','VeinStop')],before,'ropeyard')
    lights({'W06_WinchLight':(weigh_at(11.25,17.33,4.04),83.,508.),'W06_WinchReturn':(weigh_at(-51,17.31,5.04),73.,534.)},before)
    print('MOOR_WINCH',dirty()-before)
    span_plan();route_geo(world)
    yield from ropephotos()


def patina():
    library()
    key='Y1_Chapel_01_Shrine';a=current({key})[key]
    before=dirty();assert a.get_package().get_path_name()not in before
    a.modify()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        mat={'PedestalMesh':'CapeGris','BlackPillarMesh':'VeinBark','BrassHaloMesh':'gold'}[c.get_name()]
        c.modify();c.set_material(0,art.pal[mat])
    commit([a],before)
    print('MOOR_PATINA',dirty()-before)
    yield from frames('',[bird('Shrine2',anchor('synod',12.46,-9.17,2.4),anchor('synod',10,-5.64,2.92),94)])


def worn():
    import w06_ropeyard
    before=dirty();library()
    k=importlib.reload(w06_ropeyard)
    forge('BaronRuts',k.ruts(load('moor_toll')))
    yield from make([('BaronRuts','BaronRuts',weigh_at(0,0),52,True)],before,'tollpath')
    spec={'Heath':(364,'Ling2 Ling3 @Heather'),'Tuft':(186,'@Sedge Ling1 Ling0'),'Gorse':(292,'@Wildflower Ling0 @Heather'),'Thorn':(442,'Briar0 Briar1 @Briar'),'Pine':(1425,'@Pine @Pinelet')}
    radii={'Heath':3.58,'Tuft':1.51,'Gorse':1.54,'Thorn':3.11,'Pine':4.64}
    data=load('moor_brush')
    for s,rows in data.items():
        data[s]=[row+[i] for i,row in enumerate(rows) if not inspect_plant(row,radii[s]*row[4])]
        assert data[s],s
        yield
    dump('moor_brush_safe',data)
    yield from scatter('WaysideToll','moor_wayside',data,spec,before,{'Pine','Thorn'})
    print('MOOR_GRASS',sum(map(len,data.values())),dirty()-before)
    route_geo(world)
    yield from ropephotos()


def review():
    s=lambda x,y,z:anchor('synod',x,y,z)
    h=lambda x,y,z:anchor('heath',x,y,z)
    w=weigh_at
    shots=[bird('SealHeath',s(3.43,0,6.51),s(-12,46,16.9),79),
           bird('Steps',s(6.6,-2.36,5.52),s(2.51,13.21,3.54),87),
           bird('Cross',w(-5,7.31,5.82),w(34.56,-8.6,4.52),80),
           bird('CrossHill',w(-9.45,7,5.4),w(42,31,16),78),
           bird('Press',h(-6.43,-4.45,3.46),h(17.6,18.3,4.73),82),
           bird('Wick',h(2,1.58,1.26),h(27,39.46,11.42),80),
           bird('HighRoad',at(73,21,-12),at(158,45,46),82),
           bird('TornKeep',at(-9,2,4.75),at(-28,44,7.41),73),
           bird('Cliffs',at(-14,1,-7.3),at(-87,76,15.5),61)]
    yield from frames('',shots)
    test_et20.ws.set_level_viewport_camera_info(*look(*shots[0][1:4]))
    print('MOOR_REVIEW',dirty())

