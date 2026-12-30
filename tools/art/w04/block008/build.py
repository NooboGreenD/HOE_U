"""B01. Local metres XY as H07, positive Y toward porters. Run from HOE_U."""
from pathlib import Path
D=Path(__file__).parent
exec((D.parent/'guild008/shell.py').read_text(encoding='utf-8-sig').split('def facewall')[0])
import runpy,bisect
out=v/'B01'
def read(n):return json.load(open(v.parent/(n+'.json')))
rng=random.Random(301)
def save(n):
 global m
 raw={k:[*p,m.uv[k]]for k,p in m.parts.items()}
 runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair'](raw,False)
 with gzip.open(D/(n+'.json.gz'),'wt',compresslevel=2)as h:json.dump(raw,h,separators=(',',':'))
 print(n,sum(len(p[3])for p in raw.values()),list(raw))
 m=Grain(308)
origin_x,origin_y,origin_z=B[8][1];ang=radians(B[8][2])
def world(x,y):return [round(origin_x+x*cos(ang)-y*sin(ang),4),round(origin_y+x*sin(ang)+y*cos(ang),4)]
def loc(x,y,z):return ((x-origin_x)*cos(ang)+(y-origin_y)*sin(ang),(y-origin_y)*cos(ang)-(x-origin_x)*sin(ang),z-origin_z)
way=[loc(x,y,z)for x,y,t,r,l,z,h,g in read('suburbways')['porters'][124:164]]
def interp(x,j):
 i=max(0,min(len(way)-2,bisect.bisect([q[0]for q in way],x)-1));a,c=way[i:i+2]
 return a[j]+(c[j]-a[j])*(x-a[0])/(c[0]-a[0])
def axis(x):return interp(x,1)
def rise(x):return interp(x,2)+.073+.111*min(clamp((x+25)/1.7),clamp((22-x)/1.7))
def clamp(x):return min(1,max(0,x))
def curb(x,t):
 centers=[(-22,1.3),(-1.3,1.25),(8.58,1.66),(15.46,1.22)]if t<0 else [(12.37,4.52),(17.65,1.21)]
 return .11*min(clamp((abs(x-a)-r)/.739)for a,r in centers)
def walk(x,y,t):
 d=abs(y-axis(x))
 z=rise(x)+.012+curb(x,t)+.024*max(0,d-3.1)
 if t>0:
    z-=.193*clamp((d-4.28)/1.2)*clamp((x-4.3)/1.37)*clamp((16.31-x)/1.5)
    z+=clamp((y-20.32)/5.12)*clamp((x-16.2)/.4)*(-4.003-z)
 if t<0:
    z+=.115*clamp((-x-15)/5)*clamp((d-4)/3)
    z+=clamp((11-y)/4)*clamp((x-5.73)/.69)*clamp((13.41-x)/2.63)*(-2.034-z)
 return z
def yard(x,y):
 return -2.034+max(0,5.9-y)*.074+max(0,-y-5.7)*.09+max(0,7.88-x)*.157
mask={}
def poly(n,q):mask[n]=[world(x,y)for x,y in q]
def rect(n,x,u,y,h):poly(n,[(x,y),(u,y),(u,h),(x,h)])
def top(k,pts):
 a=pts[0]
 facet(m,k,pts,(a[0],a[1],a[2]-2))
def course(a,c,dx,A,D,h,k='Paver',width=.55):
 # full bearing bed and individually cut, tipped flags
 n=round((c-a)/dx)
 for i in range(n):
    l=a+(c-a)*i/n;r=a+(c-a)*(i+1)/n
    def surf(u,w,eps,z):
        pts=[]
        for x,q in [(l+eps,u),(r-eps,u),(r-eps,w),(l+eps,w)]:
            y=A(x)+(D(x)-A(x))*q
            pts.append((x,y,h(x,y)+z))
        return pts
    top('Slate',surf(0,1,0,0))
    num=max(1,round(abs(D(l)-A(l))/width))
    for j in range(num):
        top(rng.choice(k)if isinstance(k,list)else k,surf((j+.012)/num,(j+.988)/num,.004,rng.uniform(.005,.012)))
def rim(a,c,dx,A,H,U):
 for i in range(round((c-a)/dx)):
    x=a+i*dx;p=[]
    for q in (x,x+dx):
        y=A(q);p+=[(q,y,H(q,y)),(q,y,U(q,y))]
    facet(m,'Paver',[p[0],p[1],p[3],p[2]],(x,p[0][1]-.5,p[0][2]))
a,c=-25,22
cob=['Paver']*8+['Slate']
for t in [-1,1]:
 def line_at(d):return lambda x:axis(x)+t*d
 def crown(x,y):return rise(x)+.049*(1-abs(y-axis(x))/2.79)
 course(a,c,.319,line_at(0),line_at(2.79),crown,cob,.245)
 # P02 18 cm trough, 17 cm lip, 11 cm curb; 73.9 cm ramps
 def trough(x,y):return rise(x)-.011+.014*abs(abs(y-axis(x))-2.88)/.09
 for d in (2.79,2.88):course(a,c,.47,line_at(d),line_at(d+.09),trough,'Slate',.1)
 def pavement(x,y):return walk(x,y,t)
 rim(a,c,.25,line_at(2.97),trough,pavement)
 course(a,c,.5,line_at(2.97),line_at(3.14),pavement)
 far=lambda x:axis(x)+t*5.48
 course(a,c,.5,line_at(3.14),far,pavement,'Paver',.585)
 rim(a,c,.25,far,pavement,lambda x,y:pavement(x,y)-.68)
poly('porters',[(x,axis(x)+t*5.49)for t in [-1,1]for x in (range(a,c+1) if t==-1 else range(c,a-1,-1))])
save('Road')
def fill(n,x,u,y,t=-1):
 end=lambda x:axis(x)+t*5.48
 course(x,u,.461,lambda x:y,end,lambda x,y:walk(x,y,t),['Paver','Paver','Slate'],.43)
 poly(n,[(x,y),(u,y)]+[(s,end(s))for s in [u]+list(range(ceil(u)-1,ceil(x)-1,-1))+[x]])
fill('007',-22.69,-18.48,1.374)
fill('wing',-18.48,-11.15,4.314)
fill('008L',-11.15,-1.45,5.106)
fill('008',-1.45,1.45,8.688)
fill('008R',1.45,6.42,5.106)
fill('arch',6.42,10.78,5.91)
fill('009L',10.78,13.43,6.018)
fill('009',13.43,16.33,8.713)
fill('009R',16.33,19.96,6.52)
fill('022',16.354,19.77,25.61,1)
for n,x,u,y,h in [('court',6.42,10.78,-7.12,5.91),('rear',-.6,14.48,-10.65,-7.12),('shed',10.78,14.48,-7.12,-4.59)]:
 rect(n,x,u,y,h);course(x,u,.368,lambda x:y,lambda x:h,yard,cob,.317)
rim(-.6,14.4,.25,lambda x:-10.65,yard,lambda x,y:yard(x,y)-1.2)
# side return and buried stone skirting at open edges
for x,y1,y2 in [(10.754,-7.12,6.03),(14.46,-10.65,-4.59),(-.58,-10.65,-7.12),(16.36,20.43,25.61),(19.76,20.43,25.61),(-22.68,1.38,4.44),(19.95,6.53,9.23)]:
 for j in range(19):
    y=y1+(y2-y1)*(j+.5)/19
    z=yard(x,y)if y<6.03 and x>-1 else walk(x,y,1 if y>20 else -1)
    b('Paver',x,y,z-.633,.035,(y2-y1)/19+.003,1.18)
# Irregular edge ribbons below paving where neighbouring grids share a boundary.
for x,y1,y2 in [(6.42,5.1,10.12),(10.78,5.91,10.11),(13.43,6.014,8.85),(16.33,6.51,8.82),(-1.45,5.11,8.69),(1.45,5.11,8.69)]:
 for j in range(25):
    y=y1+(y2-y1)*(j+.5)/25
    b('Paver',x,y,walk(x,y,-1)-.468,.066,(y2-y1)/25+.014,.917)
for j in range(18):
 x=6.417+(j+.5)*4.37/18
 b('Paver',x,5.998,-2.265,4.37/18+.005,.437,.461)
for x in [6.628,10.478]:b('Paver',x,5.61,-2.301,.452,1.105,.782)
for i in range(10):
 x=6.434+(i+.5)*.436
 b('Paver',x,6.077,-2.085,.435,1.219,.281)
for i in range(18):
 x=-.6+(i+.5)*.441
 b('Paver',x,-7.172,yard(x,-7.172)-.164,.443,.703,.432)
rect('rearFlashing',-.6,7.338,-7.524,-6.82)
save('Court')
# Street wings: closed shopfronts with separate plinths
def roof(x,y,z,w,d,h):
 for t in [-1,1]:
    A=(x-w/2,y+t*d/2,z);Q=(x+w/2,y+t*d/2,z)
    bar('Beam',A,Q,.205)
    for i in range(12):
        def p(j,a):return (x+a*w/2,y+t*d/2*(1-j/12),z+j*h/12)
        top('Slate'if i%4 else 'Beam',[p(i,-1),p(i,1),p(i+1,1),p(i+1,-1)])
        bar('Beam',p(i,-1),p(i,1),.039)
    for s in (-1,1):bar('Oak',(x+s*w/2,y+t*d/2,z),(x+s*w/2,y,z+h),.133)
    facet(m,'Lime',[(x+t*(w/2-.117),y+j*d/2,z+(.0 if j else h))for j in [-1,0,1]],(x,y,z))
 bar('Beam',(x-w/2,y,z+h),(x+w/2,y,z+h),.16)
def win(x,y,z,w,t,h=1.48):
 b('Beam',x,y,z,w,.135,h)
 for i in range(4):
    a=x+(i-1.5)*w/4
    b('Glaze' if i%3 else 'Slate',a,y+t*.076,z,w*.227,.04,h-.061)
    for r in (-1,1):bar('Pewter',(a-w*.106,y+t*.114,z+r*h*.46),(a+w*.106,y+t*.114,z-r*h*.46),.017)
 for j in [-1,0,1]:
    b('Oak',x+j*w/2,y+t*.113,z,.102,.174,h+.163)
    b('Oak',x,y+t*.118,z+j*h/2,w+.22,.192,.094)
 b('Cut',x,y+t*.18,z-h/2-.095,w+.36,.318,.113)
def house(n,l,r,Y,d,H,t,k,bay):
 x=(l+r)/2;w=r-l;y=Y-t*d/2;z=walk(x,Y,t);e=z+H
 rect(n,l,r,min(Y,Y-t*d),max(Y,Y-t*d))
 b('Paver',x,y,z-.43,w,d,2.54)
 b(k,x,y,(e+z+.79)/2,w,d,H-.79)
 for i in range(3):
    for j in range(8):
        b('Paver',l+(j+.5)*w/8,Y,z-.156+i*.348,w/8-.012,.193,.336)
 for i in [-1,1]:
    a=x+i*(w/2-.104)
    b('Beam',a,Y,z+H/2,.196,.235,H+.12)
    bar('Oak',(a,Y+t*.137,e-1.54),(a-i*1.04,Y+t*.137,e-.213),.154)
 for u in (z+.791,z+3.474,e-.139):b('Beam',x,Y,u,w,.267,.187)
 if H>8:b('Beam',x,Y,z+6.32,w,.286,.187)
 for j in range(2 if H>8 else 1):
    for q in (-1,1):
        win(x+q*w*.221,Y,z+4.907+j*2.88,1.521,t)
        win(x+q*w*.221,Y-t*d,z+4.907+j*2.88,1.248,-t)
 door=x+w*.286
 base=walk(door,Y,t)
 for j in range(2):b('Paver',door,Y+t*(.244+.258*j),base+.086-.07*j,1.544,.551,.181)
 b('Beam',door,Y,base+1.414,1.358,.18,2.494)
 for j in range(7):b('Oak',door+(j-3)*.153,Y+t*.097,base+1.396,.146,.069,2.196)
 for j in [-1,1]:
    b('Paver',door+j*.621,Y+t*.109,base+1.418,.151,.22,2.47)
    b('Pewter',door,Y+t*.144,base+1.46+j*.742,1.09,.042,.062)
 b('Oak',door,Y+t*.121,base+2.656,1.515,.297,.21)
 rod('gold',(door+.342,Y,base+1.327),(door+.342,Y+t*.213,base+1.327),.055)
 X=x-w*.166
 if bay:
    b('Beam',X,Y+t*.34,z+2.08,2.797,.732,2.116)
    for j in (-1,1):bar('Oak',(X+j*.892,Y,z+.609),(X+j*.892,Y+t*.738,z+1.135),.174)
    win(X,Y+t*.713,z+2.094,2.546,t,1.845)
    for j in range(5):b('Slate',X,Y+t*(j*.208),z+3.42-j*.077,3.126,.238,.096)
 else:
    win(X,Y,z+1.957,2.819,t,1.861)
    if H>8:
        for i in range(12):bar('Clay'if i%2 else 'Cut',(X+(i-5.5)*.274,Y,z+3.388),(X+(i-5.5)*.274,Y+t*1.039,z+2.91),.278,.068)
 roof(x,y,e,w+.18,d+.817,2.381)
 b('Paver',x-.662,y,e+1.863,.721,.624,3.28)
 b('Beam',x-.662,y,e+3.512,.834,.733,.123)
 for j in range(9):b('Oak',l+(j+.5)*w/9,Y+t*.164,e-.184,.129,.538,.233)
 for t2 in [-1,1]:
    if not ((n=='opposite3'and t2==1)or(n=='opposite0'and t2==-1)):continue
    a=x+t2*w*.5
    for hh in [z+.83,z+3.46,e-.144]:b('Beam',a,y,hh,.216,d,.164)
    for s in (-1,1):
        b('Oak',a,y+s*2.345,z+H/2,.196,.181,H)
        bar('Oak',(a,y+s*2.3,e-.21),(a,y+s*1.392,e-1.39),.148)
        for h in [z+2,z+4.896]+([z+7.82]if H>8 else []):
            b('Beam',a,y+s*1.084,h,.171,1.298,1.739)
            b('Glaze',a+t2*.104,y+s*1.084,h,.072,1.071,1.48)
            b('Oak',a+t2*.154,y+s*1.084,h,.067,.067,1.569)
            for u in (-1,0,1):b('Oak',a+t2*.161,y+s*1.084,h+u*.779,.132,1.373,.081)
    b('Oak',a,y,e+1.04,.179,.174,2.46)
for j,(l,r,Y,h,k) in enumerate([(-24.4,-17.71,17.41,6.41,'Lime'),(-17.71,-11.04,18.998,9.164,'Clay'),(-11.04,-4.41,20.36,6.59,'Lime'),(-4.41,1.72,21.04,9.301,'Lime')]):
 house('opposite'+str(j),l,r,Y,5.014,h,-1,k,j%2==0)
 fill('pavement'+str(j),l,r,Y,1)
house('west',-18.48,-11.193,4.412,4.422,8.927,1,'Lime',True)
# Two-sided gallery over portal
cx=8.579;ay=6.136;az=-2.049
b('Lime',cx,ay-.94,az+5.73,4.231,1.923,2.651)
for t in [-1,1]:
 yy=ay-.94+t*.961
 for j in [-1,1]:
    win(cx+j*.883,yy,az+5.763,1.296,t,1.422)
    b('Beam',cx+j*1.987,yy,az+5.718,.17,.242,2.838)
 for z in [4.526,6.928]:b('Beam',cx,yy,az+z,4.21,.266,.186)
for t in [-1,1]:
 x=cx+t*1.871
 b('Paver',x,ay-1.397,.127,.477,.813,4.368)
 bar('Oak',(x,ay-1.698,1.39),(x,ay-2.147,2.489),.191)
 b('Oak',x,ay-1.986,2.422,.394,.43,.239)
roof(cx,ay-.94,az+7.064,4.319,2.696,1.586)
# court work bay along eastern return
for y in [-9.92,-5.17]:
 for x in [11.342,14.18]:
    z=yard(x,y)
    b('Paver',x,y,z+.124,.399,.398,.462)
    b('Oak',x,y,(z+2.267)/2,.217,.217,2.267-z)
    bar('Beam',(x,y,1.412),(x,y+(.646 if y<-8 else -.646),2.182),.117)
 bar('Oak',(11.22,y,2.16),(14.31,y,2.16),.226)
for x in [11.342,14.18]:bar('Oak',(x,-10.28,2.159),(x,-4.884,2.159),.206)
for j in range(12):b('Slate',11.216+j*.28,-7.519,2.315+j*.078,.317,5.486,.126)
b('Paver',7,-10.62,-.364,15.28,.315,2.477)
for x in [-.48,3.27,7.011,10.72,14.312]:
 b('Paver',x,-10.621,.315,.457,.47,2.06)
 b('Slate',x,-10.621,1.342,.516,.521,.135)
b('Beam',6.98,-10.621,.932,15.239,.422,.155)
# handcart
z=yard(12.51,-7.5)
for t in [-1,1]:
 x=12.51+t*.614
 def hub(j):return (x,-7.5+.494*cos(j*pi/10),z+.526+.494*sin(j*pi/10))
 for j in range(20):
    rod('Beam',hub(j),hub(j+1),.047,None,6)
    if j%2==0:bar('Oak',(x,-7.5,z+.526),hub(j),.046)
 b('Oak',12.51+t*.442,-7.149,z+.655,.077,2.86,.107)
 for j in range(4):b('Cut',12.51+t*.489,-7.712,z+.879+j*.131,.046,1.641,.121)
rod('Pewter',(11.74,-7.5,z+.526),(13.28,-7.5,z+.526),.079)
b('Oak',12.51,-7.712,z+.735,1.029,1.637,.113)
# stone wash bench and toe wall, roof braces, crate stack, cart rests
for j in range(13):
 y=-10.397+j*.437
 b('Paver',14.277,y,yard(14.277,y)+.198,.319,.433,.533)
 b('Slate',14.277,y,yard(14.277,y)+.471,.361,.434,.068)
for x in [11.342,12.761,14.18]:
 h=2.219+(x-11.216)*.278
 b('Oak',x,-7.519,h,.149,5.321,.152)
 for y in [-9.92,-5.17]:
    b('Beam',x,y,(h+2.142)*.5,.161,.167,h-2.067)
for t in [-1,1]:
 x=12.51+t*.442
 b('Oak',x,-6.461,z+.275,.087,.104,.757)
b('Cut',12.51,-8.493,z+.988,1.033,.067,.486)
for x,y,q in [(13.46,-9.41,0),(12.47,-9.41,0),(13.398,-9.41,.822)]:
 u=yard(x,y)+q+.398
 b('Oak',x,y,u,.883,.744,.817)
 for t in [-1,1]:
    b('Beam',x,y,u+t*.322,.902,.778,.057)
    bar('Cut',(x-.381,y+t*.396,u-.297),(x+.381,y+t*.396,u+.297),.063)
save('Row')
arch=json.load(gzip.open(D.parent/'roadside/B01/Portal.json.gz'))
assert max(abs(p[0])for r in arch.values()for p in r[0])==212.5
for p,n,s,tr,uv in arch.values():
 for q in p:q[:]=[q[0]+cx*100,ay*100-q[1],q[2]+az*100]
 for q in n:q[1]*=-1
 for q in tr:q[1],q[2]=q[2],q[1]
with gzip.open(D/'Arch.json.gz','wt')as h:json.dump(arch,h)
rect('portal',cx-2.125,cx+2.125,ay-1,ay)
(out/'B01-mask.json').write_text(json.dumps(dict(C1metres=mask,base=B[8][1],yaw=B[8][2]),indent=1))
paths={}
for d in (-4.12,0,4.12,-1.7,1.7):
 paths[str(d)]=[(x,axis(x)+d,rise(x))for x in range(-25,23)]
paths['arch']=[(8.58,y,yard(8.58,y)if y<6 else walk(8.58,y,-1))for y in range(13,-9,-1)]+[(10.48,-8.51,yard(10.48,-8.51)),(10.48,-6.29,yard(10.48,-6.29))]
paths['cross']=[(1,axis(1)+i,rise(1))for i in range(-5,6)]
paths['square']=[loc(x,y,z)for x,y,t,r,l,z,h,g in read('suburbways')['square'][-11:]]+[(14,15,-3.38)]
for i in [7,8,9,22]:
 typ,base,t,s,l,landing,*_=B[i]
 paths[str(i)]=[loc(*p) for p in read('aprons')[i]][::-1]+[loc(*local((0,4.78*s+.023,.024),base,t))]
(out/'B01-paths.json').write_text(json.dumps(paths))
for r in mask.values():
 for x,y in r:assert 90<y<163 and 490<x<570

