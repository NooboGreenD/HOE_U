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
def binder(i=15):
 import w04_manor as manor
 ns=dict(vars(manor),Mesh=Grain,pane=pane)
 src=inspect.getsource(manor.lowerhouse)
 src=src[:src.index('    if index in (2,5,6):')]+'    return m'
 src=src.replace("cube(m,'PortDampStone',*sorted((sign*1.126,sign*R)),B-.317,B,.03,3.672)", """cx=sign*R*.685
        for l,r in [(1.126,abs(cx)-.635),(abs(cx)+.635,R)]:cube(m,'Lime',*sorted((sign*l,sign*r)),B-.317,B,.03,3.672)
        for low,high in ((.03,1.3015),(2.5825,3.672)):cube(m,'Lime',cx-.635,cx+.635,B-.317,B,low,high)""")
 src=src.replace("box(m,'Reef',(sign*(R-.21),0,1.842),(.421,B*2,3.66))","""for lo,hi in ((-B,-.7385),(.7385,B)):box(m,'Lime',(sign*(R-.21),(lo+hi)/2,1.842),(.421,hi-lo,3.66))
        for lo,hi in ((.012,1.173),(2.607,3.672)):box(m,'Lime',(sign*(R-.21),0,(lo+hi)/2),(.421,1.477,hi-lo))""")

 src=src.replace('box(m,cladding','box(m,"Lime"').replace('facet(m,cladding','facet(m,"Lime"')
 exec(src,ns)
 m=ns['lowerhouse'](5 if i==132 else 0)
 R=4.26 if i==132 else 4.12
 k='Wool'
 def b(mat,x,y,z,X,Y,Z):box(m,mat,(x,y,z),(X,Y,Z))
 for t in (1,-1):
    for j in range(5):
        d=(R-1.177)/5
        b('Paver',t*(1.177+(j+.5)*d),4.827,.297,d-.017,.217,.472)
    for x in (1.191,R*.685-.918,R-.183):
        b('Beam',t*x,4.899,1.874,.156,.198,3.257)
        for z in (.612,2.707,3.283):line(m,'gold',(t*x,4.985,z),(t*x,5.033,z),.029,n=8)
    for u in (-1,1):
        for j in range(3):b(k,t*R*.685+u*(.799+j*.137),4.842,1.938,.127,.078,1.398)
        for z in (1.518,2.363):b('Pewter',t*R*.685+u*.932,4.898,z,.37,.036,.054)
    b('Oak',0,4.977*t,3.531,R*2+.451,.334,.192)
    b(k,0,5.128*t,3.422,R*2+.451,.082,.084)
    for j in range(-9,10):b('gold',j*.418,5.175*t,3.422,.038,.019,.042)
    for z in (.169,.766):
        b('Oak',t*(R-.426),0,z,.092,8.792,.132)
        b('Oak',0,-4.422,z,2*R-.81,.08,.134)
    for y in (-4.2,-2.36,-1.152,1.152,2.36,4.2):
        b('Beam',t*(R-.47),y,1.784,.136,.152,3.465)
        stick(m,'Oak',(t*(R-.47),y,2.742),(t*(R-1.176),y,3.491),.101)
    b('Oak',t*1.126,4.943,1.427,.144,.186,2.733)
    b('Paver',t*1.196,4.928,.292,.249,.522,.451)
 for y in (-4.2,-2.36,-1.152,1.152,2.36,4.2):
    b('Beam',0,y,3.493,2*R-.743,.161,.203)
 b('Oak',0,4.978,2.969,2.541,.242,.251)
 for j in range(7):b('gold',(j-3)*.338,5.11,2.961,.031,.042,.071)
 return m

def copper():
 src=inspect.getsource(tenement)
 src=src[:src.index("        if rooms and s<0")]+src[src.index("    m.box('Pitch',(0,d,296)"):]
 src=src[:src.index("    publish(")]+"    return m"
 src=src.replace("m.box('Marl',(s*(w-22),0,z),(44,2*d,53))","m.box('Lime',(s*(w-22),0,z),(44,2*d,54))")
 src=src.replace("m.box('Reef',(s*(w+102)/2,d-23,z),(w-102,45,53))","""for lo,hi in [(102,143),(255,w)] if j in (2,3,4) else [(102,w)]:m.box('Lime',(s*(lo+hi)/2,d-23,z),(hi-lo,45,54))""")
 src=src.replace("m.box('Marl',(0,25-d,z),(2*w,47,53))","m.box('Lime',(0,25-d,z),(2*w,47,54))")
 src=src.replace('for j in range(8):\n        t=pi*j/4','for j in range(0):\n        t=pi*j/4')
 ns=dict(globals(),Mesh=Grain)
 exec(src,ns)
 m=ns['tenement'](5,rooms)
 for side in (-1,1):
    pane(m,side*1.99,4.19,1.92,1.62,1.12,90)
    for h in (.28,.75):box(m,'Oak',(side*2.176,4.198,h),(2.263,.08,.105))
    for j in (1,2):
        for flank in (True,False):
            half=(419+13*j if flank else 333+12*j)
            face=(333+12*j if flank else 419+13*j)
            for sign in (-1,1):
                x=sign*half*(.48 if flank else .55)
                p=(side*(face-11),x,332*j+169) if flank else (x,side*(face-11),332*j+169)
                m.box('Clear',p,(3,104,146)if flank else (122,3,146))
    for y in (-3.46,-1.43,1.43,3.46):
        if side>0:box(m,'Oak',(side*2.866,y,1.627),(.119,.159,3.092))
    box(m,'Beam',(side*2.84,0,.243),(.108,7.52,.123))
 for j in range(11):m.box('gold',((j-5)*43,550,243),(41,7,9))
 # Suspended pan inside the retained hoop
 m.tube('Pewter',(234,570,190),(250,570,190),41,41,32)
 for side in (228,256):m.tube('gold',(side-3,570,190),(side+3,570,190),34,39,28)
 beam(m,'Oak',(242,594,215),(242,646,259),10)
 beam(m,'Pewter',(242,620,245),(242,620,277),5)
 return m
def dump(key,m):
 import runpy
 raw={k:[*p,m.uv[k]]for k,p in m.parts.items()}
 runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair'](raw,False)
 with gzip.open(D/(key+'.json.gz'),'wt')as h:json.dump(raw,h,separators=(',',':'))
 print(key,sum(len(r[3]) for r in raw.values()),list(raw))
dump('Shell015',binder())
dump('Shell016',copper())

