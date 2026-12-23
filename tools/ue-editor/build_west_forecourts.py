"""Walking and cargo routes at stations on the three western branch lines.
Measured relative to the existing platform, centimetres, +Y faces the train.
"""
from pathlib import Path
import math,json,sys
from math import sin,cos,pi,hypot
sys.path.insert(0,str(Path(__file__).parent))
import unreal as u
from build_w05_yards import art,Mesh,butt,ring
from build_west_watershed import src,dest,eal
from build_west_curves import curved_pipe,shoe
hubs=json.loads((src/'platform_heights.json').read_text())
for key,name in dict(road='Road',wood='Bark',dark='Tar',grey='Silverwood',oak='Oak',fir='Fir',rock='Granite').items():
    art.pal[key]=u.load_asset('/Game/HOE/World/West/Ashwood/M_W05_'+name)
assert all(art.pal.values())
districts=dict(ford='W06',harbour='W06',meadow='W04',castle='W04',posad='W03')
def walkways(key):
    if key in ('ford','posad'):
        yield 355,[(-1895,-312),(-1910,-1185),(-2030,-2250),(-1770,-3050),(-1720,-3850),(-2030,-5150),(-1920,-5720),(-1000,-6025),(-1000,-6570)]
        yield 241,[(-2020,-1850),(-2530,-1960),(-2890,-2220)]
        yield 173,[(-1730,-3520),(-1420,-3430),(-1050,-3400)]
        yield 306,[(-1920,-5530),(-3880,-5540),(-4970,-5620),(-5890,-5450),(-6790,-5600),(-8050,-5450),(-8480,-4650),(-8400,-3650)]
        yield 267,[(-1000,-6020),(65,-5810),(1920,-5920),(3200,-5910),(3400,-5670)]
        yield 181,[(-6760,-5700),(-7130,-6220),(-7270,-6650)] if key=='ford' else [(-8030,-5420),(-9470,-5750),(-10800,-6060),(-11140,-6650)]
        x=3790 if key=='ford' else 1898
        yield 169,[(x-460,-5850),(x,-6230),(x,-6660)]
        yield 186,[(-3800,-5550),(-3730,-5870),(-3850,-6080)] if key=='ford' else [(-6390,-5530),(-6320,-5920),(-6380,-6270)]
        if key=='posad':yield 182,[(3300,-5840),(4720,-6020),(5720,-6120),(6070,-6660)]
    elif key=='meadow':
        yield 430,[(-1840,-368),(-1860,-1070),(-2070,-2040),(-1620,-2540),(-860,-2210),(125,-2060),(850,-2300)]
        yield 296,[(-1990,-1930),(-3250,-2080),(-4530,-2210),(-5760,-2070),(-6730,-2280),(-6880,-3810),(-5910,-4300),(-3880,-4520),(-2360,-4370),(-1950,-3880),(-2010,-3050)]
        for x in (-3400,-4600,-5800):yield 150,[(x,-2140),(x+40,-2510)]
        yield 169,[(-4560,-4470),(-4500,-4930)]
        yield 275,[(-1840,-2520),(-2010,-3090)]
    elif key=='castle':
        yield 216,[(-1910,-370),(-1940,-917),(-2340,-1060),(-2750,-1103),(-2980,-1200),(-3030,-1670),(-2710,-2020),(-3300,-2200),(-4050,-2320),(-4350,-2720)]
        yield 258,[(-2710,-2020),(-2440,-3270),(-2160,-4110),(-1210,-4660),(340,-4720),(1420,-3960),(1620,-2410),(1580,-1470)]
        yield 175,[(-480,-4670),(-480,-5070)]
        yield 184,[(-2710,-2020),(-784,-2140),(-210,-1760)]
    else:
        yield 420,[(-1800,-310),(-1740,-1460),(-1990,-2220),(-2020,-3620),(-2330,-4710),(-4180,-5070),(-6260,-4830),(-7460,-3950),(-7730,-2570),(-7410,-1220),(-7710,-330)]
        yield 236,[(-1890,-1580),(-2280,-1990),(-3640,-1980),(-4840,-2010),(-5410,-2210)]
        yield 258,[(-1800,-1650),(-735,-1790),(435,-1630),(1620,-1510)]
        yield 196,[(-3920,-5000),(-3810,-5340),(-3850,-5580)]
        yield 186,[(-2010,-3330),(-2480,-3190)]
def smooth(points):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        p=points[max(0,i-1)]
        q=points[min(len(points)-1,i+2)]
        n=max(6,round(math.dist(a,b)/58))
        for j in range(n):
            t=j/n
            yield tuple(a[v]+(b[v]-a[v])*t*t*(3-2*t)+.36*t*(1-t)*((1-t)*(b[v]-p[v])-t*(q[v]-a[v])) for v in (0,1))
    yield points[-1]
def height(row,x,y):
    i,j=(x+11500)/250,(y+9500)/250
    a,b=int(i),int(j)
    assert 0<=a<92 and 0<=b<46
    def line(k):return row[k*47+b]*(1-j+b)+row[k*47+b+1]*(j-b)
    return line(a)*(1-i+a)+line(a+1)*(i-a)
def paint(m,key,h,number,w,pts,route):
    color={'W06':(.216,.143,.093),'W04':(.265,.178,.095),'W03':(.125,.108,.095)}[districts[key]]
    q=list(smooth(pts))
    r=m.rng
    last=None
    for i,(x,y) in enumerate(q):
        dx,dy=[b-a for a,b in zip(q[max(i-1,0)],q[min(i+1,len(q)-1)])]
        s=hypot(dx,dy)
        row=[]
        dist=min(i,len(q)-1-i)
        width=w*(.5+.034*sin(i*.36)+.019*cos(i*.15))*min(1.,.51+dist*.21)
        offsets=(-1.24,-1,-.77,-.49,-.36,0,.36,.49,.77,1,1.24)
        shade=(.56,.7,.87,.61,.89,1.05,.95,.62,.94,.71,.52)
        route.append([round(x),round(y),round(h(x,y)+7)])
        for k,t in enumerate(offsets):
            d=t*width+r.uniform(-18,18)*abs(t)**3
            a,b=x-dy/s*d,y+dx/s*d
            z=h(a,b)+(-9 if abs(t)>1 else 3.7 if abs(t)==1 or k in (3,7) else 6.4)+number*.32+r.uniform(-.7,.7)
            if dist==0:z-=4.2+abs(t)*4.5
            row.append(((a,b,z),shade[k]*r.uniform(.65,.94)))
        if last:
            for a,b,c,d in zip(last,last[1:],row[1:],row):
                # The lateral direction is the left normal to the tangent.
                v=[a,b,c,d]
                if (b[0][1]-a[0][1])*(c[0][0]-a[0][0])<(b[0][0]-a[0][0])*(c[0][1]-a[0][1]):v.reverse()
                prev=len(m.parts.get('road',([],))[0])
                m.face('road',[p for p,t in v])
                if len(m.parts['road'][0])>prev:
                    m.parts['road'][2][-4:]=[tuple(t*j for j in color) for p,t in v]
        last=row
        for side in (-1,1):
            if r.random()<.54:
                a,b,z=row[9 if side==1 else 1][0]
                R=r.uniform(3,14)
                m.tube(r.choice(['rock','stone','rock']),(a,b,z-6),(a+2,b,z+r.uniform(1,5)),R,R*.67,6)
def lamp(m,x,y,h,side,k):
    art.post(m,x,y,h+321,h-76,13)
    for z in (23,65,215,304):m.tube('teal',(x,y,h+z),(x,y,h+z+9),18,18,10)
    curved_pipe(m,'iron',[(x,y,h+238),(x+side*35,y,h+326),(x+side*94,y,h+326),(x+side*94,y,h+277)],6)
    art.lantern(m,x+side*94,y,h+197)
    m.tube('gold',(x,y,h+317),(x,y,h+353),17,3,10)
    m.box('dark',(x+side*29,y,h+157),(113,14,39),0,side*3)
    m.box(k,(x+side*29,y,h+158),(98,16,25),0,side*3)
    for d in (-1,1):
        m.box('gold',(x+side*54,y,h+158+d*5),(19,18,3),0,-side*d*31)
def crate(m,x,y,z,k):
    shoe(m,'dark',(x,y,z+48),(134,96,96),7,3)
    for i in range(-3,4):
        m.box(k,(x+18*i,y,z+49),(16.7,99,88))
        m.box(k,(x+18*i,y,z+97),(16.7,99,5))
    for d in (-1,1):
        m.box('iron',(x+46*d,y,z+52),(8,105,98))
        m.box('wood',(x,y+52*d,z+48),(137,7,10),0,32*d)
def awning(m,x,y,h,k):
    # Curved waxed-cloth parcel shelter. Tied hoops over an open-sided walk-in bay.
    for i in range(19):
        m.box(m.rng.choice(['fir','oak','grey']),(x+(i-9)*28,y,h+14),(26.8,306,25))
    for d in (-1,1):
        for s in (-1,1):
            art.post(m,x+d*231,y+s*122,h+297,h-64,11)
            m.tube('wood',(x+d*231,y+s*122,h+185),(x+d*133,y+s*122,h+293),8,8,7)
        m.tube('dark',(x-263,y+d*122,h+294),(x+263,y+d*122,h+294),11,11,8)
    for i in range(11):
        x0=x+(i-5.5)*53
        def v(dx,j):
            t=(j/12-.5)*pi
            return (x0+dx,y+171*sin(t),h+254+69*cos(t)-7*sin(pi*dx/53))
        for j in range(12):
            q=[v(0,j),v(0,j+1),v(53,j+1),v(53,j)]
            for p in (q,q[::-1]):m.face('canvas' if i%3 else k,p)
            m.tube('dark',v(0,j),v(0,j+1),3,3,7)
        for d in (-1,1):m.box(k,(x0+26,y+d*171,h+240),(52,5,30+7*cos(i)))
    crate(m,x-137,y,h+27,'oak')
    butt(m,x+84,y+27,h+27,43)
    butt(m,x+160,y-41,h+27,34)
    art.lantern(m,x-159,y+48,h+127)
def forecourt(key,seed):
    row=hubs['Station_'+key]
    h=lambda x,y:height(row['heights'],x,y)
    road=Mesh(920+seed)
    yard=Mesh(192+seed)
    survey=[]
    for i,(w,pts) in enumerate(walkways(key)):
        survey.append([])
        paint(road,key,h,i,w,pts,survey[-1])
    color=dict(harbour='paint',ford='teal',posad='rust',castle='cloth',meadow='spruce')[key]
    fixtures=dict(ford=[(-1460,-1280),(-2430,-4850),(-7630,-5170),(1260,-5520)],posad=[(-2270,-1180),(-2410,-4790),(-7750,-4990),(830,-5480)],harbour=[(-1210,-1190),(-1630,-4230),(-6650,-5130),(-8230,-2020)],meadow=[(-1370,-1240),(-6590,-1740),(-6250,-4850)],castle=[(-2840,-2940),(-1650,-4990),(1060,-3210)])
    for i,(x,y) in enumerate(fixtures[key]):lamp(yard,x,y,h(x,y),1 if x<-2000 else -1,color)
    x,y=dict(ford=(-3850,-6280),posad=(-6380,-6470),harbour=(-3850,-5770),meadow=(-4500,-5110),castle=(-480,-5250))[key]
    awning(yard,x,y,h(x,y),color)
    for j in range(3):
        a,b=x+390+141*j,y+yard.rng.uniform(-65,67)
        if j:butt(yard,a,b,h(a,b)-2,30+7*j)
        else:crate(yard,a,b,h(a,b)-2,'grey')
    if key in ('ford','harbour'):
        # Raised timber walk through the damp strip at the platform foot.
        for i in range(23):
            x,y=(-1890 if key=='ford' else -1800),-347-i*28
            z=h(x,y)+13+3*sin(i*.28)
            yard.box(yard.rng.choice(['grey','oak','oak','fir']),(x,y,z),(yard.rng.uniform(285,305),26,14),yard.rng.uniform(-.35,.35))
            for d in (-1,1):
                yard.tube('iron',(x+d*119,y,z+6),(x+d*119,y,z+8),2.3,2.3,6)
        for d in (-1,1):yard.box('dark',(x+119*d,-657,1),(24,675,18))
    if key in ('castle','meadow'):
        for i in range(9):
            x,y=(-1960 if key=='castle' else -1830),-378-i*68
            for j in (-1,0,1):
                a=x+86*j+yard.rng.uniform(-4,4)
                shoe(yard,yard.rng.choice(['rock','stone','rock']),(a,y,h(a,y)+4),(82,64,15),11,3)
    return row,road,yard,survey
def bake(name,m,update=False):
    asset=dest+'/SM_'+name
    exists=eal.does_asset_exist(asset)
    if exists and not update:return asset
    if update:
        assert exists and name.endswith('_Lanes')
        import shutil
        path=src.parents[1]/'Content'/(asset[6:]+'.uasset')
        backup=src/'BeforePaths'/path.name
        backup.parent.mkdir(exist_ok=True)
        if not backup.exists():shutil.copy2(path,backup)
    if 'road' in m.parts:
        # Keep the weathered road colours in linear space.
        p,n,s,t=m.parts.pop('road')
        dyn,slots=art.base.to_dynamic(m)
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.set_editor_property('vertices',[u.Vector(*v) for v in p])
        buf.set_editor_property('normals',[u.Vector(0,0,1) for v in n])
        buf.set_editor_property('uv0',[u.Vector2D(x/253,y/253) for x,y,z in p])
        buf.set_editor_property('vertex_colors',[u.LinearColor(*v,1) for v in s])
        buf.set_editor_property('triangles',[u.IntVector(*v) for v in t])
        dyn.append_buffers_to_mesh(buf,len(slots))
        slots.append('road')
    else:dyn,slots=art.base.to_dynamic(m)
    opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opt.enable_recompute_normals=False
    if not exists:u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,asset,opt)
    mesh=u.load_asset(asset)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[art.pal[k] for k in slots]
    opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opt,u.GeometryScriptMeshWriteLOD())
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(mesh,False)
    print('WEST_COURT_MESH',name,dyn.get_triangle_count())
    return asset
def main():
    report={}
    for i,key in enumerate(districts):
        row,road,yard,survey=forecourt(key,i)
        name=districts[key]+'_'+key.title()
        assets={name+'_'+k:bake(name+'_'+k,m) for k,m in [('Lanes',road),('Parcels',yard)]}
        report[key]=dict(pos=row['pos'],angle=row['angle'],routes=survey,assets=assets)
    (src/'courts.json').write_text(json.dumps(report))
    print('WEST_COURTS',list(report))
if __name__=='__main__':main()
