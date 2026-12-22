"""W05. Local roof courses from existing house plans, liveable courtyards, river tug."""
import math,json,sys
from math import cos,sin,pi,hypot
from pathlib import Path
import unreal as u
sys.path[:0]=[str(Path(__file__).parent),str(Path(__file__).parents[1]/'world')]
import build_w05_river_sites as art
import build_kit_meshes as kit
import buildings as bp
import building_meshes as bm
art.dest='/Game/HOE/World/West/Ashwood'
for key,asset in dict(canvas='WaxedCanvas',rust='PaintRust',spruce='PaintGreen',paint='PaintTeal',cream='PaintCream',redwood='CabWood').items():
    art.pal[key]=u.load_asset('/Game/HOE/Art/Kit/Materials/MI_Kit_'+asset)
assert all(art.pal.values())
src=Path(__file__).parents[2]/'HOE/Saved/W05Detail'
towns=json.loads((src/'towns.json').read_text())
centers=json.loads((src/'centers.json').read_text())
Mesh=art.base.Mesh
merge=kit.merge
ring=kit.ring
catalog=bp.load({k:bp.W05[k] for k in ('Izba','Tavern','Store','Infirmary','Forge','Warehouse','RaftOffice','TarHouse')})

def butt(m,x,y,h=0,r=39):
    for j in range(2):
        m.tube('wood',(x,y,h+r*1.39*j),(x,y,h+r*1.39*(j+1)),r*(1.12 if j else 1),r*(1 if j else 1.12),12,'cut')
    for t in (.26,1.3,2.52):
        rad=r*(1.16-abs(1.39-t)*.084)
        m.tube('iron',(x,y,h+r*t),(x,y,h+r*t+6),rad,rad,12)

def roof(m,lx,ly,top,rise,over):
    a=math.atan2(rise,ly/2)
    slope=hypot(rise,ly/2)+over
    top+=rise
    cover=m.rng.choice(['wood','wood','grey','dark','spruce','grey'])
    w=lx+over*2
    count=round(slope/51)
    for s in (-1,1):
        for i in range(count):
            start=-w/2
            t0=i*slope/count
            while start<w/2:
                width=m.rng.uniform(83,149)
                end=min(w/2,start+width)
                if w/2-end<45:end=w/2
                t1=(i+1)*slope/count+m.rng.uniform(1,5)
                def point(x,t,h):return (x,s*t*cos(a),top-t*sin(a)+h)
                p=point(start,t0,19)
                q=point(end,t0,19)
                b=point(end,t1,24)
                c=point(start,t1,24)
                mat=cover if m.rng.random()<.93 else ('dark' if cover in ('wood','spruce') else 'wood')
                m.face(mat,[p,q,b,c],(0,0,top-200))
                m.face('dark',[c,b,point(end,t1,15),point(start,t1,15)],(0,0,top-200))
                start=end
        for sign in (-1,1):
            m.box('dark',(sign*w/2,s*slope*.5*cos(a),top-slope*.5*sin(a)+14),
                  (slope+17,18,24),s*90,-math.degrees(a))
        m.box('wood',(0,s*slope*cos(a),top-slope*sin(a)+9),(w,18,23))
    m.box('dark',(0,0,top+25),(w+60,34,27))
    for s in (-1,1):m.box('iron',(s*(w*.5-29),0,top+28),(30,40,31))

def houses(m,kind):
    if kind in ('Cabin','House','Barn'):
        lx,ly,h,r,o=dict(Cabin=(640,480,326,200,70),House=(780,620,330,372,60),Barn=(1180,820,400,430.5,60))[kind]
        roof(m,lx,ly,h,r,o)
        if kind!='Barn':
            x=lx/2
            mat=m.rng.choice(['paint','rust','wood','canvas'])
            for j in range(7):
                m.box(mat,(x+83,(j-3)*34,312),(192,33,12),0,-13)
            for s in (-1,1):
                m.box('dark',(x+149,s*101,118),(13,13,342))
                m.tube('wood',(x+149,s*101,191),(x+50,s*101,307),8,8,6)
                m.box('gold',(x+149,s*101,235),(16,16,14))
            m.box('dark',(x+157,0,285),(22,248,14))
            m.tube('iron',(x+117,90,300),(x+117,90,258),2,2,5)
            art.lantern(m,x+117,90,179)
            butt(m,x+68,-ly*.39,0,34)
            art.timber(m,-85,-ly/2-89,12,3,2,286)
        return
    b=catalog[kind]
    skin=bm.SKIN[b.look]
    z=bm.FLOOR+b.floors[-1].z+b.floors[-1].height
    for x,y,w,h,spans in skin['roof']:
        x,y,w,h=[v*bp.U for v in (x,y,w,h)]
        along=w>=h/spans
        length,depth=(w,h/spans) if along else (h,w/spans)
        rise=depth/2*(.72 if skin.get('low') or depth>1300 else 1.)
        for k in range(spans):
            a=Mesh(m.rng.randrange(2**19))
            roof(a,length,depth,z+(45 if spans>1 else 0),rise,55)
            t=(k+.5)*depth
            center=b.local(x+w/2,y+t) if along else b.local(x+t,y+h/2)
            merge(m,a,(*center,0),b.turn()+(0 if along else 90))
    if kind=='Izba':
        s=m.rng.choice([-1,1])
        q=Mesh(873)
        art.timber(q,0,0,9,4,3,355)
        for j in [-1,1]:
            q.box('dark',(j*156,-80,73),(15,14,219))
            q.box('dark',(j*156,80,61),(15,14,195))
        q.box('grey',(0,0,170),(224,416,11),90,-10)
        merge(m,q,(76,s*908,0),90 if s<0 else -90)
    if kind=='Forge':
        for s in [-1,1]:
            butt(m,884,s*1000)
            butt(m,886,s*1090,0,33)

def flags(m,x,y,z,mat,scale=1):
    for j in range(5):
        h=z-9*j
        p=x-j*41*scale
        m.box(mat,(p-21*scale,y+sin(j*1.4)*14,h-47*scale),(46*scale,5,92*scale),12*cos(j*1.4),8)
        m.box('cream',(p-21*scale,y+sin(j*1.4)*14,h-77*scale),(47*scale,7,9*scale),12*cos(j*1.4),8)

def gate(m,color):
    for s in [-1,1]:
        y=s*316
        art.post(m,111,y,939,510,11)
        flags(m,111,y,907,color)
        art.lantern(m,111,y,939)
        m.tube('wood',(113,y,531),(113,0,701),11,11,7)
        m.tube('iron',(151,y,458),(151,y,578),16,16,8)
        for k in range(5):m.box('gold',(169,56*s*(k+1),595),(8,17,45))
    m.box('dark',(143,0,612),(28,692,116))
    ring(m,'gold',(176,0,614),68,9,20,'x')
    for j in range(8):
        a=j*pi/4
        m.tube('gold',(176,0,614),(176,89*sin(a),614+89*cos(a)),8,4,6)
    m.tube('copper',(165,0,614),(196,0,614),34,24,10)

def beds(m,idx):
    # The plants are provided by PCG_W05_Clearings.
    for s in [-1,1]:
        m.box('wood',(305*s,0,29),(11,438,37))
        for t in [-1,1]:
            z=154 if t==1 and idx%3==0 else 62
            m.tube('dark',(s*292,t*207,-34),(s*292,t*207,z),7,6,6,'cut')
    if idx%3==0:
        for h in (75,138):m.box('grey',(0,207,h),(598,7,9))
        for j in range(11):m.box('wood',((j-5)*49,208,92),(9,9,128),0,5*(-1)**j)
        m.box('cut',(244,-192,112),(65,8,30),7,0)
        m.box('dark',(244,-192,60),(7,7,112))
    if idx%4==1:
        for s in (-1,1):m.tube('wood',(s*288,200,0),(s*288,200,220),8,6,7)
        for j in range(8):
            x=-288+72*j
            z=lambda v:183+33*(v/288)**2
            m.tube('dark',(x,200,z(x)),(x+72,200,z(x+72)),2,2,4)
            if j in (0,4,6):continue
            h=m.rng.uniform(57,106)
            mat=m.rng.choice(['cream','paint','cloth','canvas'])
            m.box(mat,(x+36,200,z(x+36)-h/2),(60,4,h),0,2*j-7)
            m.box('cream',(x+36,200,z(x+36)-h+9),(59,6,8))

def market(m,col):
    for s in (-1,1):
        for t in (-1,1):
            x,y=s*116,t*218
            m.tube('wood',(x,y,-55),(x,y,300-31*s),9,7,7)
            m.tube('wood',(x,y,186-31*s),(x,y-t*77,260-31*s),6,6,6)
        m.box('dark',(s*116,0,285-31*s),(17,478,16))
    for j in range(11):
        y=(j-5)*46
        mat=col if j%4 else 'cream'
        m.box(mat,(0,y,301),(339,46,9),0,-14)
        m.box(mat,(161,y,243),(7,47,38))
    m.box('wood',(91,0,91),(87,452,17))
    for j in range(12):m.box('dark',(125,(j-5.5)*35,38),(11,33,90))
    for i in (-1,0,1):
        m.box('cut',(87,i*124,110),(66,105,22))
        for j in range(6):
            x,y=68+36*(j%2),i*124+(j//2-1)*31
            m.tube('redwood' if i else 'paint',(x,y,117),(x,y,150),13,10,8)
            m.tube('gold',(x,y,150),(x,y,159),6,5,6)
    for s in (-1,1):butt(m,-64,s*155,0,41)
    art.lantern(m,130,-210,168)

def village(code):
    x,y=centers[code]
    out=Mesh(430+ord(code[-1]))
    color=dict(S1='paint',S2='rust',S5='spruce',S6='cloth').get(code,'canvas')
    for n,r in sorted(towns.items()):
        if not n.startswith(code+'_') or n.endswith('_In'):continue
        kind=n.split('_')[1].replace('IzbaShut','Izba')
        if kind=='Beds':
            for j,(xx,yy,z,yaw) in enumerate(r['batches']['SM_W05_Beds']):
                a=Mesh(j+786)
                beds(a,j)
                merge(out,a,(xx-x,yy-y,z),yaw)
            continue
        a=Mesh(out.rng.randrange(2**19))
        if kind in catalog or kind in ('Cabin','House','Barn'):houses(a,kind)
        elif kind=='Gate':gate(a,color)
        elif kind=='Well':
            for s in (-1,1):
                butt(a,-108,s*136,0,26)
                for i in range(-2,3):
                    a.box('stone',(i*43,s*130,2),(39,34,10))
            a.tube('wood',(-230,0,340),(-230,106,362),8,6,6)
            a.tube('iron',(-230,99,360),(-230,99,310),2,2,5)
            art.lantern(a,-230,99,232)
            if code in ('S1','S2','S5','S6'):
                angle=dict(S1=125,S2=0,S5=163,S6=100)[code]
                ax=math.radians(angle)
                q=Mesh(31)
                market(q,color)
                merge(a,q,(778*cos(ax),778*sin(ax),0),angle+180)
                if code in ('S2','S6'):
                    merge(a,q,(-867*cos(ax),-867*sin(ax),0),angle)
        else:continue
        xx,yy,z=r['xyz']
        merge(out,a,(xx-x,yy-y,z),r['yaw'])
    return out

def tug():
    m=Mesh(7701)
    # Offsets follow the original floating timber boom. Local z = waterline.
    frames=[(-800,80,38),(-765,164,29),(-650,203,19),(-425,225,0),(230,228,0),
            (443,210,7),(625,155,27),(740,80,55),(847,3,100)]
    def at(f,s,h,b):
        x,w,r=f
        return (x*(.96+.04*b),s*w*b,h+r)
    for s in (-1,1):
        for i in range(1,len(frames)):
            f,g=frames[i-1],frames[i]
            last=-170
            width=.57
            for z,k,mat in [(-14,.88,'rust'),(24,.93,'rust'),(113,1,'iron'),(129,1.02,'redwood'),(149,1,'iron'),(155,1,'gold')]:
                p,q=at(f,s,z,k),at(g,s,z,k)
                m.face(mat,[at(f,s,last,width),p,q,at(g,s,last,width)],(0,0,0))
                last,width=z,k
            m.tube('dark',p,q,12,12,7)
            m.face('wood',[at(f,s,148,1),at(g,s,148,1),(g[0],0,148+g[2]),(f[0],0,148+f[2])],(0,0,0))
            if i>=6 or i<=2:
                m.tube('iron',p,(p[0],p[1],p[2]+70),5,5,6)
                m.tube('iron',(p[0],p[1],p[2]+70),(q[0],q[1],q[2]+70),4,4,6)
        for x in (-502,-254,-6,242,476):
            y=(224 if -480<x<445 else 211)*s
            ring(m,'obsidian',(x,y+s*14,94),39,12,13,'y')
            m.tube('wood',(x+5,y,168),(x,y+s*13,133),5,5,6)
        for x in range(-418,412,39):
            m.tube('gold',(x,s*215,102),(x,s*228,102),3,3,5)
    for f in [frames[0],frames[-1]]:
        m.face('iron',[at(f,-1,-170,.57),at(f,1,-170,.57),at(f,1,155,1),at(f,-1,155,1)],(0,0,0))
        m.tube('iron',at(f,-1,155,1),at(f,1,155,1),10,10,7)
    for j in range(24):m.box('wood',(-547+j*46,0,158),(44,383,10))
    m.box('rust',(-87,0,244),(766,291,163))
    m.box('dark',(-87,0,332),(797,318,21))
    for s in (-1,1):
        for x in [-391,-285,-179,-73,33,139,245]:
            m.tube('iron',(x,144*s,267),(x,153*s,267),31,31,12)
            m.tube('gold',(x,153*s,267),(x,158*s,267),25,25,12)
            m.tube('obsidian',(x,158*s,267),(x,161*s,267),20,20,12)
        for j in range(6):m.box('gold',(311,126*s,175+j*29),(25,48,5))
        for x in range(-481,418,154):
            m.box('iron',(x,s*193,206),(7,7,90))
        m.box('iron',(-95,s*193,252),(785,8,7))
        butt(m,-585,102*s,180,35)
        m.box('cream',(188,120*s,396),(250,15,113))
        for j in range(4):
            x=89+65*j
            m.box('paint',(x,119*s,487),(60,10,84))
            m.box('dark',(x+30,119*s,487),(8,17,101))
            m.box('gold',(x,127*s,521),(67,5,6))
    for x in [57,321]:
        m.box('cream',(x,0,391),(18,248,112))
        for j in range(4):
            y=-90+j*60
            m.box('paint',(x,y,489),(13,56,89))
            m.box('wood',(x,y+27,489),(22,7,100))
    m.box('iron',(190,0,544),(348,306,25))
    m.box('spruce',(190,0,560),(317,275,14))
    m.box('gold',(190,0,536),(352,312,8))
    art.lantern(m,317,0,563)
    # Raked, banded funnel with a perforated guard and stays.
    m.tube('iron',(-209,0,330),(-226,0,427),97,79,16)
    for z,b,t,mat in [(411,702,66,'iron'),(590,688,68,'rust'),(580,598,73,'gold'),(685,700,73,'gold'),(699,748,74,'obsidian')]:
        m.tube(mat,(-157-.15*z,0,z),(-157-.15*b,0,b),t,t,20)
    ring(m,'iron',(-269,0,749),73,7,22)
    for s in (-1,1):
        m.tube('iron',(-247,s*62,598),(-425,s*144,343),3,3,6)
        m.tube('gold',(-54,s*67,333),(-54,s*67,505),19,18,8)
        m.tube('gold',(-54,s*67,503),(-75,s*114,501),18,32,8)
    m.tube('wood',(482,0,161),(482,0,822),12,7,8)
    m.tube('wood',(482,-114,697),(482,114,697),7,7,6)
    flags(m,482,0,816,'cloth',.8)
    for s in (-1,1):
        m.tube('iron',(482,0,734),(593,143*s,193),2,2,5)
        m.tube('iron',(-520,s*129,170),(-520,s*129,218),19,19,10)
        m.tube('iron',(-520,s*129,213),(-520,s*129,225),28,28,10)
    m.tube('dark',(-663,0,163),(-663,0,431),10,7,7)
    art.lantern(m,-663,0,425)
    m.tube('iron',(-663,0,405),(-260,0,613),2,2,4)
    for z in range(193,267,13):ring(m,'canvas',(-663,0,z),41,7,13)
    for x,x1 in [(-521,-955),(589,1012)]:
        m.tube('wood',(x,-127,211),((x+x1)/2,-246,107),5,5,6)
        m.tube('wood',((x+x1)/2,-246,107),(x1,-366,117),5,5,6)
        art.post(m,x1,-366,136,-405,19)
    return m

if __name__=='__main__':
    manifest={}
    for code in ('S2','S1','S3','S4','S5','S6','BP','Tug'):
        ship=code=='Tug'
        name='S4_Tug' if ship else code+'_Yards'
        if not art.eal.does_asset_exist(art.dest+'/SM_W05_'+name):
            art.publish(name,tug() if ship else village(code))
        if ship:
            x,y=art.site['s4']
            a=pi/10
            pos=[x-5400*cos(a)-246*sin(a),y-5400*sin(a)+246*cos(a),-901]
        else:pos=centers[code]+[0]
        manifest[name]=[pos,18 if ship else 0]
    (src/'yards.json').write_text(json.dumps(manifest,indent=2))
    print('W05_YARDS_READY',len(manifest))
