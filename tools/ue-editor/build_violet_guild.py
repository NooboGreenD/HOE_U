"""Half-timbered port: weathered courses, port guilds, coping and nautical ironwork.
All layers are additive and fitted to the measured L1 or W06 Gable envelope.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_finishes import *
from build_w05_yards import bm,bp,catalog
from random import Random
read=lambda k:json.loads((src/(k+'.json')).read_text())
records={};houses={}
def layer(label,name,p,yaw):
    assert label not in records
    records[label]=['W06_'+name,p,yaw,False]
def register(label,mesh,by_slot,overrides):
    houses[label]=dict(mesh=mesh,by_slot=by_slot,overrides=overrides)
def courses(m,length,width,h,rise,over,clay,depth=21):
    # Drawn in ridge-local coordinates along X. Slightly uneven overhangs, staggered joints.
    q=m.rng
    top=h+rise
    d=hypot(width/2,rise)
    e=length/2+over
    cnt=round((d+over)/49)
    for s in (-1,1):
        for j in range(cnt):
            f=(d+over)*j/cnt
            end=(d+over)*(j+1)/cnt
            x=-e
            while x<e:
                b=min(e,x+(q.uniform(34,54) if x==-e and j%2 else q.uniform(69,116)))
                if b+27>e:b=e
                c=q.choices([clay,'Bluestone','Oxblood'],weights=(94,3,3))[0]
                z=end+q.uniform(.6,4)
                def point(x,t,k):return (x,s*t*width/(2*d),top-t*rise/d+depth+k)
                p=[point(x+.9,f,-2),point(b-.9,f,-2),point(b-.9,z-6,5),point(b-5,z,6),point(x+5,z,6),point(x+.9,z-6,5)]
                m.face(c,p,(0,0,h-50),q.uniform(.55,1.02))
                m.face('Pitch',[p[3],p[4],point(x+5,z,-3),point(b-5,z,-3)],(0,0,h-50))
                x=b
        for sign in (-1,1):
            beam(m,'Pitch',point(e*sign,0,1),point(e*sign,d+over,0),21,31)
        m.tube('Verdigris',point(-e,d+over,-8),point(e,d+over,-8),11,11,9)
    m.tube('Pitch',(-e-12,0,top+depth),(e+12,0,top+depth),18,18,10)
    for t in range(int(-e+37),int(e),116):
        m.tube('Verdigris',(t-6,0,top+depth),(t+5,0,top+depth),21,21,10)
def old(kind):
    m=Mesh(935+len(kind))
    if kind in ('Cabin','House'):
        x,y,h,r,o=(640,480,326,200,70)if kind=='Cabin' else (780,620,330,372,60)
        courses(m,x,y,h,r,o,'Clay',19)
        # Porch shelter and carved supports; central axis kept clear.
        for s in [-1,1]:
            beam(m,'SaltOak',(x/2+9,s*83,226),(x/2+108,s*83,276),13)
            beam(m,'Pitch',(x/2+9,s*83,307),(x/2+131,s*83,269),15)
        for j in range(8):
            beam(m,'Wine' if j%4 else 'Ochre',(x/2-9,28*j-98,323),(x/2+146,28*j-98,277),27,10)
        for s in (-1,1):
            m.box('SaltOak',(x/2+25,s*(150 if kind=='Cabin' else 200),149),(51,114,11))
        ring(m,'Verdigris',(x/2+22,0,h+r*.37),39,7,13,'x')
    else:
        b=catalog[kind];skin=bm.SKIN[b.look]
        z=bm.FLOOR+b.floors[-1].z+b.floors[-1].height
        for x,y,w,h,spans in skin['roof']:
            x,y,w,h=[v*bp.U for v in (x,y,w,h)]
            along=w>=h/spans
            length,depth=(w,h/spans) if along else (h,w/spans)
            rise=depth/2*(.72 if skin.get('low') or depth>1300 else 1.)
            for k in range(spans):
                part=Mesh(230+k);t=(k+.5)*depth
                courses(part,length,depth,z+(45 if spans>1 else 0),rise,55,'Clay',20)
                c=b.local(x+w/2,y+t) if along else b.local(x+t,y+h/2)
                merge(m,part,(*c,0),b.turn()+(0 if along else 90))
    return m
def pennant(m,x,y,z,cloth,span):
    def p(i,v):
        t=i/8
        return (x+t*span,y+sin(t*8)*span*.088,z-19*t-6*sin(5*t)-v*(span*.45)*(1-.96*t))
    for j in range(8):
        ps=[p(j,0),p(j+1,0),p(j+1,1),p(j,1)]
        for side in [ps,ps[::-1]]:m.face(cloth if j!=2 else 'Shell',side)
def cupola(m,h,r,steep):
    m.tube('Reef',(0,0,h-278),(0,0,h+52),r*1.04,r,12,'Pitch')
    ring(m,'gold',(0,0,h+46),r+4,10,16)
    m.tube('Pitch',(0,0,h+51),(0,0,h+281),r*.63,r*.63,12,'iron')
    for j in range(12):
        t=j*pi/6;x,y=r*cos(t),r*sin(t)
        m.tube('SaltOak',(x,y,h+45),(x,y,h+297),11,12,8)
        m.box('light',(x*.67,y*.67,h+171),(8,r*.21,132),j*30)
        m.box('Pitch',(x*.71,y*.71,h+184),(13,r*.26,11),j*30)
    for i in [68,125,275,296]:ring(m,'Verdigris',(0,0,h+i),r+9,9,16)
    profile=[(291,1.39),(354,1.05),(454,.73),(809,.04)] if steep else [(296,1.23),(337,1.14),(412,.97),(472,.65),(512,.29),(527,.12)]
    for (a,u0),(b,v) in zip(profile,profile[1:]):
        m.tube('Verdigris',(0,0,h+a),(0,0,h+b),r*u0,r*v,24)
        for j in range(12):
            x,y=r*cos(pi*j/6),r*sin(pi*j/6)
            m.tube('teal',(x*u0,y*u0,h+a),(x*v,y*v,h+b),5,5,6)
    m.tube('gold',(0,0,h+b-35),(0,0,h+b+216),12,5,9)
    pennant(m,0,0,h+b+209,'Wine',204)
def gallery(m,w,d,z,n):
    l=.81*w
    for j in range(10):
        m.box('SaltOak',(0,d+54+j*17,z+1),(2*l,16,15))
    for s in [-1,1]:
        beam(m,'Pitch',(s*l,d+39,z-152),(s*l,d+193,z),20)
        beam(m,'Pitch',(s*l,d+30,z-15),(s*l,d+226,z-15),20)
        m.box('Pitch',(s*l,d+201,z+138),(18,18,296))
        beam(m,'Pitch',(s*l,d+47,z+97),(s*l,d+212,z+97),14)
    for j in range(21):
        x=l*(-1+j/10)
        m.box('Pitch',(x,d+202,z+57),(7,8,90))
        if j%2==0:m.box('gold',(x,d+202,z+77),(12,13,16))
        beam(m,'FadedBlue' if j%5 else 'Shell',(x,d+25,z+319),(x,d+244,z+244),l*.098,9)
    m.box('SaltOak',(0,d+202,z+101),(l*2+32,20,13))
    for j in range(3):butt(m,-l+94*j+52,d+144,z+8,26)
    art.lantern(m,l-67,d+178,z+8)
def attic(m,w,d,h,rise,variant):
    # Projecting gable face capped with staggered sandstone coping.
    for s in [-1,1]:
        for j in range(6):
            width=w/6
            x=s*(j+.5)*width
            z=rise*(1-j/6)+91
            m.box('Ochre' if variant else 'Reef',(x,d+105,h+z*.5),(width+1,78,z))
            m.box('Shell',(x,d+105,h+z),(width+7,105,24))
            if j in (0,2,5):m.tube('gold',(x,d+105,h+z),(x,d+105,h+z+72),17,4,8)
        for j in (1,2,3):
            m.box('Pitch',(s*w*.177*j,d+148,h+rise*.32),(70,10,113))
            m.box('teal',(s*w*.177*j,d+156,h+rise*.32),(50,9,91))
    ring(m,'gold',(0,d+167,h+rise*.77),71,10,22,'y')
    m.tube('iron',(0,d+136,h+rise*.77),(0,d+160,h+rise*.77),69,69,18,'iron')
    for a in range(12):
        t=pi*a/6
        m.box('Shell',(56*cos(t),d+169,h+rise*.77+56*sin(t)),(11,7,6),0,a*30)
    for a in [.36,2.4]:beam(m,'gold',(0,d+179,h+rise*.77),(46*cos(a),d+179,h+rise*.77+46*sin(a)),7)
def goods(m,w,d,h):
    z=h+130
    beam(m,'Pitch',(0,d-180,z),(0,d+449,z),38)
    for s in (-1,1):
        beam(m,'SaltOak',(s*116,d+36,z-218),(s*11,d+317,z-3),26)
        ring(m,'gold',(s*31,d+405,z-62),52,7,20,'x')
        m.tube('wood',(s*22,d+405,z-113),(s*22,d+405,311),4,4,6)
    m.tube('iron',(-51,d+405,z-62),(51,d+405,z-62),41,41,12,'teal')
    ring(m,'iron',(0,d+405,288),28,7,14,'y')
    for x in [-110,110]:
        m.box('SaltOak',(x,d+63,480),(189,46,289))
        for j in range(7):m.box('Pitch',(x-84+j*28,d+91,480),(5,9,285))
        for z0 in (387,554):m.box('iron',(x,d+102,z0),(196,18,17))
        m.box('Reef',(x,d+146,336),(223,243,21))
    for j in range(6):m.tube('gold',(-28,d+179,h+143+j*8),(28,d+179,h+143+j*8),4,4,6)
def warehouse(i,variant):
    m=Mesh(1306+i*20+variant)
    w=[515,651,459,556][i];d=[682,538,602,525][i]
    h=330*[3,2,4,3][i];rise=w*[.94,.76,1.19,.88][i]
    top=h+rise
    # Match the 78 cm gable overhang used by the port's original four shop plans.
    cover=Mesh(251+i)
    courses(cover,2*(d+30),2*(w+78),h-25,rise+25,59,'Clay',34)
    merge(m,cover,(0,0,0),90)
    for s in [-1,1]:
        t=w+111
        curved_pipe(m,'Verdigris',[(s*t,d-87,h-19),(s*t,d-87,h-100),(s*(w+43),d-87,h-145),(s*(w+43),d-87,74),(s*(w+83),d-87,55)],10,7)
        for z in range(120,h-95,193):ring(m,'gold',(s*(w+43),d-87,z),13,4,9)
        for j in range(5):
            m.box('Reef',(s*(w-76),d+22,34+j*61),(167 if j%2 else 135,51,59))
        for level in range(1,h//330):
            for x in [s*(w*.34),s*w]:
                beam(m,'Pitch',(x,d+43,level*330+298),(x-s*72,d+43,level*330+215),12)
    if variant in (0,3):gallery(m,w,d,332 if i==1 else 664,i)
    if variant==1:attic(m,w,d,h,rise,i%2)
    if variant==2:goods(m,w,d,h)
    if variant==3:cupola(m,top+14,148,i in (0,2))
    if variant==0:
        for s in [-1,1]:
            x=s*(w+39)
            for y in [-d*.12,d*.51]:
                z=h+99
                m.box('Pitch',(x*.74,y,z),(abs(x)*.63,198,174))
                m.box('Wine',(x,y,z),(27,215,181))
                for b in (-1,1):
                    m.box('light',(x+18*s,y+b*31,z),(13,42,99))
                    beam(m,'Bluestone',(x*.31,y+b*139,z+63),(x*1.082,y+b*139,z+63),24)
                    for j in range(5):
                        u=(j+.5)/5
                        beam(m,'Bluestone',(x*.28,y+b*139*u,z+182-109*u),(x*1.082,y+b*139*u,z+182-109*u),31,24)
                m.tube('teal',(x*.26,y,z+201),(x*1.09,y,z+201),11,11,8)
    if variant==2:
        for x in [w*.43,w*.71]:
            z=top+m.rng.randrange(32,298)
            m.tube('Reef',(x,-d*.34,h-9),(x,-d*.34,z-131),69,52,10)
            m.tube('copper',(x,-d*.34,z-131),(x,-d*.34,z),46,46,12)
            for b in [14,95,141]:ring(m,'Pitch',(x,-d*.34,z-b),51,9)
            m.tube('Verdigris',(x,-d*.34,z),(x,-d*.34,z+44),76,12,12)
    return m
def facewall(i):
    m=Mesh(970+i);q=m.rng
    for off,y,w,h in [(0,1490,8030,0),(i*330,-1655,7240,660)]:
        for j in range(16):
            x=off+w*((j+.5)/16-.5)
            if abs(x)<535:continue
            for b in range(2):
                k=-1 if b==0 else 1
                num=4 if h else 3
                for l in range(num):
                    m.box(q.choice(['Reef','Reef','Bluestone']),(x+186*k,y+49,h-384-89*l),(q.uniform(73,98),78,84))
            for l in range(11):
                def p(t):return x+180*cos(t*pi/11),y+72,h-343+180*sin(t*pi/11)
                beam(m,'Shell' if l==5 else 'Reef',p(l+.047),p(l+.956),64,85 if l==5 else 59)
            for l in range(3):
                m.box('Reef',(x+(l-1)*w/48,y+21,h-64),(w/48-4,151,87),q.uniform(-2,2))
            if j%3!=0:
                for l in range(7):
                    m.box('SaltOak' if l%3 else 'Pitch',(x-109+l*36,y+58,h-416-74*abs(l-3)/3),(34,21,388-140*abs(l-3)/3))
                for z in [-369,-510]:m.box('iron',(x,y+83,h+z),(241,13,12))
            if j%4==1:
                art.lantern(m,x-183,y+112,h-309)
                m.box('Pitch',(x-183,y+75,h-315),(64,119,13))
    # Quiet service alleys beside the stalls. Open stair and main axial route.
    for s in [-1,1]:
        x=s*(3400 if i else 3270)
        for j in range(3):crate(m,x,854+j*112,0,'SaltOak')
        crate(m,x,937,102,'Pitch')
        for j in range(3):butt(m,x-s*153,876+j*103,0,37)
        for j in range(3):
            y=614+j*219
            art.post(m,s*3847,y,212,-157,11)
            if j:cable(m,(s*3847,y-219,203),(s*3847,y,203),34,4,'SaltOak')
    return m
def build():
    init()
    q=Random(51323)
    terra=['Clay','Oxblood','Bluestone','Clay','Oxblood','Bluestone','Verdigris']
    awnings=['Wine','FadedBlue','Ochre','Pitch']
    fronts=['Shell','SaltOak','Ochre','Shell','FadedBlue','SaltOak','Ochre']
    oldtypes=set()
    for label,a in sorted(read('actors').items()):
        if not label.startswith('L1_') or 'mesh' not in a:continue
        model=a['mesh'].split('.')[-1]
        k=model.split('_')[-1]
        if k=='IzbaShut':k='Izba'
        if k not in ('Cabin','House','Izba','Warehouse','Tavern','Chapel','Store','Forge','RaftOffice','Infirmary'):continue
        tile=q.choice(terra)
        timber=q.choice(['Pitch','SaltOak','Pitch','FadedBlue','Pitch'])
        register(label,model,False,dict(MI_Dress_Fieldstone=q.choice(['Reef','Bluestone','Reef']),
                 MI_Dress_FreshWood=q.choice(['SaltOak','Wine','FadedBlue','Pitch']),
                 MI_Dress_TarredTimber=timber,MI_Dress_LarchNeedles=tile,MI_Kit_PaintCream=q.choice(fronts),
                 MI_Dress_KilnBrick='Oxblood',MI_Dress_Wattle='SaltOak'))
        if k in ('Cabin','House','Izba','Warehouse','Tavern','Store','Forge','Infirmary'):
            oldtypes.add(k)
            key='W06_OldRoof_'+label[3:]
            layer(key,'Course_'+k,a['pos'],a['yaw'])
            register(key,'SM_W06_Course_'+k,True,dict(Clay=tile,Wine=q.choice(awnings)))
    for k in sorted(oldtypes):publish('Course_'+k,old(k))
    seen=set()
    # Six separate trades. Limit the watch lanterns to a few points on the skyline.
    sequence=[[2,2,0,1,1,0,2,0],[1,0,0,2,0,1,3,0],[0,1,2,1,0,0,1,2],
              [2,0,1,0,3,1,0,1],[0,2,2,0,1,2,0,0],[1,0,0,2,2,0,3,1]]
    for label,(n,p,y,solid)in read('wards').items():
        if n.startswith('Ward'):
            i=int(n[-1]);name='Basements'+str(i)
            layer('W06_Cellar_'+label[-1],name,p,y)
            register(label,'SM_W06_'+n,True,dict(rock='Reef',stone='Bluestone',dark='Pitch',canvas='Shell',rust=q.choice(awnings),spruce=q.choice(awnings)))
        if not n.startswith('Gable'):continue
        i=int(n[-1]);a,j=map(int,label.split('_')[-2:])
        v=sequence[a][j]
        seen.add((i,v))
        wall=q.choice(fronts)
        aw=q.choice(awnings)
        tile=q.choice(terra[:6])
        key='W06_Trade_%d_%d'%(a,j)
        name='Trade%d_%d'%(i,v)
        layer(key,name,p,y)
        register(key,'SM_W06_'+name,True,dict(Clay=tile,FadedBlue=aw))
        register(label,'SM_W06_'+n,True,dict(lime=wall,oak='SaltOak' if i!=1 else wall,grey='SaltOak' if i!=3 else wall,
                 rock='Reef',wood='Pitch',dark='Pitch',fir='SaltOak',canvas='Shell',rust=tile,redwood=tile,spruce=tile))
    for i,v in sorted(seen):publish('Trade%d_%d'%(i,v),warehouse(i,v))
    for i in range(2):publish('Basements'+str(i),facewall(i))
    for label,(n,p,y,solid)in read('quays').items():
        if n.startswith('Wharf'):
            register(label,'SM_W06_'+n,True,dict(rock='Reef',stone='Bluestone',dark='Pitch',wood='SaltOak',canvas='Shell',spruce=q.choice(awnings)))
        elif n=='Derrick':register(label,'SM_W06_Derrick',True,dict(fir='SaltOak',oak='Pitch',wood='SaltOak'))
    for i in (37,38):register('West_River_'+str(i),'SM_West_River_'+str(i),False,dict(M_WestFlow='Flow'))
    palette={k:dest+'/M_W06_'+k for k in pigments}
    palette['Flow']=ash+'M_W05_River'
    spec=dict(records=records,houses=houses,materials=palette)
    (src/'guild.json').write_text(json.dumps(spec,indent=1))
    print('VIOLET_GUILD_READY',len(records),len(houses),sorted(seen))
if __name__=='__main__':build()
