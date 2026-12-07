from PIL import Image
import numpy as np, json
from scipy import ndimage as ndi
full=np.load('tools/map-provinces/work/labels2.npy')
full[full==13]=21
# clean: each label keep largest component, reassign fragments to nearest other label
H,W=full.shape
ids=sorted(set(full.flat)-{0})
for i in ids:
    lab,n=ndi.label(full==i)
    if n>1:
        s=ndi.sum(np.ones_like(lab),lab,range(n+1)); big=np.argmax(s[1:])+1
        frag=(lab>0)&(lab!=big)
        # small islands (not touching other labels) keep; fragments touching other land -> reassign
        full[frag]=-1
mask=full==-1
d,(iy,ix)=ndi.distance_transform_edt((full<=0),return_indices=True)
nf=full[iy,ix]; full[mask]=nf[mask]
ref=np.array(Image.open('tools/map-provinces/work/ref04.png').convert('RGB'))
# order: continent by x<760 west
info=[]
for i in sorted(set(full.flat)-{0}):
    ys,xs=np.where(full==i)
    info.append(dict(old=int(i),cx=float(xs.mean()),cy=float(ys.mean()),bbox=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1],area=int(len(xs)),
        color=[int(v) for v in np.median(ref[full==i],0)]))
west=[p for p in info if p['cx']<760]; east=[p for p in info if p['cx']>=760]
def order(ps): return sorted(ps,key=lambda p:(round(p['cy']/90),p['cx']))
out=[];new=np.zeros_like(full)
for pref,ps in (('W',order(west)),('E',order(east))):
    for k,p in enumerate(ps,1):
        p['id']=f'{pref}{k:02d}'; out.append(p); new[full==p['old']]=len(out)
np.save('tools/map-provinces/work/labels_final.npy',new)
S=4; M=12
import os; os.makedirs('tools/map-provinces/work/prov_in',exist_ok=True)
for idx,p in enumerate(out,1):
    x0,y0,x1,y1=p['bbox']; cx0,cy0=max(0,x0-M),max(0,y0-M); cx1,cy1=min(W,x1+M),min(H,y1+M)
    p['crop']=[cx0,cy0,cx1,cy1]
    crop=ref[cy0:cy1,cx0:cx1].copy(); m=new[cy0:cy1,cx0:cx1]==idx
    crop[~m]=(0.35*crop[~m]+0.65*np.array([150,165,185])).astype(np.uint8)
    im=Image.fromarray(crop).resize(((cx1-cx0)*S,(cy1-cy0)*S),Image.LANCZOS)
    im.save(f"tools/map-provinces/work/prov_in/{p['id']}.png")
    del p['old']
json.dump(dict(source='ref-04-world-map-two-continents.png',source_size=[W,H],scale=S,provinces=out),open('tools/map-provinces/work/manifest.json','w'),ensure_ascii=False,indent=1)
for p in out: print(p['id'],p['bbox'],p['area'],p['color'],[ (p['crop'][2]-p['crop'][0])*S,(p['crop'][3]-p['crop'][1])*S])
