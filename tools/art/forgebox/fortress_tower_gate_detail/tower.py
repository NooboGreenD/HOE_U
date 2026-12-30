start();arc(6.4,9.4,-15,15,0,3.2,8)
finish('ShellSector30','tower center','Tower_ShellSector30')
start()
for l,r in [(-15,-10),(10,15)]:
 arc(6.4,9.16,l,r,0,3.2,8)
 for j in range(8):arc(9.16,9.4,l,r,.4*j,.4*(j+1),8,'Dress' if j%3!=1 else 'Crown')
arc(6.4,9.16,-10,10,2.6,3.2,8)
for i in range(4):arc(9.16,9.4,-10+5*i,-5+5*i,2.6,3.2,2,'Crown')
finish('DoorSector30','door sill center','Tower_DoorSector30',bevel=.012,mode='door')
start()
for v,f in groups(*fromSource('Tower_ObservationRoof')):
 z=min(p[2] for p in v);r=max(hypot(p[0],p[1]) for p in v)
 key='Paving' if z<-.1 else 'Metal' if r<8 else 'Dress' if z>.5 else 'Ashlar'
 push(v,f,key)
finish('ObservationRoof','roof walk center','Tower_ObservationRoof',bevel=.033,mode='crown')
start()
for i in [-10,0,10]:
 p=[(9.411,-1.85),(9.52,-1.85),(9.55,-1.66),(9.74,-1.43),(9.78,-1.19),(9.957,-1.01),(9.98,-.84),(10.16,-.71),(10.16,-.61),(10.24,-.58),(10.24,-.38),(9.411,-.38)]
 v=[(x*cos(radians(i))-y*sin(radians(i)),x*sin(radians(i))+y*cos(radians(i)),z) for y in [-.27,.27] for x,z in p]
 n=len(p);push(v,[list(range(n)),list(range(n,2*n))]+[[j,(j+1)%n,(j+1)%n+n,j+n] for j in range(n)],'Dress')
finish('BracketSector30','optional at roof datum',None,bevel=.016)
for j in range(9):
 for i in range(12):
  place('DoorSector30' if j==7 and i in (0,6) else 'ShellSector30',1+j*3.2,i*30)
# podium is another exact unscaled repeat
for i in range(12):
 place('ShellSector30',-2.2,i*30);place('BracketSector30',30.18,i*30)
place('ObservationRoof',30.18)
for i in [0,6]:
 o=source('Tower_RadialLanding');o.location.z=23.4;o.rotation_euler.z=radians(i*30);o.data.materials.clear();o.data.materials.append(mats['Paving'])
views=[('three',(38,-30,37),(0,0,15),49),('crown',(22,-19,42),(0,0,29),29.5),('door',(16,-3,25.9),(8.82,0,24.78),6.86),('plan',(0,0,63),(0,0,30),29)]


