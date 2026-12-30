"""Repair tiny or singular UV charts while retaining triangle order and positions."""
import math,struct
def repair(data,detail):
 def half(x):return struct.unpack('e',struct.pack('e',x))[0]
 def sub(a,b):return tuple(x-y for x,y in zip(a,b))
 def dot(a,b):return sum(x*y for x,y in zip(a,b))
 def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2]for i in range(3))
 def det(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
 for k,(p,n,s,t,u) in data.items():
  if detail and k in ('Flax','Wool'):s[:]=[round(v*(.72 if k=='Flax' else .79),4)for v in s]
  low=[tuple(map(half,q))for q in u]
  for j,ids in enumerate(t):
   a,b,c=ids
   e=sub(p[b],p[a]);f=sub(p[c],p[a]);g=cross(f,e);l=math.hypot(*g)
   normal=tuple(x/l for x in g)
   ns=[normal if dot(n[i],normal)<.08 else n[i]for i in ids]
   du=det(u[a],u[b],u[c]);dl=det(low[a],low[b],low[c])
   if abs(du)>2e-8 and dl*du>.1*du*du and all(q==n[i]for q,i in zip(ns,ids)):continue
   # Orthonormal frame centred on a corner. Expand only sub-texel islands.
   x=tuple(h/math.hypot(*e)for h in e);y=cross(x,normal)
   sc=max(1/145,math.sqrt(2e-7/l))
   start=len(p)
   for i,q,v in zip(ids,ns,[(0.,0.),(math.hypot(*e)*sc,0.),(dot(f,x)*sc,dot(f,y)*sc)]):
    p.append(p[i]);n.append(q);s.append(s[i]);u.append(v)
   t[j]=(start,start+1,start+2)
 return data
