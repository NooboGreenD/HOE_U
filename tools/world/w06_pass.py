"""Local rebuild of the two Polukruzhye approaches and their turnback. Metres east and north."""
from pathlib import Path
import numpy as np,json,math
from scipy.interpolate import CubicSpline,CubicHermiteSpline
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
D=Path(__file__).resolve().parents[2]/'HOE/Saved/Violet'
read=lambda p:json.loads((D/p).read_text())
terrain=np.fromfile(D/'pass.f32','f').reshape(565,673)/100
def ground(p):
    p=np.asarray(p)
    return map_coordinates(terrain,[462-p[...,1]/5,350+p[...,0]/5],order=1,mode='nearest')
def xyz(p):
    return np.array(p)*[100,-100,100]+[-496877,995104,0]
def local(p):
    return (np.array(p)-[-496877,995104,0])/[100,-100,100]
def lengths(p):return np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
def unit(p):return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),.00001)
def left(d):return np.stack([-d[...,1],d[...,0]],axis=-1)
def dense(q,r=5):
    return CubicHermiteSpline(np.arange(len(q)),q,np.gradient(q,axis=0))(np.linspace(0,len(q)-1,r*(len(q)-1)+1))
def ease(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
rr=read('../ET40/west20.json')
hub=read('../WestSurface/platform_heights.json')['Station_harbour']
yaw=hub['angle'];a=math.radians(yaw)
h=np.array([-math.cos(a),math.sin(a)])
v=left(h)
# Dock line lies 11.85m behind the platform pivot.
station=np.array([-116.,626.,-12.4])
dock=station[:2]+h*20+v*11.85
center=dock+v*12.1
A=254;B=47
r1=local(rr[13]['points']);r2=local(rr[15]['points'])
joint=(r1[A,:2]+r2[B,:2])/2
startdir=unit((r1[A,:2]-r1[A-1,:2])+(r2[B,:2]-r2[B+1,:2]))
def upstream():
    X=np.array([joint,[-1546,1939],[-1462,1847],[-1354,1704],[-1172,1557],[-972,1381],[-889,1132],[-805,957],[-672,832],center-385*h,center-279*h,center-225*h])
    l=lengths(X)
    fn=CubicSpline(l,X,bc_type=((1,startdir),(1,h)))
    t=np.linspace(0,l[-1],1+round(l[-1]/19.9))
    return fn(t),unit(fn(t,1))
def route():
    q,r=upstream()
    out=[]
    for side,first in [(1,r1[A]),(-1,r2[B])]:
        p=q+left(r)*side*12.1
        ld=lengths(p);p+=(first[:2]-p[0])*(1-ease(ld/220))[:,None]
        # Smooth vertical joins, no change to the original end knots.
        z=CubicSpline([0,300,780,ld[-1]-260,ld[-1]],[first[2],first[2]+3.51,-13.55,station[2],station[2]],bc_type=((1,.0119),(1,0)))(ld)
        out.append(np.c_[p,z])
    # Paired spiralling approaches to the large harbour loop. Tangent at the splice.
    R=207.;S=250.;u=math.acos((S+12.1)/(S+R));X0=555
    C=X0+(S+R)*math.sin(u)
    theta=np.linspace(0,u,1+round(S*u/19.9))
    opening=np.c_[X0+S*np.sin(theta),12.1+S*(1-np.cos(theta))]
    theta=np.linspace(math.pi/2+u,-math.pi/2-u,1+round(R*(math.pi+2*u)/19.9))
    circle=np.c_[C+R*np.cos(theta),R*np.sin(theta)]
    l=np.linspace(-225,X0,40)
    turn=np.vstack([np.c_[l,l*0+12.1],opening[1:],circle[1:-1],opening[::-1]*[1,-1],np.c_[l[-2::-1],l[-2::-1]*0-12.1]])
    s=lengths(turn)
    z=station[2]+np.minimum(8.7,np.maximum(0,np.minimum(s,s[-1]-s)-438)*.0113)
    from scipy.ndimage import gaussian_filter1d
    z=gaussian_filter1d(z,2.4)
    turn=np.vstack([turn[:8],gaussian_filter1d(turn,1.5,axis=0)[8:-8],turn[-8:]])
    turn=np.c_[center+turn[:,:1]*h+turn[:,1:]*v,z]
    # The berth and switch identifiers remain untouched.
    return [np.vstack([r1[:A],out[0][:-1],turn[:-24]]),turn[-25:],np.vstack([out[1][::-1],r2[B+1:]])]
def report():
    a,b,c=route()
    assert np.linalg.norm(a[-1]-b[0])<.001 and np.linalg.norm(b[-1]-c[0])<.001
    line=np.vstack([a[A-1:-1],b[:-1],c[:len(c)-len(r2)+B+2]])
    p=dense(line,10);d=unit(np.gradient(p[:,:2],axis=0))
    ds=np.linalg.norm(np.gradient(p[:,:2],axis=0),axis=1)
    rad=ds/np.maximum(1e-10,np.linalg.norm(np.gradient(d,axis=0),axis=1))
    grade=abs(np.gradient(p[:,2])/ds)
    deck=np.max([ground(p[:,:2]+left(d)*w) for w in (-10,0,10)],axis=0)
    gap=p[:,2]-deck
    for name,val in [('radius',rad),('negative_grade',-grade*100),('gap',gap)]:
        j=np.argmin(val);print(name,round(val[j],3),'at',np.round(p[j],2))
    print('ranges',np.round(np.percentile(gap,[0,5,50,95,100]),1),'deficits',[(j,*map(int,p[j,:2]),round(float(gap[j]),1))for j in range(0,len(p),24) if gap[j]<-.4][:23])
    print('inner radius',min(np.linalg.norm(p[:,:2],axis=1)),'berth',b[0],b[-1],np.min(np.linalg.norm(dense(b)[:,:2]-dock,axis=1)))
    print('shape',len(a),len(b),len(c))
    return p,gap,rad,grade
def wallpoint(deg):
    a=math.radians(deg)
    r=414+6*math.sin(7*a)+5*math.sin(11*a+.34)
    if abs(deg-90)<9:r=414
    return np.array([r*math.cos(a),r*math.sin(a)])
def prepare():
    p,gap,rad,grade=report()
    assert min(rad)>158 and max(grade)<.0121 and min(gap)>-.2
    new=route()
    assert np.allclose(new[0][0],r1[0]) and np.allclose(new[-1][-1],r2[-1])
    plan=dict(lines={i:xyz(q).tolist() for i,q in enumerate(new,13)},station=xyz(station).tolist(),old=hub['pos'],cut=[A,B])
    clean=[]
    def addclear(x,y,r):
        clean.append([x*100-496877,995104-y*100,r*100])
    a=lengths(p)
    for t in np.arange(60,a[-1],63):
        x,y=p[np.argmin(abs(a-t)),:2]
        if all(math.hypot(x-u,y-v)>34 for u,v in [(float((u+496877)/100),float((995104-v)/100)) for u,v,r in clean]):addclear(x,y,45)
    for angle in range(5,180,9):addclear(*wallpoint(angle),59)
    for x,y,r in [(-116,601,71),(-48,589,61),(-108,535,51),(-52,482,67),(5,424,41),(25,333,48)]:addclear(x,y,r)
    plan['clear']=clean
    print('W06_CLEARS',len(clean))
    (D/'alignment.json').write_text(json.dumps(plan))
if __name__=='__main__':prepare()
