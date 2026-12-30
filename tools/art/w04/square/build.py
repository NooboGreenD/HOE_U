from pathlib import Path
src=(Path(__file__).parent.parent/'block008/build.py').read_text(encoding='utf-8-sig')
exec(src.split('origin_x,origin_y')[0].replace("v/'B01'","v/'B03'").replace(' raw={',' for p,norm,s,t in m.parts.values():\n    for idx,q in enumerate(p):p[idx]=[a-b*100 for a,b in zip(q,O)]\n raw={'))
S=read('suburbways')['square'];O=(500,150,-80)
ap=read('aprons');mask={};lights=[]
def interp(j):
 i=min(74,int(j));return [a+(b-a)*(j-i)for a,b in zip(S[i],S[i+1])]
def clamp(v):return max(0,min(1,v))
def shift(j):return 3.35*clamp((j-57)/7)*clamp((73-j)/7)
def pt(j,d):
 j=j+clamp((j-68)/4)*min(3,max(-2.1,d*.83-.211)+.81*clamp((-d-1)/1.3))
 x,y,t,w,l,z,r,g=interp(j);u=d+shift(j)
 h=z+.185+min(.19,max(-.19,(r-l)*u/(2*w)))+.055*clamp((j-56)/5)
 if j>=67:h+=.081*(j-67)/5
 if j>69:h+=clamp((j-69)/3)*(-.063-.061*u)-.122*clamp((-u-.3)/1.7)*clamp((j-68)/1.35)
 a=abs(d)
 if a<2.32:h+=.036*(1-a/2.32)
 if a>=2.48:
    h+=.084*min([1]+[clamp((abs(j-k)-1.04)/.67)for k in (0,3.55,9,12.4,28,40,49,57,71,72)])+.016*(a-2.48)
 if d>4:
    if j<17:h+=clamp((d-4)/4)*(.014 if j>8 else -.236)
    if 46<j<59:h-=clamp((d-4)/2)*(.18 if j<53 else .365)
 return [x-u*sin(t),y+u*cos(t),h]
def emit(k,q,tint=.8):
 a=q[0];facet(m,k,q,(a[0],a[1],a[2]-1),tint)
def strip(j,d,e,a=0):
 q=[pt(i,r)for i,r in [(j,d),(j+1,d),(j+1,e),(j,e)]]
 return [[x,y,z+a]for x,y,z in q]
def band(n,j,k,d,e):
 mask[n]=[pt(i,a)[:2]for a,ii in [(d,range(j,k+1)),(e,range(k,j-1,-1))]for i in ii]
bands=[('square',0,72,-4.59,4.59),('market',0,17,-8.56,-4.59),('postal',0,8,4.59,9.97),('sale',8,17,4.59,7.36),('134',46,52,4.59,6.03),('135',55,59,4.59,6.33)]
bands.extend([('laneS',17,48,-5.55,-4.59),('laneN',17,46,4.59,5.55)])
for n,j,k,d,e in bands:band(n,j,k,d,e)
for j in range(72):
 for a,c in zip([-2.47,-2.31,0,2.31],[ -2.31,0,2.31,2.47]):emit('Joint',strip(j,a,c))
 for t in [-1,1]:
    p=strip(j,t*2.47,t*2.48)
    facet(m,'Paver',p,pt(j,0))
save('Bed')
walk=[]
for t in [-1,1]:walk.extend([(j,t*2.48,t*2.66)for j in range(72)]+[(j,t*2.66,t*4.59)for j in range(72)])
for n,j,k,d,e in bands[1:]:walk.extend((i,d,e)for i in range(j,k))
for j,d,e in walk:
 emit('Joint',strip(j,d,e))
 if abs(e)>=4.58:
    a,b0=strip(j,e,e)[:2]
    facet(m,'Paver',[a,b0,[*b0[:2],b0[2]-1.7],[*a[:2],a[2]-1.7]],pt(j,0))
for j in [0,72]:
 for a,b1 in zip([-4.59,-2.66,-2.48,-2.31,0,2.31,2.48,2.66],[-2.66,-2.48,-2.31,0,2.31,2.48,2.66,4.59]):
    p,q=pt(j,a),pt(j,b1)
    facet(m,'Paver',[p,q,[*q[:2],q[2]-.82],[*p[:2],p[2]-.82]],pt(1 if j==0 else 71,a))
save('Walk')
def pave(j,d,e,n,k,road=False):
 q=strip(j,d,e)
 def p(a,b,h):
    return [((1-a)*q[0][i]+a*q[1][i])*(1-b)+((1-a)*q[3][i]+a*q[2][i])*b+(h if i==2 else 0)for i in range(3)]
 for i in range(n):
    v=[0]+[(l+(.31 if i%2 else 0)+rng.uniform(-.099,.099))/k for l in range(1,k)]+[1]
    for l in range(k):
        x=i/n;y=(i+1)/n;a,c=v[l:l+2]
        mat='Damp' if abs(e-d)<.175 or (road and rng.random()<.052) else ('Basalt' if road else 'Flag')
        tone=rng.uniform(.57,.98)
        def loop(f,h):return [p(u,w,h)for u,w in [(x+f/n,a+f/k),(y-f/n,a+f/k),(y-f/n,c-f/k),(x+f/n,c-f/k)]]
        hi=loop(.036,.014);emit(mat,hi,tone)
        if abs(e-d)<.2 or (road and (j<17 or l==k-1)):
            lo=loop(.012,.002)
            for ii in range(4):emit(mat,[hi[ii-1],hi[ii],lo[ii],lo[ii-1]],tone*.78)
for j in range(72):
 for t in [-1,1]:
    pave(j,0,t*2.31,5 if j<17 else 4,9 if j<17 else 7,True)
    pave(j,t*2.31,t*2.47,3,1)
for j,d,e in walk:pave(j,d,e,3 if j<17 else 2,max(1,round(abs(e-d)/.6)))
save('Stone')
top=emit
# Straight banks of attached wings, oriented in C1
rows=[(6.7,-8.51,3),(18.28,-5.43,2),(31,-5.56,3),(43.56,-5.41,2),(22,5.46,2),(33.5,5.49,3),(42.5,5.5,1)]
def move(raw,x,y,z,t):
 for k,(p,n,s,tr,uv)in raw.items():
    P,N,A,F=m.parts.setdefault(k,([],[],[],[]));a=len(P)
    P.extend([[x*100+i*cos(t)-j*sin(t),y*100+i*sin(t)+j*cos(t),z*100+h]for i,j,h in p])
    N.extend([(i*cos(t)-j*sin(t),i*sin(t)+j*cos(t),h)for i,j,h in n])
    A.extend(s);F.extend([[a+i for i in q]for q in tr]);m.uv.setdefault(k,[]).extend(uv)
def capture():
 global m
 raw={k:[*p,m.uv[k]]for k,p in m.parts.items()};m=Grain(744);return raw
def rect(name,x,y,t,l,r,d,h):
 mask[name]=[[x+i*cos(t)-j*sin(t),y+i*sin(t)+j*cos(t)]for i,j in [(l,d),(r,d),(r,h),(l,h)]]
def walk(x,y,t):return -x*.097
exec('def roof'+src.split('def roof')[1].split('for j,(l,r,Y,h,k)')[0].replace(' rect(n,',' #rect(n,'))
for ix,(j,d,count)in enumerate(rows):
 x,y,z=pt(j,d);t=interp(j)[2];side=1 if d<0 else -1
 for i in range(count):
    a=(i-count/2)*6.47
    rect('wing%d_%d'%(ix,i),x,y,t,a,a+6.47,0,-side*4.86)
    house('b',a,a+6.47,0,4.86,6.446 if (i+ix)%3 else 9.16,side,'Clay'if (i+ix)%4==1 else 'Lime',(i+ix)%2==0)
    mask.pop('b',None)
    for q in (-1,1):
        if (q<0 and i>0)or(q>0 and i<count-1):continue
        X=a+3.235+q*3.23;H=6.446 if (i+ix)%3 else 9.16;Z=walk(a+3.235,0,1)
        for h in [.76,3.46,H-.16]:b('Beam',X,-side*2.43,Z+h,.142,4.876,.143)
        for h in (-1,1):
            b('Oak',X,-side*2.43+h*2.32,Z+H/2,.168,.165,H)
            bar('Oak',(X,-side*2.43+h*2.274,Z+H-1.6),(X,-side*2.43+h*.82,Z+H-.221),.158)
            for u in [2.067,4.831]+([7.72]if H>8 else []):
                Y=-side*2.43+h*1.092
                b('Beam',X,Y,Z+u,.167,1.34,1.639)
                b('Glaze',X+q*.087,Y,Z+u,.054,1.136,1.455)
                b('Oak',X+q*.124,Y,Z+u,.049,.067,1.52)
                for k in (-1,0,1):b('Oak',X+q*.123,Y,Z+u+k*.738,.091,1.312,.067)
    if i==0 and ix in (0,3,4):
        u=a+3.22
        b('Oak',u,side*.37,2.939-u*.097,.074,.855,.074)
        b('Pewter',u,side*.681,2.695-u*.097,.047,.048,.436)
        b('Flax',u,side*.681,2.377-u*.097,.171,.172,.34)
        for q in (-1,1):b('Beam',u,side*.681,2.377-u*.097+q*.196,.243,.243,.069)
        lights.append([*local((u,side*.904,2.356-u*.097),(x,y,z),degrees(t)),6,321])
 raw=capture();move(raw,x,y,z,t)
 # move accumulated geometry aside
 if ix==0:allrows=[]
 allrows.append(capture())
for raw in allrows:move(raw,0,0,0,0)
save('Fronts')
anchors=[]
for k,j,d,w,h in [('Counter',9,-6.29,2.4,1.3),('Rack',2.03,9.21,1.3,.75)]:
 x,y,z=pt(j,d);t=interp(j)[2]+(pi if d<0 else 0)
 z+=.175
 rect(k,x,y,t,-w/2-.07,w/2+.07,-h/2-.06,h/2+.06)
 b('Paver',x,y,z-.237,w+.14,h+.12,.474,degrees(t))
 anchors.append([k,x,y,z,t])
lights.append([*pt(9,-5.91)[:2],anchors[0][3]+1.89,4.6,225])
save('Market')
for k,x,y,z,t in anchors:move(json.load(gzip.open(D.parent/'roadside/B03'/(k+'.json.gz'))),x,y,z,t)
save('Goods')
routes={str(i):[pt(j/2,i) for j in range(145)]for i in [-3.43,-1.47,0,1.47,3.43]}
for i in range(132,136):
 _,base,t,s,l,landing,*_=B[i]
 routes[str(i)]=ap[i][::-1]+[local((0,4.78*s+.023,.024),base,t)]
for d in [-3.43,-1.47,0,1.47,3.43]:
 q=routes[str(d)]
 a,b0=q[-2:]
 q.append([b0[i]+(b0[i]-a[i])*1.9 for i in range(3)])
routes['rack']=[pt(2.03,d)for d in (4,6,8.17)]
routes['counter']=[pt(9,d)for d in (0,-2,-3.8,-4.96)]
for j in [3.7,12.6]:routes['queue'+str(j)]=[pt(j,4),pt(j+1.5,5.1),pt(j+1.5,6.61)]
for n,q in mask.items():
 assert all(not(552<x<568 and 144<y<164)for x,y in q),n
(out/'B03-mask.json').write_text(json.dumps(dict(C1metres=mask,origin=O,lights=lights,anchors=anchors),indent=1))
(out/'B03-paths.json').write_text(json.dumps(routes))
print('length',sum(dist(a[:2],b[:2])for a,b in zip(routes['0'],routes['0'][1:])))

