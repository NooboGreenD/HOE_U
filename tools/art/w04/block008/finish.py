"""B02 detail skins. No change to B01 collision or path surfaces. Run at project root."""
from pathlib import Path
src=Path(__file__).with_name('build.py').read_text(encoding='utf-8-sig')
exec(src.split('def course')[0])
out=v/'B02'
rng=random.Random(826)
counts={}
def bump(name):counts[name]=counts.get(name,0)+1
def face(k,pts,s=1):
 a=pts[0]
 facet(m,k,pts,(a[0],a[1],a[2]-1),s)
def stone(k,pts,s):
 # slightly rounded shoulders. All vertices remain inside a single paved strip
 x,y,z=[sum(c)/4 for c in zip(*pts)]
 center=(x,y,z-.050)
 def mix(a,b,t):return [a[j]+(b[j]-a[j])*t for j in range(3)]
 low=[];high=[]
 for i,p in enumerate(pts):
    q=mix(p,(x,y,z),rng.uniform(.016,.038))
    low.append(q)
    r=mix(q,(x,y,z),rng.uniform(.064,.112))
    high.append((r[0],r[1],r[2]+rng.uniform(.007,.012)))
 face(k,high,s)
 for j in range(4):facet(m,k,[low[j-1],low[j],high[j],high[j-1]],center,s*.78)
 bump(k)
def course(a,c,dx,A,D,h,k='Paver',width=.55):
 # Keep bearing bed triangulation of B01
 n=round((c-a)/dx)
 for i in range(n):
    l=a+(c-a)*i/n;r=a+(c-a)*(i+1)/n
    def point(x,t):
        y=A(x)+(D(x)-A(x))*t
        return (x,y,h(x,y)+.016)
    if abs(D(l)-A(l))<.2 and width==.1:
        face('Damp',[point(l,0),point(r,0),point(r,1),point(l,1)],.59+rng.random()*.32)
        continue
    if width==.245:face('Joint',[point(l,0),point(r,0),point(r,1),point(l,1)],.7)
    road=width==.245
    num=round(abs(D(l)-A(l))/(.242 if road else width))
    if num<1:continue
    shift=.37 if i%2 and num>3 else 0
    cuts=[0]+[(j+shift+rng.uniform(-.135,.135))/num for j in range(1,num)]+[1]
    for j,(u,vv)in enumerate(zip(cuts,cuts[1:])):
        p=[point(l,u),point(r,u),point(r,vv),point(l,vv)]
        if not road:face('Joint',p,.67)
        x,y,_=p[0];off=abs(y-axis(x))
        wet=2.79<off<3.12 or (2.43<off<2.79 and sin(x*4.573)>.071) or (road and (abs(off-1.07)<.27 and cos(x*1.52+off)>.16 or sin(x*.91+y*.733)+cos(y*1.7) >1.62))
        damp=(wet and (off>2.79 or sin(x*13.8+y*37.6)>-.31)) or (x>6.49 and y<5.4 and sin(x*1.43+y*.715)>.68)
        tone=.57+rng.random()*.37+.061*sin(y*3+x*1.6)
        stone('Damp'if damp else ('Basalt' if road or rng.random()<.14 else 'Flag'),p,tone)
def rim(*args):pass
exec('a,c=-25,22'+src.split('a,c=-25,22')[1].split("save('Road')")[0])
save('Cobbles')
exec('def fill'+src.split('def fill')[1].split('# side return')[0])
for j,(l,r,Y,h,k) in enumerate([(-24.4,-17.71,17.41,6.41,'Lime'),(-17.71,-11.04,18.998,9.164,'Clay'),(-11.04,-4.41,20.36,6.59,'Lime'),(-4.41,1.72,21.04,9.301,'Lime')]):fill('pavement'+str(j),l,r,Y,1)
save('Flags')
lights=[]
for j,(x,y,z,t) in enumerate([(-15.482,18.55,1.64,-1),(-2.363,20.59,-.157,-1),(-8.826,19.197,.911,-1),(-16.046,5.575,1.84,1)]):
 bump('case')
 def piece(k,i,d,h,w,a,l):b(k,x+i,y+t*d,z+h,w,a,l)
 piece('Beam',0,-.241,.755,2.52,.045,1.616)
 for i in range(14):piece('Oak'if i%3 else 'Beam',(i-6.5)*.177,-.208,.761,.173,.027,1.525)
 piece('Cut',0,-.026,-.058,2.677,.752,.116)
 piece('Oak',0,.015,1.526,2.739,.8,.108)
 piece('GlassB',0,.261,.729,2.401,.009,1.461)
 for side in (-1,1):
    piece('Oak',side*1.217,.007,.725,.123,.548,1.612)
    piece('Beam',side*1.214,.288,.717,.149,.124,1.616)
    piece('Cut',side*1.214,.297,1.298,.183,.154,.092)
    bar('Beam',(x+side*.906,y-t*.205,z-.436),(x+side*.906,y+t*.238,z-.087),.117)
    piece('Oak',side*.613,.289,.717,.044,.058,1.461)
 for h in (.034,1.088,1.464):piece('Oak',0,.293,h,2.377,.08,.063)
 piece('gold',0,.288,1.408,2.412,.027,.014)
 for i in range(8):
    for q in [-1,1]:bar('Pewter',(x+(i-3.5)*.284-.134*q,y+t*.287,z+1.106),(x+(i-3.5)*.284+.134*q,y+t*.287,z+1.426),.012)
 # swinging trade board and wrought scrolls
 xx=1.536
 piece('Pewter',xx,.256,2.134,.066,1.44,.079)
 piece('Beam',xx,-.342,1.827,.114,.163,.941)
 bar('Pewter',(x+xx,y-t*.339,z+1.719),(x+xx,y+t*.322,z+2.123),.048)
 for q in [-1,1]:
    piece('Pewter',xx,.538+q*.244,1.989,.023,.024,.288)
    piece('gold',xx,.538,1.561+q*.289,.118,.794,.031)
 piece('Beam',xx,.538,1.561,.086,.801,.561)
 for side in [-1,1]:
    def sign(a,h):return (x+xx+side*.056,y+t*(.538+a),z+1.561+h)
    for i in range(12):
        def pt(i):return sign(.239*cos(i*pi/6),.206*sin(i*pi/6))
        rod('gold',pt(i),pt(i+1),.012,None,6)
    if j%2:
        for i in [-1,1]:bar('Flax',sign(-.092,i*.128),sign(.092,-i*.128),.029)
    else:
        bar('Flax',sign(0,-.144),sign(0,.141),.023)
        for i in [-1,1]:bar('Flax',sign(0,-.05),sign(i*.131,.089),.043)
 lights.append([x,y+t*.104,z+1.085,4.2,191])
# Loose render, sill stains, corbels, board shutters
for l,r,y,t,H in [(-24.4,-17.71,17.41,-1,6.41),(-17.71,-11.04,18.998,-1,9.164),(-11.04,-4.41,20.36,-1,6.59),(-4.41,1.72,21.04,-1,9.301),(-18.48,-11.193,4.412,1,8.927)]:
 x=(l+r)/2;z=walk(x,y,t)
 for i in range(115):
    X=rng.choice([l+.26,r-.26,x])+rng.uniform(-.135,.121)
    Z=z+rng.uniform(.85,H-.12)
    w=rng.uniform(.014,.092);h=rng.uniform(.031,.248)
    facet(m,'Flag' if i%4 else 'Joint',[(X+a*w,y+t*.008,Z+b1*h)for a,b1 in [(-1,0),(.07,1),(.746,.36),(.526,-.638)]],(X,y-t,Z),.64)
 for j in range(2 if H>8 else 1):
    for q in (-1,1):
        cx=x+q*(r-l)*.221;cz=z+4.907+j*2.88
        for s in (-1,1):
            b('Beam',cx+s*.803,y+t*.146,cz,.113,.247,1.74)
            b('Oak',cx+s*.566,y+t*.196,cz-1.026,.129,.367,.229)
            for h in (-.71,.71):b('Cut',cx+s*.803,y+t*.227,cz+h,.169,.121,.133)
        for i in range(4):
            X=cx+(i-1.5)*.374
            b('Oak',X,y+t*.148,cz,.031,.061,1.47)
            for h in [-.392,.392]:
                b('Beam',X,y+t*.139,cz+h,.379,.052,.045)
        b('Oak',cx,y+t*.234,cz-.843,1.977,.29,.097)
 for k in range(9):
    X=l+(k+.5)*(r-l)/9
    bar('Oak',(X,y,z+H-.483),(X,y+t*.383,z+H-.153),.087)
# Side bench, work light and arch
b('Oak',13.54,-6.59,-.232,1.04,1.36,.112)
for t in [-1,1]:
 for q in [-1,1]:
    x=13.54+t*.414;y=-6.59+q*.579;h=yard(x,y)
    b('Beam',x,y,(h-.278)*.5,.099,.098,-.278-h)
for x,y,z in [(11.39,-5.474,1.475),(10.119,4.153,.82)]:
 b('Beam',x,y,z+.347,.31,.29,.081)
 b('Flax',x,y,z,.189,.183,.351)
 for t in [-1,1]:
    b('Pewter',x,y,z+t*.195,.285,.28,.061)
    for q in [-1,1]:b('Pewter',x+t*.104,y+q*.104,z,.023,.023,.433)
 rod('Pewter',(x,y,z+.212),(x,y,z+.782),.021)
lights.extend([[6.803,6.941,.56,6.8,317],[10.038,3.892,.714,7,345],[11.51,-5.862,1.381,14,546],[12.68,-7.42,.746,8,355]])
save('Shops')
(out/'B02-plan.json').write_text(json.dumps(dict(lights=lights,counts=counts),indent=2))

