"""Offline parametric renderable OBJ + manifest from measured U1 undercroft layout.
Source asset only: no bpy, Unreal, map IO or automatic assembly. C1 local metres,
Z up. Mesh parts intentionally separate by semantic role; no blind street/tower tie.
Run only after root authorization with an unused absolute D output directory.
"""
import hashlib,json,math,os,sys
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
LAY=D/'CivicUndercroftMeasuredLayoutV1.json'
H=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert os.environ.get('HOE_CIVIC_UNDERCROFT_GENERATE_SOURCE')=='1'
assert H(LAY)=='328f9601fa75a35c3496d3ecf19c8eb781060cf26e993ba7629241f7bf0abbe2'
L=json.loads(LAY.read_text());assert L['survey_actor_count']==297 and L['foundation_min_x_exclusion']==42.85
O=Path(sys.argv[1]);assert O.is_absolute() and O.drive.upper()=='D:' and not O.exists()
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
class Mesh:
    def __init__(self,name):self.name=name;self.v=[];self.vm={};self.tris=[]
    def vert(self,p):
        p=tuple(round(float(a),7) for a in p)
        if p not in self.vm:self.vm[p]=len(self.v);self.v.append(p)
        return self.vm[p]
    def tri(self,a,b,c,mat):
        n=cross(sub(b,a),sub(c,a));assert sum(i*i for i in n)>1e-14,(self.name,a,b,c)
        axis=max(range(3),key=lambda i:abs(n[i]));uv_axes=((1,2),(0,2),(0,1))[axis]
        uv=tuple((p[uv_axes[0]],p[uv_axes[1]]) for p in (a,b,c))
        self.tris.append(((self.vert(a),self.vert(b),self.vert(c)),mat,uv))
    def quad(self,a,b,c,d,mat):self.tri(a,b,c,mat);self.tri(a,c,d,mat)
    def box(self,x0,x1,y0,y1,z0,z1,mat):
        if min(x1-x0,y1-y0,z1-z0)<=1e-6:return
        self.wedge(x0,x1,y0,y1,z0,z0,z1,z1,mat)
    def wedge(self,x0,x1,y0,y1,b0,b1,t0,t1,mat):
        # Longitudinal Y slope; exact t/b values at shared end planes.
        assert min(x1-x0,y1-y0,t0-b0,t1-b1)>1e-6
        a,b,c,d=[(x,y,z) for x,y,z in [(x0,y0,b0),(x1,y0,b0),(x1,y1,b1),(x0,y1,b1)]]
        A,B,C,D=[(x,y,z) for x,y,z in [(x0,y0,t0),(x1,y0,t0),(x1,y1,t1),(x0,y1,t1)]]
        for face in ((d,c,b,a),(A,B,C,D),(a,b,B,A),(b,c,C,B),(c,d,D,C),(d,a,A,D)):
            self.quad(*face,mat)
    def xwedge(self,x0,x1,y0,y1,t0,t1,thick,mat):
        a=(x0,y0,t0-thick);b=(x1,y0,t1-thick);c=(x1,y1,t1-thick);d=(x0,y1,t0-thick)
        A=(x0,y0,t0);B=(x1,y0,t1);C=(x1,y1,t1);D=(x0,y1,t0)
        for f in ((d,c,b,a),(A,B,C,D),(a,b,B,A),(b,c,C,B),(c,d,D,C),(d,a,A,D)):self.quad(*f,mat)
    def profile_extrude(self,axis,v0,v1,profile,mat):
        # CCW 2D polygon expected; profile here a simple quad strip. Along Y
        # axis uses (u,v,z) where u=width coordinate, v=extrusion coordinate.
        assert len(profile)==4
        conv=lambda t,v: (t[0],v,t[1]) if axis=='X' else (v,t[0],t[1])
        A=[conv(t,v0) for t in profile];B=[conv(t,v1) for t in profile]
        # correct normals for coordinate permutation
        ff=[tuple(A[::-1]),tuple(B)]+[(A[i],A[(i+1)%4],B[(i+1)%4],B[i]) for i in range(4)]
        if axis=='X':ff=[f[::-1] for f in ff]
        for f in ff:self.quad(*f,mat)
    def arc_spandrel(self,axis,center,width,a,b,spring,apex,top,mat='Ashlar'):
        # Full segmental arch with genuine opening, exterior continuous upper
        # backing up to bearing beam. Separate stone visual ring (no overlay).
        span=b-a;mid=(a+b)/2;rad=span/2;rise=apex-spring;assert rise>.1 and top>apex+.02
        # Each quadrilateral between continuous inner and outer curve; extrude
        # full section as a single closed prism across width. No internal caps.
        vals=[]
        for i in range(25):
            t=math.pi*(1-i/24);u=mid+rad*math.cos(t);z=spring+rise*math.sin(t)
            outer=min(top-.002,z+.28)
            vals.append((u,z,outer))
        cv=lambda u,v,z: (u,v,z) if axis=='X' else (v,u,z)
        v0=center-width/2;v1=center+width/2
        for i,((u,z,out),(U,Z,OUT)) in enumerate(zip(vals,vals[1:])):
            # side faces split stone arch band and body; no duplicate planes.
            for v,flip in ((v0,False),(v1,True)):
                for low,LOW,high,HIGH,m in ((z,Z,out,OUT,'ArchVoussoir'),(out,OUT,top,top,mat)):
                    f=[cv(u,v,low),cv(U,v,LOW),cv(U,v,HIGH),cv(u,v,high)]
                    if flip==(axis=='X'):f.reverse()
                    self.quad(*f,m)
            f=[cv(u,v0,z),cv(u,v1,z),cv(U,v1,Z),cv(U,v0,Z)]
            if axis=='Y':f.reverse()
            self.quad(*f,'ArchVoussoir')
            f=[cv(u,v0,top),cv(U,v0,top),cv(U,v1,top),cv(u,v1,top)]
            if axis=='Y':f.reverse()
            self.quad(*f,mat)
        for u,z,out,flip in ((vals[0][0],vals[0][1],vals[0][2],False),(vals[-1][0],vals[-1][1],vals[-1][2],True)):
            f=[cv(u,v0,z),cv(u,v0,top),cv(u,v1,top),cv(u,v1,z)]
            if flip==(axis=='X'):f.reverse()
            self.quad(*f,mat)
    def obj(self,path):
        assert self.tris and min(v[0] for v in self.v)>=42.85-1e-6
        # OBJ vertices use Z-up C1 coordinates transformed to common pivot, no
        # per-mesh origin drift. UV0 in local physical metres, projected by face.
        with path.open('w',encoding='utf-8',newline='\n') as f:
            f.write('mtllib CivicUndercroft.mtl\no '+self.name+'\n')
            for x,y,z in self.v:f.write(f'v {x-55:.7f} {y-28.5:.7f} {z-.30:.7f}\n')
            for _,_,uv in self.tris:
                for a,b in uv:f.write(f'vt {a:.7f} {b:.7f}\n')
            old=None
            for i,(tri,mat,uv) in enumerate(self.tris):
                if mat!=old:f.write('usemtl '+mat+'\n');old=mat
                f.write('f '+' '.join(str(v+1)+'/'+str(i*3+j+1) for j,v in enumerate(tri))+'\n')
        return {'name':self.name,'file':path.name,'sha256':H(path),'vertices':len(self.v),'triangles':len(self.tris),'bounds_c1_m':[[min(p[k] for p in self.v) for k in range(3)],[max(p[k] for p in self.v) for k in range(3)]],'material_slots':sorted(set(t[1] for t in self.tris))}
# Rectilinear solids union by exact coordinate grid; emit exterior only. This
# removes coincident interior pad walls and small overlapping corner pads.
def union_boxes(m,boxes,mat):
    boxes=[tuple(round(v,7) for v in b) for b in boxes if min(b[1]-b[0],b[3]-b[2],b[5]-b[4])>1e-6]
    if not boxes:return
    X,Y,Z=[sorted(set(b[k] for b in boxes for k in pair)) for pair in ((0,1),(2,3),(4,5))];ix={v:i for i,v in enumerate(X)};iy={v:i for i,v in enumerate(Y)};iz={v:i for i,v in enumerate(Z)}
    cells=set()
    for a,b,c,d,e,f in boxes:
        cells.update((i,j,k) for i in range(ix[a],ix[b]) for j in range(iy[c],iy[d]) for k in range(iz[e],iz[f]))
    for i,j,k in sorted(cells):
        x,X1=X[i],X[i+1];y,Y1=Y[j],Y[j+1];z,Z1=Z[k],Z[k+1]
        a,b,c,d=(x,y,z),(X1,y,z),(X1,Y1,z),(x,Y1,z);A,B,C,D=(x,y,Z1),(X1,y,Z1),(X1,Y1,Z1),(x,Y1,Z1)
        for off,face in (((0,0,-1),(d,c,b,a)),((0,0,1),(A,B,C,D)),((0,-1,0),(a,b,B,A)),((1,0,0),(b,c,C,B)),((0,1,0),(c,d,D,C)),((-1,0,0),(d,a,A,D))):
            if (i+off[0],j+off[1],k+off[2]) not in cells:m.quad(*face,mat)
def pad_boxes(r,top=None):
    x,X,y,Y=r['bounds_xy'];t=r['bearing_top'] if top is None else top;f=min(r['foot_top'],t)
    boxes=[]
    for q in r['foot_step_strips']:
        z=min(f,t)
        if q['bottom']<z:boxes.append((*q['x'],*q['y'],q['bottom'],z))
    if t>f:boxes.append((x,X,y,Y,f,t))
    return boxes
M={};get=lambda k:M.setdefault(k,Mesh(k))
# Partial independent hall foundation: no service or public approach ties.
main=[p for p in L['measured_supports'] if not p['name'].startswith('ServicePier')]
B=[b for p in main for b in pad_boxes(p)]
# Continuous bearing strips and underfloor ribs (not a replacement whole slab).
B += [(43.2,43.8,17.5,39.5,.04,.30),(66.2,66.8,17.5,39.5,.04,.30),(43.2,66.8,17.5,18.1,.04,.30),(43.2,66.8,38.9,39.5,.04,.30),(43.2,66.8,20.5,21.1,.0,.26)]
for x in (44.2,50.,56.,62.,65.8):B.append((x-.32,x+.32,17.5,39.5,-.05,.26))
for y in (18.5,23.5,28.5,33.5,37.8):B.append((43.2,66.8,y-.32,y+.32,-.05,.26))
# Front apron bearings at actual measured row (no whole slab fill).
for x in (44.2,50.,56.,62.,65.8):B.append((x-.30,x+.30,15.75,18.5,.01,.30))
B.append((43.2,66.8,15.4,16.1,.01,.30))
union_boxes(get('HallFoundation'),B,'Ashlar')
# Renderable continuous spandrel arches with true curved bottom apertures;
# slightly embed end sections into adjacent supports to avoid exposed seams.
for a in L['arch_lines']:
    l,h=a['y_inner_faces'];t=a['bearing_beam_top']
    get('HallArcades').arc_spandrel('Y',a['x_center'],.90,l-.025,h+.025,a['spring_z'],a['intrados_apex_z'],t)
# Front arcade across measured footpads; shallow two spans get open beam only,
# two deep spans have full arches. Span face coordinates come from actual pads.
front=sorted((p for p in main if p['name'].startswith('FrontArcadePad')),key=lambda p:p['pier_center'][0]);assert len(front)==5
for p,q in zip(front,front[1:]):
    a,b=p['bounds_xy'][1],q['bounds_xy'][0];r=(b-a)/2
    spring=min(max(p['foot_top'],q['foot_top'])+.10,.30-r-.30)
    if max(p['pier_height_from_foot'],q['pier_height_from_foot'])<1.6:continue
    get('FrontArcades').arc_spandrel('X',15.75,.65,a-.025,b+.025,spring,spring+r,.30)
# Public apron + ramp deck, independently generated. No blind street continuation.
get('PublicApronDeck').box(43.2,66.8,15.,17.5,.14,.30,'Paving')
R=L['public_approach']['rib_footings'];union_boxes(get('PublicRibs'),[b for r in R for b in pad_boxes(r,r['bearing_top']-.12)],'Ashlar')
st=L['public_approach']['station_y_z'];deck=get('PublicRamp')
for (y,z),(Y,T) in zip(st,st[1:]):deck.wedge(53,57,y,Y,z-.14,T-.14,z,T,'Paving')
# Only the measured side entry; x52..52.5 future street interface explicitly not built.
get('PublicMeasuredSideEntry').xwedge(52.5,53.,0,2,-.27,-.30,.12,'Paving')
# Service gallery separate and intentionally closed externally until future
# tower exact fit and approach. Independent actual service support pads.
service=[p for p in L['measured_supports'] if p['name'].startswith('ServicePier')]
service_boxes=[b for p in service for b in pad_boxes(p,.17)]
service_boxes.append((43.4,64.8,40.95,41.65,-.10,.17))
union_boxes(get('ServiceSupports'),service_boxes,'Ashlar')
get('ServiceDeck').box(43.4,64.8,39.5,42.2,.14,.30,'Paving')
for p,q in zip(service,service[1:]):
    a,b=p['bounds_xy'][1],q['bounds_xy'][0];r=(b-a)/2
    if r>.25 and min(p['pier_height_from_foot'],q['pier_height_from_foot'])>1.5:
        spring=min(max(p['foot_top'],q['foot_top'])+.1,.30-r-.31)
        get('ServiceArcades').arc_spandrel('X',41.3,.75,a-.025,b+.025,spring,spring+r,.30)
# Stair solids step down, preserving exact four source stations. At lower end
# leave a temporary closure, not a fictional wall tie or unsafe open landing.
S=L['service_approach']['stair_station_y_z'];sb=[]
# Exact measured short stair and landing seating, not floating 20cm plates.
P=D/'CivicUndercroftSurvey-20261230_025924.json';N=D/'CivicNarrowSurvey-20261230_031027.json'
assert H(P)==L['survey_sha256'][0] and H(N)==L['survey_sha256'][1]
sp=[]
for f in (P,N):
    for r in json.loads(f.read_text())['rows']:
        if r['name'] in ('ServiceReturn','ServiceUpperLanding','ServiceLowerLanding') or r['name'].startswith('ServiceRiser'):
            sp.extend(p for p in r['points'] if p['terrain'])
for (y,z),(Y,T) in zip(S,S[1:]):
    if Y-y>1e-6:
        assert abs(T-z)<1e-6
        # Partition long runs by measured longitudinal strata, max 0.50m.
        count=max(1,math.ceil((Y-y)/.50))
        for k in range(count):
            a=y+(Y-y)*k/count;b=y+(Y-y)*(k+1)/count
            ground=[p['terrain']['z'] for p in sp if a-.125<=p['y']<=b+.125]
            assert ground and max(ground)<z+.025,(a,b,z,ground)
            # Short coursed plinth keyed just below actual terrain; no cliff fill.
            sb.append((43.4,45.2,a,b,min(ground)-.20,z))
union_boxes(get('ServiceStair'),sb,'Paving')
# Edge barrier: full stone guard upstands, physically closed wherever external
# connection remains unverified. Keep public arcade facade open.
def gseg(m,x0,x1,y0,y1,z0,z1):
    if x1-x0>1e-6 and y1-y0>1e-6:m.wedge(x0,x1,y0,y1,z0,z1,z0+1.10,z1+1.10,'GuardStone')
pg=get('PublicGuards')
for (y,z),(Y,T) in zip(st,st[1:]):
    gseg(pg,56.86,57.,y,Y,z,T)
    if y>=2:gseg(pg,53,53.14,y,Y,z,T)
gseg(pg,53.,57.,0,.14,-.30,-.30)
for x,X in ((43.2,53.),(57.,66.8)):gseg(pg,x,X,15.,15.14,.30,.30)
for x,X in ((43.2,43.34),(66.66,66.8)):gseg(pg,x,X,15.14,17.5,.30,.30)
sg=get('ServiceGuards')
gseg(sg,45.2,64.8,42.06,42.2,.30,.30);gseg(sg,64.66,64.8,39.5,42.06,.30,.30)
gseg(sg,43.4,43.54,39.5,42.2,.30,.30)
for (y,z),(Y,T) in zip(S,S[1:]):
    if Y-y>1e-6:
        gseg(sg,43.4,43.54,y,Y,z,T);gseg(sg,45.06,45.2,y,Y,z,T)
gseg(get('ServicePendingTieClosure'),43.4,45.2,47.86,48.,-.24,-.24)
# Final source export and exact provenance; no UE packages produced. Use a
# dedicated local mesh import later, preserving full dimensions/pivot/slots.
O.mkdir(parents=True,exist_ok=False)
mtl=O/'CivicUndercroft.mtl';mtl.write_text('newmtl Ashlar\nKd .28 .25 .22\nnewmtl ArchVoussoir\nKd .36 .32 .27\nnewmtl Paving\nKd .39 .36 .32\nnewmtl GuardStone\nKd .31 .29 .25\n',encoding='utf-8')
parts=[m.obj(O/(name+'.obj')) for name,m in M.items() if m.tris]
manifest={'scope':'offline generated source only, not UE import or placement; no wall/street ties; exact collision/render inspection required','layout_sha':H(LAY),'frame_cm_yaw':L['frame_cm_yaw'],'common_pivot_c1_m':[55,28.5,.30],'source_units':'metres','source_up_axis':'Z','parts':parts,'mtl_sha256':H(mtl),'pending':['Future exact generated gate/tower projection','Public street connection x52..52.5 and proper actual UE transition','Service lower and west tie/temporary closure','Actual collision and UV/material/readback; no old source changes']}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print('OFFLINE SOURCE GENERATED',len(parts),str(O))
