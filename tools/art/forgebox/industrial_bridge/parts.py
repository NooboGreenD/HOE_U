C='SpanCenter';A='AllBoundaries';I='InteriorBoundary';S='Start';E='End'
centers=[(x,0,0,0) for x in (-2.5,2.5)];edges=[(x,0,0,0) for x in (-5,0,5)]
def riv(x,s,y,z,r=.022):
 if fine:
  for R,Y,w,k in [(r*1.35,y+.004,.008,'Oxide'),(r,y+.018,.02,'Iron')]:
   prism([(x+R*math.cos(i*math.pi/4),z+R*math.sin(i*math.pi/4)) for i in range(8)],s*Y,w,k)
def girder(x,y,l):
 for z in [-.081,-.539]:box(x,y,z,l,.2,.042)
 box(x,y,-.31,l,.052,.416)
start()
for i in range(5):
 for j in [-1,1]:box(i-2,j*1.1,-.03,1,2.2,.06,'Tread')
save('Deck',C,centers)
start()
for y in [-2.1,-1.05,0,1.05,2.1]:girder(0,y,5)
for x in [-2,-1,0,1,2]:
 for y in [-1.575,-.525,.525,1.575]:
  box(x,y,-.31,.056,.998,.33)
  for z in [-.128,-.492]:box(x,y,z,.16,.998,.034)
for s in [-1,1]:
 for x in [-2,-1,0,1,2]:
  box(x,s*2.159,-.31,.105,.066,.416)
  for z in [-.15,-.31,-.47]:riv(x,s,2.192,z,.019)
save('Girders',C,centers)
a=5/6
def top(s,x,l):
 box(x,s*2.09,1.324,l,.122,.152)
 box(x,s*2.09,1.416,l,.18,.032)
def plate(x,s,z,t):
 prism([(x+u,z+t*v) for u,v in [(-.261,0),(.261,0),(.261,.168),(.13,.31),(-.13,.31),(-.261,.168)]],s*2.168,.034)
 for dx in [-.194,-.097,0,.097,.194]:
  for dz in [.048,.137]+([.231] if abs(dx)<.16 else []):riv(x+dx,s,2.185,z+t*dz,.018)
start()
for s in [-1,1]:
 box(0,s*2.09,.075,5,.122,.15)
 top(s,0,4*a)
 for i in range(6):
  x=-2.5+i*a;t=1 if i%2==0 else -1
  z,Z=(.15,1.248) if t==1 else (1.248,.15)
  prism([(x,z),(x+.174,z),(x+a,Z),(x+a-.174,Z)],s*2.09,.122)
 for j in [-2,0,2]:plate(j*a,s,1.4,-1)
 for j in [-1,1]:plate(j*a,s,0,1)
 for j in range(-7,8):
  if min(abs(j*.2-u*a) for u in [-2,0,2])>.3:riv(j*.2,s,2.151,1.33,.016)
save('Truss',C,centers)
start()
for s in [-1,1]:top(s,0,2*a)
save('CrownLink',I,[(0,0,0,0)])
start()
for s in [-1,1]:
 box(0,s*2.09,-.606,.48,.41,.092)
 box(0,s*2.09,-.697,.68,.51,.09)
 for dx in [-.242,.242]:riv(dx,s,2.345,-.697)
box(0,0,-.697,.68,3.67,.09)
save('Bearing',A,edges)
start()
for s in [-1,1]:
 plate(0,s,0,1)
 box(0,s*2.09,-1.89,.59,.51,2.296)
 for z in [-.846,-2.945]:
  box(0,s*2.36,z,.59,.03,.18)
  for dx in [-.213,0,.213]:riv(dx,s,2.375,z)
 for i in range(2):
  for j in [-1,1]:box(j*(.29-.04*i),s*2.09,-3.3845+i*.231,.58-.08*i,1.12-.14*i,.231,'Stone')
for j in [-1,1]:
 # diagonal across the pier in YZ
 n=len(vs);prism([(-1.835,-2.91),(-1.835,-2.719),(1.835,-.878),(1.835,-1.069)],j*.148,.115)
 vs[n:]=[(y,x*j,z) for x,y,z in vs[n:]]
save('Pier',I,[(0,0,0,0)])
start()
for i in range(10):
 n=5+i%2;w=(5.18 if i in (0,9) else 4.92)/n
 for j in range(n):box(.365,(j-(n-1)/2)*w,-3.5+(i+.5)*.2758,.73,w,.2758,'Stone')
for s in [-1,1]:
 box(.159,s*2.168,.108,.318,.034,.216)
 for x in [.05,.151,.252]:
  for z in [.056,.156]:riv(x,s,2.185,z)
save('Abutment',S,[(-5,0,0,0),(5,0,0,180)])
manifest['Abutment'].update(rule='Start + End',rules=[S,E])
def pipe(x,y,z,l,r,k,inner=0,N=24):
 i=len(vs)
 for radius in ([r,inner] if inner else [r]):
  for X in [x-l/2,x+l/2]:
   for j in range(N):vs.append((X,y+radius*math.cos(j*2*math.pi/N),z+radius*math.sin(j*2*math.pi/N)))
 for a1,b1 in ([(0,1),(1,3),(3,2),(2,0)] if inner else [(0,1)]):
  for j in range(N):
   u=i+j;v=i+(j+1)%N
   fs.append([u+a1*N,v+a1*N,v+b1*N,u+b1*N]);ms.append(k);axes.append((0,0,0))
 if not inner:
  for t in (0,1):fs.append(list(range(i+t*N,i+t*N+N)));ms.append(k);axes.append((0,0,0))
start()
for z in [.035,-.213]:
 pipe(0,-2.412,z,5,.096,'Copper',.078)
 for x in [-2.47,2.47]:pipe(x,-2.412,z,.06,.122,'Brass',.096)
 for x in [-1.5,.25,1.5]:pipe(x,-2.412,z,.064,.114,'Brass',.096)
for x in [-1.5,.25,1.5]:
 box(x,-2.33,-.36,.1,.408,.066)
 box(x,-2.534,-.09,.082,.016,.54,'Brass')
 for z in [-.294,.112]:riv(x,-1,2.542,z)
save('PipeSpan',C,centers)
manifest['PipeSpan']['optional']=True
exec((folder.parent/'view.py').read_text(encoding='utf-8-sig'))
