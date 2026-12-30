from pathlib import Path
src=(Path(__file__).parent.parent/'Base/build.py').read_text(encoding='utf8')
exec(src.split('for x in range(0,345,15)')[0].replace("zone='Base'","zone='Rim'").replace("n='Base'+tag","n='Rim'+tag"))
# A skirt surrounding all four sides. Near edge sits below the floor.
def land(x,y):
 d=max(-x,x-345,-25-y,y-536,0)
 floor=min(6,7-y*.193) if y<296 else -52-(y-296)*.1
 base=max(-87,min(-3,floor-12))
 f=min(1,d/220)
 slope=sin(x*.013+y*.021)*18+cos(x*.023-y*.016)*12+cos(x*.051+y*.063)*5+sin(y*.11)*2
 mountain=max(0,1.1-y*.002)*max(0,d-50)*.29
 return base+(slope+mountain)*f+max(0,sin(.035*x+.011*y)*sin(.016*x-.039*y))*37*f
A=list(range(-560,0,14))+list(range(0,345,15))+list(range(345,912,14))
B=list(range(-585,-25,14))+list(range(-25,536,17))+list(range(536,1108,14))
def field(x,y):
 edge=x in (0,345) or y in (-25,536)
 off=0 if edge else 3.2
 return (x+rng.uniform(-off,off),y+rng.uniform(-off,off),land(x,y)+rng.uniform(-off,off))
grid={(x,y):field(x,y)for x in A for y in B}
for x,X in zip(A,A[1:]):
 for y,Y in zip(B,B[1:]):
  if 0<=x<345 and -25<=y<536:continue
  q=[grid[(a,c)] for a,c in ((x,y),(X,y),(X,Y),(x,Y))]
  for group in (q[:3],[q[0],q[2],q[3]]):
   n=group[0];k='Slate' if n[2]<35 else 'Paver' if n[2]<81 else 'Lime'
   facet(m,k,group,(n[0],n[1],n[2]-10),rng.uniform(.53,.81))
save('Hills','none')
for s in (-1,1):
 for j in range(76):
  y=-24+j*7.26
  x=(345 if s>0 else 0)+s*6
  z=next((z for a,c,z,l in levels if a<=y<c),-52-.1*(y-296))
  for dx in (0,9):
   hh=z-rng.uniform(1,6)-dx*.9
   low=min(hh-5,land(x,y)-14)
   line(m,'Slate',(x+s*(dx+2),y,low),(x+s*(dx+2),y,hh),rng.uniform(7,11),rng.uniform(3,6),rng.randint(5,8))
for i in range(33):
 x=4+i*10.4
 line(m,'Slate',(x,-36,-28),(x,-36,rng.uniform(2,15)),13,8,7)
# Retaining lower town edges.
for x in (0,345):
 for j in range(12):
  y=296+j*20
  Q=[(x,y,-52.08-.1*(y-296)),(x,y+20,-54.08-.1*(y-296)),(x,y+20,-105),(x,y,-105)]
  facet(m,'Paver',Q,(172,y,-98))
b('Slate',172.5,535.86,-90.1,345,.28,28)
save('Cliff','none')
# Gatehouses flanking the stair and conduit brackets.
for x in (147.5,196.5):
 for a in range(-2,3):
  arch(x+4.49*a,176.86,-34,1.83,4.11,.7,.39,11)
  b('Pewter',x+4.49*a,177,-30,3.8,.12,.17)
 b('Cut',x,177,-26.44,23,.64,.44)
 for i in (-1,1):
  xx=x+i*10
  b('Paver',xx,175,-27.5,3.2,4.6,13)
  b('Cut',xx,175,-21,3.62,5.02,.52)
  b('Beam',xx,177.38,-23.65,.53,.27,2.1)
  for k in range(4):b('Cut',xx-1.42+.935*k,177.18,-20.4,.51,.51,1.0)
for y,z in ((84,0),(124,-6),(170,-12),(216,-34),(256,-43)):
 for x in range(12,338,12):
  if abs(x-171)<9:continue
  b('Paver',x,y-.38,z+1,.65,.63,2)
  b('Pewter',x,y-.38,z+2.15,.88,.84,.35)
  b('Straw',x,y-.38,z+2.66,.47,.47,.7)
  b('Pewter',x,y-.38,z+3.09,.77,.77,.2)
  line(m,'Copper',(x,y-.38,z+3.19),(x,y-.38,z+3.66),.48,.06,6)
save('Gate','none')
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))

