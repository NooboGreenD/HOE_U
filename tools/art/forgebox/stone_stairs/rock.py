n=1024
y,x=np.indices((n,n),dtype='float32')/n
rg=np.random.default_rng(815)
g=noise(5);h=noise(22);r=noise(100);t=noise(425);p=rg.standard_normal(x.shape)
for key,base,metal,gloss in [('Steel',[.296,.277,.261],.82,.496),('Stone',[.592,.539,.478],0,.787),('Wall',[.511,.472,.413],0,.846)]:
 val=.074*g+.091*h+.102*r+.096*t+.058*p
 seam=x*0
 if key=='Wall':
  Y=(y+.0018*r+.001*t)*4
  X=(x+.002*r+.001*t)*2+.5*(Y//1%2)
  cell=rg.normal(0,.117,(4,2))[(Y//1).astype(int)%4,(X//1).astype(int)%2]
  seam=np.clip(1-np.minimum(abs((X+.5)%1-.5)/2,abs((Y+.5)%1-.5)/4)/.014,0,1)
  val+=cell-.52*seam
 rgb=(1+val[:,:,None])*base
 height=val*(.095 if metal else .64)-seam*.97
 rough=gloss-.047*h-.057*r
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.975+.12*val-.37*seam,.5,1),rough,metal+x*0],2))
