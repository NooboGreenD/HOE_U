from PIL import Image, ImageDraw
import numpy as np
from scipy import ndimage as ndi
from scipy.cluster.vq import kmeans2
im=np.array(Image.open('tools/map-provinces/work/ref04.png').convert('RGB')).astype(float)
H,W,_=im.shape
sm=np.stack([ndi.median_filter(im[...,c],size=9) for c in range(3)],-1)
full=np.load('tools/map-provinces/work/labels.npy')
def split(rid):
    m=full==rid
    # normalize brightness: use chroma
    px=sm[m]; ch=px-px.mean(1,keepdims=True)
    c,l=kmeans2(ch,2,minit='++',seed=2)
    L=np.zeros((H,W),int)-1; L[m]=l
    L0=ndi.median_filter(np.where(m,L,-1),size=15)
    parts=[]
    for k in (0,1):
        lab,n=ndi.label((L0==k)&m)
        if n==0: continue
        s=ndi.sum(np.ones_like(lab),lab,range(n+1)); big=np.argmax(s[1:])+1
        parts.append(lab==big)
    return m,parts
nxt=full.max()+1
for rid in (13,14):
    m,parts=split(rid)
    print(rid,[p.sum() for p in parts])
    seed=np.zeros((H,W),int); seed[parts[0]]=rid; seed[parts[1]]=nxt
    d,(iy,ix)=ndi.distance_transform_edt(seed==0,return_indices=True)
    f=seed[iy,ix]; full[m]=f[m]; nxt+=1
# fill lakes (holes) into nearest province
land=full>0
filled=ndi.binary_fill_holes(land)
d,(iy,ix)=ndi.distance_transform_edt(~land,return_indices=True)
holes=filled&~land
full[holes]=full[iy,ix][holes]
np.save('tools/map-provinces/work/labels2.npy',full)
ids=sorted(set(full.flat)-{0})
rng=np.random.RandomState(7); pal=rng.randint(60,255,(full.max()+1,3)); pal[0]=[20,30,60]
img=Image.fromarray(pal[full].astype(np.uint8)); dr=ImageDraw.Draw(img)
for i in ids:
    ys,xs=np.where(full==i); dr.text((xs.mean()-6,ys.mean()-6),str(i),fill=(0,0,0))
    print(i,len(xs),'c',int(xs.mean()),int(ys.mean()))
img.save('/tmp/seg3.png')
