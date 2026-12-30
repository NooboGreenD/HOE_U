import math,ast,random,json,sys,types,inspect
from math import *
from pathlib import Path
v=Path('HOE/Saved/Zasevye/C1Review')
B=json.load(open(v.parent/'blocks.json'))
for file,keys in [('dress_borpassazh_level','Mesh'),('violet_core','beam'),('w06_watch','turn'),('w06_cliffkit','local cm box line stick facet at'),('w04_hold','cube'),('w04_craft','lamp counter'),('w04_manor','lowerhouse wedge'),('build_west_curves','shoe curved_pipe'),('build_w05_river_sites','lantern post'),('build_kit_meshes','ring'),('build_w06_rooms','shell stairs seat desk library bed range_stove fit'),('w06_infills','tenement')]:
 path='tools/ue-editor/'+file+'.py'
 tree=ast.parse(open(path,encoding='utf-8-sig').read())
 tree.body=[a for a in tree.body if getattr(a,'name',None) in keys.split()]
 exec(compile(tree,path,'exec'))
mod=types.ModuleType('w04_manor')
vars(mod).update(globals());sys.modules['w04_manor']=mod

import gzip

D=Path(__file__).parent
rooms=types.SimpleNamespace(fit=fit,shell=shell)
art=types.SimpleNamespace(lantern=lantern,post=post)

class Grain(Mesh):
    def __init__(self,seed=723):
        super().__init__(seed)
        self.uv={}
    def face(self,mat,pts,out=None,shade=None):
        mat={'SaltOak':'Oak','Shale':'Slate','Putty':'Flax','Oxblood':'Wine','Shell':'Lime','Verdigris':'Glaze','copper':'gold','cut':'Cut','dark':'Beam','oak':'Oak','teal':'Glaze','WaterOak':'Oak','SplitAlder':'Cut','SmokeLarch':'Beam','PortTarOak':'Beam','Pitch':'Beam','iron':'Pewter','Sailcloth':'Flax','Woad':'Wool','PortDun':'Paver','Marl':'Paver','Reef':'Paver','PortRedEarth':'Slate','PortSmoke':'Lime','PortDampStone':'Lime','PortLimewash':'Lime','PortCinder':'Slate','light':'Straw'}.get(mat,mat)
        q=len(self.parts[mat][0]) if mat in self.parts else 0
        if mat in ('Wool','Flax','Straw','Lime','Glaze','Clay'):shade=.803
        super().face(mat,pts,out,shade)
        if mat not in self.parts or len(self.parts[mat][0])==q:return
        coords=self.parts[mat][0][q:]
        n=self.parts[mat][1][q]
        A,B=max(zip(coords,coords[1:]+coords[:1]),key=lambda ab:dist(*ab))
        T=[(b-a)/dist(A,B) for a,b in zip(A,B)]
        R=[T[j-2]*n[j-1]-T[j-1]*n[j-2] for j in range(3)]
        long,short=(335,54) if mat in ('Oak','Beam','Cut','Straw') else (167,167)
        self.uv.setdefault(mat,[]).extend([(sum(a*b for a,b in zip(q,T))/long,sum(a*b for a,b in zip(q,R))/short) for q in coords])

def pane(m,x,y,z,tall,w,angle=0,rich=True,base=0):
    def pt(i,j,k):return local((i,j,k),(x,y,z+base),angle)
    def b(mat,i,j,k,d,l,h):box(m,mat,pt(i,j,k),(d,l,h),angle)
    # Individual panes set in stepped reveals
    n=4 if w>1.17 else 3
    for side in (-1,1):
        b('Oak',.095,side*(w/2+.065),0,.227,.153,tall+.284)
        b('Beam',.08,0,side*(tall/2+.062),.254,w+.361,.125)
        b('Paver' if side<0 else 'Oak',.124,0,side*(tall/2+.164),.436,w+.518,.103)
        b('Cut',.21,side*w/2,0,.033,.039,tall+.015)
        for h in (-1,1):line(m,'Pewter',pt(.21,side*(w/2+.066),h*tall*.49),pt(.235,side*(w/2+.066),h*tall*.49),.021,n=7)
    for j in range(n):
        for k in range(4):
            q=(j+.5)/n-.5
            b('Clear',.043+.014*sin(j*6+k*2+x),q*w,tall*(k-1.5)/4,.036,w/n,tall/4)
    for j in range(1,n):b('Beam',.11,w*(j/n-.5),0,.122,.073 if j==n/2 else .033,tall)
    for h in (-1,0,1):b('Oak',.108,0,tall*h/4,.111,w,.058 if not h else .031)
    if True:
        for side in (-1,1):b('Oak',-.16,side*(w*.5+.03),0,.41,.068,tall+.09)
        b('Oak',-.344,0,-tall*.53,.134,w+.27,.123)
        b('Oak',-.344,0,tall*.53,.134,w+.27,.123)
        for j in (-1,0,1):
            b('Oak',-.402,j*w/4,0,.076,.044,tall)
            b('Oak',-.402,0,j*tall/4,.076,w,.04)
        b('Cut',-.446,0,-tall*.52,.31,w+.31,.077)


H=3.31
# Full scale, metres from the original C1 block origin. Preserve original actor transform at export.
m=Grain(1708)
L,R,F,BK=-11.15,6.45,5.11,-6.89
C=-2.35
G,H,T,E=1.044,4.784,8.634,11.971
def b(k,x,y,z,X,Y,Z,t=0):box(m,k,(x,y,z),(X,Y,Z),t)
def bar(k,p,q,w,h=None):stick(m,k,p,q,w,h)
def rod(k,p,q,r,r2=None,n=9):line(m,k,p,q,r,r2,n)
def slab(k,a,b1,c,d,z,h):
 if b1>a and d>c and h>z:b(k,(a+b1)/2,(c+d)/2,(z+h)/2,b1-a,d-c,h-z)
def facewall(x1,x2,z1,z2):slab('Lime',x1,x2,F-.49,F,z1,z2)
def openingrow(z1,z2,intervals):
 left=L
 for a,c,lo,hi in intervals:
    facewall(left,a,z1,z2);facewall(a,c,z1,lo);facewall(a,c,hi,z2);left=c
 facewall(left,R,z1,z2)
def frame(xa,xb,z1,z2,n,arch=False):
 w=(xb-xa)/n
 for z,k in [(z1-.102,'Oak'),(z2+.114,'Beam')]:
    b(k,(xa+xb)/2,F+.041,z,xb-xa+.581,.507,.206)
    b('Cut',(xa+xb)/2,F+.267,z-.051,xb-xa+.662,.121,.043)
 for j in range(n+1):
    x=xa+j*w
    heavy=(j in (0,n)or (arch and j%2==0))
    b('Beam',x,F-.049,(z1+z2)/2,.179 if heavy else .096,.518 if heavy else .236,z2-z1+.064)
    b('Oak',x,F+(.214 if heavy else .082),(z1+z2)/2,.113 if heavy else .059,.068,z2-z1)
    if heavy:
        for z in [z1+.114,z2-.139]:b('Oak',x,F+.176,z,.296,.214,.156)
        if arch:
            b('Beam',x,F+.127,z1-.34,.336,.49,.42)
            b('Oak',x,F+.141,z1-.555,.287,.362,.137)
            bar('Oak',(x,F+.061,z1-.899),(x,F+.297,z1-.291),.191)
    if j==n:continue
    a=x+.045;c=x+w-.045;cx=(a+c)*.5
    b('Clear',cx,F-.064,(z1+z2)/2,c-a,.039,z2-z1)
    mid=z1+(z2-z1)*.52
    b('Oak',cx,F+.032,mid,w,.157,.082)
    # Lead lattice clipped to each light
    for slope in [-1.34,1.34]:
        for q in range(-5,17):
            offset=z1+q*.449
            ab=sorted([(z1-offset)/slope+cx,(z2-offset)/slope+cx])
            x0=max(a,ab[0]);x1=min(c,ab[1])
            if x1-x0>.012:bar('Pewter',(x0,F-.031,offset+slope*(x0-cx)),(x1,F-.031,offset+slope*(x1-cx)),.015,.014)
    if arch:
        for side in (-1,1):
            def P(t,r=0):return (cx+side*(w*.464-r)*(1-t**1.62),F+.101,z2-.806+.806*t-r)
            for i in range(10):
                bar('Oak',P(i/10),P((i+1)/10),.104,.094)
                bar('Cut',P(i/10,.071),P((i+1)/10,.071),.041,.028)
                p=P(i/10);q=P((i+1)/10)
                facet(m,'Beam',[p,q,(q[0],q[1],z2+.031),(p[0],p[1],z2+.031)],(cx,F-.2,z2))
            bar('Oak',(cx+side*.06,F+.138,z2-.202),(cx+side*.167,F+.147,z2-.381),.036)
        b('Oak',cx,F+.115,z2-.119,.081,.084,.359)
# Entry recess, foundation and terraced floor
slab('Paver',L,R,BK,2.56,-3.36,G-.08)
for t in (-1,1):
 a,c=(L,-1.23)if t<0 else (1.23,R)
 slab('Paver',a,c,2.56,F,-3.36,G-.08)
 slab('Paver',a,c,2.56,F,G-.08,G)
 b('Oak',t*1.282,3.535,G+.347,.129,2.004,.712)
 b('Beam',t*1.282,3.53,G+.717,.166,2.096,.107)
slab('Paver',-1.23,1.23,4.36,F,-.446,.024)
for j in range(6):
 y=4.36-j*.30;z=.024+(j+1)*.17
 slab('Paver',-1.23,1.23,y-.301,y,-.211,z)
 b('Cut',0,y+.004,z-.034,2.444,.049,.063)
# Main stacked stair
def guard(x,y,a,c,z,u,n):
 for i in range(n+1):
    t=i/n;X=x+(a-x)*t;Y=y+(c-y)*t;h=z+(u-z)*t
    b('Beam',X,Y,h+.46,.116,.116,1.124)
    b('Oak',X,Y,h+1.037,.148,.148,.058)
    b('gold',X,Y,h+.884,.129,.124,.038)
 for d in (.266,.614,.969):bar('Oak',(x,y,z+d),(a,c,u+d),.107,.088)
for z,u in [(G,H),(H,T)]:
 for j in range(22):
    step=6.4/22;y=1.67-j*step;h=z+(j+1)*(u-z)/22
    b('Oak',-9.59,y-step/2,h-.045,1.76,step+.003,.09)
    b('Beam',-9.59,y-.033,h-.111,1.75,.066,.188)
    b('Cut',-9.59,y+.004,h-.026,1.762,.047,.05)
 for x in (-10.37,-8.81):
    bar('Beam',(x,1.697,z-.062),(x,-4.77,u-.136),.163,.226)
    for j in (6,12,18):
        y=1.67-j*6.4/22;h=j*(u-z)/22-.169
        b('Oak',x,y,z+h*.5,.162,.154,h)
 guard(-8.756,1.566,-8.756,-4.63,z+.17,u,11)
 guard(-8.579,1.72,-8.579,-4.713,u,u,8)
 if u==T:guard(-10.662,1.72,-8.579,1.72,u,u,3)
for j in range(33):
 y=BK+(j+.5)*12/33
 for z in (H,T,E):
    x1=-8.61 if z!=E and 6<=j<=23 else L
    b('Oak'if j%4 else 'Cut',(R+x1)/2,y,z-.045,R-x1,12/33-.002,.09)
    b('Beam',(R+x1)/2,y,z-.158,R-x1,12/33,.139)
    if j%5==1:b('Beam',(R+x1)/2,y,z-.299,R-x1,.186,.166)
# Continuous floor sills under landing at both ends of stair
for z in (H,T):
 
 slab('Oak',L,-8.61,1.67,1.85,z-.227,z)
for i in range(19):
 for j in range(11):
    b('Paver',L+(i+.5)*17.6/19,BK+(j+.5)*9.45/11,G-.042,17.6/19-.003,9.45/11-.003,.084)
# Four, eight, four plus four
openingrow(G, H,[(-9.468,-2.576,1.693,4.061),(-1.04,1.04,G,3.383)])
frame(-9.468,-2.576,1.693,4.061,4)
openingrow(H,T,[(-9.453,2.211,5.167,8.091)])
frame(-9.453,2.211,5.167,8.091,8,True)
openingrow(T,E,[(-8.626,-4.695,9.218,11.072),(-.415,3.516,9.218,11.072)])
frame(-8.626,-4.695,9.218,11.072,4);frame(-.415,3.516,9.218,11.072,4)

# Rear and side windows
for z,u in [(G,H),(H,T),(T,E)]:
 for t in (1,-1):
    x=R if t==1 else L
    q=sorted([x,x-t*.423])
    for y0,y1 in [(BK,-4.311),(-2.622,.725),(2.414,F)]:slab('Lime',*q,y0,y1,z,u)
    for y in (-3.4665,1.5695):
        for lo,hi in [(z,z+.857),(z+2.557,u)]:slab('Lime',*q,y-.8445,y+.8445,lo,hi)
        pane(m,x,y,z+1.707,1.7,1.689,0 if t==1 else 180)
 prev=L
 for x in (-7.68,-2.35,2.98):
    slab('Lime',prev,x-.86,BK,BK+.448,z,u)
    for lo,hi in [(z,z+.857),(z+2.557,u)]:slab('Lime',x-.86,x+.86,BK,BK+.448,lo,hi)
    pane(m,x,BK,z+1.707,1.7,1.72,-90)
    prev=x+.86
 slab('Lime',prev,R,BK,BK+.448,z,u)
 for y in (F,BK):
    b('Beam',C,y,u-.153,17.997,.487,.309)
    b('Oak',C,y+.212,u-.268,18.066,.136,.092)
 for x in (L,R):
    b('Beam',x,-.89,u-.154,.434,12.296,.311)
    for y in (-6.756,-5.078,-.611,3.669,4.954):
        b('Oak',x,y,(z+u)*.5,.319,.247,u-z)
 for x in (-7.963,-2.411,3.023):
    b('Beam',x,-.89,u-.311,.254,11.331,.243)
 for x in (-5.695,3.981):
    for y in (-3.125,2.297):
        b('Oak',x,y,(z+u)*.5,.254,.259,u-z)
        b('Beam',x,y,z+.167,.368,.366,.334)
        for t in (1,-1):bar('Beam',(x,y,u-1.153),(x+t*.875,y,u-.356),.148)
        b('Beam',x,y,u-.339,2.069,.242,.204)
# Front plinth and returns
for a,c in [(L,-1.069),(1.069,R)]:
 n=ceil((c-a)/.911)
 for j in range(10):
    for k in range(n):
        h=.4;z=1.557-(j+.5)*h
        b('Paver',a+(k+.5)*(c-a)/n,F+.019,z,(c-a)/n-.009,.265,.391)
 b('Paver',(a+c)/2,F+.081,1.585,c-a,.391,.103)
for x in (L+.144,R-.146):
 b('Beam',x,F+.064,6.553,.302,.287,10.15)
 for z in [H,T,11.577]:b('Oak',x,F+.218,z-.292,.481,.243,.508)
for x in (-10.453,-1.934,1.921,5.673):
 if x<1.6 or x>4.5:b('Oak',x,F+.01,3.016,.189,.204,2.861)
for x in (-9.863,2.624,5.388):b('Oak',x,F+.026,6.516,.19,.207,3.314)
for x in (-9.211,-4.15,-.991,4.024):b('Oak',x,F+.046,10.216,.196,.243,3.202)
for x,t in [(L,1),(R,-1)]:bar('Beam',(x+.22*t,F+.083,9.254),(x+t*1.683,F+.083,11.69),.238)
# Human scale right hand entry, open inner door
for t in (-1,1):
 b('Paver',t*1.166,F-.169,1.666,.251,.841,3.385)
 b('Oak',t*1.081,F+.216,1.632,.137,.134,3.234)
 bar('Oak',(1.079*t,F+.212,2.977),(.763*t,F+.212,3.303),.141)
 for j in range(6):b('Oak',t*1.148,F-.523-j*.16,1.511,.067,.157,2.911)
 for z in (.466,2.426):b('Pewter',t*1.101,F-.881,z,.054,.923,.111)
 b('Paver',1.191*t,F+.176,.281,.298,.352,.512)
b('Oak',0,F+.159,3.409,2.556,.326,.247)
for x in (-1.837,5.493):
 y=F+.656
 b('Pewter',x,F+.151,2.351,.136,.189,.819)
 bar('Pewter',(x,F+.156,2.114),(x,y,2.424),.069)
 rod('gold',(x,y,2.336),(x,y,2.499),.098,.213,6)
 rod('Straw',(x,y,2.499),(x,y,3.038),.207,.292,6)
 for j in range(6):
    a=j*tau/6
    rod('Pewter',(x+.207*cos(a),y+.207*sin(a),2.484),(x+.293*cos(a),y+.293*sin(a),3.051),.021)
 rod('Pewter',(x,y,3.042),(x,y,3.293),.376,.057,6)
 rod('gold',(x,y,3.289),(x,y,3.382),.071,.024,8)
# Long pitched roof, lapped courses
for t in (-1,1):
 for j in range(17):
    y=-.89+t*(6.598-(j+.5)*6.598/17);z=E+.031+(j+.5)*3.806/17
    for i in range(38):
        box(m,'Slate' if (i+j*7)%7 else 'Beam',(C+(i-18.5)*.49,y,z),(.507,.489,.073),90,-t*29.98)
    b('Beam',C,y,z-.11,18.54,.48,.178)
 for i in range(28):b('Oak',C+(i-13.5)*.652,-.89+t*6.161,E-.214,.145,.892,.236)
 x=C+t*8.796
 facet(m,'Lime',[(x,BK,E),(x,F,E),(x,-.89,E+3.806)],(C,0,9))
 for side in (-1,1):bar('Beam',(x,-.89+side*6.397,E-.122),(x,-.89,E+3.816),.211)
rod('Beam',(L-.587,-.89,E+3.805),(R+.587,-.89,E+3.805),.179,None,10)
b('Paver',-7.529,-2.791,14.038,1.121,.963,4.568)
b('Beam',-7.529,-2.791,16.265,1.318,1.082,.175)
def dump(key,m):
 import runpy
 raw={k:[*p,m.uv[k]]for k,p in m.parts.items()}
 runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair'](raw,False)
 with gzip.open(D/(key+'.json.gz'),'wt')as h:json.dump(raw,h,separators=(',',':'))
 print(key,sum(len(r[3]) for r in raw.values()),list(raw))

for p,n,s,tris in m.parts.values():
 for j,(x,y,z)in enumerate(p):p[j]=[x/B[8][3],y/B[8][3],(z+4)/B[8][3]]
dump('Shell008',m)

