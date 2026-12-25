"""Interiors for the eight W06 shop-house types. Units in centimetres."""
import sys,math,time,importlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from finish_w06_pass import *
from build_w06_approach import Mesh,beam,art,ring,shoe,crate,butt,curved_pipe,init
from build_mole import shots
from w06_infills import tenement
widths=[344,322,369,338,365,333,349,354]
depths=[391,424,385,413,401,419,383,409]
counts=[3,2,3,4,2,3,4,3]
def shell(m,i,j,W,D,wall,trim):
    z=j*332
    for side in (-1,1):
        for flank in (True,False):
            half=D if flank else W
            face=W if flank else D
            def bar(k,u0,u1,h0,h1,deep=28,extra=0):
                if u1-u0<.01:return
                a=(u1+u0)/2;b=side*(face-deep/2+extra)
                m.box(k,(b if flank else a,a if flank else b,z+(h0+h1)/2),
                      (deep if flank else u1-u0,u1-u0 if flank else deep,h1-h0))
            c=half*(.48 if flank else .55)
            r=52 if flank else (61 if i%2 else 50)
            door=not flank and side==1 and j==1 and i in (0,3,5)
            bar(trim,-half-12,half+12,0,22,48,17)
            bar(wall,-half,half,242,332)
            for s in (-1,1):
                a=s*c-r;b=s*c+r
                bar(wall,a,b,0,96)
                bar('SaltOak',a-8,b+8,78,95,48,6)
                bar(wall,*sorted((s*half,s*(c+r))),0,242)
                bar(wall,*sorted((s*(90 if door else 0),s*(c-r))),0,242)
                for x in (a,b):bar(trim,x-6,x+6,91,251,43,4)
                bar(trim,a-6,b+6,241,253,42,3)
                for x in (a+3,b-3):bar('copper',x-2,x+2,89,250,39)
            if door:
                bar('Pitch',-93,93,222,247,38)
                for x in (-89,89):bar('SaltOak',x-5,x+5,20,225,47)
            else:bar('Pitch',-12,12,10,320,43)
            bar(trim,-half,half,301,328,52)
def stairs(m,w,d,z,j,top,rise):
    # Straight stacked runs. The central corridor links the rear and front landings.
    cx=122-w
    if not top:
        for k in range(19):
            y=198-k*22;h=z+rise*(k+1)/19
            m.box('SaltOak',(cx,y,h-10),(154,22.4,20))
            m.box('copper' if k%4==0 else 'Pitch',(cx,y+9,h-.4),(154,4,1.3))
            if k%3==0:
                art.post(m,cx+76,y,h+88,h-11,4)
        for s in [-1,1]:
            beam(m,'Pitch',(cx+s*71,209,z-6),(cx+s*71,-209,z+rise-6),13,24)
        beam(m,'SaltOak',(cx+76,209,z+99),(cx+76,-209,z+rise+99),10)
    if j:
        # Interrupt the floor only above the flight, including its stringers.
        end=cx+84
        for s in [-1,1]:
            m.box('oak',((end-w)/2,s*(d+211)/2,z-11),(w+end,d-211,22))
        m.box('Pitch',((end+w)/2,0,z-15),(w-end,2*d,19))
        for k in range(19):
            p=(w-end)/19
            m.box('SaltOak' if k%4 else 'oak',(end+(k+.5)*p,0,z-4),(p-.6,2*d,8))
        for y in [-211,211]:m.box('Pitch',(cx,y,z-15),(171,9,24))
        for y in [-199,-99,0,99,199]:art.post(m,cx+90,y,z+97,z-6,5)
        beam(m,'SaltOak',(cx+90,204,z+99),(cx+90,-204,z+99),10)
        beam(m,'iron',(cx+90,204,z+48),(cx+90,-204,z+48),5)
        if top:
            for x in range(int(cx-67),int(cx+90),34):art.post(m,x,209,z+94,z-6,4)
            beam(m,'SaltOak',(cx-69,209,z+96),(cx+88,209,z+96),10)


def warehouse_wall(m,w,d,z,wall):
    for s in (-1,1):
        m.box(wall,(s*(w+3),0,z+166),(32,2*d,332))
        for h,v in [(47,94),(280,106)]:
            m.box(wall,(0,s*(d+3),z+h),(2*w,32,v))
        cuts=[-w]+[x for j in [-1,0,1]for x in [j*w*.67-58,j*w*.67+58]]+[w]
        for a,b in zip(cuts[::2],cuts[1::2]):
            m.box(wall,((a+b)/2,s*(d+3),z+160),(b-a,32,134))
        m.box('dark',(0,s*(d+10),z+6),(2*w+88,64,28))
        m.box('dark',(s*(w+10),0,z+6),(64,2*d+88,28))
        for y in [-d*.5,d*.5]:
            m.box('SaltOak',(s*(w-20),y,z+154),(16,192,163))
            m.box('Woad',(s*(w-31),y,z+154),(8,166,135))
            for k in range(5):m.box('gold',(s*(w-37),y+k*20-48,z+119+k*17),(6,26+k*8,6))
def seat(m,x,y,z):
    for a in [-21,21]:
        for b in [-21,21]:m.box('Pitch',(x+a,y+b,z+23),(6,6,46))
    shoe(m,'SaltOak',(x,y,z+47),(55,56,9),9,3)
    for t in [-21,21]:m.box('Pitch',(x-22,y+t,z+74),(7,7,69))
    for k in range(2):m.box('SaltOak',(x-22,y,z+83+18*k),(6,51,13))
def desk(m,x,y,z,trade):
    for a in [-38,38]:
        for b in [-75,75]:m.box('Pitch',(x+a,y+b,z+41),(10,10,82))
    shoe(m,'SaltOak',(x,y,z+84),(103,183,12),11,3)
    if trade:
        for j in range(3):
            ring(m,'copper',(x+7,y-56+j*54,z+94),21,3)
            for k in range(6):
                a=k*pi/3
                beam(m,'iron',(x+7,y-56+j*54,z+94),(x+7+20*cos(a),y-56+j*54+20*sin(a),z+94),3)
    else:
        for j in range(3):m.box('Sailcloth',(x-16,y-34,z+91+2*j),(39,59,1.9),j*7)
        m.tube('iron',(x-26,y+16,z+90),(x-26,y+16,z+106),9,7,10)
        m.tube('gold',(x-26,y+16,z+103),(x-13,y+11,z+137),2,1.4,6)
        art.lantern(m,x+21,y+53,z+91)
    seat(m,x-101,y+4,z)
def library(m,x,y,z):
    m.box('Pitch',(x+21,y,z+107),(9,192,214))
    for s in [-1,1]:m.box('SaltOak',(x,y+95*s,z+107),(52,8,214))
    for j in range(5):
        h=z+8+50*j
        m.box('oak',(x,y,h),(52,190,7))
        if j==4:continue
        for k in range(12):
            b=m.rng.uniform(25,41);v=y-81+14.5*k
            m.box(m.rng.choice(['Wine','Woad','Verdigris','Ochre','Pitch']),(x,v,h+4+b/2),(33,13,b))
            m.box('gold',(x-17,v,h+10),(2,12,2))
def bed(m,x,y,z,cloth):
    shoe(m,'Pitch',(x,y,z+26),(135,222,48),10)
    shoe(m,'Sailcloth',(x,y,z+54),(128,214,21),14)
    shoe(m,cloth,(x,y+27,z+68),(133,151,15),11)
    for dy in [72,82]:m.box('Ochre',(x,y+dy,z+76),(129,5,2))
    shoe(m,'Putty',(x,y-75,z+75),(91,48,22),19)
    for s in [-1,1]:art.post(m,x+65*s,y-107,z+110,z,7)
    m.box('SaltOak',(x,y-106,z+71),(133,13,66))
def range_stove(m,x,y,z):
    m.tube('iron',(x,y,z),(x,y,z+133),42,39,14,'Pitch')
    for h in [9,101,132]:ring(m,'copper',(x,y,z+h),43,5)
    m.box('Pitch',(x-40,y,z+60),(13,58,66))
    for j in (-1,0,1):m.box('light',(x-48,y+j*13,z+56),(5,7,29))
    m.tube('iron',(x,y,z+130),(x,y,z+321),14,14,12)
    for h in [169,302]:ring(m,'gold',(x,y,z+h),17,4)
def fit(m,i,w,d,levels,wall,trim,rise=332):
    for j in range(levels):
        z=j*rise
        stairs(m,w,d,z,j,j==levels-1,rise)
        x=108 if w<400 else 165
        m.tube('iron',(x,10,z+247),(x,10,z+315),3,3,7)
        art.lantern(m,x,10,z+186)
        ring(m,'copper',(x,10,z+244),30,4)
        if j==0:
            if w>400:
                desk(m,w-157,13,6,True)
                library(m,w-85,-238,4)
                crate(m,w-149,258,5,'SaltOak')
                butt(m,w-272,281,5,42)
            continue
        for s in (-1,1):
            m.box('Pitch',(0,s*(d-69),z+289),(2*w-42,19,24))
        # Keep a continuous central route between flights, windows and balcony.
        cloth=['Wine','Woad','Verdigris','Oxblood'][(i+j)%4]
        shoe(m,cloth,(14,0,z+1.6),(173,338,3),24)
        for t in [-1,1]:
            m.box('Ochre',(t*72,0,z+4),(4,277,1.6))
            m.box('Ochre',(14,t*148,z+4),(131,4,1.6))
        if j==levels-1:
            bed(m,w-127,-d+166,z,cloth)
            library(m,w-67,d-164,z)
            range_stove(m,w-98,22,z)
        elif (i+j)%2:
            desk(m,w-112,-31,z,True)
            range_stove(m,w-100,-d+132,z)
            crate(m,w-137,d-131,z,'SaltOak')
        else:
            desk(m,w-114,8,z,False)
            for s in [-1,1]:library(m,w-67,(d-156)*s,z)
        if w>400:
            if j==levels-1:bed(m,w-276,-d+166,z,'FadedBlue')
            desk(m,-81,d-126,z,False)
            library(m,w-59,207,z)
def buildings():
    rows={}
    for j in range(len(load('lofts'))):
        i=(j*5+j//8*2)%8
        rows['W06_Infill%02d'%j]=('CanalHouse%d'%i,'LivedHouse%d'%i,widths[i],depths[i],counts[i],332)
    for k,(n,*_) in load('wards').items():
        if not n.startswith('Gable'):continue
        i=int(n[-1])
        rows[k]=(n,'LivedGable%d'%i,[515,651,459,556][i],[682,538,602,525][i],[3,2,4,3][i],330)
    return rows
def prepare():
    from build_violet_wards import herring
    from violet_core import publish
    init()
    for k in ('Marl','Shale','Sailcloth','Putty','HarbourBrick','Woad'):
        art.pal[k]=u.load_asset(dest+'/M_W06_'+k);assert art.pal[k],k
    for i in range(8):
        tenement(i,sys.modules[__name__])
        print('ROOM_TYPE',i)
        yield
    for i in range(4):
        publish('LivedGable%d'%i,herring(i,sys.modules[__name__]))
        print('ROOM_TYPE',8+i)
        yield
def apply():
    rows=buildings()
    keys={'W06_LoftLamp_'+k[4:]+'_'+str(j) for k,v in rows.items()for j in range(v[4])}
    before=dirty();sel=actors.get_selected_level_actors()
    cur=current(set(rows)|keys)
    check(cur,set(rows),before)
    pending=[];summary={}
    try:
        for k,(old,new,w,d,n,rise)in rows.items():
            a=cur[k];c=a.static_mesh_component
            name=c.static_mesh.get_name()
            assert a.actor_has_tag(tag)and name in ('SM_W06_'+old,'SM_W06_'+new),(k,name)
            mesh=u.load_asset(dest+'/SM_W06_'+new);assert mesh
            if mesh!=c.static_mesh:
                slots={str(s):c.get_material(i)for i,s in enumerate(c.get_material_slot_names())}
                a.modify();c.modify();c.set_static_mesh(mesh)
                c.set_editor_property('override_materials',[])
                for i,s in enumerate(c.get_material_slot_names()):
                    if str(s)in slots and slots[str(s)]:c.set_material(i,slots[str(s)])
                c.set_collision_profile_name('BlockAll')
                pending.append(a)
            summary[k]=[new,pos(a),a.get_actor_rotation().yaw,n]
            for j in range(n):
                label='W06_LoftLamp_'+k[4:]+'_'+str(j)
                if label in cur:continue
                p=a.get_actor_transform().transform_location(u.Vector(108 if w<400 else 165,10,213+rise*j))
                light=spawn(u.PointLight,label,xyz(p))
                l=light.get_component_by_class(u.PointLightComponent)
                l.set_mobility(u.ComponentMobility.MOVABLE)
                l.set_intensity(325. if w<400 else 485.)
                l.set_light_color(u.LinearColor(1.,.627,.346,1.))
                l.set_cast_shadows(False)
                l.set_editor_property('attenuation_radius',392. if w<400 else 482.)
                l.set_editor_property('max_draw_distance',4200.)
                pending.append(light)
            if len(pending)>22:
                commit(pending,before);pending=[];yield
        commit(pending,before)
        (src/'room_houses.json').write_text(json.dumps(summary))
        print('ROOM_APPLIED',len(rows),len(keys),list(dirty()-before))
    finally:actors.set_selected_level_actors(sel)
def stage(mode):
    if mode=='build':
        yield from prepare()
        yield from apply()
    if mode=='apply':yield from apply()
    if mode=='refit':yield from refit()
    if mode=='survey':survey()
    if mode=='views':yield from views()
from math import pi,sin,cos

def views():
    cur=current(set(buildings()))
    items=[]
    for name,k,x,y,z,pitch,yaw in [('room_stairs',0,8,288,165,9,-122),('room_bed',7,-42,278,1160,-10,-59),('room_shop',3,-45,302,497,-11,-56)]:
        a=cur['W06_Infill%02d'%k]
        items.append((name,xyz(a.get_actor_transform().transform_location(u.Vector(x,y,z))),[pitch,a.get_actor_rotation().yaw+yaw]))
    yield from shots(items)
def survey():
    data={}
    for a in actors.get_all_level_actors():
        k=a.get_actor_label()
        if k.startswith('L1_') and '_Room' not in k and isinstance(a,u.StaticMeshActor):
            c=a.static_mesh_component
            if c.static_mesh:
                b=c.static_mesh.get_bounding_box()
                data[k]=[pos(a),a.get_actor_rotation().yaw,xyz(a.get_actor_scale3d()),xyz(b.min),xyz(b.max)]
    (src/'room_bounds.json').write_text(json.dumps(data))

def refit():
    import w06_infills as f
    from place_w06_pass import move
    from violet_sites import xy
    from violet_core import publish
    f.init()
    rows=load('lofts_fit')
    m=Mesh(627)
    for x,y,z,yaw,a,b in rows:
        d=math.hypot(a-x,b-y)
        f.pavement(m,[(x+(a-x)*3.79/d,y+(b-y)*3.79/d),(a,b)],2.97)
    publish('RoomAprons',m)
    apron='W06_ShopAprons'
    changes={}
    for j in [8,17,21,25,26,34]:
        k='W06_Infill%02d'%j
        x,y,z,yaw,*_=rows[j]
        X,Y=xy('harbour',x,y)
        _,_,w,d,n,rise=buildings()[k]
        changes[k]=([X,Y,z],yaw)
        t=math.radians(yaw)
        def local(a,b,h):return [X+a*math.cos(t)-b*math.sin(t),Y+a*math.sin(t)+b*math.cos(t),z+h]
        for l in range(n):changes['W06_LoftLamp_'+k[4:]+'_'+str(l)]=(local(108,10,213+rise*l),None)
        if (j*5+j//8*2)%8 not in (0,3,5) and j%5!=1:
            for s in (-1,1):changes['W06_WindowBox%d_%d'%(j,s)]=(local((w+12)*.55*s,d+57,387),yaw)
    names=set(changes)|{apron}
    cur=current(names);before=dirty()
    check(cur,names,before)
    assert all(cur[k].actor_has_tag(tag)for k in names)
    a=cur[apron];a.modify();c=a.static_mesh_component;c.modify()
    c.set_static_mesh(u.load_asset(dest+'/SM_W06_RoomAprons'))
    for k,(p,yaw) in changes.items():move(cur[k],p,yaw)
    commit([cur[k]for k in names],before)
    path=src/'lofts.json'
    if not (src/'lofts_prev.json').exists():(src/'lofts_prev.json').write_bytes(path.read_bytes())
    path.write_text(json.dumps(rows))
    yield from apply()
    yield from importlib.reload(f).beds()

