from PIL import Image
import numpy as np
from scipy import ndimage as ndi
im=np.array(Image.open('tools/map-provinces/work/ref04.png').convert('RGB')).astype(float)
H,W,_=im.shape
sm=np.stack([ndi.median_filter(im[...,c],size=9) for c in range(3)],-1)
land=sm.mean(2)>185
land[:6,:]=land[-6:,:]=False; land[:,:6]=land[:,-6:]=False
dx=np.abs(np.diff(sm,axis=1)).max(2); dy=np.abs(np.diff(sm,axis=0)).max(2)
T=float(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 5
edge=np.zeros((H,W),bool)
edge[:,1:]|=dx>T; edge[1:,:]|=dy>T
reg=land&~edge
lab,n=ndi.label(reg)
sizes=ndi.sum(np.ones_like(lab),lab,range(n+1))
keep=np.where(sizes>1500)[0]; keep=keep[keep>0]
out=np.zeros_like(lab)
for i,k in enumerate(keep,1): out[lab==k]=i
d,(iy,ix)=ndi.distance_transform_edt(out==0,return_indices=True)
full=out[iy,ix]; full[~land]=0
# remove tiny land islands (not part)
print('regions',len(keep))
for i in range(1,len(keep)+1):
    ys,xs=np.where(full==i); m=sm[full==i].mean(0).astype(int)
    print(i,len(xs),tuple(m),'c',int(xs.mean()),int(ys.mean()))
np.save('tools/map-provinces/work/labels.npy',full)
rng=np.random.RandomState(5); pal=rng.randint(60,255,(len(keep)+1,3)); pal[0]=[20,30,60]
img=Image.fromarray(pal[full].astype(np.uint8))
from PIL import ImageDraw
dr=ImageDraw.Draw(img)
for i in range(1,len(keep)+1):
    ys,xs=np.where(full==i); dr.text((xs.mean()-6,ys.mean()-6),str(i),fill=(0,0,0))
img.save('/tmp/seg2.png')
