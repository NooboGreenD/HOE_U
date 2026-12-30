"""Offline H07b overlay for existing Trim NoCollision; run from project root."""
from pathlib import Path
D=Path(__file__).parent
exec((D/'shell.py').read_text(encoding='utf-8-sig').split('def facewall')[0])
# Dressed ashlar, run a mitred bevel around the front arris
def block(x,z,w,h,depth=.608,y=5.107,bevel=.021):
    def loop(Y,a):
        return [(x+dx*(w*.5-a),Y,z+dz*(h*.5-a))for dx,dz in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    back=loop(y,0);base=loop(y+depth-bevel,0);front=loop(y+depth,bevel)
    def face(q):facet(m,'Paver',q,(x,y+.5*depth,z))
    face(back);face(front)
    for a,c in [(back,base),(base,front)]:
        for i in range(4):face([a[i-1],a[i],c[i],c[i-1]])
for t in (-1,1):
    block(1.307*t,.303,.524,.546,.671)
    for j in range(6):
        w=.426+.046*(j%2)
        block(t*(1.051+w/2),.817+j*.469,w,.458,.592+j%3*.008)
    block(t*1.287,3.396,.475,.439,.638)
    bar('Paver',(t*1.154,5.438,2.964),(t*.733,5.438,3.384),.227,.504)
    for j in range(2):block(t*(.389+j*.436),3.433,.426,.364,.627)
block(0,3.424,.334,.461,.68)
b('Beam',0,5.362,3.703,3.104,.614,.119)
# Left leaf, opened flat against the reveal. Metal straps and loose drop ring
for j in range(7):
    y=4.454+j*.139
    b('Oak'if j%3 else 'Cut',-1.071,y,1.495,.108,.136,2.858)
    for z in (.418,1.998,2.578):
        rod('Pewter',(-.99,y,z),(-.968,y,z),.018,.012,8)
for z in (.418,1.998,2.578):
    b('Pewter',-1.003,4.918,z,.03,.894,.083)
    rod('Pewter',(-.994,5.311,z-.111),(-.994,5.311,z+.111),.046,None,12)
    rod('Pewter',(-.994,4.524,z),(-.994,4.411,z),.058,.01,8)
b('Pewter',-.995,4.565,1.239,.042,.118,.251)
rod('gold',(-.978,4.565,1.27),(-.896,4.565,1.27),.036,.022,12)
def ringpt(i):return (-.905,4.565+.097*cos(i*pi/12),1.178+.098*sin(i*pi/12))
for j in range(24):rod('Pewter',ringpt(j),ringpt(j+1),.015,None,8)
# Existing shared footings stay untouched
_,base,_,s,l,landing,*rest=B[8]
assert ceil((base[2]-landing)/.192)==9
for j in range(9):
    y=4.78*s+l*j/9;z=.024+(landing-base[2])*j/9
    for q in range(3):
        x=(q-1)*.774
        b('Paver',x,y+l/18,z-.011,.768,l/9+.023,.033)
        block(x,z-.089,.767,.155,.052,y+l/9-.026,.006)
    for t in (-1,1):b('Paver',1.31*t,y+l/18,z-.013,.25,l/9-.004,.048)
# Paired ribs, carved bosses, coved cornice
w=11.664/8
for j in range(8):
    x=-9.453+(j+.5)*w
    for t in (-1,1):
        def pt(a):return (x+t*w*.464*(1-a**1.62),5.319,7.285+.806*a)
        for i in range(10):bar('Cut',pt(i/10),pt((i+1)/10),.049,.058)
    rod('Oak',(x,5.283,8.054),(x,5.428,8.054),.091,.056,8)
for j in range(5):
    x=-9.453+j*2*w
    b('Beam',x,5.389,6.628,.145,.12,3.272)
    for z in (5.314,7.29,8.078):b('Oak',x,5.392,z,.243,.208,.124)
for j in range(23):
    x=-11.031+j*.787
    b('Beam',x,5.455,11.632,.171,.524,.256)
    b('Oak',x,5.646,11.589,.201,.166,.11)
b('Beam',C,5.703,11.937,18.386,.153,.177)
b('Oak',C,5.778,11.861,18.39,.058,.068)
# Keep original flue axis, extend cap above ridge
for j in range(5):
    for t in (-1,1):block(-7.529+t*.274,16.566+j*.281,.541,.272,.948,-3.263,.012)
block(-7.529,17.886,1.227,.142,1.06,-3.32)
b('Slate',-7.529,-2.791,18.012,1.299,1.146,.114)
import runpy
raw={k:[*p,m.uv[k]]for k,p in m.parts.items()}
runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair'](raw,False)
pipe=json.load(gzip.open(D/'Trim.json.gz'))
for k,r in pipe.items():
    p,n,s,t,u=raw.setdefault(k,[[],[],[],[],[]]);a=len(p)
    p.extend(r[0]);n.extend(r[1]);s.extend(r[2]);t.extend([[a+i for i in f]for f in r[3]]);u.extend(r[4])
with gzip.open(D/'TrimB.json.gz','wt')as h:json.dump(raw,h,separators=(',',':'))
print(sum(len(r[3])for r in raw.values()))
