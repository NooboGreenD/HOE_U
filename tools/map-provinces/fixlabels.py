import numpy as np, json
from scipy import ndimage as ndi
lab=np.load('tools/map-provinces/work/labels_final.npy'); H,W=lab.shape
non=lab==0
st=ndi.generate_binary_structure(2,1)
op=ndi.binary_opening(non,structure=st,iterations=4)
cl,n=ndi.label(op)
edge_ids=set(np.unique(np.concatenate([cl[0],cl[-1],cl[:,0],cl[:,-1]])))-{0}
sizes=ndi.sum(np.ones_like(cl),cl,range(n+1))
sea=np.isin(cl,[i for i in range(1,n+1) if i in edge_ids or sizes[i]>4000])
sea=ndi.binary_dilation(sea,structure=st,iterations=4)&non
fill=non&~sea
d,(iy,ix)=ndi.distance_transform_edt(lab==0,return_indices=True)
lab2=lab.copy(); lab2[fill]=lab[iy,ix][fill]
print('filled px',fill.sum())
np.save('tools/map-provinces/work/labels_final2.npy',lab2)
man=json.load(open('tools/map-provinces/work/manifest.json'))
for i,p in enumerate(man['provinces'],1):
    ys,xs=np.where(lab2==i)
    bb=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1]
    c=p['crop']; assert bb[0]>=c[0] and bb[1]>=c[1] and bb[2]<=c[2] and bb[3]<=c[3],(p['id'],bb,c)
    p['bbox']=bb; p['area']=int(len(xs))
json.dump(man,open('tools/map-provinces/work/manifest.json','w'),ensure_ascii=False,indent=1)
