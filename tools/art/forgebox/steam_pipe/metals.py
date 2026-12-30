n=768
y,x=np.indices((n,n),dtype='float32')/n
rg=np.random.default_rng(108)
g=noise(5);h=noise(25);r=noise(99);t=noise(410);p=rg.standard_normal(x.shape)
for key,base,metal,gloss in [('Steel',[.309,.294,.284],.83,.491),('Bright',[.58,.565,.543],.91,.322),('Copper',[.755,.434,.297],.87,.353),('Brass',[.719,.567,.339],.81,.404),('Seal',[.132,.12,.099],.03,.82)]:
 val=.055*g+.064*h+.071*r+.058*t+.044*p
 ox=np.clip((g*.54+h*.41+r*.3+t*.19-1.09)*1.6,0,1) if key in ['Steel','Brass','Copper'] else 0*x
 rgb=(1+val[:,:,None])*base
 if key=='Steel':rgb=rgb*(1-ox[:,:,None]*.77)+ox[:,:,None]*[.243,.129,.072]
 if key in ['Copper','Brass']:
  heat=np.clip(g*.28+.21*h+.18*r,0,1)
  rgb+=heat[:,:,None]*[-.059,-.061,-.028]
  rgb=rgb*(1-ox[:,:,None]*.77)+ox[:,:,None]*[.189,.251,.201]
 height=val*.086+ox*.055
 rough=gloss-.054*h-.046*r+.235*ox
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.975+.12*val,.5,1),rough,metal*(1-ox)],2))
