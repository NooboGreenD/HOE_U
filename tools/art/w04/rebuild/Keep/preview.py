import math,json,gzip,zlib,struct
from pathlib import Path
p=Path('tools/art/w04/rebuild/Keep')
w,h=1152,365
pixels=bytearray(bytes([174,188,203])*w*h);depth=[-1e9]*w*h
palette={'Paver':[149,135,118],'Cut':[189,169,143],'Slate':[62,68,71],'Beam':[69,50,37],'Lime':[210,190,154],'Oak':[94,64,52],'Pewter':[102,98,86],'Copper':[121,80,54],'Glaze':[46,67,65],'Wine':[128,42,38],'gold':[220,179,73]}
def project(v):
 x,y,z=[a/100 for a in v]
 return (x-172)*3.29+y*.42+w/2,300-z*3.4+y*.86-x*.09,y+z*.267-x*.13
for f in p.glob('*.json.gz'):
 d=json.loads(gzip.decompress(f.read_bytes()))
 for k,(P,N,S,T,U) in d.items():
  A=[project(q)for q in P]
  for i,j,l in T:
   a,b,c=A[i];d,e,f=A[j];g,q,r=A[l]
   det=(d-a)*(q-b)-(g-a)*(e-b)
   if abs(det)<.01:continue
   n=N[i]
   col=bytes(max(0,min(255,round(v*(.68+.54*max(0,n[0]*-.65+n[1]*.45+n[2]*.74))*S[i]*1.18)))for v in palette[k])
   for y in range(max(0,math.ceil(min(b,e,q))),min(h,int(max(b,e,q))+1)):
    for x in range(max(0,math.ceil(min(a,d,g))),min(w,int(max(a,d,g))+1)):
     u=((x-a)*(q-b)-(y-b)*(g-a))/det;t=((y-b)*(d-a)-(x-a)*(e-b))/det
     if u<0 or t<0 or u+t>1:continue
     z=c+u*(f-c)+t*(r-c);ix=y*w+x
     if depth[ix]<z:depth[ix]=z;pixels[3*ix:3*ix+3]=col
def pack(x):return struct.pack('>I',x)
def chunk(key,b):return pack(len(b))+key+b+pack(zlib.crc32(key+b))
raw=b''.join(b'\x00'+pixels[y*w*3:(y+1)*w*3]for y in range(h))
(p/'preview.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',pack(w)+pack(h)+bytes([8,2,0,0,0]))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))

