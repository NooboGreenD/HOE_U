import json,math
from pathlib import Path
d=Path('HOE/Saved/Vegetation/W04/B01')
read=lambda k:json.loads((d/(k+'.json')).read_bytes())
original=read('delta')
def roots(stage,k='outside'):return set(tuple(r[:3]) for r in read('live/'+stage+'-audit')[k])
def gap(p,b):
 _,a,c,h,t,w,r=b;x=(p[0]-a)/100;y=(p[1]-c)/100;t=math.radians(t)
 return abs(x*math.cos(t)+y*math.sin(t))-w,abs(y*math.cos(t)-x*math.sin(t))-r
def near(p):return min(max(gap(p,b)) for b in original)
lost=roots('before')-roots('initial')
print(len(lost),sorted(round(near(p),3) for p in lost))
print(sorted(round(near(p),3) for p in roots('initial'))[:20])
def carve(box,p,r):
    tag,x,y,z,t,w,h=box
    a=math.radians(t);c,s=math.cos(a),math.sin(a)
    u=((p[0]-x)*c+(p[1]-y)*s)/100
    v=((p[1]-y)*c-(p[0]-x)*s)/100
    if abs(u)>=w+r or abs(v)>=h+r:return [box]
    out=[]
    for l,b,m,n in [(-w,-h,u-r,h),(u+r,-h,w,h),(max(-w,u-r),-h,min(w,u+r),v-r),(max(-w,u-r),v+r,min(w,u+r),h)]:
        if m-l<.035 or n-b<.035:continue
        i,j=(l+m)*50,(b+n)*50
        out.append([tag,x+i*c-j*s,y+j*c+i*s,z,t,(m-l)/2,(n-b)/2])
    return out
def dump(arr):
    for i,b in enumerate(arr):b[0]=f'B01/{i:03}'
    raw=json.dumps(arr,indent=2).encode()
    import hashlib
    print(len(arr),hashlib.sha256(raw).hexdigest())
    (d/'live/refined.json').write_bytes(raw)
if __name__=='__main__':
    arr=original
    for p in sorted(lost):arr=[b for box in arr for b in carve(box,p,1.08)]
    dump(arr)

