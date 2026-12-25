"""Port masonry and slate for Province_West, local harbour in centimetres."""
from build_violet_guild import bm,catalog,courses,merge
from build_w06_rooms import Mesh,shoe,ring,beam,art,init,shots,crate,butt
from violet_core import publish
from place_w06_basin import *
import math, json, time, traceback
from math import sin,cos,pi,radians,hypot
def survey():
    data={}
    for a in actors.get_all_level_actors():
        k=a.get_actor_label()
        x,y,z=pos(a)
        if hypot(x+496877,y-995104)>52000:continue
        model=''
        if isinstance(a,u.StaticMeshActor):
            m=a.static_mesh_component.static_mesh
            if m:model=m.get_name()
        o,e=a.get_actor_bounds(False)
        data[k]=[pos(a),a.get_actor_rotation().yaw,xyz(a.get_actor_scale3d()),model,xyz(o),xyz(e)]
    (src/'town_live.json').write_text(json.dumps(data))
    print('TOWN_LIVE',len(data),dirty())
def run(mode):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if mode=='townfish':yield from spits()
    if mode=='townlast':yield from last()
    if mode=='townshore':yield from breakwater()
    if mode=='townstreet':yield from street()
    if mode=='towninspect':inspect()
    if mode=='townfit':yield from fit()
    if mode=='townpics':yield from picture()
    if mode=='townlit':yield from lit()
    if mode=='townstalls':stalls()
    if mode=='townscan' and not (src/'town_live.json').exists():survey()
    if mode=='townmodels':yield from models()
    if mode=='townplace':yield from place()
    if mode=='townviews':yield from views()
    if mode=='towncheck':yield from verify()


def palette():
    init()
    for k in ('Marl','Shale','Sailcloth','Putty','HarbourBrick','Woad'):
        art.pal[k]=u.load_asset(dest+'/M_W06_'+k);assert art.pal[k]
def convert_izba(shut):
    # Reuse the authored room and door openings, including the interaction pivots.
    import copy
    b=copy.deepcopy(catalog['Izba'])
    old=bm.SKIN[b.look]
    try:
        bm.SKIN[b.look]=dict(old,walls=['frame'],chimney='Brick')
        m=bm.shell(b,shut)
    finally:bm.SKIN[b.look]=old
    colors=dict(Stone='Reef',Timber='Pitch',FreshWood='SaltOak',Brass='gold',GreyWood='Shale',PaintCream='Putty',Cream='Putty',Lime='Putty',Brick='HarbourBrick',Patina='Verdigris',Tar='Pitch',WarmGlow='light',Iron='iron',Steel='iron',Glass='Woad',Ashlar='Marl',Wattle='Ochre')
    print('TOWN_COLORS',list(m.parts))
    for k in list(m.parts):
        if k not in art.pal:bm.pour(m,k,colors.get(k,'SaltOak'))
    return m
def pane(m,x,y,z,w,h,coat,lit,sign=1):
    for dx,dy,dz,b,c,f,mat in [(0,0,0,10,w+18,h+23,'Pitch'),(6,0,0,5,w,h,'light' if lit else 'Woad'),
                              (13,0,-h/2-9,34,w+37,10,'Marl'),(9,0,h/2+10,23,w+31,13,'Pitch')]:
        m.box(mat,(x+dx*sign,y+dy,z+dz),(b,c,f))
    for s in [-1,1]:
        m.box('SaltOak',(x+10*sign,y+s*(w/2+4),z),(12,9,h+9))
        m.box(coat,(x+11*sign,y+s*(w/2+21),z),(7,24,h))
        for t in [-1,1]:m.box('iron',(x+16*sign,y+s*(w/2+21),z+t*h*.34),(4,26,4))
    m.box('Pitch',(x+10*sign,y,z),(8,6,h))
    for f in [-.24,.24]:m.box('Pitch',(x+10*sign,y,z+f*h),(8,w,5))
def dwelling(i,court=0,returns=()):
    m=Mesh(7123+i)
    a=[320,390,444][i//4];b=[234,302,355][i//4]
    floors=[1,2,2,3][i%4];h=319*floors+15
    rise=b*[1.27,1.05,1.45,1.14][i%4]
    wall=['Putty','Marl','Ochre','HarbourBrick'][i%4]
    coat=['Verdigris','Wine','SaltOak','FadedBlue'][i%4]
    tile=['Shale','Clay','Bluestone','Oxblood'][i%4]
    m.box('Reef',(0,0,-178),(2*a+12,2*b+12,360))
    m.box('SaltOak',(0,0,5),(2*a,2*b,18))
    for j in range(floors):
        z=14+319*j
        x=a+j*10;y=b+j*8
        k=wall if j else ('HarbourBrick' if i%2 else 'Reef')
        if j:m.box('Pitch',(0,0,z),(2*x+33,2*y+35,29))
        for side in (-1,1):
            linking=not j and side==court and len(returns)==2
            if linking:
                for hand in (-1,1):
                    m.box(k,(hand*(x+84)/2,side*(y-14),z+158),(x-84,28,318))
                    m.box('SaltOak',(hand*83,side*y,z+114),(13,44,228))
                m.box(k,(0,side*(y-14),z+277),(168,28,80))
                m.box('Pitch',(0,side*y,z+237),(192,47,19))
            else:m.box(k,(0,side*(y-14),z+158),(2*x,28,318))
            if side<0 or j:
                m.box(k,(side*(x-14),0,z+158),(28,2*y,318))
            else:
                for s in [-1,1]:m.box(k,(x-14,s*(y+76)/2,z+158),(28,y-76,318))
                m.box(k,(x-14,0,z+279),(28,152,78))
            for s in [-1,1]:
                m.box('Pitch',(x*s,y*side,z+158),(19,19,322))
                pane(m,x*side,s*y*.57,z+159,74 if b<260 else 88,117,coat,(i+j+side+2*s)%5==0,side)
            for t in [-.68,0,.68]:
                if linking and t==0:continue
                m.box('Pitch',(t*x,side*y,z+157),(16,19,315))
            for t in [-1,1]:
                if not j and side==court and t in returns:continue
                part=Mesh(447)
                pane(part,y,0,z+164,92,124,coat,(j+i+t)%6==1)
                merge(m,part,(t*x*.34,0,0),side*90)
                beam(m,'SaltOak',(x*t*.69,y*side,z+39),(x*t*.97,y*side,z+278),15)
            for z0 in [z+27,z+287]:
                if linking and z0==z+27:continue
                m.box('Pitch',(0,side*(y+4),z0),(2*x+16,16,15))
            if j:
                m.box('Pitch',(side*x,0,z+156),(19,15,320))
                for s in (-1,1):beam(m,'Pitch',(side*x,0,z+28),(side*x,s*y*.3,z+292),14)
    # Open ground floor with rear trade counter, storage and ledgers.
    m.box('SaltOak',(-a+115,0,67),(74,2*b-202,102))
    shoe(m,'Pitch',(-a+115,0,122),(102,2*b-173,12),11)
    for n in range(4):m.box(coat,(-a+111,50,131+7*n),(51,33,6),n*4)
    for s in (-1,1):
        crate(m,-a+65,s*(b-92),14,'SaltOak')
        if s!=court or len(returns)<2:butt(m,110,s*(b-67),14,33)
        m.box('Pitch',(a+3,76*s,139),(34,21,252))
        beam(m,'SaltOak',(a+6,s*89,225),(a+98,s*89,265),12)
    m.box('Pitch',(a+3,0,259),(39,203,21))
    for j in range(7):
        beam(m,coat if j%2 else 'Pitch',(a-2,j*31-93,303),(a+123,j*31-93,267),31,11)
    art.lantern(m,a+33,-104,173)
    for y0 in [-1,1]:
        m.tube('Verdigris',(-a+52,y0*(b+23),43),(-a+52,y0*(y+30),h-5),8,8,9)
        for t in range(60,h-20,154):ring(m,'gold',(-a+52,y0*(b+23),t),10,2)
    m.box('Pitch',(0,0,h-4),(2*x+21,2*y+28,25))
    for s in [-1,1]:
        m.face(wall,[(s*x,-y,h),(s*x,y,h),(s*x,0,h+rise)],(0,0,h))
        for t in [-1,1]:
            beam(m,'Pitch',(s*x,t*y,h),(s*x,0,h+rise),17)
        m.box('Pitch',(s*x,0,h+rise*.45),(17,19,rise*.89))
        pane(m,s*x,0,h+rise*.34,71,min(113,rise*.37),coat,i%3==0,s)
        if s>0:
          for sign in (-1,1):
            m.face('Pitch',[(s*x,0,h+rise),(-s*x,0,h+rise),(-s*x,sign*y,h),(s*x,sign*y,h)],(0,0,h-500))
    courses(m,2*x,2*y,h,rise,44,tile,14)
    X,Y=-a*.57,y*.42
    m.box('HarbourBrick',(X,Y,h+rise*.62),(72,76,rise*.94))
    for s in [-1,1]:
        m.tube('Clay',(X+17*s,Y,h+rise*1.1),(X+17*s,Y,h+rise*1.1+47),13,16,9)
    m.box('Reef',(X,Y,h+rise*1.1),(89,92,18))
    return m
def crest(i):
    m=Mesh(321+i)
    # Salt-weathered iron hanging brackets sit outside the porch.
    x=[320,390,444][i//4]
    beam(m,'iron',(x,105,254),(x+179,105,254),7)
    for q in (109,163):beam(m,'copper',(x+q,105,254),(x+q,105,227),3)
    m.box('Pitch',(x+136,105,196),(81,10,63))
    ring(m,'gold',(x+136,105,196),22,3,14,'y')
    for s in (-1,1):beam(m,'gold',(x+122,105,196-13*s),(x+150,105,196+13*s),4)
    return m
def models():
    palette()
    for shut in [True,False]:
        publish('Burgher'+str(int(shut)),convert_izba(shut))
        yield
    for i in range(12):
        publish('Rookery'+str(i),dwelling(i))
        publish('Chandler'+str(i),crest(i))
        print('TOWN_TYPE',i)
        yield


def place():
    import w06_infills,importlib,w06_furniture,build_w06_rooms
    from place_w06_pass import move
    from violet_sites import xy
    palette()
    live=load('town_live');plan=load('town_plan')
    before=dirty();sel=actors.get_selected_level_actors()
    m=Mesh(627)
    for x,y,z,yaw,a,b in plan['lofts']:
        d=hypot(a-x,b-y)
        w06_infills.pavement(m,[(x+(a-x)*3.79/d,y+(b-y)*3.79/d),(a,b)],2.97)
    publish('QuartersAprons',m)
    shifts={}
    for k,(dx,dy)in plan['moves'].items():
        if k.startswith('L1_IzbaShut'):
            keys=[k,'W06_OldRoof_'+k[3:]]
        else:
            keys=[n for n in live if n==k or '_'+k[4:]+'_' in n or n.startswith('W06_WindowBox%d_'%int(k[-2:]))]
        for n in keys:shifts[n]=(dx*100,dy*100,0)
    # Complete the shop sign relocation after raising the stone terrace.
    # The house and its porch were raised before this survey.
    shifts['W06_Arms_2_3']=(-239.8216984,345.268134,160)
    models={'W06_ShopAprons':'QuartersAprons'}
    for k in sorted(live):
        if not k.startswith(('L1_Izba_','L1_IzbaShut_','L1_Cabin_','L1_House_')) or k.count('_')!=2:continue
        if 'Izba' in k:
            models[k]='Burgher'+str(int('Shut'in k))
        else:
            i=(int(k[-2:])*7+int(k[-2:])//4)%4+(4 if 'House'in k else 0)
            models[k]='Rookery'+str(i)
            models['W06_OldRoof_'+k[3:]]='Chandler'+str(i)
    additions={}
    for j,(i,x,y,z,yaw,a,b) in enumerate(plan['houses']):
        k='W06_Close%03d'%j
        additions[k]=('Rookery'+str(i),[*xy('harbour',x,y),z],yaw)
    names=set(shifts)|set(models)
    cur=current(names|set(additions))
    check(cur,names,before)
    meshes={n:u.load_asset(dest+'/SM_W06_'+n) for n in set(models.values())|{v[0]for v in additions.values()}}
    assert all(meshes.values())
    for k in sorted(names):
        a=cur[k]
        if k in models:assert a.static_mesh_component.static_mesh.get_name() in (live[k][3],meshes[models[k]].get_name()),k
        assert math.dist(pos(a),live[k][0])<.3 or (k in shifts and math.dist(pos(a),[v+t for v,t in zip(live[k][0],shifts[k])])<.3),k
    print('TOWN_READY',len(models),len(shifts),len(additions))
    batch=[]
    try:
        for k in sorted(names):
            a=cur[k];changed=False
            if k in shifts and math.dist(pos(a),live[k][0])<.3:
                move(a,[v+t for v,t in zip(live[k][0],shifts[k])],None);changed=True
            if k in models:
                c=a.static_mesh_component
                mesh=meshes[models[k]]
                if c.static_mesh!=mesh:
                    a.modify();c.modify();c.set_static_mesh(mesh)
                    c.set_editor_property('override_materials',[])
                    c.set_collision_profile_name('BlockAll' if k.startswith('L1_') else 'NoCollision')
                    changed=True
            if changed:batch.append(a)
            if len(batch)>=24:
                commit(batch,before);batch=[]
                yield
        commit(batch,before);batch=[]
        for k,(n,p,y)in additions.items():
            if k in cur:
                assert cur[k].actor_has_tag(tag)and math.dist(pos(cur[k]),p)<.1
                continue
            a=spawn(u.StaticMeshActor,k,p,y)
            c=a.static_mesh_component;c.set_static_mesh(meshes[n]);c.set_collision_profile_name('BlockAll')
            batch.append(a)
            if len(batch)>=20:
                commit(batch,before);batch=[]
                yield
        commit(batch,before)
        path=src/'lofts.json'
        if not (src/'lofts_oldtown.json').exists():(src/'lofts_oldtown.json').write_bytes(path.read_bytes())
        path.write_text(json.dumps(plan['lofts']))
        (src/'household.json').write_text(json.dumps(w06_furniture.layout()))
        yield from build_w06_rooms.apply()
        yield from importlib.reload(w06_infills).beds('PCG_W06_Quarters')
        print('TOWN_SAVED',len(models),len(shifts),len(additions),dirty()-before)
    finally:actors.set_selected_level_actors(sel)


def kiosk(i,plinth=True):
    m=Mesh(904+i)
    if plinth:
        for j in range(8):m.box('SaltOak',((j-3.5)*39,0,-12),(38,346,45))
        for s in (-1,1):
            m.box('Pitch',(0,s*142,-36),(315,26,63))
    if i<3:
        # Battered fish and cloth stalls with raised canvas fronts.
        for s in (-1,1):
            for t in (-1,1):
                m.tube('Pitch',(s*110,t*148,7),(s*110,t*148,249+s*23),7,8,7)
            beam(m,'SaltOak',(s*110,-170,248+s*23),(s*110,170,248+s*23),12)
        for t in range(11):
            a=(t-5)*31;c='Sailcloth' if t%2 else ['Wine','Woad','Verdigris'][i]
            beam(m,c,(-136,a,222),(0,a,238),31,5)
            beam(m,c,(0,a,238),(144,a,281),31,5)
            m.box(c,(145,a,267),(6,31,31))
        for t in [-124,0,124]:
            m.box('Pitch',(61,t,54),(77,16,94))
        shoe(m,'SaltOak',(62,0,103),(93,289,11),9)
        for j in [-1,0,1]:
            if i==0:
                butt(m,68,j*89,109,26)
            elif i==1:
                for t in range(4):m.tube(['Wine','Sailcloth','Ochre','Woad'][t],(29,88*j+17*(t-1.5),120),(92,88*j+17*(t-1.5),120),9,9,10,'Pitch')
            else:
                for t in range(4):ring(m,'copper',(63,j*86,113+t*7),32,4,16)
        art.lantern(m,115,131,173)
        crate(m,-76,82,11,'oak')
    elif i==3:
        # Handcart with spoked wheels and sprung shafts.
        for s in (-1,1):
            ring(m,'Pitch',(-30,s*92,73),56,7,22,'y')
            ring(m,'iron',(-30,s*92,73),61,3,22,'y')
            for j in range(10):
                t=j*pi/5
                beam(m,'SaltOak',(-30,s*92,73),(-30+54*cos(t),s*92,73+54*sin(t)),5)
            beam(m,'Pitch',(-122,s*57,78),(162,s*57,47),9)
            for h in range(3):m.box('SaltOak',(-30,s*78,101+18*h),(193,9,17))
        m.box('Pitch',(-30,0,85),(196,168,12))
        butt(m,-63,0,91,36)
        butt(m,20,19,91,29)
    elif i==4:
        # District water pump, flanged supply and catch basin.
        shoe(m,'Reef',(28,0,38),(187,159,61),37)
        shoe(m,'Bluestone',(28,0,70),(154,122,6),25)
        m.tube('Verdigris',(-89,0,8),(-89,0,247),29,19,14)
        for z in range(51,250,57):ring(m,'copper',(-89,0,z),30,4)
        m.tube('copper',(-89,0,181),(23,0,181),11,11,12)
        m.tube('copper',(22,0,181),(22,0,141),11,14,12)
        beam(m,'iron',(-89,0,240),(-141,0,128),11)
        art.lantern(m,-89,0,249)
        butt(m,61,122,11,27)
    else:
        for i in [-1,0,1]:
            butt(m,-71,i*94,11,37)
            crate(m,55,i*101,11,'SaltOak')
        for h in range(3):ring(m,'Ochre',(54,0,131+h*6),37,4,16)
    return m
def street():
    import w06_infills
    from violet_sites import xy
    from place_violet_detail import apply_meshes
    palette()
    plan=load('town_plan')
    before=dirty();sel=actors.get_selected_level_actors()
    rows={}
    for i in range(6):
        publish('PortYard'+str(i),kiosk(i))
        yield
    for j,(i,x,y,z,yaw)in enumerate(plan['props']):
        rows['W06_StreetLife%03d'%j]=['W06_PortYard'+str(i),[*xy('harbour',x,y),z],yaw,True]
    for j in range(5):
        m=Mesh(842+j)
        for i,a,b in plan['roads']:
            if i==3+j:w06_infills.pavement(m,[a,b],3.7,True)
        for i,x,y,z,t,a,b in plan['houses'][j::5]:
            d=[3.2,3.9,4.44][i//4]
            w06_infills.pavement(m,[(x+d*cos(radians(t)),y+d*sin(radians(t))),(a,b)],2.55)
        n='QuarterWay%d'%j
        publish(n,m)
        rows['W06_'+n]=['W06_'+n,[*xy('harbour',0,0),0],0,False]
        yield
    try:
        cur=current(set(rows))
        yield from apply_meshes(cur,before,rows,'streetlife')
        print('TOWN_STREET',len(rows),dirty()-before)
    finally:actors.set_selected_level_actors(sel)



def inspect():
    keys=set(load('town_live'))|{'W06_Close%03d'%j for j in range(len(load('town_plan')['houses']))}
    keys.update(['L1_Chapel_01','L1_Keep_01','L1_RaftOffice_01'])
    cur=current({k for k in keys if k.startswith(('W06_Close','L1_','W06_Infill','W06_Merchant_','W06_AdventurersHall'))})
    report={};blocked=[];ground=[]
    for k,a in cur.items():
        if k not in keys or not k.startswith(('W06_Close','L1_','W06_Infill','W06_Merchant_','W06_AdventurersHall')) or not isinstance(a,u.StaticMeshActor):continue
        c=a.static_mesh_component
        if not c.static_mesh:continue
        model=c.static_mesh.get_name()
        if 'Ship' in model or 'Skiff' in model or 'Pier' in model:continue
        bb=c.static_mesh.get_bounding_box()
        report[k]=[pos(a),a.get_actor_rotation().yaw,xyz(bb.min),xyz(bb.max),model]
        if 'Rookery'not in model:continue
        tr=a.get_actor_transform()
        length=[320,390,444][int(model[-1])//4] if not model.endswith(('10','11')) else 444
        lift={'L1_Cabin_30':153,'L1_Cabin_14':170,'L1_Cabin_12':126}.get(k,0)
        pt=lambda x,y,z:tr.transform_location(u.Vector(x,y,z+lift))
        args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False]
        for x,y,z,X,Y in [(length+(48 if lift else 145),0,124,0,0),(0,0,124,-length+209,0),(0,-102,124,0,102)]:
            hit=u.SystemLibrary.capsule_trace_single(world,pt(x,y,z),pt(X,Y,z),35,90,*args)
            if isinstance(hit,tuple):hit=hit[1]
            if hit:
                obj=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
                if obj:blocked.append((k,x,obj.get_owner().get_actor_label()))
        hit=u.SystemLibrary.line_trace_single(world,pt(length+76,0,130),pt(length+76,0,-500),*args)
        if hit:
            h=round(hit.to_tuple()[4].z-pos(a)[2]-lift)
            if h<-28 or h>46:ground.append((k,h))
    (src/'town_check.json').write_text(json.dumps([report,blocked,ground]))
    print('TOWN_CHECK',len(report),len(blocked),blocked[:4],len(ground),ground[:5],dirty())
def views():
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    cur=current({'W06_Close000','L1_Cabin_01'})
    shots_list=[('town_bay',[-496877,1020700,25400],[-28,-90]),
                ('town_east',[-474155,987700,1357],[-26,-54])]
    for k,name in [('W06_Close000','slate'),('L1_Cabin_01','quay')]:
        a=cur[k]
        shots_list.append(('town_'+name,xyz(a.get_actor_transform().transform_location(u.Vector(1840,-874,288))),[8,a.get_actor_rotation().yaw+151]))
    try:yield from shots(shots_list)
    finally:ws.set_level_viewport_camera_info(loc,rot)



def fit():
    from place_w06_pass import move
    import w06_infills,build_w06_rooms,w06_furniture
    palette()
    lifts={'L1_Cabin_30':153,'L1_Cabin_14':170,'L1_Cabin_12':126}
    report=load('town_check')[0]
    for i in range(4):
        publish('RookeryFit'+str(i),dwelling(i))
        yield
    for k,H in lifts.items():
        i=int(report[k][4][-1])
        m=Mesh(873)
        merge(m,dwelling(i),(0,0,H))
        m.box('Reef',(0,0,-328),(645,471,662))
        steps=round(H/17)
        for t in range(steps):
            z=H+14-t*H/steps
            x=352 if t==0 else 384+(t-.5)*29
            w=64 if t==0 else 29
            m.box('Reef',(x,0,(z-25)/2),(w,190,z+26))
            m.box('Marl',(x,0,z-3),(w+3,194,6))
            for s in (-1,1):
                m.box('Pitch',(x,103*s,(z+12)/2),(w,13,z+12))
                if t%3==0 or t==steps-1:m.tube('Pitch',(x,102*s,z),(x,102*s,z+95),6,6,9)
        for s in (-1,1):
            beam(m,'SaltOak',(349,102*s,H+109),(399,102*s,H+92),10)
            beam(m,'SaltOak',(399,102*s,H+92),(384+(steps-1.5)*29,102*s,109+H/steps),10)
        publish('RookeryHill'+k[-2:]+'_'+str(i),m)
        yield
    live=load('town_live');fix=load('town_adjust')
    models={k:'RookeryFit'+n[-1] for k,(_,_,_,_,n)in report.items()if n in ['SM_W06_Rookery'+str(i) for i in range(4)]}
    shifts={}
    for k,h in lifts.items():
        models[k]='RookeryHill'+k[-2:]+'_'+report[k][4][-1]
        l='W06_OldRoof_'+k[3:]
        shifts[l]=[0,0,h]
    for k,p in fix.items():
        delta=[v-u for u,v in zip(report[k][0],p)]
        for n in live:
            if n==k or n=='W06_OldRoof_'+k[3:] or (k=='W06_Infill26' and '_Infill26_'in n):
                shifts[n]=delta
    lofts=load('town_plan')['lofts']
    x,y,z=fix['W06_Infill26']
    lofts[26][:2]=[(x+496877)/100,(y-995104)/100]
    m=Mesh(627)
    for x,y,z,yaw,a,b in lofts:
        d=hypot(a-x,b-y)
        w06_infills.pavement(m,[(x+(a-x)*3.79/d,y+(b-y)*3.79/d),(a,b)],2.97)
    publish('QuartersApronsB',m)
    models['W06_ShopAprons']='QuartersApronsB'
    keys=set(models)|set(shifts)
    cur=current(keys)
    before=dirty()
    check(cur,keys,before)
    batch=[]
    for k in sorted(keys):
        a=cur[k]
        if k in models:
            mesh=u.load_asset(dest+'/SM_W06_'+models[k]);assert mesh
            c=a.static_mesh_component
            if mesh!=c.static_mesh:
                a.modify();c.modify();c.set_static_mesh(mesh)
        if k in shifts:
            orig=live[k][0]
            delta=load('town_plan')['moves']['W06_Infill26'] if 'Infill26' in k else (0,0)
            move(a,[v+d+t for v,d,t in zip(orig,shifts[k],[100*delta[0],100*delta[1],0])],None)
        batch.append(a)
        if len(batch)>=24:
            commit(batch,before);batch=[]
            yield
    commit(batch,before)
    (src/'lofts.json').write_text(json.dumps(lofts))
    (src/'household.json').write_text(json.dumps(w06_furniture.layout()))
    yield from build_w06_rooms.apply()
    print('TOWN_FIT',len(keys),dirty()-before)
    inspect()


def verify():
    import w06_furniture,test_w06_rooms
    assert not dirty(),dirty()
    for C in (test_w06_rooms.Access,w06_furniture.FurnitureTrial):
        t=C()
        while not t.done:yield
        for _ in range(10):yield

def picture():
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    plan=load('town_plan')
    items=[('town_crescent',[-496877,1035200,32400],[-25,-90]),('town_roofs',[-502177,980220,1370],[-21,-71])]
    for k,index in enumerate([1,3,7,9]):
        i,x,y,z,t,a,b=plan['houses'][index]
        items.append(('town_lane'+str(k),[-496877+100*a,995104+100*b,z+270],[11,t+180]))
    try:yield from shots(items)
    finally:ws.set_level_viewport_camera_info(loc,rot)



def stalls():
    from place_w06_pass import move
    from violet_sites import xy
    plan=load('town_plan')
    keys={'W06_StreetLife%03d'%j for j in range(len(plan['props']))}
    cur=current(keys)
    before=dirty();check(cur,keys,before)
    k='W06_StreetLife178';a=cur[k]
    assert a.actor_has_tag(tag)
    x,y=plan['props'][178][1:3]
    X,Y=xy('harbour',x,y)
    target=[X+187,Y+12,pos(a)[2]]
    if math.dist(pos(a),target)>.1:
        assert math.dist(pos(a)[:2],[X,Y])<.1
        move(a,target,None)
        commit([a],before)
    report=load('town_check')[0]
    for k in keys:
        a=cur[k]
        c=a.static_mesh_component;bb=c.static_mesh.get_bounding_box()
        report[k]=[pos(a),a.get_actor_rotation().yaw,xyz(bb.min),xyz(bb.max),c.static_mesh.get_name()]
    (src/'town_stalls.json').write_text(json.dumps(report))
    print('TOWN_FINAL',len(report),dirty())



def lit():
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    sel=actors.get_selected_level_actors()
    try:
        actors.set_selected_level_actors([])

        yield from shots([('port_w06',[-496877,1036300,32900],[-32,-90]),
          ('port_ward',[-502177,980220,1380],[-24,-71]),
          ('port_bazaar',[-478023,986362,-3092],[-9,-56]),
          ('port_avenue',[-513095,986331,-3730],[-3,-126])])
    finally:

        ws.set_level_viewport_camera_info(loc,rot)
        actors.set_selected_level_actors(sel)




def lighttower():
    m=Mesh(937)
    # Tapered blockwork and an open maintenance gallery below the beacon.
    for j in range(23):
        z=j*67
        r=420-6*j
        for n in range(19):
            t=2*pi*(n+(j%2)*.5)/19
            if j in (10,11,18,19) and n%5==1:continue
            k=m.rng.choice(['Reef','Reef','Bluestone','Marl' if j<4 else 'Reef'])
            m.box(k,((r-35)*cos(t),(r-35)*sin(t),z+33),(73,2*(r-1)*math.tan(pi/19),65.7),math.degrees(t))
    m.tube('Pitch',(0,0,-230),(0,0,1540),378,233,32)
    for h,r,k in [(0,443,'Reef'),(279,433,'Reef'),(751,389,'SaltOak'),(1177,347,'Reef'),(1533,363,'Pitch'),(1571,389,'Reef'),(1624,400,'Verdigris')]:
        m.tube(k,(0,0,h-29),(0,0,h+25),r,r-6,32)
    for j in range(20):
        t=2*pi*j/20
        def at(r,h):return r*cos(t),r*sin(t),h
        beam(m,'SaltOak',at(296,1430),at(382,1594),24)
        m.tube('iron',at(373,1641),at(373,1745),6,6,9)
        if j%2==0:
            m.tube('Pitch',at(205,1637),at(205,1996),16,16,10)
            beam(m,'SaltOak',at(205,1900),at(267,1990),14)
    for h in (1692,1748):ring(m,'copper',(0,0,h),373,6,32)
    for h in range(1670,1990,60):ring(m,'gold',(0,0,h),197,8,24)
    m.tube('light',(0,0,1661),(0,0,1977),157,157,24)
    for j in range(8):
        r=279-33*j
        m.tube('Verdigris' if j%3 else 'Pitch',(0,0,1984+j*53),(0,0,2040+j*53),r,r-41,20)
    m.tube('gold',(0,0,2378),(0,0,2601),17,4,10)
    for j in range(9):m.box('SaltOak',(431,18*(j-4),126),(27,17,252))
    for z in [24,128,225]:m.box('iron',(446,0,z),(12,174,11))
    for s in (-1,1):
        m.box('Reef',(432,96*s,144),(59,23,288))
        art.lantern(m,475,s*123,182)
    m.box('Reef',(435,0,266),(63,212,37))
    return m
def net():
    m=Mesh(543)
    for y in [-190,190]:
        m.tube('SaltOak',(0,y,-42),(0,y,244),11,9,10)
        beam(m,'Pitch',(-68,y,0),(0,y,148),12)
        for h in [184,196,208]:ring(m,'Ochre',(0,y,h),13,4,9)
    for i in range(17):
        def p(j,k):
            y=(j-8)*23
            return 15*sin(k*.36+j*.1),y,203-32*sin(j*pi/16)-k*16
        for j in range(8):
            if i<16:
                beam(m,'Ochre' if j==0 else 'Pitch',p(i,j),p(i+1,j+1),1.8)
                beam(m,'Pitch',p(i+1,j),p(i,j+1),1.8)
        if i%2==0:
            x,y,z=p(i,0)
            m.tube('Clay',(x,y-8,z),(x,y+8,z),9,9,8)
    for j in [-1,1]:
        butt(m,107,j*130,0,33)
        for t in range(4):ring(m,'Ochre',(110,j*43,4+t*6),34,3.8,16)
    return m
def spits():
    from violet_sites import xy
    from place_violet_detail import apply_meshes
    from w06_infills import pavement
    palette()
    sc=load('spits')
    sel=actors.get_selected_level_actors()
    before=dirty()
    publish('NetFrame',net());yield
    publish('HeadLight',lighttower());yield
    rows={}
    for i,(name,x,y,z,yaw)in enumerate(sc['items']):
        rows['W06_Fishers%03d'%i]=['W06_'+name,[*xy('harbour',x,y),z],yaw,True]
    for i in range(2):
        m=Mesh(345+i)
        for a,b,w in sc['paths']:
            if (a[0]>0)==bool(i):pavement(m,[a,b],w,w>3.1)
        n='NetWalk%d'%i
        publish(n,m)
        rows['W06_'+n]=['W06_'+n,[*xy('harbour',0,0),0],0,False]
        yield
    try:
        cur=current(set(rows))
        yield from apply_meshes(cur,before,rows,'fishers')
        print('TOWN_FISH',len(rows),dirty()-before)
    finally:actors.set_selected_level_actors(sel)




def last():
    keys={'W06_Fishers%03d'%j for j in range(len(load('spits')['items']))}
    cur=current(keys)
    check(cur,keys,dirty())
    report=load('town_stalls')
    obstacles=[]
    for k in sorted(keys):
        a=cur[k]
        c=a.static_mesh_component;bb=c.static_mesh.get_bounding_box()
        n=c.static_mesh.get_name()
        report[k]=[pos(a),a.get_actor_rotation().yaw,xyz(bb.min),xyz(bb.max),n]
        if 'Rookery' not in n:continue
        L=[320,390,444][int(n.split('Rookery')[-1].replace('Fit',''))//4]
        pt=lambda x,y:a.get_actor_transform().transform_location(u.Vector(x,y,124))
        for p,q in [(pt(L+145,0),pt(-L+209,0)),(pt(0,-102),pt(0,102))]:
            hit=u.SystemLibrary.capsule_trace_single(world,p,q,35,90,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
            if isinstance(hit,tuple):hit=hit[1]
            if hit:
                obj=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
                if obj:obstacles.append((k,obj.get_owner().get_actor_label()))
    (src/'town_all.json').write_text(json.dumps(report))
    print('TOWN_ALL',len(report),len(obstacles),obstacles[:6],dirty())
    ws=test_et20.ws
    loc,rot=ws.get_level_viewport_camera_info()
    sel=actors.get_selected_level_actors()
    try:
        actors.set_selected_level_actors([])
        yield from shots([('Polukruzhye',[-496877,1035200,29000],[-31,-90]),
         ('Fishers',[-484640,1004180,-650],[-20,-34]),
         ('Mole',[-512045,1002765,-2030],[-13,-146])])
    finally:
        ws.set_level_viewport_camera_info(loc,rot)
        actors.set_selected_level_actors(sel)


def breakwater():
    from violet_sites import height
    from place_violet_detail import apply_meshes
    palette()
    before=dirty();sel=actors.get_selected_level_actors()
    rows={}
    for s in (-1,1):
        m=Mesh(852+s);q=m.rng;load_spit=load('spits')['items']
        def boulder(x,y,z,r):
            center=(x,y,z)
            tilt=q.random()*pi
            w=r*q.uniform(.59,1.04)
            h=r*q.uniform(.59,1.45)
            count=q.randrange(6,10)
            levels=[]
            for j,(scale,dz) in enumerate([(1,-1.7),(.98,-.21),(.79,.62),(.53,.86)]):
                rim=[]
                for l in range(count):
                    t=l*2*pi/count+.14*j
                    R=scale*q.uniform(.76,1.13)
                    X,Y=r*R*cos(t)+j*r*.055,w*R*sin(t)
                    rim.append((x+X*cos(tilt)-Y*sin(tilt),y+X*sin(tilt)+Y*cos(tilt),z+h*(dz+q.uniform(-.13,.13))))
                levels.append(rim)
            face=q.choice(['Reef','Reef','Bluestone','Marl','Shale'])
            for j in range(3):
                low,high=levels[j:j+2]
                for l in range(count):
                    m.face('Bluestone' if j==0 else face,[low[l-1],low[l],high[l],high[l-1]],center,q.uniform(.57,.98))
            m.face(face,levels[-1],center,.92)
        # Follow the upper tide line from the inner beach to the outer wall.
        prev=None;run=0
        for j in range(411):
            t=.14+j*(pi-.49)/410
            c,d=cos(t)*s,sin(t)
            def point(r):return 242*s+r*c,r*d
            lo,hi=0,148
            for _ in range(12):
                r=(lo+hi)*.5
                if height('harbour',*point(r))>-4310:lo=r
                else:hi=r
            X,Y=point(lo)
            if abs(X)<175 or abs(X)>352 or Y<28:prev=None;continue
            if prev:
                dx,dy=X-prev[0],Y-prev[1];L=hypot(dx,dy);run+=L
                if L<2.8 and (.49<t<1.17 or 1.84<t<2.56):
                    yaw=math.degrees(math.atan2(dy,dx))
                    for layer in range(5):
                        m.box('Reef' if layer<4 else 'Marl',((X-dx/2)*100,(Y-dy/2)*100,-4490+layer*71),(L*101,137 if layer<4 else 155,69),yaw)
            prev=(X,Y)
            if j%2==0:
                x,y=point(lo+q.uniform(.4,2.1))
                r=q.uniform(68,163)*(1.14+.24*sin(j*.093))
                boulder(x*100,y*100,height('harbour',x,y)-.12*r,r)
            if q.random()<.54:
                x,y=point(lo-q.uniform(1,5.7))
                if (abs(X)<193 or abs(X)>310)and Y<49:continue
                if any(hypot(x-u,y-v)<9 for _,u,v,*_ in load_spit):continue
                r=q.uniform(118,304)*(1+.5*sin(j*.121))
                boulder(x*100,y*100,height('harbour',x,y)-r*.21,r)
            if j%5==1:
                x,y=point(lo+q.uniform(2,3.8))
                boulder(x*100,y*100,height('harbour',x,y),q.uniform(61,131))
        name='ShoreFacing'+str((s+1)//2)
        publish(name,m)
        rows['W06_'+name]=['W06_'+name,[-496877,995104,0],0,True]
        print('TOWN_SHORE',name,round(run))
        yield
    try:yield from apply_meshes(current(set(rows)),before,rows,'stonecoast')
    finally:actors.set_selected_level_actors(sel)


