
"""Millimetre-scale cross-checks against UE's saved West height field. W06 only."""
from plan_w06_wild import *
def reach(n,knots):
    X,Y,H=routes['rivers'][n][-1]
    result=[]
    # Interpolate centreline with cubic Hermite legs. Render at ~1.5 m intervals.
    p=np.array(knots,dtype=float)
    for i,(a,b) in enumerate(zip(p,p[1:])):
        da=(b-p[i-1])/2 if i else b-a
        db=(p[i+2]-a)/2 if i+2<len(p) else b-a
        for t in np.linspace(0,1,ceil(hypot(*(b-a)[:2])/1.5),endpoint=False):
            x,y,z,r=a+(b-a)*t*t*(3-2*t)+t*(1-t)*((1-t)*da-t*db)
            result.append([X+100*x,Y+100*y,z,r*100])
    arr=np.array(result)
    dv=np.gradient(arr[:,:2],axis=0)
    dv/=np.linalg.norm(dv,axis=1)[:,None]
    return np.column_stack((arr,-dv[:,1],dv[:,0]))
fork=reach(40,[(-9,-5.144,-4049,11.4),(0,0,-4048.7,11.8),(9.7,6,-4058,11.2),(20.2,12.7,-4110,9.8),(27,16.3,-4183,10.6),(34.5,19,-4217,12.4),(41,21,-4226,13.)])
sea=reach(37,[(2.03,-9,-4307,11.8),(0,0,-4305.95,12.2),(-8,24,-4321,13.3),(-24,52,-4337,12.8),(-34,79,-4354,11.4),(-34,113,-4376,12.6),(-39,132,-4387,13.8),(-56,154,-4402,12.4),(-83,184,-4420,13.4),(-95,208,-4439,17.4),(-99,229,-4457,20),(-112,254,-4485,22),(-126,276,-4503,24),(-142,304,-4526,26)])
pts=saved('wild_probe')
cut=[];buff=[];sediment=[]
for n,line in enumerate((fork,sea)):
    for x,y,z in pts:
        if abs(ground(x,y)-z)>1.1:raise RuntimeError('Update landscape reference')
        D=np.hypot(line[:,0]-x,line[:,1]-y)
        i=int(np.argmin(D));d=D[i]
        U,V,h,w,a,b=line[i]
        if d>w+1540:continue
        side=1 if (x-U)*a+(y-V)*b>0 else -1
        w+=sin(i*.18+1.52*side)*128+sin(i*.37+side)*47
        if n==0 and i>len(line)-10:w-=130
        f=min(1.,max(0.,(d-w+780)/1920))
        c=h-239+min(1.,(d/w)**2)*73
        Z=min(z,c+(max(h+96,z)-c)*f*f*(3-2*f))
        if z-Z<3:continue
        assert -868800<=x<=-840000 and 957000<y<1010000 and ((x+4132800)//403200,(y+4132800)//403200)==(8,12)
        assert not g.contains_xy(mask,x,y) and (inside(x,y) or (n and z<-4130))
        cut.append([x,y,float(round(Z,2)),z])
    for x,y,z,r,*_ in line[::10]:
        if z>-4490:buff.append([x,y,r+1330])
assert len(cut)==len(set((x,y)for x,y,*_ in cut))
for x,y,z,h in cut:field[int((y-y0)/step),int((x-x0)/step)]=round((z-z0)/dz)
for n,line in enumerate([fork,sea]):
    print('depth',round(min(z-ground(x,y)for x,y,z,*_ in line)),len(line))
    for j,(x,y,z,w,a,b) in enumerate(line):
        if z<-4493 or j<3 or (not n and j>len(line)-9):continue
        for s in (-1,1):
            def P(d):return x+a*s*d,y+b*s*d
            r=next((d for d in range(500,4600,34)if ground(*P(d))>z+2),None)
            if r==None:continue
            if j%3==0:sediment.append([*P(r),z,r])
            for kind,lo,hi,rate in [('Stone',-108,250,.91),('Bunch',122,374,.73),('Moss',319,665,.56),('Fens',570,1330,.65),('Tangles',917,2800,.59),('Grove',1960,6040,.124)]:
                if q.random()>rate*(.71+.31*sin(.32*j+s)+.21*cos(.105*j+2.5*s)):continue
                u,v=P(r+q.uniform(lo,hi))
                h=ground(u,v)
                if h<z-53 or h<-4465 or (kind=='Grove' and (z<-4415 or h<z+196)):continue
                if n==0 and hypot(u+844118,v-962497)<2056:continue
                if not n and kind=='Grove':continue
                push(kind,u,v,h-11,q.uniform(.76,1.52))
store('wild_delta',dict(fork=fork.tolist(),sea=sea.tolist(),cut=cut,buff=buff,toe=sediment))
print('Delta cut',len(cut),'max',round(max(h-z for x,y,z,h in cut)), 'metres',sum(np.sum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))for a in [fork,sea])/100)
save('wild_shore')
obstacles={}
for k,vs in saved('wild_overlap').items():
    for x,y,z,*_ in vs:
        if z-ground(x,y)>37:obstacles.setdefault(k,[]).append([x,y,z])
print([(k,len(v))for k,v in obstacles.items()][:20]);store('wild_shift',obstacles)


def write_mesh(key,kind,center,v,t):
    v=np.asarray(v,dtype='<f4').reshape(-1,11)
    t=np.asarray(t,dtype='<i4').reshape(-1,3)
    assert np.isfinite(v).all() and t.max()<len(v)
    (src/(key+'.mesh')).write_bytes(v.tobytes()+t.tobytes())
    return dict(name=key,kind=kind,center=center,vertices=len(v),triangles=len(t))
meshes=[]
for name,idx,line in [('W06_Sporerun',40,fork),('W06_ReedEstuary',37,sea)]:
    old=next(r for r in json.loads((root/'water.json').read_text())if r['name']==f'West_River_{idx}')
    data=np.fromfile(root/(old['name']+'.mesh'),'<f4',old['vertices']*11).reshape(-1,11)
    U=old['center']
    v=data[-9:].tolist()
    t=[]
    length=0
    prev=data[-5,:3]+U
    for i,(x,y,z,r,a,b) in enumerate(line):
        if i<8:continue
        L=hypot(x-prev[0],y-prev[1]);length+=L;prev=[x,y,z]
        dist=r+670 if idx==37 else 1875 if i<17 else 1520
        if idx==40 and i>=26:dist*=max(.15,1-(i-26)/16)
        if idx==37 and z<-4483:
            z-=min(68,(-4483-z)*2.65)
            dist*=max(.2,1-(i-204)*.021)
        start=len(v)-9
        for j,k in enumerate((-1,-.84,-.64,-.33,0,.33,.64,.84,1)):
            d=k*dist
            X,Y=x+a*d,y+b*d
            edge=np.clip(1-(z-ground(X,Y))/260,0,1)
            tint=np.array([.024,.059,.067])*(1-edge)+np.array([.112,.178,.137])*edge
            f=min(length/1900,1)
            col=tint*f+data[-9+j,6:9]*(1-f)
            if idx==37:
                fade=np.clip((z+4481)/68,0,1)
                col=col*fade+np.array([.012,.03,.039])*(1-fade)
            v.append([X-U[0],Y-U[1],z-U[2],0,0,1,*col,d/2400,data[-5,10]-length/7500])
            if j<8:
                h=start+j;t.extend([[h,h+9,h+10],[h+10,h+1,h]])
    meshes.append(write_mesh(name,'Flow',U,v,t))
old=next(r for r in saved('banks') if r['name']=='W06_Peat_37_2')
p=(root/(old['name']+'.mesh')).read_bytes()
v=np.frombuffer(p,'<f4',11*old['vertices']).reshape(-1,11).copy()
t=np.frombuffer(p,'<i4',offset=44*len(v)).reshape(-1,3)
recess=0
for row in v:
    x,y,z=row[:3].astype(float)+old['center']
    if not (958000<y<966000 and -850000<x<-841000):continue
    D=np.hypot(fork[:,0]-x,fork[:,1]-y);i=D.argmin()
    f=np.clip((2050-D[i])/820,0,1)
    if f:
        row[2]=min(row[2],z+(ground(x,y)-85-z)*f)
        recess+=1
print('peat',recess)
meshes.append(write_mesh('W06_PeatRace','Peat',old['center'],v,t))
store('wild_mesh',meshes)

