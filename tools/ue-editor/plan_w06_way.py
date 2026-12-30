"""Pedestrian approach to the West harbour. World cm, local metres."""
from plan_w06_fen import *
import sys
def read(n):return json.loads((src/(n+'.json')).read_text())
def write(n,d):(src/(n+'.json')).write_text(json.dumps(d,separators=(',',':')))
ang=radians(14.093704224);c,s=cos(ang),sin(ang)
def local(x,y):
    a=(x+490500)/100;b=(y-933980)/100
    return c*a+s*b,-s*a+c*b
def world(x,y):return -490500+100*(x*c-y*s),933980+100*(x*s+y*c)
def base(x,y):return ground(*world(x,y))*.01
def split(poly,k,bound,f):
    left=[];right=[]
    for a,b in zip(poly[-1:]+poly[:-1],poly):
        x=(a[k]-bound)*f;y=(b[k]-bound)*f
        if (x<0)!=(y<0):
            mid=a+(b-a)*x/(x-y)
            left.append(mid);right.append(mid)
        (left if y>=0 else right).append(b)
    return left,right
def cut():
    table=[]
    for row in read('talus'):
        if row['name'] not in ['W06_Talus_1920_640','W06_Talus_1920_320']:continue
        origin=row['center'];n=row['vertices']
        p=root/(row['name']+'.mesh')
        v=np.fromfile(p,'<f4',n*11).reshape(-1,11).astype(float)
        t=np.fromfile(p,'<i4',offset=n*44).reshape(-1,3)
        assert len(t)==row['triangles']
        x,y=local(v[:,0]+origin[0],v[:,1]+origin[1])
        vs=np.column_stack([x,y,v]);vout=list(vs);tout=[]
        drop=0
        for tri in t:
            poly=[vs[i] for i in tri]
            j0=min(p[1]for p in poly);j1=max(p[1]for p in poly)
            lo,hi=(-90.,-52.)if j0<0 else (54.,151.)
            if j0>hi or j1<lo or min(p[0]for p in poly)>-6.64 or max(p[0]for p in poly)<-19.36:
                tout.append(tri);continue
            drop+=1
            for k,b,f in ((0,-19.36,1),(0,-6.64,-1),(1,lo,1),(1,hi,-1)):
                poly,keep=split(poly,k,b,f)
                if len(keep)>2:
                    i=len(vout);vout.extend(keep)
                    for j in range(1,len(keep)-1):
                        a,d,e=keep[0],keep[j],keep[j+1]
                        if abs((d[0]-a[0])*(e[1]-a[1])-(d[1]-a[1])*(e[0]-a[0]))>1e-5:tout.append([i,i+j,i+j+1])
                if len(poly)<3:break
        assert drop>50
        out=dict(row);out.update(name=row['name'].replace('Talus','Underpass'),vertices=len(vout),triangles=len(tout))
        with (src/(out['name']+'.mesh')).open('wb')as f:
            np.asarray(vout,'<f4')[:,2:].tofile(f);np.asarray(tout,'<i4').tofile(f)
        print(out['name'],drop,len(tout))
        table.append(out)
    write('way_notch',table)
def easing(t):return t*t*(3-2*t)
def smooth(pts,step):
    c=[pts[0]]
    for a,b,d in zip(pts,pts[1:],pts[2:]):
        for t in (0,.125,.25,.375,.5,.625,.75,.875,1):
            c.append(tuple(y+.397*((x-y)*(1-t)**2+(z-y)*t*t) for x,y,z in zip(a,b,d)))
    ln=g.LineString(c+[pts[-1]])
    n=ceil(ln.length/step)
    return [ln.interpolate(j/n,normalized=True).coords[0] for j in range(n+1)]
def approach():
    p=routes['roads'][34][:16]
    north=smooth([local(*r) for r in p]+[(-236,-122),(-216,-113),(-190,-114),(-157,-117),(-129,-114),(-88,-115),(-56,-113),(-35,-110),(-21,-103),(-13,-90),(-13,-71),(-13,-52)],1.54)
    entry=read('clear_entry')['road']
    south=smooth([(-13,54),(-13,129),(-11.56,151),(-10.7,167),(-11.38,185),local(*entry[109][:2])],1.03)
    tunnel=[(-13,float(y))for y in range(-51,54)]
    pts=north+tunnel+south
    heights=[]
    for i,(x,y)in enumerate(pts):
        a,b=pts[max(i-1,0)];d,e=pts[min(i+1,len(pts)-1)]
        phi=atan2(e-b,d-a)
        if y<=-52:
            z=max(base(x-u*sin(phi),y+u*cos(phi)) for u in (-3.82,0,3.82))+.135
            if y>-121:z=max(z,-34.75-(-y-52)*.026)
            if y>-95:z=-34.75-(-y-52)*.026
        elif y<=54:z=-34.75-.55*(y+52)/106
        else:z=float(np.interp(y,[54,124,151,186,194,202,210],[-35.30,-36.92,-37.53,-37.91,-38.12,-38.57,-38.96]))
        heights.append(z)
    chain=np.r_[0,np.cumsum([dist(a,b) for a,b in zip(pts,pts[1:])])]
    bed=np.max(np.array(heights)[:,None]-.167*abs(chain[:,None]-chain[None,:]),axis=0)
    bed=np.convolve(np.pad(bed,3,'edge'),np.ones(7)/7,'valid')
    path=[[*p,round(z,4)] for p,z in zip(pts,bed)]
    print('entry',len(pts),round(chain[-1],1),'max embankment north',round(max(bed[:len(north)]-heights[:len(north)]),3),'ends',path[0],path[-1])
    write('way_axis',path)
    data=read('way_bore')
    sides=[]
    for start,end in [(-90,-52),(54,151)]:
        for i in (-19.36,-6.64):
            heights=[]
            for j in range(start,end+1):
                top=data[round(i)+39][j+103][0]/100
                if -64<j<60:top=float(np.interp(j,[-64,-52,54,60],[-30.08,-22.19,-21.24,-24.12]))
                heights.append([i,j,top])
            sides.append(heights)
    write('way_sides',sides)
if __name__=='__main__':cut();approach()
