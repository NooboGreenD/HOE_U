from w06_clear_roads import *
from build_west_curves import shoe
from place_violet_detail import banks
import struct
from math import sin,cos,radians
def paving():
    before=dirty()
    names=sorted(k for k in load('road_live') if k.startswith(('W06_SaltLane','W06_YardWay','W06_HighRoad','W06_ShopAprons','W06_QuarterWay')))
    cur=current(set(names));check(cur,set(names),before)
    parts=load('clear_paving');assert len(parts)==len(names)
    eal=u.EditorAssetLibrary
    for part in parts:
        path=dest+'/SM_W06_Plinth'+part
        if eal.does_asset_exist(path):continue
        material=u.load_asset(dest+'/M_W06_'+('CourtSetts' if part.startswith('Setts') else 'CarriageStone'))
        assert material
        vert=list(struct.iter_unpack('<fff',(src/(part+'.tri')).read_bytes()))
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=[u.Vector(*p) for p in vert]
        buf.normals=[u.Vector(0,0,1)]*len(vert)
        buf.uv0=[u.Vector2D(x/300.,y/300.)for x,y,z in vert]
        buf.triangles=[u.IntVector(j,j+1,j+2)for j in range(0,len(vert),3)]
        dyn=u.new_object(u.DynamicMesh);dyn.append_buffers_to_mesh(buf,0)
        assert dyn.get_triangle_count()==len(vert)//3
        create=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        create.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,create)
        mesh=u.load_asset(path)
        opt=u.GeometryScriptCopyMeshToAssetOptions()
        opt.replace_materials=True
        opt.new_materials=[material]
        opt.new_material_slot_names=['Flags']
        opt.enable_recompute_normals=False
        opt.enable_recompute_tangents=True
        opt.emit_transaction=False
        u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opt,u.GeometryScriptMeshWriteLOD())
        assert eal.save_loaded_asset(mesh,False)
        yield
    pending=[]
    for part,k in zip(parts,names):
        a=cur[k]
        assert math.dist(pos(a),[-496877,995104,0])<.2,k
        swap(a,'Plinth'+part,pending)
        if a in pending:
            c=a.static_mesh_component;c.set_cast_shadow(False);c.set_editor_property('ld_max_draw_distance',105000.)
    commit(pending,before)
    print('ROAD_FLAGS',len(pending),dirty()-before)
def run(mode):
    if mode=='roadgreen':yield from civicmask()
    if mode=='roaddetail':yield from plate()
    if mode=='roadinfo':
        current({'L1_Chapel_01','W06_GateBed00','Nature_West','AirMast_harbour','AirMast_strait'})
        examine(world,'road_local')
        transient()
        fieldcheck()
    if mode=='roadlocal':
        verifyflowers()
        checkbeds()
        probe(world)
    if mode=='roadkerb':yield from kerbs()
    if mode=='roadmask':yield from filterplants()
    if mode=='roadfinal':yield from finalpics()
    if mode=='roadfix':yield from fix()
    if mode=='roadpave':yield from paving()
    if mode=='roadbeds':yield from gardens()
    if mode=='roadwings':yield from wings()
    if mode=='roadgame':
        trial=Check()
        while not trial.done:yield
    if mode=='roadpics':yield from pics()

def gardens():
    palette();palette2()
    before=dirty()
    for i in range(3):
        m=Mesh(366+i)
        rock=['PortCobble','PortRedEarth','PortDun'][i]
        rad=[48,77,32][i]
        for mat,z,w,d,h,r in [('PortDampStone',5,403,180,52,rad),('PortUmber',29,388,164,18,rad),
                            (rock,39,396,173,16,rad),('PortDampStone',47,401,179,9,rad),
                            (rock,51,399,176,7,rad),('PortUmber',53,356,135,6,rad-19)]:
            shoe(m,mat,(0,0,z),(w,d,h),r,6)
        for side in (-1,1):
            for j in range(-2,3):
                x=j*59.
                m.box(rock,(x,side*90,19),(57.8,9,32))
                if (j+i)%2:
                    ring(m,'PortGreenCopper',(x,side*95,21),10,2,12,'y')
                    m.tube('gold',(x,side*94,21),(x,side*98,21),4,3,7)
        publish('GateBed'+str(i),m)
        yield
    rows={};pts=[];q=Random(395)
    for j,(x,y,z,t) in enumerate(load('clear_beds')):
        X,Y=xy('harbour',x,y)
        rows['W06_GateBed%02d'%j]=['W06_GateBed'+str(j%3),[X,Y,z],t,True]
        c=cos(radians(t));s=sin(radians(t))
        for a in range(-3,4):
            for b in (-1,0,1):
                if q.random()<.1:continue
                dx=a*46+q.uniform(-10,10);dy=b*40+q.uniform(-6,6)
                pts.append((X+dx*c-dy*s,Y+dx*s+dy*c,z+53,t))
    (src/'GateHeather.scroll').write_bytes(b''.join(struct.pack('<ffff',*p) for p in pts))
    manifest={'GateHeather':dict(count=len(pts),lo=[min(c) for c in list(zip(*pts))[:3]],hi=[max(c) for c in list(zip(*pts))[:3]])}
    (src/'gatepcg.json').write_text(json.dumps(manifest))
    import build_w06_relief
    importlib.reload(build_w06_relief).plants('PCG_W06_HeatherBoxes','gatepcg')
    yield from apply_meshes(current(set(rows)),before,rows,'stone_beds')
    key='W06_PCG_StoneFlowers'
    yield from banks(current({key}),before,key,'gatepcg','PCG_W06_HeatherBoxes',2,'gatepcg_saved')
    print('ROAD_FLOWERS',len(pts),len(rows),dirty()-before)

def house_return(key,plan):
    import w06_oldtown as city
    from build_w06_rooms import library
    form,i,side,span,legs=plan
    m=city.dwelling(i,side,[h for h,L in legs])
    a=[320,390,444][i//4];b=[234,302,355][i//4]
    q=Random('court'+key)
    for hand,L in legs:
        # Ridge faces away from the party wall. Windows and entrance turn into the court.
        wing=Mesh(q.randrange(100000))
        w=span/2
        ydir=hand*side
        h=q.randint(297,327)
        rise=int(w*q.uniform(.96,1.26))
        wall=q.choice(['PortLimewash','PortRedEarth','PortDun','PortPewter'])
        oak=q.choice(['PortShipwood','PortUmber','PortTarOak'])
        roof=q.choice(['PortGalena','PortSmoke','PortFired','PortCinder','PortLichen'])
        paint=q.choice(['PortLichen','Wine','PortGreenCopper','PortRedEarth'])
        wing.box('PortDampStone',(L/2,0,-66),(L,span+8,137))
        wing.box(oak,(L/2,0,8),(L,span,13))
        wing.box(wall,(L-13,0,h/2),(26,span,h))
        for s in [-1,1]:
            Y=s*(w-11)
            runs=[(0,L)] if s!=ydir else [(0,L/2-78),(L/2+78,L)]
            for A,B in runs:
                for z,ht,mat,th in [(h/2,h,wall,22),(45,64,'PortDampStone',32),(86,12,oak,34)]:
                    wing.box(mat,((A+B)/2,Y,z),(B-A,th,ht))
                for x in [A+8,B-8]:wing.box(oak,(x,s*w,h/2),(16,19,h))
                if B-A>138:beam(wing,oak,(A+12,s*w,96),(B-12,s*w,h-34),11)
            if s==ydir:
                wing.box(wall,(L/2,Y,(h+233)/2),(156,22,h-233))
                wing.box('Pitch',(L/2,s*w,249),(198,37,18))
                for t in [-1,1]:
                    wing.box(oak,(L/2+79*t,s*w,132),(15,30,236))
                    beam(wing,oak,(L/2+75*t,s*w,197),(L/2+43*t,s*w,247),10)
                art.lantern(wing,L/2+111,s*(w+16),158)
            wing.box(oak,(L/2,s*w,h-12),(L+22,32,28))
            wing.box('PortGreenCopper',(L/2,s*(w+16),h-21),(L+36,11,12))
            for x in range(50,L,91):
                beam(wing,'Pitch',(x,s*w,h-58),(x,s*(w+24),h-12),10)
            wing.face('Pitch',[(0,0,h+rise),(L+17,0,h+rise),(L+17,s*w,h),(0,s*w,h)],(L/2,0,h-140))
            beam(wing,oak,(L+9,0,h+rise+8),(L+9,s*(w+13),h-7),16)
            wing.box(oak,(L+3,s*(w-8),h/2),(19,19,h))
        wing.face(wall,[(L,-w,h),(L,w,h),(L,0,h+rise)],(0,0,h))
        wing.box(oak,(L+4,0,h),(17,span,21))
        beam(wing,oak,(L+6,0,h),(L+6,0,h+rise),15)
        pane(wing,L,0,163,98,126,paint,q.random()<.36)
        for t in [-1,1]:
            for j in range(5):wing.box('PortCobble',(L+4,t*(w-14),28+36*j),(28,33 if j%2 else 47,34))
        tiles=Mesh(q.randrange(10000))
        courses(tiles,L,span,h,rise,29,roof,12)
        merge(wing,tiles,(L*.5,0,0))
        wing.tube('PortGreenCopper',(L-25,-ydir*(w+19),28),(L-25,-ydir*(w+19),h-19),7,8,9)
        for z in [79,232]:ring(wing,'iron',(L-25,-ydir*(w+19),z),9,2,10)
        # Rear workbench, built-in storage and a flue on the outer slope.
        wing.box('HarbourBrick',(L*.27,-ydir*(w-43),h*.5+rise*.52+101),(58,69,h+rise+176))
        wing.box('PortDampStone',(L*.27,-ydir*(w-43),h+rise+169),(75,85,16))
        wing.tube('PortRedEarth',(L*.27,-ydir*(w-43),h+rise+177),(L*.27,-ydir*(w-43),h+rise+230),17,21,10)
        for x in (L-137,L-61):
            for y in (-83,83):wing.box(oak,(x,y,54),(9,9,83))
        shoe(wing,oak,(L-100,0,98),(102,193,10),10)
        for j in range(4):wing.box(paint if j==3 else 'Sailcloth',(L-106,-46,106+5*j),(44,54,5),j*7)
        art.lantern(wing,L-98,63,104)
        if hand>0:
            shelf=Mesh(521);library(shelf,0,0,14);merge(wing,shelf,(59,0,0),180)
        else:
            crate(wing,82,42,14,'SaltOak');butt(wing,82,-65,14,34)
        merge(m,wing,(hand*(a-w),side*b,0),side*90)
    return m

def wings():
    import w06_oldtown
    importlib.reload(w06_oldtown)
    palette();palette2()
    before=dirty();sets=load('clear_wings');old=load('road_town')
    cur=current(set(sets));check(cur,set(sets),before)
    names={k:'CourtHouse'+k for k in sets}
    for k,item in sets.items():
        assert math.dist(pos(cur[k]),old[k][0])<.3
        assert cur[k].static_mesh_component.static_mesh.get_name() in (old[k][4],'SM_W06_'+names[k])
        publish(names[k],house_return(k,item))
        yield
    pending=[]
    for k in sets:
        c=cur[k].static_mesh_component
        materials={str(v):c.get_material(j) for j,v in enumerate(c.get_material_slot_names())}
        swap(cur[k],names[k],pending)
        if cur[k] in pending:
            for j,v in enumerate(c.get_material_slot_names()):
                if str(v) in materials:c.set_material(j,materials[str(v)])
    commit(pending,before)
    print('ROAD_RETURNS',len(pending),dirty()-before)
    yield

def probe(w):
    from collections import Counter
    cur={a.get_actor_label():a for a in u.GameplayStatics.get_all_actors_of_class(w,u.StaticMeshActor)}
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False]
    log=[];counts=Counter()
    def trace(category,start,end):
        counts[category]+=1
        h=u.SystemLibrary.capsule_trace_single(w,start,end,35,86,*args)
        if isinstance(h,tuple):h=h[1]
        if h:
            obj=next((v for v in h.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
            if obj:
                log.append([category,obj.get_owner().get_actor_label(),xyz(start),xyz(end)])
    def line(p,q):
        hit=u.SystemLibrary.line_trace_single(w,p,q,*args)
        if isinstance(hit,tuple):hit=hit[1]
        if hit:
            obj=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
            if obj:return [round(hit.to_tuple()[4].z,2),obj.get_owner().get_actor_label()]
        return [None,'-']
    harbour={}
    for j in range(1,5):
        k='L1_Pier_%02d'%j
        T=cur[k].get_actor_transform()
        pt=lambda x,y,z:T.transform_location(u.Vector(x,y,z))
        for y in [-82,0,82]:
            strip=[line(pt(x,y,190),pt(x,y,-330)) for x in range(-2320,-1129,10)]
            harbour[k+'_'+str(y)]=strip
            for x in range(-2320,-1170,50):
                def z(t):return 65-54*max(0,min(1,(t+2020)/463))+101
                trace('pier',pt(x,y,z(x)),pt(x+50,y,z(x+50)))
    (src/'road_isthmus.json').write_text(json.dumps(harbour))
    print('ROAD_PIER_TEST',[(k,sum(z is None for z,a in row),max((abs(p[0]-q[0]) for p,q in zip(row,row[1:]) if p[0] and q[0]),default=0)) for k,row in harbour.items() if k.endswith('_0')])
    for key,(mode,i,s,span,legs) in load('clear_wings').items():
        T=cur[key].get_actor_transform()
        pt=lambda x,y:T.transform_location(u.Vector(x,y,124))
        a=[320,390,444][i//4];b=[234,302,355][i//4]
        trace('house',pt(a+135,0),pt(0,0))
        if mode=='U':trace('house',pt(0,0),pt(0,s*(b+max(L for _,L in legs)+75)))
        for hand,L in legs:
            x=hand*(a-span);y=s*(b+L/2)
            trace('wing',pt(x-hand*105,y),pt(x+hand*span/2,y))
    temples=[k for k,a in cur.items() if a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name()=='SM_W06_SynodTide']
    print('ROAD_CHURCH_LIVE',temples,len(cur))
    if temples:
        T=cur[temples[0]].get_actor_transform()
        trace('church',T.transform_location(u.Vector(1440,0,149)),T.transform_location(u.Vector(900,0,149)))
    for kind in ['road']:
        points=load('clear_entry')[kind]
        for (x,y,z),(X,Y,Z) in zip(points,points[1:]):
            if y<950500:continue
            d=hypot(X-x,Y-y) or 1
            for t in (0,-135,135):
                dx=t*(y-Y)/d;dy=t*(X-x)/d
                trace(kind+str(t),u.Vector(x+dx,y+dy,z+121),u.Vector(X+dx,Y+dy,Z+121))
    from violet_sites import height
    def point(p):return u.Vector(*xy('harbour',*p),height('harbour',*p)+134)
    lines=load('clear_lines')
    lines.extend(load('clear_extras'))
    for kind,path,width in lines:
        for a,b in zip(path,path[1:]):
            if kind not in ('yard','bend') or not (170<a[0]<220 and -324<a[1]<-260):
                trace(kind,point(a),point(b))
                continue
            # Walk the changing grade in short steps instead of sweeping through a crest.
            n=math.ceil(math.dist(a,b)/.55)
            last=None
            for j in range(n+1):
                p=point([x+(X-x)*j/n for x,X in zip(a,b)])
                z,owner=line(p+u.Vector(0,0,45),p-u.Vector(0,0,330))
                if z and 'Landscape'in owner:p.z=z+124
                if last:trace(kind,last,p)
                last=p
    (src/'road_hits.json').write_text(json.dumps(dict(counts=counts,hits=log)))
    print('ROAD_RUN',sum(counts.values()),len(log),Counter(k for k,a,b,c in log))
class Check(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame==7:
                hero=u.GameplayStatics.get_player_pawn(w,0)
                if hero:hero.set_actor_location(u.Vector(-496889,963911,-3972),False,True)
            if self.frame<50:return
            examine(w,'road_loaded')
            probe(w)
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()

def pics():
    ws=test_et20.ws
    cam=ws.get_level_viewport_camera_info()
    editor.editor_set_game_view(True)
    u.SystemLibrary.execute_console_command(world,'viewmode lit')
    cur=current({'L1_Chapel_01','W06_GateBed00','L1_Pier_02','W06_Close015','W06_Close039','W06_Close054','L1_House_22'})
    def place(label,key,camera,target):
        T=cur[key].get_actor_transform()
        pt=T.transform_location(u.Vector(*camera))
        delta=T.transform_location(u.Vector(*target))-pt
        return (label,xyz(pt),[degrees(atan2(delta.z,hypot(delta.x,delta.y))),degrees(atan2(delta.y,delta.x))])
    try:
        yield from shots([place('ReturnCourt','W06_Close015',(426,-1732,1590),(0,-144,357)),
                          place('ReturnShop','W06_Close039',(-803,1326,1320),(70,210,308)),
                          place('ReturnWalk','W06_Close054',(31,-1266,193),(0,-401,221)),
                          place('ReturnStone','W06_GateBed00',(202,365,161),(0,0,85)),
                          place('ReturnPier','L1_Pier_02',(-973,917,784),(-1844,0,43)),
                          place('ReturnChurch','L1_Chapel_01',(3060,-1370,1140),(322,0,555)),
                          ('ReturnGate',[-496858,954225,-2740],[-13,90]),
                          ('ReturnSquare',[-496899,960430,-3700],[-2,90])])
    finally:ws.set_level_viewport_camera_info(*cam)

def examine(w,name):
    report={}
    for a in u.GameplayStatics.get_all_actors_of_class(w,u.Actor):
        k=a.get_actor_label()
        if k not in ('L1_Chapel_01','W06_GateBed00','AirMast_harbour','AirMast_strait','Nature_West','L1_Warehouse_01','L1_House_07') and not k.startswith('W06_PCG') and math.dist(pos(a),[-506805,973077,-4169])>1480:continue
        row=[a.get_class().get_name(),pos(a),a.is_hidden_ed()]
        for prop in ['is_spatially_loaded','is_editor_only_actor','hidden']:
            try:row.append(a.get_editor_property(prop))
            except:row.append(None)
        if isinstance(a,u.PCGVolume):row.append(a.get_editor_property('pcg_component').get_graph().get_path_name())
        sub={}
        for c in a.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh:continue
            if isinstance(c,u.InstancedStaticMeshComponent):
                sub[c.static_mesh.get_name()]=c.get_instance_count()
            else:sub[c.static_mesh.get_name()]=[xyz(c.get_world_location()),xyz(c.get_world_scale()),str(c.get_collision_profile_name()),c.is_visible()]
        report[k]=[row,sub]
    (src/(name+'.json')).write_text(json.dumps(report))
    print('ROAD_INFO',name,len(report))

def fieldcheck():
    data={}
    for a in actors.get_all_level_actors():
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not c.static_mesh:continue
            k=a.get_actor_label()+'__'+c.static_mesh.get_name()
            ids=set()
            for p in ([-524619,981024,-4150],[-498807,957384,-4150],[-499700,964431,-4140]):
                ids.update(c.get_instances_overlapping_sphere(u.Vector(*p),1090.,True))
            if ids:
                data[k]=[xyz(c.get_instance_transform(j,True).translation) for j in sorted(ids)[:4]]
    (src/'road_flora.json').write_text(json.dumps(data))
    print('ROAD_FLORA',len(data))
    grid={}
    for key in ['AirMast_harbour','AirMast_strait','L1_Warehouse_01','L1_House_07','L1_Chapel_01','W06_Fishers000','W06_Fishers001']:
        a=current({key})[key]
        x,y,z=pos(a)
        pts=[]
        for i in range(-22,23):
            for j in range(-22,23):
                p=u.Vector(x+i*100,y+j*100,-4042)
                h=u.SystemLibrary.capsule_trace_single(world,p,p+u.Vector(0,0,1),44,86,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
                if isinstance(h,tuple):h=h[1]
                if h:
                    obj=next((v for v in h.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
                    if obj and obj.get_owner()==a:pts.append([(p.x+496877)/100,(p.y-995104)/100])
        grid[key]=pts
    (src/'road_facilities.json').write_text(json.dumps(grid))
    print('ROAD_GRID',len(grid))

def fix():
    from build_west_forecourts import lamp
    from violet_core import stonepath
    from build_tide import pavement
    from place_violet import spawn
    import build_w06_approach
    palette();palette2()
    sc=load('clear_entry')
    key='L1_Chapel_01'
    models={'W06_PilgrimsRoad':'GateArrival','W06_CrookedLanes':'MastLane','W06_NetWalk0':'BeaconWest','W06_NetWalk1':'BeaconEast'}
    keys=set(models)|{key}
    cur=current(keys)
    before=dirty();check(cur,keys,before)
    arrival=importlib.reload(build_w06_approach).causeway(sc['road'])
    publish('GateArrival',arrival)
    yield
    paths=load('clear_extras')
    m=Mesh(5139)
    for k,line,w in paths:
        if k!='bend':continue
        stonepath(m,'harbour',line,200*w)
        if w<2:
            for x,y in line[1::2]:lamp(m,x*100+235,y*100,height('harbour',x,y),1,'rust')
    for k,(p,q,y)in load('streets')['moves'].items():
        if not k.startswith('L1_Cabin') or math.dist(p,q)<1700:continue
        x=(q[0]+496877)/100;t=(q[1]-995104)/100
        stonepath(m,'harbour',[(x+cos(radians(y))*d,t+sin(radians(y))*d)for d in [3.7,7,10]],178)
        m.box('Reef',(x*100,t*100,q[2]-146),(790,568,264),y)
    publish('MastLane',m)
    yield
    for i,name in enumerate(['BeaconWest','BeaconEast']):
        m=Mesh(345+i)
        for k,line,w in paths:
            if k=='net' and (line[0][0]>0)==bool(i):pavement(m,line,2*w,w>1.55)
        publish(name,m)
        yield
    # Match the civic paving, leave both intersections open and put lamps outside its edges.
    m=Mesh(1480)
    lights={}
    for j,((x,y),(X,Y)) in enumerate(zip(sc['guild'],sc['guild'][1:])):
        if j>=24:continue
        for sign in (-1,1):
            t=sign*3.65
            d=hypot(X-x,Y-y)
            def point(s):
                a=x+(X-x)*s+t*(Y-y)/d;b=y+(Y-y)*s-t*(X-x)/d
                return a*100,b*100,height('harbour',a,b)+4.4
            beam(m,'PortDampStone' if j%5 else 'PortCobble',point(.014),point(.986),26,5)
            if j in (3,12,21):
                u0,v,h=point(.5)
                x0=u0+29*sign
                shoe(m,'PortCobble',(x0,v,h+13),(78,69,32),12)
                lamp(m,x0,v,h+27,-sign,'rust')
                lights['W06_SeekersLight_%02d_%d'%(j,sign+1)]=[-496877+x0-sign*94,995104+v,h+252]
    publish('SeekersPromenade',m)
    yield
    yield from paving()
    pending=[]
    for k,v in models.items():swap(cur[k],v,pending)
    if cur[key].get_editor_property('is_spatially_loaded'):
        cur[key].modify();cur[key].set_editor_property('is_spatially_loaded',False);pending.append(cur[key])
    commit(pending,before)
    name='W06_SeekersPromenade'
    yield from apply_meshes(current({name}),before,{name:['W06_SeekersPromenade',[-496877,995104,0],0,True]},'guild_footway')
    cur=current(set(lights))
    new=[]
    for label,p in lights.items():
        if label in cur:continue
        a=spawn(u.PointLight,label,p)
        l=a.get_component_by_class(u.PointLightComponent)
        l.set_mobility(u.ComponentMobility.MOVABLE)
        l.set_light_color(u.LinearColor(1.,.565,.244,1.))
        l.set_intensity(43.)
        l.set_cast_shadows(False)
        for prop,value in [('attenuation_radius',613.),('max_draw_distance',9400.),('source_radius',19.)]:
            l.set_editor_property(prop,value)
        new.append(a)
    commit(new,before)
    print('ROAD_AVENUE',len(pending),len(new),dirty()-before)
    yield

def kerbs():
    import w06_oldtown as city
    importlib.reload(city)
    palette();palette2()
    before=dirty();rows={};batches={}
    for typ,a,b in load('clear_kerbs'):
        x,y,z=a;X,Y,Z=b
        key=(int((x+42000)//16200),int((y+43000)//16200))
        batches.setdefault(key,[]).append((typ,a,b))
    for (cx,cy),segments in sorted(batches.items()):
        name='CurbStone%d_%d'%(cx,cy)
        m=Mesh(709+cx*41+cy)
        x0=cx*16200-33900;y0=cy*16200-34900
        for kind,(x,y,z),(X,Y,Z) in segments:
            w,h={'outer':(32,14),'house':(23,10),'bed':(25,12)}[kind]
            length=hypot(X-x,Y-y)
            mat=m.rng.choices(['PortCobble','PortDampStone','Marl','PortPewter'],weights=[55,25,11,9])[0]
            m.box(mat,((x+X)*.5-x0,(y+Y)*.5-y0,(Z+z)*.5+h-10+m.rng.uniform(-.35,.35)),
                   (max(5,hypot(length,Z-z)-.85),w,20),degrees(atan2(Y-y,X-x)),degrees(atan2(Z-z,length)))
        publish(name,m)
        rows['W06_'+name]=['W06_'+name,[-496877+x0,995104+y0,0],0,False]
        yield
    yield from apply_meshes(current(set(rows)),before,rows,'edgestones')
    print('ROAD_KERBS',len(rows),sum(len(s) for s in batches.values()))
    flat=load('clear_props')
    report=load('road_live');report.update(load('road_moves'))
    names={k for k,v in report.items()if 'PortYard'in v[4]}
    for i in range(6):
        for level in ['Set','Slope']:
            m=Mesh(188+i)
            # Uneven terrain only gets a local stone footing. No perimeter around the prop.
            if level=='Slope':shoe(m,'PortCobble',(0,0,-34),(322,352,89),15,4)
            merge(m,city.kiosk(i,False),(0,0,(-[7,7,7,9,7.5,11][i]+2.55) if level=='Set' else 0))
            publish('Civic'+level+str(i),m)
            yield
    cur=current(names);check(cur,names,before)
    pending=[]
    for k in sorted(names):
        a=cur[k]
        i=report[k][4][-1]
        name='Civic'+('Set' if k in flat else 'Slope')+i
        assert a.static_mesh_component.static_mesh.get_name() in (report[k][4],'SM_W06_'+name)
        assert math.dist(pos(a),report[k][0])<.3
    for k in sorted(names):
        name='Civic'+('Set' if k in flat else 'Slope')+report[k][4][-1]
        swap(cur[k],name,pending)
        if len(pending)>=25:commit(pending,before);pending=[];yield
    commit(pending,before)
    print('ROAD_PROPS',len(names),len(flat),dirty()-before)

def filterplants():
    import build_w06_relief
    from place_violet import groups
    pg=importlib.reload(build_w06_relief)
    for key,graph,manifest in [('W06_PCG_StoneFlowers','PCG_W06_HeatherBoxes','gatepcg'),('W06_PCG_Cliffs','PCG_W06_ClearCliffs','civicplants')]:
        before=dirty()
        pg.plants(graph,manifest)
        yield from banks(current({key}),before,key,manifest,graph,2,manifest+'_saved')
        print('ROAD_HORT',key,dirty()-before)
    print('ROAD_CAM',test_et20.ws.get_level_viewport_camera_info())
    yield

def checkbeds():
    d=dirty();info={};instances={}
    for a in actors.get_all_level_actors():
        k=a.get_actor_label()
        if a.get_package().get_path_name() in d:print('ROAD_DIRTY',k,a.get_package().get_path_name())
        for c in a.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh:continue
            mid,e,r=u.SystemLibrary.get_component_bounds(c)
            if abs(mid.x+499145)>e.x+640 or abs(mid.y-964550)>e.y+630 or abs(mid.z+4169)>e.z+110:continue
            mesh=c.static_mesh
            nm=mesh.get_name()
            if isinstance(c,u.InstancedStaticMeshComponent):
                instances[k+'__'+nm]=c.get_instance_count()
            else:info[k+'__'+nm]=[round(e.x),round(e.y),round(e.z)]
    (src/'road_props.json').write_text(json.dumps([info,instances]))
    print('ROAD_BYGUILD',len(info),len(instances))

def verifyflowers():
    from place_violet import groups
    key='W06_PCG_StoneFlowers'
    a=current({key})[key]
    assert a.get_editor_property('pcg_component').get_graph().get_name()=='PCG_W06_HeatherBoxes'
    counts=dict(groups(a))
    assert sum(counts.values())==872 and len(counts)==2
    package=a.get_package().get_path_name()
    assert package==load('gatepcg_saved')['package']
    if package in dirty():commit([a],dirty()-{package})
    (src/'gatepcg_saved.json').write_text(json.dumps(dict(package=package,counts=counts)))
    print('ROAD_HEDGES',counts,dirty())

def finalpics():
    ws=test_et20.ws
    cam=ws.get_level_viewport_camera_info()
    actors.set_selected_level_actors([])
    cur=current({'L1_Chapel_01','W06_GateBed16','L1_Pier_02','W06_Close015','W06_Close039','W06_Close054'})
    def place(label,key,camera,target):
        T=cur[key].get_actor_transform()
        pt=T.transform_location(u.Vector(*camera))
        delta=T.transform_location(u.Vector(*target))-pt
        return (label,xyz(pt),[degrees(atan2(delta.z,hypot(delta.x,delta.y))),degrees(atan2(delta.y,delta.x))])
    try:
        yield from shots([('Polukruzhye',[-493891.66,964949.51,-2221.8],[-30.6,-174.57267]),
                         ('Pilgrims',[-497705,968275,-2221],[-32,-112]),
                         place('Courtyard','W06_Close054',(600,-1665,1810),(0,-198,360)),
                         place('Workshop','W06_Close039',(-914,1590,1431),(0,195,377)),
                         place('Heather','W06_GateBed16',(188,541,219),(0,0,66)),
                         place('Chapel','L1_Chapel_01',(2329,566,2291),(-53,0,489)),
                         place('OakPier','L1_Pier_02',(-973,917,784),(-1844,0,43)),
                         ('CleanGate',[-496858,954225,-2740],[-13,90])])
    finally:
        if math.dist(xyz(cam[0]),[-496889,963911,-3972])<1800:
            ws.set_level_viewport_camera_info(u.Vector(-493891.66,964949.51,-2221.8),u.Rotator(pitch=-30.6,yaw=-174.57267))
        else:ws.set_level_viewport_camera_info(*cam)
    print('ROAD_PHOTOS',dirty())

def transient():
    near={}
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        if not c.static_mesh or not c.get_owner() or c.get_owner().get_world()!=world or c.get_instance_count()<1:continue
        mid,e,r=u.SystemLibrary.get_component_bounds(c)
        if abs(mid.x+499145)>e.x+1080 or abs(mid.y-964550)>e.y+1080:continue
        ids=c.get_instances_overlapping_sphere(u.Vector(-499140,964550,-4150),1350,True)
        if ids:
            near[c.get_owner().get_actor_label()+'__'+c.static_mesh.get_name()]=[len(ids),c.get_path_name()]
    print('ROAD_TRANSIENT',list(near)[:9])
    (src/'road_overlap.json').write_text(json.dumps(near))

def civicmask():
    before=dirty();key='Nature_West'
    cur=current({key})
    check(cur,{key},before)
    a=cur[key];c=a.get_editor_property('pcg_component')
    graph=u.load_asset(dest+'/Pass/PCG_W06_Courts')
    assert graph and c.get_graph().get_name() in ('PCG_West_Pass','PCG_W06_Courts')
    labels=[]
    for node in graph.get_editor_property('nodes'):
        setting=node.get_settings()
        if isinstance(setting,u.HoePlantingSettings) and setting.get_editor_property('map').get_name()=='BM_W06_Courts':
            labels.append(str(node.get_editor_property('node_title')))
    assert sorted(labels)==['HeathPatches','Heather','Meadow'],labels
    if c.get_graph()!=graph:
        a.modify();c.modify();c.set_graph(graph)
        for i in range(10):yield
        commit([a],before)
    print('ROAD_GREENS',labels,dirty())
def details():
    ws=test_et20.ws
    cam=ws.get_level_viewport_camera_info()
    actors.set_selected_level_actors([])
    try:
        yield from shots([('CivicGuild',[-497705,968275,-2221],[-32,-112]),
                          ('CivicCorner',[-493891.66,964949.51,-2221.8],[-30.6,-174.57267]),
                          ('CivicArcade',[-499435,966475,-3864],[-3,-101])])
    finally:ws.set_level_viewport_camera_info(*cam)
    print('ROAD_SHOTS',dirty())

def plate():
    before=dirty()
    rt=u.RenderingLibrary.create_render_target2d(world,1440,810,u.TextureRenderTargetFormat.RTF_RGBA8)
    cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(-497705,968275,-2221),transient=True)
    try:
        cap=cam.capture_component2d
        for key,v in dict(texture_target=rt,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR,capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True).items():cap.set_editor_property(key,v)
        cur=current({'L1_Chapel_01','W06_GateBed16','L1_Pier_02','W06_Close015','W06_Close039','W06_Close054'})
        def at(k,eye,target,fov):
            T=cur[k].get_actor_transform()
            return (xyz(T.transform_location(u.Vector(*eye))),xyz(T.transform_location(u.Vector(*target))),fov)
        plans={
            'StoneGuild':([-497755,968456,-1776],[-499348,964484,-3900],79),
            'StoneJunction':([-493891.66,964949.51,-2221.8],[-497650,965042,-4180],85),
            'StoneCourt':at('W06_Close054',(958,-2225,2130),(0,-198,360),72),
            'StoneCorner':at('W06_Close039',(-914,1590,1431),(0,195,377),78),
            'StoneFlowers':at('W06_GateBed16',(188,541,219),(0,0,66),79),
            'StoneChurch':at('L1_Chapel_01',(2510,1073,2643),(-53,0,640),81),
            'StonePier':at('L1_Pier_02',(-973,917,784),(-1844,0,43),83)}
        for name,(eye,target,fov) in plans.items():
            pp=cap.get_editor_property('post_process_settings')
            pp.set_editor_property('override_auto_exposure_bias',True)
            pp.set_editor_property('auto_exposure_bias',1.45 if name=='StoneGuild' else 3.25)
            cap.set_editor_property('post_process_settings',pp)
            cap.set_editor_property('post_process_blend_weight',1.)
            cap.set_editor_property('fov_angle',fov)
            d=u.Vector(*target)-u.Vector(*eye)
            rot=u.Rotator(pitch=degrees(atan2(d.z,hypot(d.x,d.y))),yaw=degrees(atan2(d.y,d.x)))
            cam.set_actor_location_and_rotation(u.Vector(*eye),rot,False,True)
            for _ in range(13):
                cap.capture_scene()
                yield
            u.RenderingLibrary.export_render_target(world,rt,str(src),name+'View.png')
            print('ROAD_PHOTO',name)
            yield
    finally:
        actors.destroy_actor(cam)
        print('ROAD_PLATES',dirty()-before)
