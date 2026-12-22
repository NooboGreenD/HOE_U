"""HL-01 for Province_West. +X forward, origin at the rail bed, dimensions in cm."""
import sys,math,json
from math import sin,cos,pi
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_travel import art,Mesh,kit,merge,verge,src
from build_w05_yards import ring
eal=u.EditorAssetLibrary
dest='/Game/HOE/Art/ET40'
report={}
def publish(name,m):
    path=dest+'/SM_ET40_'+name
    extent=[[round(f(p[k] for a in m.parts.values() for p in a[0]),2) for k in range(3)] for f in (min,max)]
    assert max(abs(p[1]) for p in extent)<=730.01 and extent[1][2]<=2400.01,(name,extent)
    if not eal.does_asset_exist(path):
        dyn,slots=art.base.to_dynamic(m)
        spec=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        spec.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,spec)
        asset=u.load_asset(path)
        opt=u.GeometryScriptCopyMeshToAssetOptions()
        opt.replace_materials=True
        opt.new_materials=[art.pal[k] for k in slots]
        opt.new_material_slot_names=slots
        opt.enable_recompute_normals=False
        opt.emit_transaction=False
        u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opt,u.GeometryScriptMeshWriteLOD())
        assert eal.save_loaded_asset(asset,False)
    report[name]=[extent,sum(len(p[3]) for p in m.parts.values())]
    print('ET40_PART',name,report[name])
S=(-1,1)
def cyl(m,mat,x,y,z,h,r,r1=None,n=14):
    m.tube(mat,(x,y,z),(x,y,z+h),r,r if r1 is None else r1,n)
def pipe(m,mat,pts,r,n=9):
    for a,b in zip(pts,pts[1:]):m.tube(mat,a,b,r,r,n)
def boiler(m,x1,x2,y,z,r,mat='iron'):
    for a,b,k,mm in [(x1,x2,1,mat),(x1-4,x1+15,1.05,'copper'),(x2-15,x2+4,1.05,'copper')]:
        m.tube(mm,(a,y,z),(b,y,z),k*r,k*r,24)
    for i in range(1,5):
        a=x1+(x2-x1)*i/5
        m.tube('iron',(a-9,y,z),(a+9,y,z),r+7,r+7,24)
        m.tube('gold',(a-4,y,z),(a+4,y,z),r+10,r+10,24)
def turret(m,x,y,z,r,h,glow=True):
    cyl(m,'iron',x,y,z,h*.78,r)
    if glow:
        cyl(m,'light',x,y,z+.23*h,h*.4,r+1)
        for i in range(12):
            a=pi*i/6
            cyl(m,'iron',x+r*cos(a),y+r*sin(a),z+.21*h,h*.45,7,n=6)
    for k in (.18,.44,.67,.76):cyl(m,'gold',x,y,z+h*k,8,r+9)
    cyl(m,'copper',x,y,z+h*.78,h*.09,r+10,r*.77)
    cyl(m,'copper',x,y,z+h*.87,h*.07,r*.77,r*.4)
    cyl(m,'gold',x,y,z+h*.94,.06*h,r*.27,6)
def rail(m,x0,x1,y,z):
    for h in (47,95):m.box('gold' if h>60 else 'iron',((x0+x1)/2,y,z+h),(x1-x0+6,7,7))
    n=math.ceil((x1-x0)/148)
    for i in range(n+1):m.box('iron',(x0+i*(x1-x0)/n,y,z+47),(8,8,105))
def porthole(m,x,y,z,r,d):
    for offset,mat,k in [(0,'iron',1.22),(6,'gold',1.08),(11,'iron',.95),(13,'light',.77)]:
        m.tube(mat,(x,y+offset*d,z),(x,y+(offset+6)*d,z),k*r,k*r,12)
    m.box('iron',(x,y+20*d,z),(r*1.6,4,5))
def arch(m,x,y,z,w,h,d,lit):
    r=w*.5
    k=h-r
    m.box('coal',(x,y,z+h*.5),(w+22,16,h+22))
    y+=d*10
    m.box(lit,(x,y,z+k*.5),(w,7,k))
    prev=None
    for i in range(9):
        a=i*pi/8
        pt=(x+r*cos(a),y+d*7,z+k+r*sin(a))
        if prev:
            m.face(lit,[(x,y,z+k),(prev[0],y,prev[2]),(pt[0],y,pt[2])],(x,y-d*41,z))
            m.tube('copper',prev,pt,7,7,5)
        prev=pt
    for a in [-1,-.5,0,.5,1]:
        hh=k+r*math.sqrt(1-a*a)
        m.box('iron',(x+r*a,y+d*6,z+hh*.5),(9,14,hh+4))
    for hh in (k,k*.44):m.box('iron',(x,y+d*7,z+hh),(w+8,11,9))
    m.box('gold',(x,y+9*d,z-7),(w+30,17,11))
def gangway(m,l):
    m.box('iron',(-l-119,0,100),(302,194,17))
    for d in S:
        m.box('iron',(-l-116,d*96,157),(235,8,96))
        m.box('gold',(-l-116,d*96,210),(240,10,8))
        for i in range(5):m.box('copper',(-l-24-i*48,d*101,156),(8,5,92))
def base(m,l,role):
    engine=role==101
    tender=role==100
    service=role<4
    gap=120 if tender else 130 if service else 0
    cx=555 if tender else 0
    if tender:
        m.box('iron',(-142.5,0,96),(1155,520,28))
        m.box('iron',(577.5,0,96),(285,220,28))
        for s in S:
            for j in range(3):
                m.box('iron',(577.5,s*(135+50*j),77-24*j),(285,50,18))
                m.box('gold',(577.5,s*(157+50*j),85-24*j),(282,5,4))
    else:m.box('dark',(0,0,96),(2*l,520,28))
    for d in S:
        # The lower level stays within the station loading gauge.
        for a,b in [(-l,cx-gap),(cx+gap,l)] if gap else [(-l,l)]:
            if b-a<60:continue
            mid=(a+b)*.5
            m.box('iron',(mid,d*247,270),(b-a,24,312))
            m.box('copper',(mid,d*258,133),(b-a,10,35))
            m.box('gold',(mid,d*262,364),(b-a,8,7))
            n=max(1,int((b-a)/205))
            for i in range(n):
                xx=a+(i+.5)*(b-a)/n
                m.box('rust' if i%4==0 else 'coal',(xx,d*262,199),((b-a)/n-14,6,79))
                porthole(m,xx,d*259,301,37,d)
                m.box('copper',(a+i*(b-a)/n,d*265,271),(10,9,287))
        if gap:m.box('gold',(cx,d*247,377),(gap*2,28,30))
        m.box('iron',(0,d*241,536),(l*2,37,240))
        m.box('rust',(0,d*255,468),(l*2,18,47))
        for x in range(-l+95,l-50,184):
            m.box('copper',(x,d*265,541),(12,11,214))
            m.box('light',(x+53,d*261,562),(65,5,88))
            m.box('iron',(x+53,d*266,562),(7,6,89))
        if role<4 and d==1:
            for j in range(2):m.box('iron',(0,285+50*j,64-j*36),(260,50,18))
    if role<38:
        for a,b,y,w in [(-l,l,-65,390),(-l,-700,195,130),(-250,l,195,130)]:
            m.box('dark',((a+b)*.5,y,420),(b-a,w,20))
        for i in range(16):
            m.box('wood',(-686+i*28.125,187,420-i*20),(28.125,111,20))
        m.tube('gold',(-700,125,523),(-250,125,203),5,5)
    else:m.box('iron',(0,0,420),(2*l,520,20))
    for end in S:
        for s in S:
            if engine and end==1:continue
            m.box('rust',(end*(l-9),s*175,260),(18,170,300))
            m.box('gold',(end*(l-10),s*94,260),(20,9,292))
        m.box('iron',(end*(l-10),0,562),(20,510,290))
    if role!=37:gangway(m,l)
    if role==37:m.box('gold',(-1196,0,177),(12,192,134))
    # Suspended girders, swept transition to the observation galleries.
    m.box('coal',(0,0,673),(2*l,530,88))
    for d in S:
        for i in range(7):
            x=(i-3)*(l-90)/3
            m.tube('iron',(x,d*237,620),(x,d*632,810),39,26,6)
            m.tube('copper',(x-15,d*241,620),(x-15,d*632,810),14,11,6)
        for y,z in [(309,689),(418,737),(522,775)]:
            m.tube('copper',(-l,d*y,z),(l,d*y,z),23,23,10)
    m.box('iron',(0,0,819),(l*2,1460,78))
    m.box('gold',(0,0,851),(l*2+2,1460,12))
    for s in S:rail(m,-l+30,l-30,s*711,853)
    for s in S:
        x=round((l+120)*.68)*s
        m.box('coal',(x,0,65),(307,213 if tender and s>0 else 324,38))
        if not (tender and s>0):
            for d in S:m.box('copper',(x,d*161,75),(265,23,28))
def car(role):
    m=Mesh(840+role)
    l=720 if role==100 else 1200
    base(m,l,role)
    style=role%5
    finish=['rust','spruce','teal','rust','iron'][style]
    wall=555
    m.box('iron',(0,0,1174),(2*l-122,wall*2,636))
    for d in S:
        for x in range(-l+112,l-60,240):
            m.box(finish,(x,d*wall,1168),(213,26,614))
        n=3 if role==100 else (5 if style in (0,2) else 7)
        pitch=(2*l-242)/n
        for i in range(n):
            x=(i-(n-1)/2)*pitch
            arch(m,x,d*(wall+19),985,pitch*.78,452,d,'light' if (i+style)%4 else 'cream')
            for side in S:
                cyl(m,'iron',x+side*(pitch*.5-10),d*601,943,523,15)
            m.box('gold',(x,d*594,1475),(pitch-6,32,14))
        boiler(m,-l+40,l-40,d*625,905,31,'copper')
    for z,mat,h,w in [(1500,'copper',25,1250),(1530,'iron',38,1280),(1552,'gold',9,1285)]:
        m.box(mat,(0,0,z),(2*l-50,w,h))
    top=1595+38*style
    m.box('iron',(0,0,(1555+top)/2),(l*2-250,859,top-1555))
    for d in S:
        rail(m,-l+96,l-96,607*d,1550)
        for x in range(-l+157,l-110,171):
            m.box('light' if x%3 else 'cream',(x,d*431,1550+(top-1550)*.46),(105,10,max(26,top-1576)))
            m.box('iron',(x,d*437,1550+(top-1550)*.46),(8,10,top-1550))
    boiler(m,-l+135,l-135,0,top,244,'rust' if style%2 else 'teal')
    for d in S:boiler(m,-l+72,l-72,d*339,top,72,'iron')
    turret(m,l-242,0,top+119,145,327+style*36)
    if role==100:
        # Power tender with two piston blocks and six-metre flywheels.
        for d in S:
            cyl(m,'copper',-334,380*d,1526,476,97)
            for z in (1550,1770,1860,1960):cyl(m,'gold',-334,380*d,z,20,110)
            for y in (628,682):ring(m,'copper',(0,y*d,1184),283,17,32,'y')
            for j in range(12):
                a=j*pi/6
                m.tube('gold',(0,d*657,1184),(273*cos(a),d*657,1184+273*sin(a)),17,11,7)
            m.tube('iron',(0,d*602,1184),(0,d*702,1184),65,52,16)
            m.tube('gold',(0,d*699,1184),(-330,d*699,1485),23,27,8)
    elif style in (0,3):turret(m,-l+242,0,top+100,104,345)
    return m
def lamp(m,x,y,z,r):
    for k,(a,c) in enumerate([(1.28,'iron'),(1.18,'gold'),(1.11,'iron'),(1,'copper'),(.88,'coal'),(.76,'light')]):
        m.tube(c,(x+r*k*.087,y,z),(x+r*(k+1)*.087,y,z),r*a,r*a,32)
    for i in range(12):
        t=i*pi/6
        m.tube('gold',(x+.27*r,y+r*cos(t),z+r*sin(t)),(x+.42*r,y+r*cos(t),z+r*sin(t)),r*.034,r*.034,7)
    for k in (-.44,0,.44):
        m.box('gold',(x+.55*r,y+k*r,z),(.047*r,.037*r,2*r*math.sqrt(.6-k*k)))
    m.box('copper',(x+.55*r,y,z),(.043*r,r*1.65,r*.038))
def engine():
    m=Mesh(1001)
    base(m,1680,101)
    # Forward cab and a clear sight line below the pitched armour.
    for y in S:
        m.box('iron',(1565,203*y,258),(230,84,317))
        m.box('gold',(1675,y*158,310),(19,16,197))
        m.box('iron',(1485,y*97,163),(380,194,102))
        if y==1:m.box('rust',(1070,128,135),(65,59,50))
        if y==1:m.box('dark',(1037,128,187),(18,63,109))
        for x in range(-1470,910,360):
            cyl(m,'copper',x,153*y,113,267,52)
            for h in (125,311,364):cyl(m,'gold',x,153*y,h,11,57)
    m.box('gold',(1238,0,190),(36,440,48))
    for j in range(5):lamp(m,1255,-160+74*j,224,24)
    # Heavy cowcatcher with spaces between the blades.
    for y in range(-240,241,40):
        m.box('iron',(1714,y,116),(243,20,19),0,-52)
        m.box('gold',(1728,y,116),(224,4,8),0,-52)
    m.box('copper',(1790,0,26),(20,514,17))
    m.box('iron',(1631,0,225),(40,520,59))
    for d in S:lamp(m,1650,215*d,239,41)
    boiler(m,-1160,1234,0,1292,442)
    for y in S:
        # Long copper manifolds, expansion joints, side armour and buttresses.
        boiler(m,-1460,1192,y*491,1082,141,'rust')
        boiler(m,-1500,1280,y*620,959,54,'copper')
        pipe(m,'gold',[(-1460,y*670,918),(-870,y*670,918),(-777,y*670,1026),(80,y*670,1026),(258,y*670,1188),(983,y*670,1188)],15)
        for i in range(9):
            x=-1270+262*i
            m.box('rust',(x,y*450,1428),(245,74,273))
            for z in (1314,1530):
                m.box('gold',(x,y*491,z),(220,9,6))
                for dx in S:m.tube('gold',(x+99*dx,480*y,z),(x+99*dx,506*y,z),8,8,7)
        m.box('iron',(1038,504*y,1173),(1041,117,166),0,-32)
        m.box('copper',(1038,572*y,1211),(1041,25,78),0,-32)
        m.box('gold',(1038,587*y,1240),(1004,13,11),0,-32)
        for x in (-1330,-1125):cyl(m,'copper',x,y*532,942,630,74)
        for z in (1002,1274,1480):
            for x in (-1330,-1125):cyl(m,'gold',x,y*532,z,30,87)
        porthole(m,1012,493*y,1405,86,y)
        lamp(m,1464,y*511,951,67)
    # Frontal tower and armoured plough. Lower edge leaves the platform roof clear.
    m.box('iron',(1142,0,1211),(563,954,753))
    m.box('rust',(1458,0,801),(586,1173,97),0,-36)
    m.box('iron',(1524,0,723),(469,922,100),0,-36)
    for i in range(-5,6):
        m.box('copper',(1564,i*77,656),(377,24,52),0,-46)
    m.box('copper',(1698,0,523),(62,934,42))
    for d in S:
        m.box('rust',(1195,d*460,1286),(412,108,533))
        m.box('gold',(1397,d*445,1328),(28,35,521))
        for z in (1116,1276,1436):
            m.box('copper',(1428,d*404,z),(50,115,16))
    lamp(m,1411,0,1285,263)
    m.box('coal',(1558,0,920),(67,602,178),0,-18)
    plaque=Mesh()
    kit.sign(plaque,'ВЕЧНЫЙ',(0,0,44),62,1,'gold')
    kit.sign(plaque,'СОСТАВ',(0,0,-36),62,1,'gold')
    merge(m,plaque,(1626,0,928),-90)
    for d in S:
        m.box('gold',(1616,293*d,931),(22,18,181))
        m.box('copper',(1610,0,931+84*d),(23,597,13))
    # Articulated pilot house and three banded chimneys.
    m.box('iron',(1040,0,1650),(598,866,171))
    for j in range(-3,4):
        m.box('light',(1344,j*114,1646),(11,88,84))
        m.box('copper',(1354,j*114,1646),(8,6,95))
    m.box('copper',(1040,0,1754),(660,945,44))
    turret(m,1010,0,1770,170,230)
    for i,x in enumerate((460,49,-362)):
        top=2400-84*i
        cyl(m,'copper',x,0,1685,158,156,111)
        cyl(m,'iron',x,0,1802,top-1802,99,107,20)
        for z in (1811,1945,top-81,top-24):cyl(m,'gold' if z!=top-81 else 'copper',x,0,z,23,119)
        cyl(m,'coal',x,0,top-1,1,95)
    m.box('iron',(-1321,0,1284),(647,808,881))
    m.box('rust',(-1321,0,1734),(676,857,73))
    for d in S:
        arch(m,-1321,d*417,1260,252,385,d,'light')
        rail(m,-1632,-994,d*472,1747)
    turret(m,-1291,0,1752,171,482)
    turret(m,-838,-231,1611,98,367,False)
    turret(m,-838,231,1611,98,367,False)
    return m
def wheel(r=36):
    m=Mesh()
    for d in S:
        kit.wheel(m,0,d*192,d*216,0,r,12 if r>60 else 8)
    m.tube('iron',(0,-201,0),(0,201,0),9,9,10)
    return m
def track():
    m=Mesh()
    for a,b,h,k in [(-292,-233,-7,4),(-233,233,4,4),(233,292,4,-7)]:
        m.face('stone',[(-63,a,h),(63,a,h),(63,b,k),(-63,b,k)],(0,0,-300))
    for x in (-30,30):m.box('dark',(x,0,5),(32,482,8))
    for y in (-204,-130,130,204):
        for z,w,h,c in [(9.5,20,2,'iron'),(12,6,5,'iron'),(14.5,13,3,'Steel')]:
            m.box(c,(0,y,z),(126,w,h))
        for x in S:
            m.box('iron',(30*x,y,9),(25,41,3))
            for s in S:m.box('copper',(x*30,y+14*s,11.1),(8,7,5))
    return m
def main():
    if not eal.does_directory_exist(dest):eal.make_directory(dest)
    art.pal.update(coal=art.pal['obsidian'],Steel=u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_RailSteel'),BlackMetal=art.pal['iron'],Brass=art.pal['gold'])
    if not art.pal['Steel']:art.pal['Steel']=art.pal['teal']
    art.pal.update({k:u.load_asset(art.dest+'/M_W05_'+v) for k,v in dict(fir='Fir',oak='Oak',wood='Bark',grey='Silverwood',dark='Tar').items()})
    assert all(art.pal.values())
    publish('HL01',engine())
    for n,r in [('Power',100),('Arcade',0),('Hall',1),('Clinic',2),('Foundry',3),('Habitat',4),('Court',5),('Garden',6),('Tower',7),('Tail',37)]:publish(n,car(r))
    publish('Gauge',track())
    publish('OuterWheel',wheel())
    publish('Pilot',wheel(50))
    publish('Driver',wheel(104))
    from build_w05_travel import crossing
    for name,m in [('Waymarks_Mast',verge(json.loads((src/'travel.json').read_text())['routes']['BP'])),('FootCrossing_Twin',crossing())]:
        if not eal.does_asset_exist(art.dest+'/SM_W05_'+name):art.publish(name,m)
    (src.parent/'ET40'/'parts.json').write_text(json.dumps(report,indent=2))
    print('ET40_BUILT',len(report))
if __name__=='__main__':main()
