"""Pure exact Stage2A East road Bezier alignment, pilot-local metres. No UE mutation."""
import math
U=(31/math.hypot(31,13.5),-13.5/math.hypot(31,13.5));V=(5/math.hypot(5,6.6),-6.6/math.hypot(5,6.6))
def on_line(x):return (x,11.8-(x-36)*13.5/31)
def offset(P,dir,d):return (P[0]+dir[0]*d,P[1]+dir[1]*d)
P0=(33.,12.4);P1=on_line(47.);P2=on_line(63.);P3=(72.,-8.3);L=math.dist(P1,P2)
CONTROLS=((P0,(39.5,12.4),offset(P1,U,-4.5),P1),(P1,offset(P1,U,L/3),offset(P2,U,-L/3),P2),(P2,offset(P2,U,5.5),offset(P3,V,-3.),P3))
def evaluate(ctrl,t):
 a,b,c,d=ctrl;u=1-t
 p=tuple(u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k] for k in (0,1));v=tuple(3*(u*u*(b[k]-a[k])+2*u*t*(c[k]-b[k])+t*t*(d[k]-c[k]))for k in(0,1));acc=tuple(6*(u*(c[k]-2*b[k]+a[k])+t*(d[k]-2*c[k]+b[k]))for k in(0,1));cross=abs(v[0]*acc[1]-v[1]*acc[0]);radius=math.hypot(*v)**3/cross if cross>1e-8 else 1e9
 return p,v,radius

def stations(step=.65):
 """Dense original Bezier subintervals; independent arrive/leave derivative lengths exactly preserve XY curve."""
 out=[]
 for ctrl in CONTROLS:
  n=math.ceil(sum(math.dist(a,b)for a,b in zip(ctrl,ctrl[1:]))/step)
  for i in range(n+1):
   p,v,_=evaluate(ctrl,i/n);t=tuple(x/n for x in v)
   if out and i==0:assert math.dist(out[-1]['p'],p)<1e-8;out[-1]['leave']=t
   else:out.append(dict(p=p,arrive=t,leave=t))
 return out

def dense(step=.10):
 out=[]
 for ctrl in CONTROLS:
  n=math.ceil(sum(math.dist(a,b)for a,b in zip(ctrl,ctrl[1:]))/step)
  for i in range(n+(not out)):
   t=i/n if not out else (i+1)/n
   if t<=1:out.append(evaluate(ctrl,t)[0])
 # Simpler exact all pieces including final, no duplicate joins.
 return [evaluate(ctrl,i/n)[0]for k,ctrl in enumerate(CONTROLS) for n in [math.ceil(sum(math.dist(a,b)for a,b in zip(ctrl,ctrl[1:]))/step)]for i in range(0 if k==0 else 1,n+1)]
def circum(a,b,c):
 ab=(b[0]-a[0],b[1]-a[1]);ac=(c[0]-a[0],c[1]-a[1]);x=abs(ab[0]*ac[1]-ab[1]*ac[0]);return math.dist(a,b)*math.dist(b,c)*math.dist(a,c)/(2*x)if x>1e-9 else 1e9

def check():
 radii=[min(evaluate(c,i/1000)[2]for i in range(1001))for c in CONTROLS];assert min(radii)>14.;p=dense(.05);ds=[0.]
 for a,b in zip(p,p[1:]):ds.append(ds[-1]+math.dist(a,b))
 import bisect
 def at(s):i=min(len(p)-2,max(0,bisect.bisect_right(ds,s)-1));t=(s-ds[i])/(ds[i+1]-ds[i]);return tuple((1-t)*a+t*b for a,b in zip(p[i],p[i+1]))
 mins=[]
 for step in (.4,.6,.75,1.):
  q=[at(min(i*step,ds[-1]))for i in range(math.ceil(ds[-1]/step)+1)];mins.append(min(circum(a,b,c)for a,b,c in zip(q,q[1:],q[2:])))
 assert min(mins)>14.;return dict(min_analytic_radius_m=min(radii),piece_radii_m=radii,resampled_min_radius_m=min(mins),length_m=ds[-1],control_points=CONTROLS)
if __name__=='__main__':print(check())
