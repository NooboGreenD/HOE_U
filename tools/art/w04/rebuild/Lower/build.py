"""Lower. Atlas local XY metres, Z up. No editor dependencies."""
from pathlib import Path
import math, csv, gzip, json, random, struct, hashlib, collections
from math import hypot, sin, cos, pi, sqrt
OUT=Path(__file__).resolve().parent
ATLAS=OUT.parents[4]/'docs/w04/atlas'
def read(name):return list(csv.DictReader((ATLAS/(name+'.csv')).open(encoding='utf-8-sig')))
def points(r):return [tuple(map(float,p.split(',')))for p in r.split()]
sites={i['unit']:i for i in read('lots') if i['unit'].startswith('B')}
bounds={i['name']:points(i['polygon'])for i in read('volumes')}
use={i['unit']:i['rights'] for i in read('move')}
assert len(sites)==136 and set(sites)=={'B%03d'%i for i in range(136)}
def alt(y):return -52-(y-296)*.1
def dot(a,b):return sum(i*j for i,j in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2]for i in range(3))
def unit(a):
    s=hypot(*a); assert s>1e-8
    return tuple(x/s for x in a)
class Mesh:
    def __init__(self):self.data={};self.tris=0
    def face(self,k,q,out,shade=.76):
        # Unreal uses reversed indices relative to a conventional right handed cross product.
        ps=[world(*v)for v in q];u=unit(sub(ps[1],ps[0]));n=unit(cross(sub(ps[2],ps[0]),u));v=cross(u,n)
        if dot(n,sub(ps[0],world(*out,check=False)))<0:ps.reverse();n=tuple(-i for i in n)
        p,N,S,t,uv=self.data.setdefault(k,[[],[],[],[],[]]);idx=len(p)
        n=tuple(round(i,6)for i in n)
        for a in ps:
            p.append(a);N.append(n);S.append(shade)
            uv.append(tuple(round(dot(sub(a,ps[0]),b)/150,6)for b in (u,v)))
        t.extend((idx,idx+j,idx+j+1) for j in range(1,len(q)-1));self.tris+=len(q)-2
    def box(self,k,x,y,z,w,d,h,shade=.8):
        assert min(w,d,h)>.0001,(key,k,x,y,z,w,d,h)
        pts=[(x+i*w/2,y+j*d/2,z+l*h/2) for i in (-1,1) for j in (-1,1)for l in (-1,1)]
        for ids in ((0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)):
            self.face(k,[pts[i]for i in ids],(x,y,z),shade)

def world(x,y,z,check=True):
    if check:assert -.0001<=y<=D+.0001 and abs(x)<=W/2+.0001,(key,x,y,z,W,D)
    return (round((cx+ux*x+vx*y)*100,3),round((cy+uy*x+vy*y)*100,3),round(z*100,3))
def base(x,y):return alt(cy+uy*x+vy*y)
def panel(mat,x,z,w,h,bump,shade=.8):
    y=F+sign*bump
    deco.face(mat,[(x+i*w,y,z+j*h)for i,j in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],(x,y-sign,z),shade)
def plank(mat,x,z,w,h,bump,depth,shade=.8):
    deco.box(mat,x,F+sign*bump,z,w,depth,h,shade)
def skew(mat,x,z,X,Z,width,bump):
    a=Z-z;b=x-X;c=hypot(a,b)/width*2;a/=c;b/=c;y=F+sign*bump
    deco.face(mat,[(x-a,y,z-b),(x+a,y,z+b),(X+a,y,Z+b),(X-a,y,Z-b)],(x,F,z),.75)
def window(x,z,w,h,premium=False,shop=False,shutters=False):
    # Recessed sash on an extruded masonry or timber casing, no coincident glass.
    rim='Paver' if guild else 'Oak' if premium else 'Beam'
    plank(rim,x,z,w+.2,h+.2,.06,.17,.71)
    panel('Beam',x,z,w+.04,h+.04,.148,.5)
    panel('Glaze',x,z,w,h,.155,.73)
    n=4 if shop else 2
    for j in range(1,n):panel('Beam',x+w*(j/n-.5),z,.043,h,.164)
    for j in ([.36,.74]if premium else [.62]):panel('Oak',x,z+h*(j-.5),w,.059,.172)
    if premium:
        plank('Cut',x,z-h/2-.116,w+.36,.123,.14,.32,.72)
        plank(rim,x,z+h/2+.129,w+.32,.105,.112,.28,.84)
    if shutters:
        for i in (-1,1):
            X=x+i*(w/2+.273)
            plank('Wine' if num%3==0 else 'Oak',X,z,.318,h+.055,.072,.076,.75)
            for s in (-1,1):panel('Beam',X,z+s*h*.34,.315,.073,.118)
def arch(x,z,r,thick):
    for i in range(12):
        def at(j,a):
            t=(i+j)*pi/12;return (x+a*cos(t),F+sign*.21,z+a*sin(t))
        deco.face('Cut' if i in (5,6) else 'Paver',[at(0,r),at(.98,r),at(.98,r+thick),at(0,r+thick)],(x,F,z),.68+.037*(i%6))
        deco.face('Beam',[at(0,r),at(1,r),at(1,r-.073),at(0,r-.073)],(x,F,z),.6)
def lamp(x,z):
    plank('Pewter',x,z+.27,.064,.08,.28,.565)
    plank('Straw',x,z,.184,.314,.49,.185,.96)
    for j in (-1,1):plank('Beam',x,z+j*.175,.25,.079,.49,.25)
def signboard(x,z):
    plank('Oak',x,z+.47,.081,.12,.402,.789)
    plank('Pewter',x,z+.27,.033,.31,.55,.033)
    plank('Wine'if num%2 else 'Beam',x,z-.11,.104,.641,.55,.434)
    for j in (-1,1):
        for i in (-1,1):plank('gold',x+j*.054,z-.11+i*.269,.012,.044,.55,.42)
def banner(x,z):
    # Heraldic field reserved for later owner marks.
    plank('Beam',x,z,1.58,1.75,.208,.184)
    for q,r in ((.315,.792),(.335,.685)):
        y=F+sign*q;a=1 if r>.7 else .88
        deco.face('Copper'if r>.7 else 'Wine',[(x-r,y,z+a),(x+r,y,z+a),(x+r,y,z-.43*a),(x,y,z-1.24*a),(x-r,y,z-.43*a)],(x,F,z),.86)
    for i in (-1,1):skew('gold',x+i*.43,z+.27,x,z-.42,.092,.35)
    panel('gold',x,z+.29,.89,.081,.37)
def awning(x,z,w):
    n=max(5,int(w/.47))
    for j in range(n):
        X=x-w*.5+j*w/n;R=X+w/n
        k='Flax' if j%2 else ('Wine','Clay','Wool')[num%3]
        q=[(a,F+sign*b,z-.49*b)for a,b in [(X,0),(R,0),(R,.823),(X,.823)]]
        deco.face(k,q,(x,F,z-1),.81)
        deco.face(k,[(a,b,c-.027)for a,b,c in q],(x,F,z+1),.68)
        panel(k,(X+R)/2,z-.49*.823-.078,w/n,.16,.823,.72)
    for i in (-1,1):plank('Pewter',x+i*w*.455,z-.445,.051,.056,.4,.832)
def street(front):
    global F,sign
    F=frontY if front else rearY;sign=-1 if front else 1
    sill=base(door,F)+.12
    # Plinth, opening and lintel form one continuous protected vestibule opening.
    for a,b in [(-L,door-clear/2),(door+clear/2,L)]:
        core.box('Paver',(a+b)/2,F-sign*.115,(floor0+topPlinth)/2,b-a,.23,topPlinth-floor0,.68)
        core.box(finish,(a+b)/2,F-sign*.115,(topPlinth+roofZ)/2,b-a,.23,roofZ-topPlinth,tint)
        plank('Cut',(a+b)/2,topPlinth,b-a,.136,.078,.2,.77)
    core.box(finish,door,F-sign*.115,(sill+doorH+roofZ)/2,clear,.23,roofZ-sill-doorH,tint)
    for i in (-1,1):
        x=door+i*(clear/2+.107)
        plank('Paver' if guild or trade else 'Beam',x,sill+doorH/2,.207,doorH+.25,.098,.26)
        if front:
            for j in range(3):plank('Cut'if guild else 'Paver',x,sill+(j+.5)*.216,.25,.199,.119,.29,.72)
    plank('Beam',door,sill+doorH+.095,clear+.49,.214,.112,.3)
    if front:
        lamp(door-math.copysign(clear*.5+.45,door),sill+2.35)
        if trade:signboard(door-math.copysign(clear*.5+.92,door),sill+2.45)
    # Structural bands tie each storey together.
    band='Cut'if guild else 'Beam'
    for z in [level+i*storey for i in range(N-1)]+[roofZ-.15]:
        plank(band,0,z,2*L,.185,.086,.25)
        if front:plank('Oak'if not guild else 'Paver',0,z+.14,2*L,.073,.157,.316)
    for i in (-1,1):
        plank(band,i*(L-.13),(roofZ+topPlinth)/2,.208,roofZ-topPlinth,.092,.208)
        if front and not guild:
            skew('Oak',i*(L-.17),roofZ-1.15,i*(L-.87),roofZ-.237,.139,.029)
    if guild and front:
        for idx,x in enumerate((-5.8,0,5.8)):
            arch(x,base(x,F)+2.32,1.81,.32)
            for a in [-1,1]:
                y=base(x+a*1.94,F)
                plank('Paver',x+a*1.96,y+1.22,.342,2.52,.083,.25)
                plank('Cut',x+a*1.96,y+2.34,.5,.195,.102,.314)
            if idx!=2:window(x,base(x,F)+1.62,3.27,2.22,True,True)
        banner(0,level+.43)
    else:
        for a,b in [(-L+.35,door-clear/2-.39),(door+clear/2+.39,L-.35)]:
            if b-a<1.67:continue
            n=max(1,round((b-a)/(3.91 if trade else 2.84)))
            for j in range(n):
                x=a+(j+.5)*(b-a)/n
                w=min(2.84 if trade else 1.45,(b-a)/n-.48)
                shop=trade and front
                h=1.69 if shop else 1.37
                window(x,max(topPlinth+.98,level-1.57),w,h,front,shop)
            if front and trade and b-a>2.65:awning((a+b)*.5,level-.169,b-a-.1)
    for f in range(N-1):
        z=level+storey*(f+.51)
        n=6 if guild else min(5,max(2,round(W/(2.95 if front else 3.4))))
        step=2*L/n
        for j in range(n):
            x=-L+(j+.5)*step
            if j:plank(band,x-step/2,z-.025,.119,storey-.18,.051,.142)
            window(x,z,min(1.43 if front else 1.13,step-.81),1.68 if guild else 1.395,front,False,front and step>2.82 and (num+j+f)%4==1)
            if front and guild and f==0:arch(x,z+.69,.74,.18)
            if front and (j+f+num)%3==0:plank('Oak',x,level+storey*f-.17,.196,.32,.153,.294)
    if front and num%3!=1:
        x=-L+.244
        plank('Copper',x,(roofZ+topPlinth)/2,.087,roofZ-topPlinth,.259,.09)
        for j in range(N):plank('Pewter',x,topPlinth+.35+storey*j,.129,.124,.264,.127)

def roof():
    # Alternate a street gable with an eaves front. Roof never crosses the lot.
    end=(num%5 in (0,1) and not guild)
    a=L+.036 if end else D/2-.056
    b=D/2-.083 if end else L+.022
    lift=min(3.64,a*(.577+.054*(num%4))) if not guild else 4.12
    def roofpt(x,y,z):return (x,D/2+y,roofZ+z) if end else (y,D/2+x,roofZ+z)
    center=roofpt(0,0,-.7)
    for t in (-1,1):
        # Inclined slate courses, standing seams and ridge.
        for j in range(10):
            q=[roofpt(t*a*(1-u/10),s*b,lift*u/10)for u,s in [(j,-1),(j,1),(j+1,1),(j+1,-1)]]
            deco.face('Slate'if num%7 else 'Clay',q,center,.69+.026*((j+num)%5))
            deco.face('Beam',[q[0],q[1],(q[1][0],q[1][1],q[1][2]+.046),(q[0][0],q[0][1],q[0][2]+.046)],center,.7)
        for j in range(-2,3):
            y=j*b/2.5
            deco.face('Pewter' if guild else 'Beam',[roofpt(t*a*u,y+v,.052+lift*(1-u))for u,v in [(0,0),(1,0),(1,.039),(0,.039)]],center,.68)
        core.face(finish,[roofpt(-a,t*(b-.042),-.03),roofpt(a,t*(b-.042),-.03),roofpt(0,t*(b-.042),lift)],center,tint)
        for s in (-1,1):
            deco.face('Oak',[roofpt(s*a*u,t*b,lift*(1-u)+v)for u,v in [(0,.05),(1,.05),(1,-.116),(0,-.116)]],center,.74)
        if end:
            plankY=D/2+t*(b-.021)
            deco.box('Beam',0,plankY,roofZ+lift*.43,.147,.072,lift*.87)
            for s in (-1,1):
                deco.box('Oak',s*.69,plankY,roofZ+.825,.746,.091,1.088)
                deco.box('Slate',s*.69,plankY+t*.046,roofZ+.825,.542,.035,.907)
                deco.box('Beam',s*.69,plankY+t*.063,roofZ+.825,.05,.024,.925)
        else:
            deco.box('Copper'if guild else 'Beam',0,D/2+t*(a-.087),roofZ-.05,2*b,.161,.173)
    deco.box('Beam',0,D/2,roofZ+lift,.155 if end else 2*b,2*b if end else .155,.183)
    for i in range(2 if guild else 1):
        x=(1 if num%2 else -1)*.243*W*(-1)**i
        y=D*(.43+.06*(num%4))
        for mat,off,w,h in [('Paver',-.74,.663,3.54),('Cut',1.148,.83,.19),('Beam',1.28,.701,.083),('Clay',1.5,.43,.365),('Cut',1.693,.52,.09)]:
            deco.box(mat,x,y,roofZ+lift+off,w,w*.88,h,.73)
    if not end and frontY>.5:
        for i in range(3 if guild else (1 if num%2 else 2)):
            x=(-5.8+i*5.8)if guild else (0 if num%2 else (-1 if i==0 else 1)*W*.206)
            y=.935;z=roofZ+.211
            deco.box('Beam',x,y+1,z+.631,1.344,2,1.26)
            deco.box('Cut',x,y-.025,z+.622,1.249,.137,1.139)
            deco.box('Glaze',x,y-.11,z+.622,.973,.057,.96)
            for w,h in ((.08,1.04),(1.041,.08)):deco.box('Beam',x,y-.15,z+.622,w,.055,h)
            for t in [-1,1]:
                deco.face('Slate',[(x+t*dx,y+dy,z+1.714-dx*.601) for dx,dy in [(0,-.32),(.858,-.32),(.858,3.2),(0,3.2)]],(x,y,z))
            deco.face('Oak',[(x-.796,y-.196,z+1.227),(x+.796,y-.196,z+1.227),(x,y-.196,z+1.714)],(x,y+1,z))
def hall():
    # Sky occlusion, continuous floor and aisle. Guard return framing from both ends.
    for i in (-1,1):
        core.box(finish,i*(L-.109),D/2,(floor0+roofZ)/2,.217,D-frontY-(D-rearY)-.46,roofZ-floor0,tint)
    for s in (-1,1):
        x=door+s*(clear/2+.116)
        core.box('Lime',x,(frontY+rearY)*.5,(floor0+level)/2,.23,rearY-frontY-.46,level-floor0,.75)
        for j in range(1,5):
            y=frontY+(rearY-frontY)*j/5
            z=base(x,y)
            deco.box('Oak',x-s*.121,y,(level+z)/2,.094,.183,level-z,.65)
            if s==1:deco.box('Beam',door,y,level-.172,clear,.174,.208)
    floor=[(door+s*clear/2,y,base(door+s*clear/2,y)+.095) for s,y in [(-1,frontY-.244),(1,frontY-.244),(1,rearY+.237),(-1,rearY+.237)]]
    core.face('Paver',floor,(door,D/2,floor0),.63)
    core.box('Oak',0,(frontY+rearY)/2,level,2*L-.462,rearY-frontY-.46,.14)
    core.box('Beam',0,(frontY+rearY)/2,roofZ-.049,2*L-.464,rearY-frontY-.461,.075)
def build(id):
    global key,num,W,D,ux,uy,vx,vy,cx,cy,finish,N,L,trade,guild,door,clear,frontY,rearY,topPlinth,level,floor0,roofZ,tint,storey,doorH
    key=id;num=int(key[1:]);r=sites[key];A,B,C,E,Q=points(r['points_local_m']);assert [A,B,C,E,Q]==bounds[key]
    ux,uy=unit(sub(B,A));vx,vy=unit(sub(E,A))
    cx,cy=[(a+b)/2 for a,b in zip(A,B)]
    W=float(r['width']);D=float(r['depth']);L=W/2-.077;N=int(r['floors'])
    guild=use[key].startswith('G');trade=use[key]in ('Лавка','Производство','Служба','Склад','Гостевой','Аренда')
    frontY=1 if trade else .887;rearY=D-.553
    clear=3.12 if guild else 2.43 if use[key]=='Склад' else 1.94 if trade else 1.71
    door=5.8 if guild else min(W*.265,L-clear/2-.676)*(1 if num%2 or num in (0,132)else -1)
    doorH=2.92 if guild else 2.61 if trade else 2.413
    tint=.69+.031*(num%6)
    finish='Paver'if guild else ('Lime','Flax','Lime','Clay','Lime','Lime','Flax')[num%7]
    top=max(alt(y)for x,y in (A,B,C,E))
    floor0=min(alt(y)for x,y in (A,B,C,E))-.288
    topPlinth=top+.376
    level=top+(4.54 if guild else 3.78 if trade else 3.32)
    storey=3.77 if guild else 3.061+.086*(num%5)
    roofZ=level+(N-1)*storey
    street(True);street(False);hall();roof()
    audit.append(dict(id=key,block=r['district'],usage=use[key],floors=N,roof_eave_z=round(roofZ,4),clear=clear,entry_cm=world(door,frontY,base(door,frontY)+.095),yard_cm=world(door,rearY,base(door,rearY)+.095)))
manifest={'zone':'Lower','meshes':{},'instances':[]}
def save(name,m,collision):
    assert 0<m.tris<45000,(name,m.tris)
    fn=name+'.json.gz'
    for k,(p,n,s,t,u) in m.data.items():
        assert len(p)==len(n)==len(s)==len(u)
        for i,j,l in t:
            g=cross(sub(p[l],p[i]),sub(p[j],p[i]))
            assert dot(g,n[i])>1e-5,(name,k,p[i],p[j],p[l])
            a,b=sub(u[j],u[i]);c,d=sub(u[l],u[i]);assert abs(a*d-b*c)>1e-8
    buf=gzip.compress(json.dumps(m.data,separators=(',',':'),allow_nan=False).encode(),compresslevel=2,mtime=0)
    (OUT/fn).write_bytes(buf)
    manifest['meshes'][name]={'file':fn,'collision':collision}
    manifest['instances'].append(dict(id=name,mesh=name,xyz=[0,0,0],yaw=0,scale=[1,1,1]))
    counts[name]=m.tris
    print(name,m.tris,len(m.data),len(buf))
audit=[];counts={}
for j in range(1,10):
    zone='K%02d'%j
    core=Mesh();deco=Mesh();index=0
    for id,r in sites.items():
        if r['district']!=zone:continue
        build(id)
        if deco.tris>=36500:
            save('Lower'+zone+'Trim'+str(index),deco,'none');deco=Mesh();index+=1
    save('Lower'+zone+'Body',core,'complex')
    if deco.tris:save('Lower'+zone+'Trim'+str(index),deco,'none')
for fname,value in [('audit',{'counts':counts,'buildings':audit}),('manifest',manifest)]:
    (OUT/(fname+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=1),encoding='utf8')
print('TOTAL',sum(counts.values()),len(audit))

