"""Offline B03 mesh writer. Project metres, Z up. Run from any directory."""
from pathlib import Path
import math as m, csv, gzip, json,random,hashlib,xml.etree.ElementTree as ET
from collections import Counter
D=Path(__file__).resolve().parent
atlas=D.parents[4]/'docs/w04/atlas'
rng=random.Random(741205)
U=rng.uniform
tau=m.tau
def csvrows(k):return list(csv.DictReader((atlas/(k+'.csv')).read_text(encoding='utf-8-sig').splitlines()))
def points(s):return [tuple(map(float,p.split(','))) for p in s.split()]
def bounds(q):
 x,y=zip(*q);return min(x),min(y),max(x),max(y)
def overlap(a,b):return min(a[2],b[2])>=max(a[0],b[0]) and min(a[3],b[3])>=max(a[1],b[1])
def pad(q,d):return q[0]-d,q[1]-d,q[2]+d,q[3]+d
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def unit(a):
 d=m.hypot(*a);assert d>1e-8
 return tuple(x/d for x in a)
def distance(p,a,b):
 v=sub(b,a);t=max(0,min(1,dot(sub(p,a),v)/dot(v,v)))
 return m.dist(p,[x+t*y for x,y in zip(a,v)])
def segment_box(a,b,q):
 x,y,r,s=q
 if not overlap(bounds([a,b]),q):
    return min([distance(p,a,b) for p in [(x,y),(r,y),(r,s),(x,s)]]+[m.hypot(max(0,x-u,u-r),max(0,y-v,v-s)) for u,v in [a,b]])
 return 0
lots=csvrows('lots')
fixed={r['name']:bounds(points(r['polygon'])) for r in csvrows('volumes')}
fixed.update({'lot/'+r['unit']:bounds(points(r['points_local_m'])) for r in lots})
roads=[]
for k in csvrows('streets')+csvrows('passages'):
 path=points(k.get('axis_m') or k['path_m'])
 radius=float(k.get('carriageway') or k['width'])/2+float(k.get('sidewalk_each',0))
 roads.extend((a,b,radius) for a,b in zip(path,path[1:]))
roads.extend([((x,43),(x,279),1.75) for x in (14,330)])
plans=[]
for i,z in enumerate([0,-6,-12,-34,-43,-52]):
 group=[bounds(points(k['points_local_m'])) for k in lots if k['district']==f'U{i+1}']
 x=min(p[0] for p in group)-14 if i%2 else max(p[2] for p in group)+14
 y=74+40*i+12*(i>=3)
 plans.append((f'U{i+1}',(x-10,y-23,x+10,y),z))
plans.extend([('West',(71,8,100,39),6),('East',(245,8,274,39),6)])
assert [p[1] for p in plans]==[bounds(points(e.attrib['points'])) for e in ET.parse(atlas/'upper.svg').iter() if e.attrib.get('fill') in ('#426c54','#406550') and 'points' in e.attrib]
for j,(l,r) in enumerate([(18,62),(68,119),(138,163),(182,228),(250,284),(292,326)]):
 plans.append((f'South{j+1}',(l,493,r,521),None))
for key,q,z in plans:
 assert not any(overlap(q,p) for p in fixed.values()),key
 assert min(segment_box(a,b,q)-r for a,b,r in roads)>0,key
print(plans)
manifest=dict(zone='Gardens',meshes={},instances=[])
report={};mesh={};total=0
def ground(x,y):return level if level!=None else -52-(y-296)*.1
def face(mat,ps,center,shade):
 global total
 P,N,S,F,V=mesh.setdefault(mat,[[],[],[],[],[]])
 for i in range(1,len(ps)-1):
    a,b,c=ps[0],ps[i],ps[i+1]
    n=unit(cross(sub(c,a),sub(b,a)))
    if dot(n,sub(a,center))<0:b,c=c,b;n=tuple(-x for x in n)
    t=unit(sub(b,a));w=cross(n,t);j=len(P)
    for p in (a,b,c):
        assert L<=p[0]<=R and A<=p[1]<=B,(key,p)
        P.append([round(x*100,4) for x in p])
        N.append([round(x,6) for x in n]);S.append(round(shade,3))
        V.append([round(dot(sub(p,a),e)/1.35,6) for e in (t,w)])
    F.append([j,j+1,j+2]);total+=1
def flush():
 global mesh,total
 if not total:return
 name='Gardens'+key+part+str(1+len(report[key]['meshes']))
 assert total<=45000 and name not in manifest['meshes'],(name,total)
 # Weld identical corners within a material, including normal, UV and tone.
 for data in mesh.values():
    P,N,S,F,V=data;vertices={};ix=[]
    for p,n,s,v in zip(P,N,S,V):ix.append(vertices.setdefault((*p,*n,s,*v),len(vertices)))
    data[:]=[[a[:3] for a in vertices],[a[3:6] for a in vertices],[a[6] for a in vertices],[[ix[i] for i in f] for f in F],[a[7:] for a in vertices]]
 raw=json.dumps(mesh,separators=(',',':'),allow_nan=False).encode()
 path=D/(name+'.json.gz')
 path.write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
 manifest['meshes'][name]=dict(file=path.name,collision='complex' if part=='Ground' else 'none')
 manifest['instances'].append(dict(id=name+'01',mesh=name,xyz=[0,0,0],yaw=0,scale=[1,1,1]))
 report[key]['meshes'][name]=total
 total=0;mesh={}
def prism(mat,rings,shade,cap=True):
 center=tuple(sum(v)/len(v) for v in zip(*(p for ring in rings for p in ring)))
 for a,b in zip(rings,rings[1:]):
    for i in range(len(a)):face(mat,[a[i-1],a[i],b[i],b[i-1]],center,shade*U(.88,1.04))
 if cap:
    face(mat,rings[0],center,shade*.7);face(mat,rings[-1],center,shade)
def block(mat,l,y,r,s,z,h,shade=.78):
 prism(mat,[[(i,j,ground(i,j)+k) for i,j in [(l,y),(r,y),(r,s),(l,s)]] for k in (z,h)],shade)
def tube(mat,a,b,r,s=None,n=6,shade=.74):
 axis=unit(sub(b,a));u=unit(cross(axis,(1,0,0) if abs(axis[0])<.9 else (0,1,0)));v=cross(axis,u)
 prism(mat,[[tuple(x+h*(y*m.cos(i*tau/n)+z*m.sin(i*tau/n)) for x,y,z in zip(p,u,v)) for i in range(n)] for p,h in [(a,r),(b,s if s else r)]],shade)
def crown(x,y,z,rx,ry,h,mat='Glaze',shade=.69,n=7,profile=None):
 if profile is None:profile=[(-.83,.4),(-.28,1),(.42,.9),(.9,.35)]
 phase=U(0,6);rings=[]
 for level0,rad in profile:
    ring=[]
    for i in range(n):
        angle=i*tau/n+phase
        k=rad*U(.84,1.06)
        ring.append((x+rx*k*m.cos(angle),y+ry*k*m.sin(angle),z+level0*h))
    rings.append(ring)
 prism(mat,rings,shade)
def plant(x,y,h,kind):
 if total>40800:flush()
 report[key]['plants'].append([kind,round(x,2),round(y,2),round(h,2)])
 z=ground(x,y)+.12
 if kind=='Cypress':
    tube('Beam',(x,y,z),(x,y,z+h*.66),h*.025,.047,8)
    for j in range(4):
        k=1-j*.17
        crown(x+.055*j,y,z+h*(.29+j*.18),.112*h*k,.105*h*k,.16*h,'Glaze',.36+.087*j,9,[(-.86,.68),(-.46,1),(.39,.73),(1,.11 if j==3 else .57)])
    return
 base=(x,y,z);fork=(x+U(-.15,.15),y+U(-.12,.12),z+h*.34)
 tube('Oak',base,fork,h*.038,h*.022,8)
 tube('Beam',base,(x,y,z+.38),h*.053,h*.036,8)
 phase=U(0,6)
 for j in range(6):
    a=phase+j*2.4;r=h*(.166 if j<5 else .03)
    b=(x+r*.62*m.cos(a),y+r*.62*m.sin(a),z+h*(.43+.03*j))
    c=(x+r*m.cos(a),y+r*m.sin(a),z+h*(.56+.048*j))
    tube('Oak',fork,b,h*.016,h*.011,5)
    tube('Beam',b,c,h*.012,.025,5)
    shade=U(.51,.76)+j*.03
    crown(*c,h*.171,h*.153,h*.186,shade=shade)
    for l in range(3):
        t=a+l*2.1
        e=(c[0]+h*.127*m.cos(t),c[1]+h*.117*m.sin(t),c[2]+U(-.08,.1)*h)
        crown(*e,h*.085,h*.078,h*.087,shade=shade*U(.79,1.03),n=5,profile=[(-1,.29),(0,1),(.9,.32)])
        if kind=='Fruit' and l==0:
            crown(e[0],e[1],e[2]-h*.068,.089,.089,.103,rng.choice(['Wine','Clay','gold']),.88,5,[(-1,.25),(0,1),(.9,.34)])
def border(l,y,r,s):
 block('Clay',l+.12,y+.12,r-.12,s-.12,-.005,.153,.46)
 for a,b0,c,d0 in [(l,y,r,y+.15),(l,s-.15,r,s),(l,y+.15,l+.15,s-.15),(r-.15,y+.15,r,s-.15)]:
    count=m.ceil(max(c-a,d0-b0)/1.34)
    for i in range(count):
        u=(i+.006)/count;v=(i+.994)/count
        if c-a>d0-b0:rect=(a+(c-a)*u,b0,a+(c-a)*v,d0)
        else:rect=(a,b0+(d0-b0)*u,c,b0+(d0-b0)*v)
        block('Cut' if not south else 'Oak',*rect,.002,.209,U(.6,.81))
def trellis(x,y,length):
 if total>38000:flush()
 report[key]['trellises']+=1
 def p(u,v,h):return x+u,y+v,ground(x+u,y+v)+h
 left=-length/2
 for u in [left,0,-left]:
    block('Oak',x+u-.074,y-.071,x+u+.074,y+.071,.135,2.38)
    block('Pewter',x+u-.084,y-.081,x+u+.084,y+.081,2.22,2.28)
 for z in [.5,1.3,2.12]:block('Beam',x+left-.09,y-.057,x-left+.09,y+.057,z,z+.092)
 for i in range(8):
    a=left+i*length/8;b=a+length/8
    for j in range(2):
        for sign in (-1,1):
            tube('Oak',p(a,.071*sign,.56+j*.79),p(b,.071*sign,.56+(j+sign)*.79 if sign>0 else .56+j*.79-.79),.022,n=4) if sign>0 else tube('Oak',p(a,-.071,1.35+j*.79),p(b,-.071,.56+j*.79),.022,n=4)
 for side in (-1,1):
    for j in range(2):
        start=p(side*.14,.16,.13)
        for i in range(8):
            u=side*(i+.4)*length/16
            z=.6+j*.79+.54*m.sin(.31*i)
            end=p(u,.145,z)
            tube('Beam',start,end,.034,.022,5);start=end
            crown(*end,.24,.167,.214,shade=U(.56,.95),n=5,profile=[(-1,.35),(.1,1),(.89,.31)])
            if i%2:crown(*p(u,.245,z-.19),.073,.065,.09,'Wine' if j else 'Clay',.95,5,[(-1,.2),(0,1),(.88,.4)])
def basin(x,y):
 report[key]['water']=[x,y,ground(x,y)]
 block('Slate',x-1.11,y-.86,x+1.11,y+.86,.14,.395)
 for a,b0,c,d0 in [(-1,-.77,1,-.59),(-1,.59,1,.77),(-1,-.59,-.81,.59),(.81,-.59,1,.59)]:
    block('Cut',x+a,y+b0,x+c,y+d0,.38,.77)
 block('Pewter',x-.808,y-.588,x+.808,y+.588,.396,.61)
 block('Paver',x-.24,y-1.2,x+.24,y-.76,.142,1.41)
 block('Cut',x-.31,y-1.25,x+.31,y-.7,1.41,1.54)
 z=ground(x,y)
 tube('Copper',(x,y-.81,z+1.21),(x,y-.31,z+1.21),.072,n=8)
 tube('Copper',(x,y-.34,z+1.21),(x,y-.34,z+1.06),.078,n=8)
 for i in range(8):block('Beam',x-.59+i*.16,y+1,x-.54+i*.16,y+1.4,.15,.198)
 block('Slate',x-.65,y+.95,x+.65,y+1.45,.154,.172)
 report[key]['drain']=[x,y+1.2,ground(x,y+1.2)]
def herb(x,y,h,flower):
 z=ground(x,y)+.147
 crown(x,y,z+h*.43,.235,.228,h*.53,shade=U(.55,.93),n=5,profile=[(-.9,.45),(.2,1),(.9,.4)])
 for j in range(3):
    a=j*tau/3+U(-.45,.45);u,v=.152*m.cos(a),.152*m.sin(a)
    tip=(x+u,y+v,z+h*U(.9,1.26))
    tube('Glaze',(x,y,z+.065),tip,.029,.012,3)
    if flower:crown(*tip,.068,.068,.084,flower,.95,4,[(-.74,.35),(.25,1),(.74,.37)])
def path(l,y,r,s):
 # A continuous walkable slab with narrow coursed paving above it.
 block('Slate',l,y,r,s,-.08 if south else .001,.027,.56)
 horiz=r-l>s-y
 length=r-l if horiz else s-y
 n=m.ceil(length/1.53)
 for i in range(n):
    a=(i+.006)/n;b=(i+.994)/n
    rect=(l+a*length,y+.008,l+b*length,s-.008) if horiz else (l+.008,y+a*length,r-.008,y+b*length)
    block('Paver' if i%5 else 'Cut',*rect,.028,.046,U(.6,.85))
def split(l,r,n,width):
 step=(r-l-width)/n
 return [(l+step*i,l+step*i+width) for i in range(n+1)],[(l+step*i+width,l+step*(i+1)) for i in range(n)]
for index,(key,q,level) in enumerate(plans):
 L,A,R,B=q
 south=level is None;upper=index in (6,7)
 report[key]=dict(bounds=q,plants=[],meshes={},trellises=0)
 nx=max(3,round((R-L)/6.7)) if south else (4 if upper else 3)
 ny=4 if upper or south else 3
 width=1.64 if not south else 1.48
 xp,xb=split(L+.31,R-.31,nx,width);yp,yb=split(A+.31,B-.31,ny,width)
 part='Ground'
 for l,r in xp:path(l,A+.31,r,B-.31)
 for l,r in xb:
    for y,s in yp:path(l,y,r,s)
    for y,s in yb:border(l,y,r,s)
 # Low backing wall, with a central opening to the rear walk.
 for l,r in [(L+.32,sum(xb[0])/2-.92),(sum(xb[0])/2+.92,R-.32)]:
    if r-l>.2:
        block('Paver',l,A+.06,r,A+.28,-.079 if south else .001,.45)
        block('Cut',l,A+.035,r,A+.302,.45,.552)
 flush()
 part='Planting'
 for j,(y,s) in enumerate(yb):
    for i,(l,r) in enumerate(xb):
        if total>37300:flush()
        x=(l+r)/2;v=(y+s)/2
        water=(i,j)==(nx//2,ny//2)
        vine=(j==0 and (key!='West' or i%2==0) and (south or upper or i==1))
        if water:basin(x,v);continue
        if vine:trellis(x,y+.51,r-l-1.09)
        if south:
            kind='Fruit' if j==1 or (j==2 and i%2==0) else None
        elif upper:
            kind='Cypress' if i in (0,nx-1) and j in (1,3) else ('Fruit' if key=='East' and j in (1,2) else None)
        else:
            kind='Cypress' if j==0 or (j==1 and i==(index%2)*2) else ('Fruit' if index%2 else 'Linden')
        if kind:
            height=U(5.5,7.6) if kind=='Cypress' else min(U(4.25,5.55),1.26*(r-l),1.27*(s-y))
            plant(x+U(-.12,.12),v+(.51 if vine else 0),height,kind)
        bloom=['Flax','Wine','Straw','Clay',None,None][(index+i+2*j)%6]
        if kind:
            for a in range(7):
                t=a*tau/7
                crown(x+.87*m.cos(t),v+.8*m.sin(t),ground(x,v)+.305,.37,.31,U(.23,.44),shade=U(.43,.75),n=6)
        else:
            for a in range(4):
                xx=l+.56+(r-l-1.12)*a/3
                for b in range(5):
                    yy=y+(.99 if vine else .58)+(s-y-(1.57 if vine else 1.16))*b/4
                    if total>43000:flush()
                    herb(xx+U(-.06,.06),yy+U(-.06,.06),U(.31,.59),bloom if b%2==0 else None)
 flush()
 print(key,sum(report[key]['meshes'].values()),len(report[key]['plants']),report[key]['trellises'])
(D/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
(D/'layout.json').write_text(json.dumps(report,indent=2),encoding='utf8')
