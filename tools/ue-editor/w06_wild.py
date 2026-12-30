"""Local changes to the W06 backcountry. Coordinates in Unreal centimetres."""
from w06_fen import *
from w06_watch import boot,forge,make,lights,pt,turn,move,swap,commit,dirty,current,check,xyz,pos,load,dump,Trial,test_et20,world,actors,editor
from pathlib import Path
import time,traceback,random
def run(cmd):
    if cmd=='scan':survey()
    if cmd=='banks':yield from margins()
    if cmd=='timber':yield from timber()
    if cmd=='uplands':yield from uplands()
    if cmd=='views':yield from views()
    if cmd=='sweep':sweep(world,None,'edit')
    if cmd=='soil':yield from soil()
    if cmd=='mouth':mouth_samples()
    if cmd=='pack':inspectpacks()
    if cmd=='flow':inspectwater()
    if cmd=='final':yield from inspect_final()
    if cmd=='mudflats':yield from mudflats()
    if cmd=='trial':
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            trial=Outlet('mouth')
            while not trial.done:yield
        finally:test_et20.ws.set_level_viewport_camera_info(*view)
    if cmd=='seaview':
        test_et20.ws.set_level_viewport_camera_info(*look(*bird('Delta',(-851200,978120,-4450),(-825320,1005170,26850))[1:4]))
    if cmd=='depth':yield from tint_delta()
    if cmd=='mask':yield from mask_delta()
    if cmd=='clean':yield from clips()
    if cmd=='tide':yield from seablend()
    if cmd=='cut':
        assert not editor.is_in_play_in_editor()
        u.SystemLibrary.execute_console_command(world,'DEFER py '+(Path(__file__).parent/'cut_w06_estuary.py').as_posix())
    if cmd=='estuary':yield from estuary()
    if cmd=='cover':yield from cover()
    yield

def survey():
    p,r=test_et20.ws.get_level_viewport_camera_info()
    print('FEN_EYE',xyz(p),r.pitch,r.yaw,dirty())
    dump('wild_eye',[xyz(p),[r.pitch,r.yaw]])
    data={};cur=current(set(load('fen'))|{'West_River_37','West_River_40'})
    for k,obj in cur.items():
        p=pos(obj)
        if not (k.startswith('West_River_') or any(math.dist(p[:2],v[:2])<27000 for name,v in sites.items() if name!='harbour')):continue
        c=obj.get_component_by_class(u.StaticMeshComponent)
        mats=[];mesh=''
        if c and c.static_mesh:
            mesh=c.static_mesh.get_name()
            mats=[c.get_material(i).get_path_name() if c.get_material(i) else '' for i in range(c.get_num_materials())]
        data[k]=[p,obj.get_actor_rotation().yaw,mesh,mats]
    dump('wild_live',data)
    print('FEN_SURVEY',len(data))


def sweep(w,k,report,hero=None):
    radius=42.;half=96.;ignore=[]
    if hero:
        radius,half=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        ignore=[hero]
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,False]
    def obj(hit):
        el=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
        return el.get_owner().get_actor_label() if el else '?'
    errors=[];n=0;distance=0
    for site,lines in load('wild_walks' if (src/'wild_walks.json').exists() else 'fen_walks').items():
        if k and site!=k:continue
        for j,(a,b) in enumerate(lines):
            prev=None
            count=ceil(dist(a,b)/24)
            distance+=dist(a,b)
            for i in range(count+1):
                x,y,z=[p+(q-p)*i/count for p,q in zip(a,b)]
                p=u.Vector(*pt(x,y,z,sites[site],0))
                h=u.SystemLibrary.line_trace_single(w,p+u.Vector(0,0,49),p-u.Vector(0,0,48),*args)
                if isinstance(h,tuple):h=h[1]
                n+=1
                if not h:
                    errors.append([site,j,i,'gap']);prev=None;continue
                ground=h.to_tuple()[4].z
                if abs(ground-z)>30:errors.append([site,j,i,'floor',obj(h)])
                if prev:
                    if abs(ground-prev.z)>31:errors.append([site,j,i,'rise',obj(h)])
                    lift=max(ground,prev.z)+half+19.
                    block=u.SystemLibrary.capsule_trace_single(w,u.Vector(prev.x,prev.y,lift),u.Vector(p.x,p.y,lift),radius,half,*args)
                    if isinstance(block,tuple):block=block[1]
                    if block:errors.append([site,j,i,'block',obj(block)])
                prev=u.Vector(p.x,p.y,ground)
    dump('wild_'+report,dict(samples=n,errors=errors,length=distance/100,radius=radius,half=half))
    print('FEN_SWEEP',report,n,len(errors),errors[:2])
    return len(errors)


def pigments():
    from violet_finishes import coat
    import dress_borpassazh_level as base
    old=base.MAT_DIR
    try:
        # Seed variants share the same weathering texture but vary wax, soot and dampness.
        for key,dark,light,rough in [
            ('WaterOak',(.018,.014,.011),(.094,.073,.043),.51),
            ('SplitAlder',(.039,.022,.014),(.213,.116,.055),.78),
            ('SmokeLarch',(.021,.017,.013),(.104,.076,.056),.69),
            ('LichenTiles',(.022,.023,.014),(.107,.103,.057),.65),
            ('CloveTiles',(.034,.016,.009),(.145,.069,.032),.71),
            ('WaxShakes',(.028,.024,.021),(.127,.109,.081),.58)]:
            art.pal[key]=coat(key,dark,light,True,rough,0.)
            yield
    finally:base.MAT_DIR=old

def clad(i):
    m=lodge(i)
    R=420+22*(i%3);H=327+13*i
    q=random.Random(968+i)
    def p(a,r,z):return r*sin(a),r*cos(a),z
    # Replace the exposed roof with staggered courses of overlapping split shakes.
    roof=['WaxShakes','CloveTiles','LichenTiles','SmokeLarch','WaxShakes'][i]
    def wood(a,b,c):
        return q.choices([a,b,c],[7,2,1])[0]
    for j in range(12):
        t=j*pi/6;a=t+pi/12
        for sign in (-1,1):
            beam(m,'WaterOak',p(a,R,-147),p(a+.23*sign,R+28,-37),16,21)
        for z in [-93,-65,38,52,H-51]:
            ring(m,'PortGreenCopper' if z in (38,-93) else 'SaltOak',p(a,R,z),18,2.4,10)
        for z in [-21,H-22]:
            beam(m,'WaterOak',p(t-pi/12,R+45,z),p(a,R+45,z),21,31)
        if j==0:continue
        w=R*.527
        def tile(k,x,d,z,L,D,h):
            X,Y=turn((x,d),-j*30)
            m.box(k,(X,Y,z),(L,D,h),-j*30)
        window=(j+i)%3!=0
        for l in range(10):
            if window and 3<=l<7:continue
            tile('WaterOak' if l<2 else wood('SplitAlder','SmokeLarch','SaltOak'),0,.966*R+14,H*(l+.5)/10,w-8,11,H/10-1)
        if window:
            for s in (-1,1):
                tile('WaterOak',s*(w*.5-21),R-4,H*.5,42,19,H*.4+6)
                tile('Pitch',s*36,R-8,H*.5,5,12,H*.4)
                for z in [.32,.66]:tile('iron',s*(w*.5-21),R+7,H*z,39,4,6)
            tile('SmokeLarch',0,R+2,H*.29,w+14,43,9)
            tile('WaterOak',0,R-1,H*.73,w+11,31,16)
        else:
            for s in [-1,1]:beam(m,'WaterOak',p(t+s*.236,R+22,25),p(t-s*.236,R+22,H-37),17)
        if j%2==0:
            beam(m,'SmokeLarch',p(a,R,H-106),p(a,R+132,H-17),19)
    for l in range(3+i%2):
        r=(R+156)*(1-l*.72/(2+i%2));z=H+l*149
        count=round(r*2*pi/41)
        for j in range(count):
            a=2*pi*j/count+.176*l
            u=r+q.uniform(33,50)
            v=z-q.uniform(21,32)
            beam(m,wood(roof,'SmokeLarch','WaxShakes'),p(a,u,v),p(a,r-108,z+221),2*pi*(r+18)/count,17)
            if j%3==0:
                x,y,h=p(a,u-3,v)
                m.tube('iron',(x,y,h-3),(x,y,h+9),2.6,2.3,6)
        ring(m,'PortGreenCopper', (0,0,z+43),r-2,5,48)
    return m

def route(k):
    first=k=='marsh';h=villages[k]
    original=load('fen_walks')[k]
    m=Mesh(874 if first else 434);lines=[]
    def walk(a,b,w=261):
        plankway(m,[a,b],w,True,False)
        beam(m,'WaterOak',(*a[:2],a[2]-16),(*b[:2],b[2]-16),w-14,12)
        lines.append([a,b])
    for j,(a,b) in enumerate(original[:19 if first else 12]):
        if j>=(5 if first else 4) and (j-(5 if first else 4))%2:
            lines.append([a,b]);continue
        walk(a,b,331 if not j else 261)
    for j,(a,b)in enumerate(original[19:22] if first else original[12:15]):
        # Keep the landing level until the ramp has cleared the main walk and its pile heads.
        joint=(a[0]+204,a[1],a[2])
        walk(a,joint,367)
        walk(joint,b,367)
        for s in [-1,1]:
            X,Y,z=b
            art.post(m,X,Y+s*164,z+85,z-711)
            for h0 in (19,29,39):ring(m,'SaltOak',(X,Y+s*164,z+h0),21,4,12)
            cable(m,(X,Y+s*164,z+48),(X-330,Y+s*164,z+64),31,4,'SaltOak')
            art.post(m,X-330,Y+s*164,z+71,z-640)
        butt(m,X-126,Y+124,z,32)
        lamp(m,a[0]+219,a[1]-186,h-26,1,'rust')
        if j==1:x=a[0]
    # Open service lane between the cube and river. All four posts outside the walking line.
    walk((x-30,1500,h),(x+1170,1500,h),417)
    plankway(m,[(x+235,1910,h),(x+1170,1910,h)],459,True,False)
    for X in (x+270,x+1120):
        for Y in (1327,2081):
            art.post(m,X,Y,h+434,h-630)
            for s in (-1,1):beam(m,'SplitAlder',(X,Y,h+261),(X+115*s,Y,h+403),15)
    for s in (-1,1):
        for j in range(29):
            X=x+196+j*36
            beam(m,'SmokeLarch' if j%4 else 'WaterOak',(X,1700,h+601),(X,1700+s*445,h+397),37,19)
    for j,y in enumerate(([-3520,-165,3470] if first else [-3150,-350,2260,3550])):
        X=-2080+y*.068 if first else -3080-y*.328
        walk((X,y,h-4),(X+568,y,h-4),421)
        for t in (264,425):
            crate(m,X+t,y+142,h-5,'SplitAlder')
        if j%2:butt(m,X+401,y+142,h+94,36)
        for s in [-1,1]:art.post(m,X+547,y+184*s,h+98,h-530,12)
        for s in (-1,1):
            beam(m,'WaterOak',(X+547,y+184*s,h+92),(X+547,y+93*s,h+92),11)
            art.post(m,X+547,y+93*s,h+97,h-31,9)
        art.lantern(m,X+547,y-182,h+103)
    return m,lines,[*xy(k,(x+722)/100,18.97),h]

def timber():
    boot();before=dirty()
    yield from pigments()
    edits={};lines={};stills={}
    for i in range(5):
        forge('Reedhall'+str(i),clad(i));yield
    data=load('fen')
    for k in villages:
        m,lines[k],stills['W06_'+k+'_Still']=route(k)
        label='SedgeWalk'+k
        forge(label,m);yield
        edits['W06_'+k+'Walk']=(label,'SM_W06_FenWharfMarsh' if k=='marsh' else 'SM_W06_FenTrestleeastbank')
        for i in range(7 if k=='marsh' else 4):
            n=(i+(0 if k=='marsh' else 2))%5
            edits['W06_'+k+'_Lodge'+str(i)]=('Reedhall'+str(n),'SM_W06_BogHall'+str(n))
    names=set(edits)|set(stills)
    cur=current(names);check(cur,names,before)
    for key,(n,old) in edits.items():
        assert cur[key].static_mesh_component.static_mesh.get_name() in (old,'SM_W06_'+n,'SM_W06_TanneryWalk'+key[4:-4]),key
        assert dist(pos(cur[key]),data[key][1])<.5,key
    batch=[]
    for key,(n,old) in edits.items():swap(cur[key],n,batch)
    for key,v in stills.items():
        if dist(pos(cur[key]),v)>.2:
            move(cur[key],v,0);batch.append(cur[key])
    commit(batch,before)
    dump('wild_walks',lines)
    print('FEN_TIMBER',len(batch),dirty()-before)
    yield
    sweep(world,None,'edit')



class Visit(Trial):
    def __init__(self,site=None):
        self.site=site
        super().__init__()
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            if time.monotonic()-self.began>300:raise TimeoutError('PIE lowlands')
            w=test_et20.ws.get_game_world()
            if not w:return
            if not hasattr(self,'test'):self.test=self.walk(w)
            next(self.test);return
        except StopIteration:pass
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
    def walk(self,w):
        for i in range(12):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        report=load('wild_run') if self.site and (src/'wild_run.json').exists() else {}
        for k in ([self.site] if self.site else villages):
            a,b=load('wild_walks')[k][0]
            if self.site=='marsh':a,b=b,a
            A=u.Vector(*pt(*a,sites[k],0));B=u.Vector(*pt(*b,sites[k],0))
            dx,dy=B.x-A.x,B.y-A.y
            L=hypot(dx,dy);dx/=L;dy/=L
            v=hero.character_movement
            v.stop_movement_immediately()
            hero.set_actor_location(A+u.Vector(dx*128,dy*128,h+10),False,True)
            v.set_movement_mode(u.MovementMode.MOVE_FALLING)
            for _ in range(45):yield
            count=sweep(w,k,'pie_'+k,hero)
            start=u.GameplayStatics.get_time_seconds(w);drift=drop=0
            moved=0;last=0;steps=[]
            for i in range(2200):
                p=hero.get_actor_location()
                if i in (0,36,77):
                    print('FEN_STEPS',k,i,xyz(p),str(v.movement_mode),v.max_walk_speed,u.GameplayStatics.is_game_paused(w),u.GameplayStatics.get_time_seconds(w))
                along=(p.x-A.x)*dx+(p.y-A.y)*dy
                cross=(p.y-A.y)*dx-(p.x-A.x)*dy
                steps.append([along,cross,p.z,str(v.movement_mode)])
                drift=max(drift,abs(cross));drop=max(drop,A.z+h-p.z)
                if along>=L-170 or abs(cross)>156 or drop>70:break
                if along>moved+10:moved=along;last=i
                if i-last>80 or u.GameplayStatics.get_time_seconds(w)-start>53:break
                steer=max(-.43,min(.43,cross/132))
                hero.add_movement_input(u.Vector(dx+dy*steer,dy-dx*steer,0),1.,True)
                yield
            v.stop_movement_immediately()
            report[k]=dict(scanErrors=count,covered=round((along-128)/100,2),drift=round(drift,1),drop=round(drop,1),success=bool(along>=L-170 and drift<156 and drop<70))
            print('FEN_WALK',k,report[k])
            dump('wild_steps_'+k,steps)
            dump('wild_run',report)



def lily(seed):
    m=Model(seed);q=m.r
    for j in range(9):
        r=q.uniform(10,25);x=q.uniform(-92,92);y=q.uniform(-66,66);z=q.uniform(-.6,.6)
        az=2*pi*q.random()
        leaf=q.choice([rgb(88,101,49),rgb(126,115,48),rgb(79,98,58),rgb(106,77,39)])
        def edge(i):
            a=az+(2*pi-.35)*i/14
            f=r*q.uniform(.9,1.08)
            return x+f*cos(a),y+f*sin(a),z+q.uniform(.6,2.4)
        l=edge(0)
        for i in range(1,15):
            e=edge(i)
            m.face([(x,y,z),e,l],scaled(leaf,q.uniform(.85,1.15)),normal=(0,0,1));l=e
        if j==0:
            for i in range(8):
                a=i*.785
                def p(d,t,h):return x+cos(a)*d-sin(a)*t,y+sin(a)*d+cos(a)*t,z+h
                m.face([p(0,0,2),p(4,2,6),p(7,0,9),p(4,-2,6)],rgb(213,158,76))
    return m

def margins():
    before=dirty()
    mats={False:u.load_asset('/Game/HOE/World/West/Ashwood/M_W05_Timber')}
    old=wood.dest
    try:
        wood.dest=dest
        if not eal.does_asset_exist(dest+'/SM_W06_SmallCup'):
            lily(606).publish('SmallCup',mats,'SM_W06_')
    finally:wood.dest=old
    yield
    data=load('wild_banks')
    spec={'Boulders':(419,'Slate0 Slate1 @Gravel'),'Mossrock':(321,'Felt Felt Slate0'),
          'Rush':(347,'@Cattails @Sedge @Cattails'),'Damp':(255,'Brake @Sedge Ling1 Brake'),
          'Clumps':(282,'Briar0 Briar1 Buttons'),'Deadfall':(487,'BogPine0 BogPine1'),
          'Riparian':(1582,'Nurse Chalice Clasp Saddle FanHigh'),'Russet':(184,'Buttons Buttons Ling1'),'Floats':(237,'SmallCup')}
    hits=0
    for kind,items in data.items():
        if kind=='Floats':continue
        for i,row in enumerate(items):
            x,y,z=row[:3]
            if min(hypot(x-sites[k][0],y-sites[k][1])for k in villages)>42800:continue
            hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+302),u.Vector(x,y,z-86),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(hit,tuple):hit=hit[1]
            if not hit:continue
            info=hit.to_tuple()
            comp=next((v for v in info if isinstance(v,u.PrimitiveComponent)),None)
            if comp and any(s in comp.get_owner().get_actor_label() for s in ('Peat','Scroll','Landscape','Shoal')):
                row[2]=round(info[4].z-(19 if kind in ('Mossrock','Boulders','Riparian') else 6),2)
                hits+=1
            if i%420==419:yield
    print('FEN_SNAPPED',hits)
    yield from scatter('WetLips','wild_lips',data,spec,before,{'Riparian','Deadfall'})


def soil():
    from sculpt_w05_basin import owner,lib
    land,fam=owner()
    p,r=test_et20.ws.get_level_viewport_camera_info()
    print('FEN_LOC',xyz(p),r.pitch,r.yaw,len(fam),dirty())
    print('FEN_TILE',[(a.get_name(),k.split('/')[-1])for k,a in fam.items() if '_504_8_12' in a.get_name()])
    data={}
    for k in ('heath','ruins','weigh','synod'):
        for x,y in [(0,0),(-20,-8),(20,0),(50,20),(90,-55),(-18,50),(5,-28)]:
            X,Y=xy(k,x,y)
            hit=u.SystemLibrary.line_trace_single(world,u.Vector(X,Y,26000),u.Vector(X,Y,-5500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(hit,tuple):hit=hit[1]
            if hit:
                info=hit.to_tuple()
                comp=next((v for v in info if isinstance(v,u.PrimitiveComponent)),None)
                data[k+str((x,y))]=[int(info[4].z),comp.get_owner().get_actor_label() if comp else '',int(height(k,x,y))]
    dump('wild_top',data)
    for a in actors.get_all_level_actors():
        if isinstance(a,u.PCGVolume):
            p,e=a.get_actor_bounds(False)
            if abs(p.x+851000)<e.x+18200 and abs(p.y-981000)<e.y+30000:
                print('FEN_OVERLAP',a.get_actor_label())
    yield

def mouth_samples():
    from sculpt_w05_basin import owner,lib
    land,fam=owner()
    data={};pts=[]
    for lo,hi in [((-852000,956800),(-840000,966400)),((-868800,974400),(-842400,1010400))]:
        for x in range(lo[0],hi[0]+1,800):
            for y in range(lo[1],hi[1]+1,800):
                pts.append([x,y])
    before=dirty()
    vals=lib.sample_saved_landscape(land,[u.Vector2D(x,y) for x,y in pts])
    # GetHeightDataFast marks the proxies it reads. No yields and no edits in this interval.
    assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
    for k in (dirty()-before)&set(fam):assert assets.set_dirty_flag(fam[k],False)
    dump('wild_probe',[[x,y,z]for (x,y),z in zip(pts,vals)])
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        if not c.static_mesh or not c.get_owner() or c.get_owner().get_world()!=world or c.get_instance_count()<1:continue
        mid,e,r=u.SystemLibrary.get_component_bounds(c)
        if abs(mid.x+855600)>e.x+18800 or abs(mid.y-984000)>e.y+30000:continue
        ids=c.get_instances_overlapping_box(u.Box(min=u.Vector(-870000,956000,-6000),max=u.Vector(-839500,1010500,0)),True)
        if not ids:continue
        key=c.get_owner().get_actor_label()+'__'+c.static_mesh.get_name()
        rows=data.setdefault(key,[])
        for i in ids:
            v=c.get_instance_transform(i,True)
            if isinstance(v,tuple):v=v[1]
            rows.append([*xyz(v.translation),*xyz(v.scale3d)])
    dump('wild_overlap',data)
    print('FEN_SAMPLES',len(vals),len(data),sum(map(len,data.values())))


def inspectpacks():
    from sculpt_w05_basin import owner
    land,fam=owner();d=dirty()
    print('FEN_DIRTY',len(d),len(d&set(fam)),[n for n in dir(land.get_package()) if 'dirty' in n])
    print('FEN_UNSAVED',[a.get_actor_label() for a in actors.get_all_level_actors() if a.get_package().get_path_name() in d][:5])
    v=current({'Nature_West'})['Nature_West'];c=v.get_editor_property('pcg_component');g=c.get_graph()
    print('FEN_NATURE',g.get_path_name())
    for n in g.get_editor_property('nodes'):
        if str(n.get_editor_property('node_title')) not in ('Trees','Grass','FarForest'):continue
        s=n.get_settings()
        print('FEN_BIOMES',str(s.get_class().get_name()),[x for x in dir(s) if 'biome' in x or 'map' in x])


def estuary():
    from build_west_watershed import bake
    import build_west_watershed as kit
    assert (src/'wild_cut.json').exists()
    before=dirty()
    upstream=current({'West_River_40','West_River_37'})
    rows=[]
    previous=kit.src,kit.dest
    try:
        kit.src=src;kit.dest=dest
        for row,index in zip(load('wild_mesh')[:2],(40,37)):
            name=row['name'][4:]
            original=upstream['West_River_'+str(index)]
            assert dist(pos(original),row['center'])<.5
            if not eal.does_asset_exist(dest+'/SM_'+row['name']):
                bake(row,original.static_mesh_component.get_material(0))
            rows.append((name,name,row['center'],0,False))
            yield
    finally:kit.src,kit.dest=previous
    yield from make(rows,before,'delta')
    names={'W06_'+k for k,*_ in rows}
    cur=current(names)
    batch=[]
    for key in names:
        a=cur[key];c=a.static_mesh_component
        a.modify();c.modify();c.set_cast_shadow(False);c.set_editor_property('affect_distance_field_lighting',False)
        c.set_editor_property('ld_max_draw_distance',0.)
        if a.get_editor_property('is_spatially_loaded'):a.set_editor_property('is_spatially_loaded',False)
        batch.append(a)
    commit(batch,before)
    print('FEN_DELTA_WATER',len(batch),dirty()-before)
    yield
    spec={'Stone':(468,'Slate0 Slate1 @Gravel'),'Bunch':(310,'@Cattails @Sedge Brake'),'Moss':(365,'Felt Felt Slate0'),'Fens':(321,'Brake @Sedge Buttons'),'Tangles':(341,'Briar0 Briar1 Ling1'),'Grove':(1500,'Saddle Clasp FanHigh Chalice')}
    yield from scatter('SporeEstuary','wild_estuary',load('wild_shore'),spec,before,{'Grove'})


def bird(name,target,eye,fov=74):
    def rel(p):
        x,y,z=p
        return (x-sites['marsh'][0])/100,(y-sites['marsh'][1])/100,(z-villages['marsh'])/100
    return (name,'marsh',rel(eye),rel(target),fov)
def views():
    yield from frames('',[
        bird('Confluence',(-846330,962305,-4159),(-840600,969000,786),74),
        bird('WestMouth',(-853900,992122,-4430),(-867200,1016920,11051),74),
        bird('SeaLink',(-851200,978120,-4450),(-825320,1005170,26850),82),
        bird('Foreshore',(-857988,1000011,-4480),(-852700,1006312,-698),81),
        bird('Croft',(-1043962,581657,7950),(-1041770,586250,9398),80),
        bird('Cape',(-1356100,617600,-740),(-1356380,621900,-880),80)])


def inspectwater():
    keys={'W06_Sporerun','W06_ReedEstuary','West_River_37','West_River_40','Sea','Nature_West','W06_PCG_Bends','W06_PCG_TideLine','W06_PCG_TidalMargins','W06_PCG_WetLips','W06_PCG_Riverbanks'}
    for k,obj in current(keys).items():
        if k not in keys:continue
        if isinstance(obj,u.StaticMeshActor):
            c=obj.static_mesh_component
            print('FEN_FLOW',k,c.get_material(0).get_name(),c.static_mesh.get_material(0).get_name(),xyz(obj.get_actor_bounds(False)[0]),c.static_mesh.get_editor_property('nanite_settings').get_editor_property('enabled'))
        else:
            g=obj.get_editor_property('pcg_component').get_graph()
            print('FEN_PCG',k,g.get_name(),sorted({s.get_editor_property('map').get_name() for node in g.get_editor_property('nodes') if isinstance((s:=node.get_settings()),u.HoePlantingSettings) and s.get_editor_property('biomes') & 6}))
    print('FEN_FN',forge.__module__,Mesh.__module__)
    verifydelta()
def verifydelta():
    d=load('wild_delta')
    for section in ['sea','fork']:
        collisions=[];distances=[];bad=[]
        for i,(x,y,z,*_)in enumerate(d[section]):
            h=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+840),u.Vector(x,y,z-1200),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(h,tuple):h=h[1]
            if not h:bad.append(i);continue
            distances.append(z-h.to_tuple()[4].z)
            if distances[-1]<0:
                el=next((v for v in h.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
                collisions.append([i,el.get_owner().get_actor_label() if el else '?'])
        print('FEN_DEPTH',section,len(distances),min(distances,default=None),len(bad),collisions[:2])


def tint_delta():
    import build_west_watershed as bake
    before=dirty()
    labels=['W06_Sporerun','W06_ReedEstuary','W06_Peat_37_2']
    cur=current(set(labels));check(cur,set(labels),before)
    previous=bake.src,bake.dest
    try:
        bake.src=src;bake.dest=dest
        for key,row in zip(labels,load('wild_mesh')):
            a=cur[key];c=a.static_mesh_component
            assert dist(pos(a),row['center'])<.5,(key,pos(a),row['center'])
            assert c.static_mesh.get_name() in ('SM_'+key,'SM_'+row['name'])
            bake.bake(row,c.get_material(0))
            yield
    finally:bake.src,bake.dest=previous
    batch=[]
    swap(cur[labels[-1]],'PeatRace',batch)
    batch.extend(cur[k] for k in labels[:2] if cur[k].get_package().get_path_name() in dirty()-before)
    commit(batch,before)
    yield
    verifydelta()
    print('FEN_TINT',len(batch),dirty()-before)


def mask_delta():
    delta=load('wild_delta')
    pts=[(*delta['fork'][20][:2],3040)]
    for j in [17,47,77,107,137,167,194]:
        x,y,z,r,*_=delta['sea'][j]
        pts.append((x,y,r+2230))
    yield from mask_region('RootBeds','SeaRun','Delta',pts)

def mask_region(old_name,new_name,folder,pts):
    before=dirty()
    parts=current({'Nature_West'})
    a=parts['Nature_West'];c=a.get_editor_property('pcg_component');g=c.get_graph()
    if g.get_name()=='PCG_W06_'+new_name:return
    assert g.get_name()=='PCG_W06_'+old_name and a.get_package().get_path_name() not in before
    def settings(g):
        for node in g.get_editor_property('nodes'):
            s=node.get_settings()
            if isinstance(s,u.HoePlantingSettings) and s.get_editor_property('biomes') & 6:yield s
    path=dest+'/'+folder+'/'
    if not eal.does_directory_exist(path):eal.make_directory(path)
    maps={}
    # Preserve the map asset names for UHoeBiomeMap::Sample's ridge projection.
    for s in settings(g):
        m=s.get_editor_property('map')
        name=m.get_name()
        if name in maps:
            assert maps[name][0]==m;continue
        target=path+name
        if not eal.does_asset_exist(target):
            b=eal.duplicate_asset(m.get_path_name().split('.')[0],target)
            for x,y,r in pts:
                assert b.clear_around(u.Vector2D(x,y),r)
                yield
            assert eal.save_loaded_asset(b,False)
        b=u.load_asset(target)
        assert abs(b.get_ground_z(*xy('heath',0,0))-m.get_ground_z(*xy('heath',0,0)))<.01
        maps[name]=(m,b)
        print('FEN_MASK',name,len(pts))
        yield
    new=path+'PCG_W06_'+new_name
    if not eal.does_asset_exist(new):
        h=eal.duplicate_asset(g.get_path_name().split('.')[0],new)
        for s in settings(h):
            m=s.get_editor_property('map')
            s.set_editor_property('map',maps[m.get_name()][1])
        h.force_notification_for_editor()
        assert eal.save_loaded_asset(h,False)
    h=u.load_asset(new)
    assert all(m.get_editor_property('map')==maps[m.get_editor_property('map').get_name()][1] for m in settings(h))
    a.modify();c.modify();c.set_graph(h)
    for _ in range(10):yield
    commit([a],before)
    print('FEN_SEARUN',h.get_name(),dirty()-before)


def clips():
    from place_w05_detail import groups
    before=dirty();d=load('wild_delta')
    def blocked(x,y):
        if not (-869000<x<-840000 and 957000<y<1009000):return False
        for line in (d['fork'],d['sea']):
            if any((u-x)**2+(v-y)**2<(r+904)**2 for u,v,_,r,*__ in line[::3]):return True
        return False
    keys={'W06_PCG_'+k for k in ('Bends','TideLine','TidalMargins','WetLips','Riverbanks')}
    cur=current(keys)
    for k in sorted(keys):
        v=cur[k]
        c=v.get_editor_property('pcg_component');old=c.get_graph()
        path=dest+'/Delta/PCG_W06_Trim'+k[8:]
        if old.get_path_name().startswith(path):continue
        assert v.get_package().get_path_name() not in before
        count=sum(groups(v).values())
        print('FEN_TRIM_START',k,count)
        removed=0;edits=[]
        for i,node in enumerate(old.get_editor_property('nodes')):
            s=node.get_settings()
            if not isinstance(s,u.PCGCreatePointsSettings):continue
            pts=s.get_editor_property('points_to_create')
            ok=[]
            for pt0 in pts:
                p=pt0.transform.translation
                if not blocked(p.x,p.y):ok.append(pt0)
            if len(pts)!=len(ok):
                removed+=len(pts)-len(ok)
                edits.append((i,ok))
            yield
        if not removed:continue
        assert removed<count and count>0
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
        selected=any(isinstance(n.get_settings(),u.PCGSelectPointsSettings) for n in h.get_editor_property('nodes'))
        while not c.get_editor_property('generated') or not (count-removed<=sum(groups(v).values())<=(count if selected else count-removed)):
            assert time.monotonic()<end,(k,count,removed,sum(groups(v).values()))
            yield
        for _ in range(3):yield
        commit([v],before)
        print('FEN_TRIMMED',k,count,removed,sum(groups(v).values()))
    print('FEN_CLEANUP',dirty()-before)


def tide():
    import dress_borpassazh_level as base
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    name='M_W06_Brackish'
    if eal.does_asset_exist(dest+'/'+name):return u.load_asset(dest+'/'+name)
    prev=base.MAT_DIR
    try:
        base.MAT_DIR=dest;m=base._new_material(name)
    finally:base.MAT_DIR=prev
    pos=e(m,u.MaterialExpressionWorldPosition,-2040,0)
    uv=e(m,u.MaterialExpressionComponentMask,-1780,0,r=True,g=True,b=False,a=False)
    base._link(pos,uv,'')
    tex=u.load_asset('/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq')
    def wave(y,a,b,s,t):
        scale=e(m,u.MaterialExpressionConstant2Vector,-1750,y+110,r=a,g=b)
        grid=op(m,u.MaterialExpressionMultiply,-1520,y,uv,scale)
        pan=e(m,u.MaterialExpressionPanner,-1320,y,speed_x=s,speed_y=t)
        base._link(grid,pan,'Coordinate')
        noise=e(m,u.MaterialExpressionTextureSample,-1120,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(pan,noise,'UVs')
        return op(m,u.MaterialExpressionSubtract,-890,y,(noise,'R'),None,const_b=.5)
    a=wave(-270,.00039,.00082,.011,.035)
    b=wave(60,.00061,.00027,-.015,.009)
    pair=op(m,u.MaterialExpressionAppendVector,-655,40,a,b)
    stream=wave(380,.00097,.0011,.024,-.036)
    c=e(m,u.MaterialExpressionVertexColor,-710,610)
    for y,p,code in [(160,prop.MP_NORMAL,'return float3(Chop.xy*(.16+.21*w)+float2(.21,-.26)*Ripple*w,1.);'),
                     (470,prop.MP_BASE_COLOR,'return lerp(float3(.012,.029,.039),Tint.rgb*(.82+.41*Ripple),w);')]:
        code='float w=smoothstep(-4450.,-4312.,(float)Place.z); '+code
        node=e(m,u.MaterialExpressionCustom,-338,y,code=code,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description='Estuary')
        pins=[]
        inputs=[('Chop',pair),('Ripple',stream),('Tint',c),('Place',pos)]
        for label,_ in inputs:
            pin=u.CustomInput();pin.set_editor_property('input_name',label);pins.append(pin)
        node.set_editor_property('inputs',pins)
        for label,s in inputs:base._link(s,node,label)
        assert link(node,'',p)
    assert link(e(m,u.MaterialExpressionConstant,-221,748,r=.23),'',prop.MP_ROUGHNESS)
    m.set_editor_property('two_sided',True)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def seablend():
    before=dirty();mat=tide()
    yield
    key='W06_ReedEstuary'
    a=current({key})[key]
    assert a.get_package().get_path_name() not in before
    c=a.static_mesh_component;a.modify();c.modify();c.set_material(0,mat)
    commit([a],before)
    print('FEN_BRACKISH',mat.get_name(),dirty()-before)


def willow():
    m=Model(606);q=m.r
    bark=rgb(65,49,33);moss=rgb(91,105,47);rim=rgb(181,116,54)
    a=[(-263,3,14),(-152,13,39),(-37,18,35),(54,14,30),(157,-19,44),(241,-13,28)]
    organ(m,a,[46,57,51,48,38,13],bark,10)
    for j in range(7):
        angle=j*.54
        b=[(x,y+(40-i*3)*cos(angle),z+(41-i*3)*sin(angle))for i,(x,y,z) in enumerate(a)]
        organ(m,b,[5,13,12,11,7,3],scaled(moss if j in (2,3,4) else bark,.74+q.random()*.38),4)
    for s in (-1,1):
        organ(m,[a[3],(92,s*81,68),(105,s*152,77),(158,s*214,38)],[18,10,9,3],bark,6)
    for j in range(13):
        f=j/13
        shell(m,(-170+231*f,-24,36+14*sin(j*2.7)),q.uniform(12,29),j,
            [(.12,-.36,bark),(.82,0,rim),(1,.067,rim),(.79,.21,scaled(rim,.61)),(.1,.26,bark)],10,.77,.13,j)
    return m

def sedge():
    m=Model(883);q=m.r
    for j in range(6):
        x,y=q.gauss(0,47),q.gauss(0,51)
        color=q.choice([rgb(122,82,35),rgb(129,109,48),rgb(80,90,47),rgb(69,92,44)])
        for k in range(15):
            a=2.399*k+j;length=q.uniform(23,66);height0=q.uniform(25,75)
            def p(t,w):
                return x+length*cos(a)*t-sin(a)*w,y+length*sin(a)*t+cos(a)*w,-9+height0*(2.79*t-2.27*t*t)
            for s in (-1,1):
                for i in range(3):
                    t=i/3;u1=t+1/3
                    v=[p(t,0),p(t+.02,s*(2.3+3.1*sin(t*pi))),p(u1,s*(5.2*sin(u1*pi))),p(u1,0)]
                    if i==2:v.pop()
                    for side in [v,v[::-1]]:m.face(side,scaled(color,q.uniform(.75,1.22)),normal=(0,0,1))
    return m
def cover():
    before=dirty();old=wood.dest
    try:
        wood.dest=dest
        for key,m in [('SnagShelf',willow()),('FoxSedge',sedge())]:
            m.publish(key,{False:u.load_asset('/Game/HOE/World/West/Ashwood/M_W05_Timber')},'SM_W06_')
            yield
    finally:wood.dest=old
    spec={'NurseLog':(437,'SnagShelf'),'Copperleaf':(155,'Brake FoxSedge FoxSedge'),'Mounds':(180,'Felt Felt @Pebbles'),'Caps':(150,'Buttons Ling1'),'Reedbed':(192,'@Sedge @Sedge Brake FoxSedge')}
    yield from scatter('WetHollows','wild_hollows',load('wild_cover'),spec,before,{'NurseLog'})
    sweep(world,None,'edit')


def apiary():
    m=Mesh(3166);q=m.rng
    def skep(x,y,r):
        z=height('heath',x/100,y/100)
        t=z+58
        shoe(m,'PortLichen',(x,y,z-15),(r*2.7,r*2.58,57),21,3)
        for s in (-1,1):
            beam(m,'WaterOak',(x+s*r*.69,y-42,z+31),(x+s*r*.69,y+42,z+31),18,44)
        m.box('SplitAlder',(x,y,t-6),(r*2.63,108,11))
        for i in range(12):
            def rad(i):return r*(1-.64*(i/12)**3)
            z=t+i*7
            m.tube('PortDun' if i%3 else 'SplitAlder',(x,y,z),(x,y,z+8),rad(i),rad(i+1),14,'PortDun')
            ring(m,'PortDun',(x,y,z+4),rad(i),2.6,14)
        m.box('Pitch',(x,y+r,t+9),(21,4,8))
        for i in (0,5,9):ring(m,'PortTarOak',(x,y,t+5+i*7),rad(i)+2,2.7,14)
        m.tube('WaterOak',(x,y,t+83),(x,y,t+98),.82*r,5,14,'WaterOak')
        for s in (-1,1):beam(m,'PortTarOak',(x+s*r*.7,y,t+4),(x+s*r*.51,y,t+86),4)
    for i in range(6):
        skep(234+i*190,-636+sin(i*.79)*71,q.uniform(32,44))
        skep(92+i*207,-1301+cos(i*.9)*78,q.uniform(32,42))
    # An open-sided wax shed with a gravity strainer, a hooded kettle and a honey press.
    b=Mesh(558)
    for i in range(26):
        b.box('WaterOak' if i%3 else 'SplitAlder',(-400+32*i,0,-10),(31,684,20))
    for y in (-289,0,289):b.box('WaterOak',(0,y,-42),(844,27,51))
    for x in (-372,0,372):
        for s in (-1,1):
            y=282*s
            art.post(b,x,y,361,-264,18)
            for z in [12,312,329]:ring(b,'iron',(x,y,z),19,3,12)
            beam(b,'WaterOak',(x,y,248),(x,y-s*112,357),21)
            beam(b,'WaterOak',(x,0,550),(x,s*405,301),22)
        beam(b,'SplitAlder',(x,-320,353),(x,320,353),20)
        beam(b,'SmokeLarch',(x,0,351),(x,0,545),17)
    for i in range(10):
        b.box('SmokeLarch' if i%3 else 'SplitAlder',(0,-293,17+i*31),(777,20,29))
    for i in range(7):
        b.box('SmokeLarch',(-386,0,16+i*28),(18,556,27))
    for x in (-282,-161,-43,73,194,315):b.box('PortShipwood',(x,-275,155),(17,19,314))
    for s in [-1,1]:
        for row in range(4):
            for i in range(25):
                x=-460+38*i+row%2*14
                t=99*row
                beam(b,q.choice(['LichenTiles','LichenTiles','SmokeLarch','WaxShakes']),(x,s*t,573-t*.61),(x,s*(t+121),500-t*.61),39,15)
    beam(b,'PortGreenCopper',(-497,0,577),(512,0,577),38,31)
    for j in range(5):b.box('WaterOak',(18,353+j*38,-12-j*17),(225,42,24))
    # Timber screw press and curved coopered receiver.
    for x in (-273,-110):
        b.box('WaterOak',(x,-90,132),(24,28,264))
    for z in (48,244):b.box('SplitAlder',(-191,-90,z),(217,33,26))
    b.tube('PortTarOak',(-191,-90,137),(-191,-90,308),13,13,12)
    for j in range(13):ring(b,'PortDun',(-191,-90,153+j*9),14,3,12)
    b.tube('iron',(-305,-90,284),(-71,-90,284),6,6,9)
    b.tube('SplitAlder',(-191,-90,60),(-191,-90,132),66,69,18,'PortDun')
    for j in [67,113,134]:ring(b,'iron',(-191,-90,j),68,5,16)
    for x in (93,293):
        for y in (-228,-109):b.box('WaterOak',(x,y,46),(12,12,92))
    shoe(b,'SplitAlder',(193,-167,96),(247,157,12))
    for j in range(6):
        x=126+j%3*62;y=-187+j//3*51
        b.tube('PortGreenCopper',(x,y,102),(x,y,137),17,20,12,'PortDun')
        ring(b,'PortDun',(x,y,134),21,2.6)
    for x in (-312,307):butt(b,x,136,0,45)
    art.lantern(b,210,281,263)
    merge(m,b,(-1180,-933,8271),-6)
    for i in range(3):
        x=-2037+q.uniform(-12,12);y=-285-i*186
        crate(m,x,y,height('heath',x/100,y/100)-19,'SplitAlder')
    # A broken, low windbreak facing the prevailing wind, dry stacked.
    for j in range(61):
        if j in range(24,30) or 43<j<47:continue
        x=-2470+j*69;y=-1919+54*sin(j*.172)+.000063*x*x
        z=height('heath',x/100,y/100)
        for i in range(3+(sin(j*.37)>.23)):
            m.box(q.choice(['PortLichen','PortDampStone','PortCinder']),(x+31*(i%2),y+q.uniform(-11,11),z+i*34-31),(q.uniform(66,81),81-i*9,38),q.uniform(-19,15),q.uniform(-12,9))
    return m


def outwork():
    from build_violet_trail import vault
    m=vault(False);q=m.rng
    for i in range(45):
        if 19<i<24 or i in (27,30,40):continue
        x=2693+sin(i*.18)*178-1.11*i*i;y=-i*82
        X,Y=turn((x,y),5)
        z=height('ruins',X/100,Y/100)+3966
        for j in range(2+round(1.6+1.6*cos(i*.23))):
            m.box(q.choice(['PortDampStone','PortCinder','PortLichen']),(x+q.gauss(0,12),y+34*(j%2),z+j*69-61),(182-9*j,q.uniform(72,94),76),q.gauss(0,7),q.gauss(-1,4))
    # Mortared beacon with split stair and iron coal basket.
    b=Mesh(236)
    for i in range(9):
        R=360-11*i
        for j in range(20):
            a=pi*(j+.5*(i%2))/10
            if 1.06<a<2.1 and i>=3:continue
            b.box(q.choice(['PortDampStone','PortLichen','PortSmoke']),(R*cos(a),R*sin(a),i*58-123),(R*.314,145,60),degrees(a)+90)
    b.tube('PortCinder',(0,0,-169),(0,0,338),339,218,23,'PortDampStone')
    for s in (-1,1):
        for j in range(12):b.box('PortDampStone',(s*76,652-j*38,j*28),(152,44,55))
    b.tube('iron',(0,0,333),(0,0,398),127,113,19,'PortGlow0')
    for i in range(17):
        a=i*2*pi/17;beam(b,'iron',(108*cos(a),108*sin(a),370),(171*cos(a),171*sin(a),559),11)
        beam(b,'WaterOak',(23*cos(a),23*sin(a),384),(150*cos(a+.44),150*sin(a+.44),q.randint(463,589)),26)
    for z in [410,494,550]:ring(b,'PortGreenCopper',(0,0,z),112+.34*(z-383),8,24)
    X,Y=turn((2250,-1241),5)
    merge(m,b,(2250,-1241,height('ruins',X/100,Y/100)+3966))
    return m

def uplands():
    boot();before=dirty()
    yield from pigments()
    forge('Waxcroft',apiary())
    yield
    k='W06_Headland';a=current({k})[k]
    # The newer headland has its own gate and raised terrain. Keep them on regional refresh.
    if not a.static_mesh_component.static_mesh.get_name().startswith('SM_W06_CapeGate'):
        assert a.static_mesh_component.static_mesh.get_name() in ('SM_W06_Headland','SM_W06_BeaconArch')
        forge('BeaconArch',outwork())
        yield
        batch=[];swap(a,'BeaconArch',batch);commit(batch,before)
    yield from make([('Waxcroft','Waxcroft',[*xy('heath',0,0),0],0,True)],before,'croft')
    lights({'W06_ApiaryLamp':([*xy('heath',-9.45,-6.14),8558],587.,727.)},before)
    spec={'Heather':(324,'Ling2 Ling3 @Heather Ling2'),'Shingle':(570,'Slate0 Slate1 @Gravel Felt'),'Blackthorn':(319,'Briar0 Briar1 @Briar'),'Blossom':(177,'@Wildflower Ling0 @Heather'),'Oaks':(1464,'#Oak_A #Oak_B #Oak_C'),'Firs':(1500,'@Pine @Pinelet')}
    yield from scatter('NorthBraes','wild_upper',load('wild_hills'),spec,before,{'Oaks','Firs'})
    print('FEN_HILLS',dirty()-before)


def inspect_final():
    verifydelta()
    sweep(world,None,'edit')
    yield from frames('',[
        bird('Apiary',(-1044342,580730,8330),(-1043444,582640,8986),78),
        bird('Press',(-1045142,580724,8427),(-1045074,581710,8554),83),
        bird('Croft',(-1043962,581657,7950),(-1041770,586250,9398),80),
        bird('Cape',(-1356100,617600,-740),(-1356380,621900,-880),80),
        bird('SeaLink',(-851200,978120,-4450),(-825320,1005170,26850),82),
        bird('SeaReach',(-854300,991220,-4410),(-852300,1012000,5111),84)])
    inspectpacks()
class Outlet(Visit):
    def walk(self,w):
        for j in range(10):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        hero.set_actor_location(u.Vector(-854661,994850,-3852),False,True)
        hero.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
        for j in range(67):yield
        ocean,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeSeaVolume)
        d=load('wild_delta')
        seen=[obj.get_actor_label() for obj in u.GameplayStatics.get_all_actors_of_class(w,u.StaticMeshActor) if obj.get_actor_label() in ('West_River_40','West_River_37','W06_Sporerun','W06_ReedEstuary','Sea')]
        result={'surfaces':seen}
        path=[r for r in json.loads((src.parent/'WestSurface'/'lines.json').read_text())['rivers'][37] if r[1]>963400]
        print('FEN_PIE_RIVER',seen,len(path))
        for kind,line in [('fork',d['fork']),('between',path),('sea',d['sea'])]:
            wet=[];errors=[];depths=[]
            for i,(x,y,z,*_) in enumerate(line):
                if kind=='sea':
                    opened=ocean.contains_water(u.Vector(x,y,-4512.))
                    if opened:wet.append(i)
                    if z<-4483:z-=min(68,(-4483-z)*2.65)
                    if opened:z=max(-4500,z)
                h=u.SystemLibrary.line_trace_single(w,u.Vector(x,y,z+1200),u.Vector(x,y,z-1200),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero],u.DrawDebugTrace.NONE,False)
                if isinstance(h,tuple):h=h[1]
                if not h:errors.append([i,'no floor']);continue
                depths.append(z-h.to_tuple()[4].z)
                if depths[-1]<0:
                    el=next((v for v in h.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
                    errors.append([i,el.get_owner().get_actor_label() if el else '?'])
            result[kind]=dict(n=len(line),errors=errors,depth=min(depths,default=None),sea=wet)
            print('FEN_PIE_DEPTH',kind,len(line),len(errors),errors[:2],result[kind]['depth'],wet[:1],wet[-1:])
        dump('wild_outlet',result)


def mudflats():
    before=dirty()
    yield from scatter('Nectar','wild_nectar',load('wild_honey'),{'Lichen':(154,'Felt @Gravel @Pebbles'),'Nectar':(221,'Ling0 Ling1 @Heather @Wildflower @Wildflower')},before,set())
    yield from scatter('SaltReaches','wild_salt',load('wild_beach'),{'ShoreStone':(601,'Slate0 Slate1 @Gravel @Gravel'),'Wrack':(271,'FoxSedge @Sedge @Pebbles'),'Strand':(334,'SnagShelf')},before,{'Strand'})
    key='W06_ApiaryLamp';a=current({key})[key]
    assert a.get_package().get_path_name() not in before
    c=a.get_component_by_class(u.PointLightComponent)
    a.modify();c.modify();c.set_intensity(145.)
    commit([a],before)
    print('FEN_SALTMARSH',dirty()-before)

