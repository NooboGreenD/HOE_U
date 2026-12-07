from PIL import Image, ImageFilter
import numpy as np, json, os
from scipy import ndimage as ndi
man=json.load(open('tools/map-provinces/work/manifest.json')); S=man['scale']
lab=np.load('tools/map-provinces/work/labels_final2.npy')
H,W=lab.shape
ids_all=np.unique(lab)
best=None; big=None
for v in ids_all:
    ind=ndi.gaussian_filter((lab==v).astype(np.float32),1.0)
    up=np.array(Image.fromarray(ind).resize((W*S,H*S),Image.BICUBIC))
    if best is None: best=up; big=np.full(up.shape,v,dtype=lab.dtype)
    else:
        u=up>best; big[u]=v; best[u]=up[u]
np.save('tools/map-provinces/work/labels_big.npy',big)
# boundaries
b_int=np.zeros(big.shape,bool); b_coast=np.zeros(big.shape,bool)
for sh in [(0,1),(1,0),(0,-1),(-1,0)]:
    n=np.roll(big,sh,axis=(0,1))
    diff=(n!=big)&(big>0)
    b_coast|=diff&(n==0); b_int|=diff&(n>0)
b_int=ndi.binary_dilation(b_int,iterations=2)&(big>0)
b_coast=ndi.binary_dilation(b_coast,iterations=2)&(big>0)
os.makedirs('docs/assets/maps/provinces',exist_ok=True)
REF='tools/map-provinces/work/ref04.png'
ref_up=np.array(Image.open(REF).convert('RGB').resize((W*S,H*S),Image.LANCZOS)) if os.path.exists(REF) else None
canvas=np.zeros((H*S,W*S,3),np.uint8); canvas[:]=(196,205,206)
done=[]
RECOLOR={'W01':0.75}  # id -> strength
for idx,p in enumerate(man['provinces'],1):
    cx0,cy0,cx1,cy1=[v*S for v in p['crop']]
    yy,xx=np.where(big==idx); x0,y0,x1,y1=int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1
    assert x0>=cx0 and y0>=cy0 and x1<=cx1 and y1<=cy1
    m=big[y0:y1,x0:x1]==idx
    reuse=False
    src=f"tools/map-provinces/work/prov_out/{p['id']}.png"
    if os.path.exists(src):
        g=np.array(Image.open(src).convert('RGB').resize((cx1-cx0,cy1-cy0),Image.LANCZOS)).astype(np.float32)
        Hc,Wc=g.shape[:2]
        cm=big[cy0:cy1,cx0:cx1]==idx
        fr=np.concatenate([g[:6].reshape(-1,3),g[-6:].reshape(-1,3),g[:,:6].reshape(-1,3),g[:,-6:].reshape(-1,3)])
        cents=[np.median(fr,0)]
        def bgmask(a):
            d=np.min([np.sqrt(((a-c)**2).sum(2)) for c in cents],0)
            mag=(a[...,0]>110)&(a[...,2]>110)&(np.minimum(a[...,0],a[...,2])-a[...,1]>35)  # magenta key incl. soft/textured fringe
            return (d<30)|mag
        def fgmask(a):
            f=~bgmask(a); f=ndi.binary_opening(f,iterations=3)
            l,n=ndi.label(f)
            if n:
                ss=ndi.sum(np.ones_like(l),l,range(n+1)); f=ndi.binary_fill_holes(l==np.argmax(ss[1:])+1)
            return f
        def iou(f): return (f&cm).sum()/max(1,(f|cm).sum())
        fg=fgmask(g); i0=iou(fg); p['iou_raw']=round(float(i0),3)
        ya,xa=np.where(fg); yb,xb=np.where(cm)
        if len(xa)>100:
            ax0,ax1,ay0,ay1=np.percentile(xa,1),np.percentile(xa,99),np.percentile(ya,1),np.percentile(ya,99)
            bx0,bx1,by0,by1=np.percentile(xb,1),np.percentile(xb,99),np.percentile(yb,1),np.percentile(yb,99)
            sx=(ax1-ax0)/max(1,bx1-bx0); sy=(ay1-ay0)/max(1,by1-by0)
            if 0.7<sx<1.4 and 0.7<sy<1.4:
                img=Image.fromarray(g.astype(np.uint8))
                g2=np.array(img.transform((Wc,Hc),Image.AFFINE,(sx,0,ax0-sx*bx0,0,sy,ay0-sy*by0),resample=Image.BICUBIC,fillcolor=tuple(int(v) for v in cents[0]))).astype(np.float32)
                i1=iou(fgmask(g2))
                if i0>=0.6 and i1>i0+0.01: g=g2; p['warp']=[round(sx,3),round(sy,3)]; p['iou']=round(float(i1),3)
        p.setdefault('iou',p['iou_raw'])
        edge_band=ndi.distance_transform_edt(cm)<60
        bad=ndi.binary_dilation(bgmask(g)&cm&edge_band,iterations=3)&cm
        good=cm&~bad
        sig=18
        num=np.stack([ndi.gaussian_filter(g[...,c]*good,sig) for c in range(3)],-1)
        den=ndi.gaussian_filter(good.astype(np.float32),sig)[...,None]+1e-4
        soft=num/den
        g[bad]=soft[bad]
        p['fixed_px']=int(bad.sum())
        if p['id'] in RECOLOR:  # AI drifted off the ref-04 hue: shift light (paper/wash) pixels toward the canon colour, keep ink
            lum=g.mean(2); br=g[cm&(lum>np.percentile(lum[cm],60))]
            delta=np.array(p['color'],np.float32)-np.median(br,0)
            w=np.clip((lum-90)/140,0,1)[...,None]
            g=g+w*delta*RECOLOR[p['id']]; p['recolor']=[round(float(v),1) for v in delta]
        tile=np.clip(g[y0-cy0:y1-cy0,x0-cx0:x1-cx0],0,255).astype(np.uint8); done.append(p['id'])
    elif os.path.exists(f"docs/assets/maps/provinces/{p['id']}.png"):
        # no fresh AI output (work/ is scratch): keep the committed tile as is (borders already drawn)
        t=np.array(Image.open(f"docs/assets/maps/provinces/{p['id']}.png").convert('RGBA'))
        assert t.shape[:2]==m.shape, p['id']
        tile=t[...,:3].copy(); reuse=True; done.append(p['id'])
    else:
        assert ref_up is not None, 'work/ref04.png needed for untiled province '+p['id']
        tile=ref_up[y0:y1,x0:x1].copy()
    bi=b_int[y0:y1,x0:x1]; bc=b_coast[y0:y1,x0:x1]
    if reuse: bi=bc=np.zeros_like(m)
    tile[bi]=(tile[bi]*0.35+np.array([120,80,60])*0.65).astype(np.uint8)
    tile[bc]=(tile[bc]*0.2+np.array([60,50,45])*0.8).astype(np.uint8)
    alpha=(m*255).astype(np.uint8)
    if os.path.exists(src):
        Image.fromarray(np.dstack([tile,alpha])).save(f"docs/assets/maps/provinces/{p['id']}.png",optimize=True)
        p['tile']=f"{p['id']}.png"
    p['offset_px']=[x0,y0]; p['size_px']=[x1-x0,y1-y0]
    c=canvas[y0:y1,x0:x1]; c[m]=tile[m]
man['canvas_px']=[W*S,H*S]; man['done']=done
json.dump(man,open('docs/assets/maps/provinces/provinces.json','w'),ensure_ascii=False,indent=1)
Image.fromarray(canvas).save('tools/map-provinces/work/assembled_full.png')
Image.fromarray(canvas).resize((W*S//3,H*S//3),Image.LANCZOS).save('/tmp/assembled.jpg',quality=85)
# zoom check region around W03/W02/W05 junction
Image.fromarray(canvas[1500:2300,1000:2200]).save('/tmp/zoom.jpg',quality=85)
Image.fromarray(canvas).resize((2057,1039),Image.LANCZOS).save('docs/assets/maps/provinces/preview_stitched.jpg',quality=88)
Image.fromarray(big.astype(np.uint8),mode='L').save('docs/assets/maps/provinces/province_ids.png',optimize=True)
print(done)
