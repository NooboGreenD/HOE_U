from pathlib import Path
import numpy as np, json, gzip, csv
root=Path(__file__).resolve().parent
def read(n):return json.loads((root/(n+'.json')).read_text('utf8'))
d=read('audit')
rows=d['buildings']
raw=read('manifest')
assert len(rows)==136
assert len(raw['instances'])==18
triangles=0
min_area=1e6
centers={}
bad=0
for name,item in raw['meshes'].items():
    tr=[]
    for slot,(p,n,s,t,u)in json.loads(gzip.decompress((root/item['file']).read_bytes())).items():
        p,n,s,t,u=map(np.asarray,(p,n,s,t,u))
        assert np.isfinite(p).all()
        assert np.max(t)<len(p)
        assert np.min(t)>=0
        T=p[t];U=u.astype('float16').astype('float32')[t]
        tr.append(T)
        triangles+=len(t)
        A=T[:,2]-T[:,0];B=T[:,1]-T[:,0]
        area=np.einsum('ij,ij->i',np.cross(A,B),n[t[:,0]])
        assert np.min(area)>0
        min_area=min(min_area,np.min(area)/2)
        D=U[:,1]-U[:,0];E=U[:,2]-U[:,0]
        det=D[:,0]*E[:,1]-D[:,1]*E[:,0]
        assert np.min(abs(det))>0
    if item['collision']=='complex':centers[name[5:8]]=np.concatenate(tr)
def cast(tr,pt,other):
    e=tr[:,1]-tr[:,0];f=tr[:,2]-tr[:,0]
    h=np.cross(other-pt,f);a=(h*e).sum(1)
    ok=np.abs(a)>1e-8
    inv=np.where(ok,1/np.where(ok,a,1),0)
    s=pt-tr[:,0];u=inv*(s*h).sum(1)
    q=np.cross(s,e);v=inv*(q*(other-pt)).sum(1)
    t=inv*(f*q).sum(1)
    return ((t>0)&(t<1)&(u>=0)&(v>=0)&(u+v<=1)).sum()
for r in rows:
    a,b=map(np.asarray,(r['entry_cm'],r['yard_cm']))
    for x,y,z in (a,b):assert abs(z-(-5200-(y-29600)*.1+9.5))<.001
    v=b-a;v=v/np.linalg.norm(v[:2])
    for u in (-42,0,42):
        for h in (1,90,180):
            off=np.array([-u*v[1],u*v[0],h+.1*u*v[0]*-1])
            count=cast(centers[r['block']],a-40*v+off,b+40*v+off)
            assert count==0,(r['id'],u,h,count)
print('SUCCESS',triangles,'triangles, min cm2',min_area,'support',sum(len(q)for q in centers.values()),'samples',len(rows)*9)

