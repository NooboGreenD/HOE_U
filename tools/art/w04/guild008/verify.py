import numpy as np,gzip,json,sys
from pathlib import Path
d=Path(__file__).parent
result={}
for key in ('Reception','Council','Archive','Title','Shell008'):
 data=json.load(gzip.open(d/(key+'.json.gz')))
 out=result[key]={}
 for k,(p,n,s,t,u) in data.items():
  p,n,t,u=map(np.array,(p,n,t,u))
  a,b,c=p[t].transpose(1,0,2)
  f=np.cross(c-a,b-a);l=np.linalg.norm(f,axis=1)
  dot=(f[:,None,:]*n[t]).sum(axis=2)/np.maximum(l[:,None],1e-14)
  def area(uv):
   a,b,c=uv[t].transpose(1,0,2)
   return abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])
  r=area(u)
  out[k]=dict(count=len(t),zeroGeo=int(sum(l<1e-9)),badN=int(sum(abs(np.linalg.norm(n,axis=1)-1)>1e-4)),badDot=int(sum(dot.min(axis=1)<=.001)),zeroUV=int(sum(r<1e-12)),small=int(sum(r<1e-8)),halfZero=int(sum(area(u.astype('f2').astype(float))<1e-12)),minArea=float(r.min()/2))
 for k in out[next(iter(out))]:print(key,k,(min if k=='minArea'else sum)(v[k]for v in out.values()))
(d.parents[3]/'HOE/Saved/Zasevye/C1Review/H07/uv.json').write_text(json.dumps(result,indent=2))

