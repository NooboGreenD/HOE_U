def cut(l,r,y,Y,z,Z,k,e):
 # octagonal faces with recessed arrises and uncut section seams
 start=len(vs);off=(random.random(),random.random());shift=random.uniform(0,.004) if k!='Crown' else 0
 for py,j in [(y+shift,e),(y+e,0),(Y-e,0),(Y-shift,e)]:
  a1=l+(j if l>-3.0499 else 0);a2=r-(j if r<3.0499 else 0)
  c=e*.83
  vs.extend((u,py,v) for u,v in [(a1+c,z+j),(a2-c,z+j),(a2,z+j+c),(a2,Z-j-c),(a2-c,Z-j),(a1+c,Z-j),(a1,Z-j-c),(a1,z+j+c)])
 for n in range(3):
  for i in range(8):
   h=start+8*n+i;t=start+8*n+(i+1)%8
   fs.append([h,t,t+8,h+8])
 for n in (0,24):fs.append(list(range(start+n,start+n+8)))
 ms.extend([k]*26);shifts.extend([off]*26)
def chisels(a,d,y,Y,z,Z,count,k,seed):
 rg=random.Random(seed);L=(d-a)/count
 div=[a]+[a+(i+rg.uniform(-.19,.19))*L for i in range(1,count)]+[d]
 for l,r in zip(div,div[1:]):cut(l,r,y,Y,z,Z,k,rg.uniform(.009,.015))
