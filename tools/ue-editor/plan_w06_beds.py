"""Cross sections of W06 paths and abutments using measurements from the live world."""
from plan_w06_downs import *
spans={'Castle':(2,26,-4040),'Q19':(361,408,-4090),'Mire':(289,332,-3292),'Cross25_37_0':(19,65,-2862),
'Cross25_40_0':(9,60,-2270),'Cross25_40_1':(28,55,-1085),'Cross25_40_2':(12,57,-2380),
'Cross26_39_0':(9,69,-4135),'Cross27_40_0':(27,56,-1674),'Cross28_40_0':(26,57,-2815),'Cross30_38_0':(26,57,-2628)}
d=read('way_network');measure=read('way_measured')
for k,row in d.items():
    path=np.array(row.pop('xy'));n=len(path)
    h=np.array([[p[0]for p in r]for r in measure[k]])
    assert len(h)==n
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    a=np.maximum(h[:,0],h[:,1:].max(1)-13)
    floor=a+10
    last=row['end']
    if k=='Winch':spans[k]=(183,n-1,-4040)
    if k in spans:
        left,right,mid=spans[k]
        if k=='Winch':
            floor[left:]=np.maximum(floor[left:],np.interp(s[left:],s[[183,201,222,n-1]],[-3070,-3670,-4120,-4390]))
        else:
            t=np.linspace(0,1,right-left+1)
            floor[left:right+1]=np.maximum(floor[left:right+1],mid+41*np.sin(t*pi))
        row['span']=[left,right]
    if last is not None:floor[-1]=last+2
    # Short bleed from the road into soil, with a skirt below the terrain.
    grade=.174 if k not in ('Wax','Q17','Winch','Z11','Q14')else .205
    def limit(v):
        for i in range(1,len(v)):v[i]=max(v[i],v[i-1]-grade*(s[i]-s[i-1]))
        for i in reversed(range(len(v)-1)):v[i]=max(v[i],v[i+1]-grade*(s[i+1]-s[i]))
        return v
    v=limit(floor.copy())
    v=limit(np.maximum(floor-4.,np.convolve(np.pad(v,2,'edge'),np.array([.08,.24,.36,.24,.08]),'valid')))
    if last is not None:
        v=np.minimum(v,last+4+grade*(s[-1]-s))
    if k=='Slip':
        v[-2:]=[26.8,28.5]
        v=limit(v)
    # A continuous walking strip runs through all road junctions.
    row['path']=np.column_stack([path,v,h[:,0],h[:,1],h[:,2]]).round(2).tolist()
    print(k,n,round(s[-1]/100),round(max(abs(np.diff(v)/np.diff(s))),3),int(max(v-h[:,0])),int(min(v-h[:,0])),int(v[0]-h[0,0]),int(v[-1]-h[-1,0]))
write('way_beds',d)
print('metres',int(sum(sum(dist(a[:3],b[:3])for a,b in zip(w['path'],w['path'][1:]))for w in d.values())/100))

