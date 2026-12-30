import gzip,json
d=json.load(gzip.open('../../../guild008/Shell008.json.gz'))
def hit(X,Z):
 out=[]
 for k,(p,_,_,fs,uv) in d.items():
  for a,b,c in fs:
   x,y,z=p[a];A,B,C=p[b];D,E,F=p[c]
   det=(A-x)*(F-z)-(D-x)*(C-z)
   if abs(det)<.00001:continue
   u=((X-x)*(F-z)-(D-x)*(Z-z))/det;v=((A-x)*(Z-z)-(X-x)*(C-z))/det
   if min(u,v,1-u-v)>-.00001:out.append((round(y+u*(B-y)+v*(E-y),2),k))
 return max(out,default=None)
for X in [-369,-355,-114.3,114.3,369]:
 print(X,[(z,hit(X,z)) for z in [36,165,190,204,218,286,520,646,791,927,970,996]])
