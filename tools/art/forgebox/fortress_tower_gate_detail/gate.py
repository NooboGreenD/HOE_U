# Physical vertex positions read directly from the two original source objects.
scale=refs['GatehouseFinalLanding']['bp_scale'];proto='GatehouseFinalLanding'
with b.data.libraries.load(str(src.parent/'GatehouseFinalLanding_Prototype.blend')) as (L,D):D.objects=['Gatehouse_Interior_Physical','Gatehouse_Roof_Physical']
sections={}
def part(key,v,f,k):
 sections.setdefault(key,[]).append((v,f,k))
def block(key,x,X,p,k):
 n=len(p);v=[(u,y,z) for u in (x,X) for y,z in p]
 f=[tuple(range(n)),tuple(range(n,2*n))]+[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
 part(key,v,f,k)
def panel(key,x,X,y,Y,z,Z,k):
 block(key,x,X,[(y,z),(Y,z),(Y,Z),(y,Z)],k)
for roof,o in enumerate(D.objects):
 v=[tuple(t.co) for t in o.data.vertices];f=[tuple(t.vertices) for t in o.data.polygons]
 for vv,ff in groups(v,f):
  x,y,z=[round(min(q[i] for q in vv),5) for i in range(3)]
  X,Y,Z=[round(max(q[i] for q in vv),5) for i in range(3)]
  dx,dy,dz=[round(q,4) for q in (X-x,Y-y,Z-z)]
  thin=sorted([dx,dy,dz])[1]<.195 or (len(vv)==8 and dz<.193)
  thin=thin or (len(vv)==8 and sum(math.dist(vv[i],vv[j]) < .17 for i,j in {tuple(sorted((p[t-1],p[t]))) for p in ff for t in range(len(p))})>=8)
  if roof:
   part('GateRoof',vv,ff,'Metal' if thin else 'Paving' if z==29 else 'Crown' if z>30 else 'Ashlar');continue
  if dx==26.58 and dy==.25 and Z==17.55:
   # clipped to the inner face of the dressed portal arch
   part('GateVault',[(math.copysign(13.03,p),q,h) for p,q,h in vv],ff,'Ashlar');continue
  if abs(x+13.29)<.001 and X==-12.19 or x==12.19 and X==13.29:
   if dy==11.5 and z==0 and Z==29:
    # replacement skin of the portal, full height outer corner chain
    s=1 if y>0 else -1
    def wingFace(lo,hi,bot,top,a,d,mat,key='GateFacade'):
     l,r=sorted((lo*s,hi*s));panel(key,a,d,l,r,bot,top,mat)
    i,j=(x,x+.26) if x<0 else (X-.26,X)
    u,w=(x+.26,X) if x<0 else (x,X-.26)
    wingFace(6,17.5,0,29,u,w,'Ashlar')
    for bot,top,mat in [(0,1.56,'Foot'),(1.56,17.55,'Ashlar'),(17.55,17.93,'Crown'),(17.93,28.28,'Ashlar'),(28.28,28.64,'Dress'),(28.64,29,'Crown')]:
     wingFace(7.2 if bot<17.55 else 6,16.35,bot,top,i+.16*(bot==17.93 and x<0),j-.16*(bot==17.93 and x>0),mat)
    for h in range(50):
     wingFace(16.35,17.5,h*.58,(h+1)*.58,i,j,'Crown' if h%4==0 else 'Dress','GateQuoins')
    continue
   if dy==12 and z==17.55:
    for bot,top,mat in [(17.55,17.93,'Crown'),(17.93,28.28,'Ashlar'),(28.28,28.64,'Dress'),(28.64,29,'Crown')]:
     panel('GateFacade',x+.16*(bot==17.93 and x<0),X-.16*(bot==17.93 and x>0),y,Y,bot,top,mat)
    continue
  if (dy==1.15 and z>=0 and (abs(abs(y)-6)<.01 or abs(abs(Y)-6)<.01 or max(abs(y),abs(Y))==17.5) and dx>1):
   vv=[(min(12.19,max(-12.19,p)),q,h) for p,q,h in vv]
  if z==-18:key='GateBase';mat='Foot'
  elif thin:key='GateRails';mat='Metal'
  elif len(vv)==20 or (dz<.51 and (z<0 or abs(y)>17.49)):key='GateStairs';mat='Paving' if dz<.51 else 'Dress'
  elif dz<.7:key='GateDecks';mat='Paving'
  else:key='GateShell';mat='Ashlar'
  part(key,vv,ff,mat)
for a,d in [(-13.29,-13.03),(13.03,13.29)]:
 for j in range(48):
  y=-6+j*.25;Y=y+.25
  t=math.sqrt(max(0,36-y*y));u=math.sqrt(max(0,36-Y*Y))
  ring=[(y,7.5+t),(Y,7.5+u),(Y*1.2,7.5+u*1.2),(y*1.2,7.5+t*1.2)]
  block('GatePortal',a,d,ring,'Crown' if j%7==0 or j in (23,24) else 'Dress')
  block('GateFacade',a,d,[ring[3],ring[2],(Y*1.2,17.55),(y*1.2,17.55)],'Ashlar')
 for s in [-1,1]:
  y,Y=sorted([s*6,s*7.2])
  for j in range(15):panel('GatePortal',a,d,y,Y,j*.5,(j+1)*.5,'Crown' if j in [0,1,13,14] else 'Dress')
for s in [-1,1]:
 for j in range(-12,13):
  profile=[(13.13,27.04),(13.17,27.04),(13.195,27.5),(13.235,27.65),(13.235,27.96),(13.29,28.05),(13.29,28.28),(13.13,28.28)]
  part('GateFrieze',[(s*x,j*1.32+y,z) for y in [-.24,.24] for x,z in profile],[tuple(range(8)),tuple(range(8,16))]+[(i,(i+1)%8,8+(i+1)%8,8+i) for i in range(8)],'Dress')
for key,items in sections.items():
 start()
 for vv,ff,k in items:push(vv,ff,k)
 trim=key in ('GatePortal','GateQuoins','GateFrieze')
 finish(key,'gate center • BP scale',proto,scale,.017 if trim else .029 if key=='GateRoof' else 0,'trim' if trim else 'gate')
 place(key)
floor=b.data.meshes.new('Datum');floor.from_pydata([(-95,-95,-.01),(95,-95,-.01),(95,95,-.01),(-95,95,-.01)],[],[(0,1,2,3)])
floor.materials.append(plain('Court',(.154,.149,.124)));obj('Court view',floor,(0,0,0))
for p in [(0,0,10),(0,-10,22),(0,10,22)]:
 l=b.data.lights.new('Bounce','POINT');l.energy=750;l.color=(1,.68,.4);l.shadow_soft_size=3;obj('Bounce',l,p)
views=[('three',(-57,-38,37),(0,0,14.4),56),('portal',(-33,-4,9),(-12,0,7.7),25),('interior',(1,2,58),(0,0,24),45),('roof',(0,0,63),(0,0,29),45)]

