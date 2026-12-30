from b01_edge import *
arr=read('live/trim1')
for x,y,z,_ in read('live/probe1-audit')['inside']:
    outside=[p for p in roots('before') if math.dist(p[:2],(x,y))<300]
    def score(i,j):
        pt=x+i,y+j,z
        if not any(max(gap(pt,b))<0 for b in original):return -1
        return min(math.dist(p[:2],pt[:2]) for p in outside)
    val,i,j=max((score(i,j),i,j) for i in range(-39,40,3) for j in range(-39,40,3) if i*i+j*j<=39**2)
    print(val,i,j,score(0,0))
    arr.append(['',x+i,y+j,z,original[0][4],.045,.045])
dump(arr)

