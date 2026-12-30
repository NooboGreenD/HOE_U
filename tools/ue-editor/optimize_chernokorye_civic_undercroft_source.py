"""Offline exact oriented-boundary simplifier for generated orthogonal OBJ parts.
No Blender/UE/map IO. Existing V1 never overwritten. Preserve physical geometry,
metric UV mapping and material identities. Split every merged rectangle perimeter
at all shared line vertices so no T-junctions. Refuse non-manifold regressions.
"""
import collections,hashlib,json,math,sys,bisect,shutil
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
SRC=D/'CivicUndercroftSourceV1';OUT=D/'CivicUndercroftSourceV2'
assert not OUT.exists();H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((SRC/'manifest.json').read_text());Q=10_000_000;PIV=(55*Q,285*Q//10,3*Q//10)
OPT={'HallFoundation','PublicRibs','ServiceSupports','ServiceStair'}
assert set(OPT)<=set(p['name'] for p in manifest['parts'])
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def normal(a,b,c):return cross(sub(b,a),sub(c,a))
def uv(p,k):return tuple(p[i]+PIV[i] for i in ((1,2),(0,2),(0,1))[k])
def coord(s):return int(round(float(s)*Q))
def read(path):
    V=[];U=[];F=[];mat=None
    for line in path.open(encoding='utf-8'):
        t=line.split()
        if not t:continue
        if t[0]=='v':V.append(tuple(map(coord,t[1:4])))
        elif t[0]=='vt':U.append(tuple(map(coord,t[1:3])))
        elif t[0]=='usemtl':mat=t[1]
        elif t[0]=='f':
            assert len(t)==4 and mat
            a=[s.split('/') for s in t[1:]]
            assert all(len(s)>=2 and int(s[0])>0 and int(s[1])>0 for s in a)
            F.append((tuple(int(s[0])-1 for s in a),tuple(int(s[1])-1 for s in a),mat))
    return V,U,F

def audit(V,U,F,expect_axis=False):
    E=collections.Counter();orient=collections.Counter();planes=collections.Counter();dup=set();ndup=0;bad=0;uvbad=0;uvzero=0;volume=0;area=0.0;adj=collections.defaultdict(list);vertex_used=set()
    for i,(tri,tu,mat) in enumerate(F):
        points=[V[j] for j in tri];n=normal(*points);axis=max(range(3),key=lambda j:abs(n[j]));a=math.sqrt(dot(n,n))/2
        if a==0:bad+=1
        area+=a;volume+=dot(points[0],cross(points[1],points[2]))
        us=[U[j] for j in tu];du=(us[1][0]-us[0][0])*(us[2][1]-us[0][1])-(us[1][1]-us[0][1])*(us[2][0]-us[0][0])
        if du==0:uvzero+=1
        if any(us[k]!=uv(points[k],axis) for k in range(3)):uvbad+=1
        s=tuple(sorted(points))
        if s in dup:ndup+=1
        dup.add(s);vertex_used.update(points)
        for p,q in zip(points,points[1:]+points[:1]):
            e=tuple(sorted((p,q)));E[e]+=1;orient[e]+=1 if p<q else -1;adj[p].append((q,i));adj[q].append((p,i))
        if expect_axis:
            assert sum(v!=0 for v in n)==1,(mat,n,points)
            assert len(set(p[axis] for p in points))==1
            planes[(axis,points[0][axis],1 if n[axis]>0 else -1,mat)]+=abs(n[axis])
    boundary=sum(v==1 for v in E.values());nonman=sum(v>2 for v in E.values());same=sum(E[e]==2 and orient[e]!=0 for e in E)
    # Vertex link: incident faces at one vertex should be a single fan/cycle.
    links_bad=0
    for p,l in adj.items():
        graph=collections.defaultdict(set);fs=set()
        for q,i in l:graph[q].add(i);fs.add(i)
        f0=next(iter(fs));seen={f0};stack=[f0];conn=collections.defaultdict(set)
        for z in graph.values():
            for i in z:conn[i].update(z-{i})
        while stack:
            for j in conn[stack.pop()]:
                if j not in seen:seen.add(j);stack.append(j)
        if seen!=fs:links_bad+=1
    return {'vertex_count':len(V),'used_geometric_vertex_count':len(vertex_used),'triangles':len(F),'zero_area_triangles':bad,'duplicate_triangles_geometric':ndup,'boundary_edges':boundary,'nonmanifold_edges':nonman,'same_direction_shared_edges':same,'disconnected_vertex_fans':links_bad,'uv_metric_mismatches':uvbad,'uv_zero_area_triangles':uvzero,'signed_volume_m3':volume/(6*Q**3),'surface_area_m2':area/Q**2,'bounds_local_quantized':[[min(p[k] for p in V) for k in range(3)],[max(p[k] for p in V) for k in range(3)]],'volume_six_quantized':volume},planes

def rects(V,F):
    G=collections.defaultdict(list)
    assert len(F)%2==0
    for (ia,_,ma),(ib,_,mb) in zip(F[::2],F[1::2]):
        A=[V[i] for i in ia];B=[V[i] for i in ib];assert ma==mb
        assert A[0]==B[0] and A[2]==B[1],(A,B)
        p=A+[B[2]];n=normal(*A);axis=max(range(3),key=lambda i:abs(n[i]));assert sum(i!=0 for i in n)==1
        d=1 if n[axis]>0 else -1;plane=p[0][axis];assert all(t[axis]==plane for t in p)
        u,v=((1,2),(0,2),(0,1))[axis];u0=min(t[u] for t in p);u1=max(t[u] for t in p);v0=min(t[v] for t in p);v1=max(t[v] for t in p)
        assert len(set(p))==4 and set((t[u],t[v]) for t in p)=={(u0,v0),(u1,v0),(u0,v1),(u1,v1)}
        G[(axis,plane,d,ma)].append((u0,u1,v0,v1))
    return G

def merge(key,rs):
    us=sorted({x for r in rs for x in r[:2]});vs=sorted({x for r in rs for x in r[2:]});ui={x:i for i,x in enumerate(us)};vi={x:i for i,x in enumerate(vs)};cells=set()
    for a,b,c,d in rs:
        for j in range(vi[c],vi[d]):
            for i in range(ui[a],ui[b]):
                assert (i,j) not in cells,('overlap',key,i,j);cells.add((i,j))
    before=frozenset(cells);out=[]
    # Exact occupied cell partition, greedy largest contiguous row/height.
    while cells:
        i,j=min(cells,key=lambda t:(t[1],t[0]));k=i+1
        while (k,j) in cells:k+=1
        l=j+1
        while all((x,l) in cells for x in range(i,k)):l+=1
        new={(x,y) for x in range(i,k) for y in range(j,l)};cells.difference_update(new);out.append((us[i],us[k],vs[j],vs[l]))
    after=set()
    for a,b,c,d in out:
        for i in range(ui[a],ui[b]):
            for j in range(vi[c],vi[d]):assert (i,j) not in after;after.add((i,j))
    assert after==before
    return out

def rectangle(key,r):
    k,p,d,mat=key;a,b,c,e=r;u,v=((1,2),(0,2),(0,1))[k]
    def p3(x,y):
        q=[0,0,0];q[k]=p;q[u]=x;q[v]=y;return tuple(q)
    q=[p3(a,c),p3(b,c),p3(b,e),p3(a,e)]
    if normal(*q[:3])[k]*d<0:q.reverse()
    return q

def linekey(a,b):
    k=next(i for i in range(3) if a[i]!=b[i]);assert sum(a[i]!=b[i] for i in range(3))==1
    return (k,*[a[i] for i in range(3) if i!=k])

def simplify(V,F):
    G=rects(V,F);R=[]
    for key,rs in sorted(G.items()):
        for r in merge(key,rs):R.append((key,rectangle(key,r)))
    lines=collections.defaultdict(set)
    for key,q in R:
        for a,b in zip(q,q[1:]+q[:1]):
            l=linekey(a,b);k=l[0];lines[l].update((a[k],b[k]))
    # Split at every rectangle endpoint that lies on each edge. Shared line
    # endpoints are propagated even across perpendicular planes. No T junctions.
    lines={k:sorted(v) for k,v in lines.items()};vn=[];vm={};un=[];fn=[]
    def vert(v):
        if v not in vm:vm[v]=len(vn);vn.append(v)
        return vm[v]
    def tri(a,b,c,key):
        k,_,d,mat=key;n=normal(a,b,c);assert n[k]*d>0 and sum(i!=0 for i in n)==1
        v=tuple(vert(p) for p in (a,b,c));tu=tuple(range(len(un),len(un)+3));un.extend(uv(p,k) for p in (a,b,c));fn.append((v,tu,mat))
    for key,q in R:
        ring=[]
        for a,b in zip(q,q[1:]+q[:1]):
            l=linekey(a,b);k=l[0];tx=lines[l];lo,hi=sorted((a[k],b[k]));v=tx[bisect.bisect_left(tx,lo):bisect.bisect_right(tx,hi)]
            if a[k]>b[k]:v=v[::-1]
            for x in v[:-1]:p=list(a);p[k]=x;ring.append(tuple(p))
        if len(ring)==4:tri(*ring[:3],key);tri(ring[0],ring[2],ring[3],key)
        else:
            cen=tuple((min(p[i] for p in q)+max(p[i] for p in q))//2 for i in range(3))
            for a,b in zip(ring,ring[1:]+ring[:1]):tri(cen,a,b,key)
    return vn,un,fn,len(R),len(G)

def write(path,V,U,F):
    def f(x):return format(x/Q,'.7f')
    with path.open('w',encoding='utf-8',newline='\n') as o:
        o.write('mtllib CivicUndercroft.mtl\no '+path.stem+'\n')
        for p in V:o.write('v '+' '.join(map(f,p))+'\n')
        for p in U:o.write('vt '+' '.join(map(f,p))+'\n')
        old=None
        for tri,tu,mat in F:
            if mat!=old:o.write('usemtl '+mat+'\n');old=mat
            o.write('f '+' '.join(str(v+1)+'/'+str(u+1) for v,u in zip(tri,tu))+'\n')

OUT.mkdir();shutil.copyfile(SRC/'CivicUndercroft.mtl',OUT/'CivicUndercroft.mtl')
report={};parts=[]
for p in manifest['parts']:
    path=SRC/p['file'];assert H(path)==p['sha256'];V,U,F=read(path);a,ap=audit(V,U,F,p['name'] in OPT)
    assert a['zero_area_triangles']==0 and a['uv_zero_area_triangles']==0,(p['name'],a)
    dst=OUT/path.name
    if p['name'] in OPT:
        v,u,f,R,G=simplify(V,F);write(dst,v,u,f);v,u,f=read(dst);b,bp=audit(v,u,f,True)
        assert bp==ap and b['bounds_local_quantized']==a['bounds_local_quantized'] and b['volume_six_quantized']==a['volume_six_quantized'],(p['name'],a,b)
        assert b['zero_area_triangles']==b['duplicate_triangles_geometric']==b['uv_metric_mismatches']==b['uv_zero_area_triangles']==0,(p['name'],b)
        assert b['boundary_edges']==b['same_direction_shared_edges']==0,(p['name'],a,b)
        assert b['nonmanifold_edges']<=a['nonmanifold_edges'] and b['disconnected_vertex_fans']<=a['disconnected_vertex_fans'],(p['name'],a,b)
        assert len(f)<len(F)
        r={'before':a,'after':b,'oriented_plane_area_exact':True,'exact_volume':True,'exact_bounds':True,'rectangle_partition_exact':True,'merged_rectangles':R,'planes':G,'reduction_pct':100*(1-len(f)/len(F))}
        p.update({'sha256':H(dst),'vertices':len(v),'triangles':len(f)})
    else:
        shutil.copyfile(path,dst);assert H(dst)==H(path);r={'before':a,'after':a,'unchanged_sha256':H(dst)}
    report[p['name']]=r;parts.append(p);print(p['name'],a['triangles'],'->',r['after']['triangles'],'edges',r['after']['boundary_edges'],r['after']['nonmanifold_edges'],'vertex fans',r['after']['disconnected_vertex_fans'],flush=True)
manifest['parts']=parts;manifest['scope']+='; offline exact orthogonal boundary simplification of four measured union parts; untouched other OBJs; no UE/Blender'
manifest['optimization']={'source_manifest_sha256':H(SRC/'manifest.json'),'report':'topology_uv_audit.json','method':'per-oriented-plane exact cell occupancy partition; conforming edge split; exact signed volume and bounds; roundtrip OBJ audit','collision':'geometry source only; actual independent UE collision still required'}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');(OUT/'topology_uv_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('OFFLINE SOURCE V2 COMPLETE',str(OUT))
