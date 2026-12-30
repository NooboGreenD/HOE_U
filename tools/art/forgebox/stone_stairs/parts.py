steps=[(round(-4.3+i*.4+j*5,4),0,round((10*j+i+1)*.17,4),0) for j in range(2) for i in range(10)]
lands=[(-5,0,0,0),(0,0,1.7,0),(5,0,3.4,0)]
def sides(L,dz=0):return [(x,s*1.35,z+dz,0) for x,y,z,r in L for s in [-1,1]]
for name,L,w in [('Step',steps,.4),('Landing',lands,1)]:
 start()
 for i in range(5):
  for j in range(1 if w==.4 else 2):
   box(0 if w==.4 else -.25+.5*j,(i-2)*.58,-.04,w if w==.4 else .5,.58,.08,'Stone')
 save(name,'TopCenter',L)
 start();box(0,0,.1,w,.2,.2,'Stone')
 save(name+'Curb','SideBase',sides(L))
start()
for i in range(5):box(0,(i-2)*.58,-.125,.4,.58,.09,'Stone')
save('Riser','TopCenter',steps)
start();box(0,0,-.5,1,2.9,1,'Wall')
P=[(x,0,round(z-.17,5),0) for x,y,z,r in steps]+[(x,0,z-.08,0) for x,y,z,r in lands[1:]]
save('Foundation','FoundationTop',P)
scales=[]
for i,(x,y,z,r) in enumerate(P):
 o=b.data.objects['Foundation'+('.%03d'%i if i else '')]
 o.scale=(.4 if i<20 else 1,1,z+.08);scales.append(list(o.scale))
 o.modifiers.clear()
manifest['Foundation']['scale_xyz']=scales
start()
for w,z,h in [(.156,0,.027),(.099,.027,.039),(.068,.066,.094),(.044,.16,.567),(.068,.727,.028),(.06,.755,.095)]:
 box(0,0,z+h/2,w,w,h)
for i in [-1,1]:
 for j in [-1,1]:box(i*.059,j*.059,.034,.018,.018,.014)
postloc=[steps[i] for i in [0,3,6,9,10,13,16,19]]
save('Post','CurbTop',sides(postloc,.2))
start()
for x,y,z,w,l,h in [(0,0,0,.2,.34,.125),(0,0,.125,.18,.28,.05),(0,0,.175,.162,.232,.578),(0,0,.753,.2,.3,.065),(0,0,.818,.18,.3,.042)]:
 box(x,y,z+h/2,l,w,h,'Stone')
save('Terminal','CurbTop',sides([(-5.3,0,0,0),(5.3,0,3.4,0)],.2))
manifest['Terminal']['optional']=True
def rail(name,positions,l,h,x1=.03,x2=.03):
 start()
 for dz,w,H in [(0,.068,.025),(.025,.038,.023)]:
  def Z(x):return h*(x-x1)/(l-x1-x2)-dz
  a=x1;d=l-x2
  prism([(a,Z(a)-H),(d,Z(d)-H),(d,Z(d)),(a,Z(a))],0,w,'Steel')
 save(name,'RailAxis',sides(positions,1.05))
rail('Rail',[postloc[i] for i in (0,1,2,4,5,6)],1.2,.51)
rail('Transition',[postloc[3]],1.4,.17)
rail('Entry',[(-5.3,0,0,0)],1,.17,.15,.03)
rail('Exit',[postloc[-1]],1,0,.03,.15)
exec((folder.parent/'view.py').read_text(encoding='utf-8-sig'))

