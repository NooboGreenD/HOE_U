"""Interactive W06 furniture. Positions are local to the saved house, cm, +X faces desk."""
from build_w06_rooms import buildings,seat,Mesh,shoe,ring,beam,art,init,shots
from violet_core import publish
from place_w06_basin import *
import math, traceback, time, json
from math import cos,sin,pi
scope='W06_Household'
parts=['ValveWheel','DockCoupling','GaugeCase']
def make_models():
    init()
    # Removed from the table by the existing LooseBrass action. Origins at table height.
    m=Mesh(190)
    ring(m,'gold',(0,0,2),10.5,1.8,24)
    for i in range(5):
        a=i*2*pi/5
        beam(m,'copper',(0,0,2),(10*cos(a),10*sin(a),2),2.1)
    m.tube('gold',(0,0,.1),(0,0,6),4,3.8,10)
    m.tube('Pitch',(0,0,6),(0,0,6.1),2,2,6)
    publish(parts[0],m)
    m=Mesh(191)
    for h,H,r,R,t,k in [(0,3,10,10,8,'gold'),(3,12,7,6,16,'copper'),(12,16,8,8,8,'gold'),(16,16.15,5,5,16,'Pitch')]:
        m.tube(k,(0,0,h),(0,0,H),r,R,t)
    for h in [4.5,6.5,8.5,10.5]:ring(m,'gold',(0,0,h),6.6,.57)
    publish(parts[1],m)
    m=Mesh(192)
    m.tube('copper',(0,0,0),(0,0,7),10,10,24)
    m.tube('Shell',(0,0,7),(0,0,7.3),9,9,24)
    ring(m,'gold',(0,0,7.4),9.6,1.2,24)
    for j in range(13):
        t=pi*(.3+1.4*j/12)
        beam(m,'Pitch',(7*cos(t),7*sin(t),7.4),(8.6*cos(t),8.6*sin(t),7.4),.6)
    beam(m,'Wine',(-5,4,7.7),(1,-1,7.7),1)
    m.tube('gold',(0,0,7.4),(0,0,8.2),1.6,1.6,10)
    publish(parts[2],m)
    # Turned shop stool with foot rail and worn leather pad.
    m=Mesh(193)
    for j in range(4):
        t=pi*(.25+j*.5)
        m.tube('SaltOak',(27*cos(t),27*sin(t),0),(17*cos(t),17*sin(t),51),3,4,9)
    ring(m,'copper',(0,0,18),23,2,20)
    for z,r,h,k in [(49,26,6,'Pitch'),(55,25,2,'copper'),(57,24,4,'Wine')]:
        m.tube(k,(0,0,z),(0,0,z+h),r,r-1,24)
    publish('QuayStool',m)
    for i,cloth in enumerate(['Wine','Verdigris','FadedBlue']):
        m=Mesh(204+i)
        seat(m,0,0,0)
        shoe(m,cloth,(2,0,53),(41,47,5),8)
        for y in [-42,42]:
            for x in [75,125]:
                m.tube('Pitch',(x,y,0),(x,y,76),3.7,5.2,9)
                for z in [4,64]:ring(m,'copper',(x,y,z),5.2,1.3,9)
            beam(m,'SaltOak',(75,y,16),(125,y,16),6)
        shoe(m,'Pitch',(100,0,68),(59,92,12),6)
        shoe(m,'SaltOak',(100,0,77),(74,106,7),8)
        shoe(m,cloth,(100,0,81),(63,94,1),6)
        for y in [-22,22]:
            m.box('oak',(70,y,68),(4,40,9))
            m.tube('gold',(68,y,68),(64,y,68),2.4,2.4,9)
        # Bound port register, hand-ruled pages and copper spine.
        for j in [-1,1]:
            m.box('Pitch',(91,-13+j*12,82.5),(35,24,2))
            m.box('Shell',(91,-13+j*11.7,85),(33,22.5,3))
            for t in range(7):
                m.box('Woad',(80+t*3.3,-13+j*12,86.6),(.4,12+(j*t)%6,.2))
        m.box('gold',(91,-13,86.6),(35,.8,.5))
        art.lantern(m,119,30,82)
        publish('ChartDesk'+str(i),m)
        yield

def layout():
    rows=buildings()
    cur=current(set(rows))
    records={}
    for k,(_,mesh,w,d,n,rise) in rows.items():
        a=cur[k]
        assert a.static_mesh_component.static_mesh.get_name()=='SM_W06_'+mesh
        tr=a.get_actor_transform()
        i=int(mesh[-1])
        def station(kind,x,y,z,dx,dy,h,angle=0,furn=None):
            code=k[4:]+'_'+str(j)+'_'+kind
            def add(pre,X,Y,Z,yaw,model=None):
                p=xyz(tr.transform_location(u.Vector(X,Y,Z)))
                records['W06_'+pre+'_'+code]=[pre,p,a.get_actor_rotation().yaw+yaw,model]
            add('Chair',x,y,z+4,angle)
            if furn:add('Furniture',x,y,z,angle,furn)
            t=math.radians(angle)
            v=sum(map(ord,code))
            add('Find',x+cos(t)*dx-sin(t)*dy,y+sin(t)*dx+cos(t)*dy,z+h+.2,angle+v%53-27,parts[v%3])
        for j in range(n):
            z=j*rise
            if j==0:
                if w>400:station('Shop',w-258,17,6,73,-65,90)
                else:station('Counter',w-177,-95,8,82,37,99.5,0,'QuayStool')
                continue
            if j==n-1:
                if w<400:station('Reading',w-175,d-210,z,82,30,81.5,90,'ChartDesk'+str(i%3))
            elif (i+j)%2:station('Trade',w-213,-27,z,73,-65,90)
            else:station('Study',w-215,12,z,73,58,90)
            if w>400:station('Ledger',-182,d-122,z,84,-38,95.95)
    return records

def apply():
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    before=dirty()
    yield from make_models()
    plan=layout()
    (src/'household.json').write_text(json.dumps(plan))
    cur=current(set(plan))
    meshes={m:u.load_asset(dest+'/SM_W06_'+m) for _,_,_,m in plan.values() if m}
    assert all(meshes.values())
    sel=actors.get_selected_level_actors()
    batch=[]
    try:
        for label,(kind,p,yaw,model) in plan.items():
            cls,extra={'Chair':(u.HoeBench,['RoomSeat','TableSeat','SingleChair']),
                       'Find':(u.HoeResourceNode,['LooseBrass']),
                       'Furniture':(u.StaticMeshActor,[])}[kind]
            a=cur.get(label)
            if a:
                assert a.actor_has_tag(scope) and isinstance(a,cls) and math.dist(pos(a),p)<.1,label
                continue
            a=spawn(cls,label,p,yaw)
            a.set_editor_property('tags',[tag,'W06',scope]+extra)
            a.set_folder_path('West/Watershed/W06/Household/'+kind)
            if model:
                c=a.get_component_by_class(u.StaticMeshComponent)
                c.set_static_mesh(meshes[model])
                c.set_relative_scale3d(u.Vector(1,1,1))
                c.set_collision_profile_name('NoCollision' if kind=='Find' else 'BlockAll')
                if kind=='Find':c.set_editor_property('ld_max_draw_distance',4500)
            batch.append(a)
            if len(batch)>=35:
                commit(batch,before);batch=[]
                yield
        commit(batch,before)
        print('HOUSE_SAVED',len(plan),sum(r[0]=='Chair' for r in plan.values()),dirty()-before)
    finally:actors.set_selected_level_actors(sel)

def run(mode):
    if mode=='furnish':yield from apply()
    elif mode=='furntest':
        assert not dirty()
        t=FurnitureTrial()
        while not t.done:yield
    elif mode=='furnviews':yield from views()

    elif mode=='furnporch':yield from terrace()
def views():
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    cur=current(set(buildings()))
    items=[]
    for k,name,x,y,z,yaw,pitch in [
        ('W06_Infill00','reading',27,36,812,38,-21),
        ('W06_Infill00','fitting',60,87,495,-31,-24),
        ('W06_Infill03','bookcase',29,169,490,-36,-21)]:
        a=cur[k]
        items.append(('w06_'+name,xyz(a.get_actor_transform().transform_location(u.Vector(x,y,z))),[pitch,a.get_actor_rotation().yaw+yaw]))
    try:yield from shots(items)
    finally:ws.set_level_viewport_camera_info(loc,rot)



def terrace():
    from place_w06_pass import move
    from build_w06_rooms import apply as update_manifest
    init()
    # Local sill 160 cm above the ward. Nine risers and one deep threshold.
    m=Mesh(623)
    for j in range(9):
        h=160*(9-j)/9
        y=682+53 if not j else 788+32*(j-.5)
        depth=106 if not j else 32
        m.box('Reef',(0,y,(h-18)/2),(292,depth+1,h+6))
        for t in range(3):
            m.box('Bluestone' if (j+t)%3 else 'SaltOak',((t-1)*98,y,h-6),(97.7,depth+1,12))
        for side in (-1,1):
            m.box('Reef',(side*158,y,(h+10)/2),(27,depth+1,h+36))
            if j in (0,4,8):
                m.tube('Pitch',(side*158,y,h+16),(side*158,y,h+107),7,6,10)
                m.tube('copper',(side*158,y,h+104),(side*158,y,h+113),8,7,10)
    for side in (-1,1):
        beam(m,'SaltOak',(side*158,732,266),(side*158,799,251),11)
        beam(m,'SaltOak',(side*158,799,251),(side*158,1033,121),11)
    publish('QuaySteps',m)
    k='W06_Merchant_2_3'
    names={k,'W06_Loft_2_3','W06_Trade_2_3'}|{'W06_LoftLamp_Merchant_2_3_'+str(j) for j in range(3)}
    names.update(b for b in load('household') if '_Merchant_2_3_' in b)
    label='W06_MerchantStoop23'
    cur=current(names|{label})
    before=dirty()
    check(cur,names,before)
    a=cur[k]
    assert all(cur[b].actor_has_tag(tag) for b in names)
    if label in cur:
        assert abs(pos(a)[2]+3435)<1
        return
    assert abs(pos(a)[2]+3595)<1
    tr=a.get_actor_transform()
    delta=tr.transform_location(u.Vector(-190,375,160))-a.get_actor_location()
    goal=a.get_actor_location()+delta
    porch=spawn(u.StaticMeshActor,label,xyz(goal-u.Vector(0,0,160)),a.get_actor_rotation().yaw)
    porch.static_mesh_component.set_static_mesh(u.load_asset(dest+'/SM_W06_QuaySteps'))
    porch.static_mesh_component.set_collision_profile_name('BlockAll')
    for b in names:move(cur[b],xyz(cur[b].get_actor_location()+delta),None)
    commit([cur[b]for b in names]+[porch],before)
    (src/'household.json').write_text(json.dumps(layout()))
    yield from update_manifest()
    print('HOUSE_PORCH',len(names),pos(a),dirty()-before)


