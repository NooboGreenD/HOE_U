import numpy as np,bpy as b,json
from pathlib import Path
p=Path(__file__).parent
n=1024
y,x=np.mgrid[:n,:n]/n
rng=np.random.default_rng(42)
def layer(a,c):
 v=rng.normal(size=(c,a))
 X=x*a;Y=y*c;i=X.astype(int);j=Y.astype(int);u=X-i;w=Y-j
 u=u*u*(3-2*u);w=w*w*(3-2*w)
 return (1-w)*((1-u)*v[j,i]+u*v[j,(i+1)%a])+w*((1-u)*v[(j+1)%c,i]+u*v[(j+1)%c,(i+1)%a])
def sat(a):return a.clip(0,1)
def chips(N,density):
 a=rng.random((N,N,6));h=np.zeros_like(x);c=h.copy()
 for i in [-1,0,1]:
  for j in [-1,0,1]:
   u=X*N;v=Y*N;I=np.floor(u).astype(int)+i;J=np.floor(v).astype(int)+j
   q=a[J%N,I%N];dx=u-I-.18-.64*q[:,:,0];dy=v-J-.18-.64*q[:,:,1]
   rad=.16+.32*q[:,:,2]
   f=sat((1-((dx+.42*dy*(q[:,:,5]-.5))**2+(dy*(1+.58*q[:,:,4]))**2)/rad**2)*1.25)*(q[:,:,3]<density)
   c=np.where(f>h,(q[:,:,5]-.36)*.65,c);h=np.maximum(h,f)
 return h,c
for k,rgb in zip(['Paving','Gravel','Ruts','Path','Shoulder'],[(125,116,102),(143,129,109),(101,75,56),(132,104,75),(110,95,75)]):
 macro=layer(5,5)*.064+layer(15,15)*.042
 grain=layer(72,72)*.045+layer(290,290)*.065+rng.normal(size=x.shape)*.059
 X=x+.002*layer(10,10)+.001*grain;Y=y+.003*layer(9,9)+.002*grain
 tone=1+macro+grain;h=.55*grain+macro;ao=.965+.24*grain
 if k=='Paving':
  V=Y*13;row=np.floor(V).astype(int);U=X*10+rng.random(13)[row%13];col=np.floor(U).astype(int)
  t=rng.random((13,10))[row%13,col%10]
  edge=.5-((abs(U%1-.5)**5+abs(V%1-.5)**5)**.2)
  f=sat((edge-.018+grain*.052)/.093)
  h+=f*.83+.18*edge;ao-=.42*(1-f);tone+=.24*(t-.5)-.345*(1-f)
 else:
  d=dict(Gravel=.96,Ruts=.09,Path=.17,Shoulder=.57)[k]
  for N,m in [(39,1),(83,.48)]:
   f,c=chips(N,d);tone+=sat(f*3)*c*m;h+=f*.35*m;ao-=.19*m*4*f*(1-f)
  if k=='Ruts':tone+=layer(9,35)*.061
 u,v=[(np.roll(h,1,i)-np.roll(h,-1,i))*.97 for i in (1,0)]
 one=np.ones_like(h);norm=np.stack([u,-v,one],2)
 for tag,arr in [('BaseColor',tone[:,:,None]*np.array(rgb)/255),('ORM',np.stack([ao,(.63 if k=='Ruts' else .79)+grain*.37-macro*.28,one*0],2)),('NormalDX',.5+.5*norm/np.linalg.norm(norm,axis=2,keepdims=True))]:
  im=b.data.images.new(k+tag,n,n,alpha=False);im.colorspace_settings.name='Non-Color'
  im.pixels.foreach_set(np.dstack((arr.clip(0,1),one)).astype('f').ravel());im.filepath_raw=str(p/(k+'_'+tag+'.png'));im.file_format='PNG';im.save();b.data.images.remove(im)
 print(k,flush=True)

