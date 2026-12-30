"""Offline exact source geometry repair, V2 -> V3. No Blender/Unreal/map access.
Arcades: conforming boundary T-junction split with existing points only.
Wedges: occupied vertical envelope union, strip ends merged, corner-only
contacts remain separate semantic meshes. Exact source UV in metres retained.
"""
import collections,hashlib,json,math,sys,bisect,shutil,itertools
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');SRC=D/'CivicUndercroftSourceV2';OUT=D/'CivicUndercroftSourceV3'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not OUT.exists();assert H(SRC/'manifest.json')=='8bc2005e33bddebe6b8aad40cf8b9afb123dc43c57da1c1f9074b30b481c5ecf'
# Reuse exact hash-pinned OBJ parser, audit and writer definitions, not its execution.
T=Path(__file__).with_name('optimize_chernokorye_civic_undercroft_source.py')
assert H(T)=='7a50aae3a3416561e75fafe2089f32119808a37d4dc6a3010acabce6812a60bf'
s=T.read_text(encoding='utf-8-sig');Q=10_000_000;PIV=(55*Q,285*Q//10,3*Q//10)
exec(compile(s[s.index('def cross'):s.index('\nOUT.mkdir()')],str(T),'exec'))
manifest=json.loads((SRC/'manifest.json').read_text());ARC={'HallArcades','FrontArcades','ServiceArcades'};WEDGES={'PublicRamp','PublicGuards','ServiceGuards'}

def on_segment(a,b,p):
    v=sub(b,a);w=sub(p,a)
    return p!=a and p!=b and cross(v,w)==(0,0,0) and 0<dot(v,w)<dot(v,v)
def triangulate_ring(ring,n):
    # Convex planar polygon with necessary collinear edge points. Remove an
    # ear only if its replacement diagonal does not skip any other vertex.
    q=list(ring);out=[]
    while len(q)>3:
        found=False
        for i,b in enumerate(q):
            a,c=q[i-1],q[(i+1)%len(q)];nn=normal(a,b,c)
            if dot(nn,n)<=0:continue
            if any(on_segment(a,c,p) for j,p in enumerate(q) if j not in ((i-1)%len(q),i,(i+1)%len(q))):continue
            out.append((a,b,c));q.pop(i);found=True;break
        assert found,('triangulate',ring,q)
    assert dot(normal(*q),n)>0;out.append(tuple(q));return out

def pack(tris):
    V=[];vm={};U=[];F=[]
    for points,mat in tris:
        ids=[]
        for p in points:
            if p not in vm:vm[p]=len(V);V.append(p)
            ids.append(vm[p])
        n=normal(*points);assert dot(n,n)>0;axis=max(range(3),key=lambda j:abs(n[j]));tu=tuple(range(len(U),len(U)+3));U.extend(uv(p,axis) for p in points);F.append((tuple(ids),tu,mat))
    return V,U,F

def conform_triangles(tris):
    # Every boundary edge can have a T-junction. Check all existing geometric
    # vertices along those edges; split both orientations into exact subsegments.
    E=collections.Counter();V=set()
    for points,mat in tris:
        V.update(points)
        for a,b in zip(points,points[1:]+points[:1]):E[tuple(sorted((a,b)))]+=1
    split={}
    for a,b in E:
        if E[(a,b)]!=1:continue
        k=max(range(3),key=lambda i:abs(b[i]-a[i]));lo,hi=sorted((a[k],b[k]));v=[p for p in V if lo<p[k]<hi and on_segment(a,b,p)]
        if v:split[(a,b)]=sorted(v,key=lambda p:dot(sub(p,a),sub(b,a)))
    out=[]
    for points,mat in tris:
        ring=[]
        for a,b in zip(points,points[1:]+points[:1]):
            ring.append(a);q=split.get(tuple(sorted((a,b))),[]);ring.extend(q if a<b else q[::-1])
        if len(ring)==3:out.append((tuple(ring),mat))
        else:out.extend((t,mat) for t in triangulate_ring(ring,normal(*points)))
    return out,len(split)

def arc_repair(V,F):
    tris=[(tuple(V[i] for i in t),m) for t,_,m in F]
    tr,n=conform_triangles(tris);return pack(tr),n

def wedges(V,F):
    assert len(F)%12==0;A=[]
    for i in range(0,len(F),12):
        fs=F[i:i+12];assert len({m for _,_,m in fs})==1;mat=fs[0][2];p={V[j] for t,_,_ in fs for j in t};assert len(p)==8
        x,X=sorted({v[0] for v in p});y,Y=sorted({v[1] for v in p});b,t=sorted({v[2] for v in p if v[1]==y});B,T=sorted({v[2] for v in p if v[1]==Y});assert b<t and B<T
        A.append((x,X,y,Y,b,B,t,T,mat))
    return A

def z_at(w,y,k):return round(w[k]+(w[k+1]-w[k])*(y-w[2])/(w[3]-w[2]))

def union_wedges(A):
    # All actual guard/ramp wedges slope only longitudinal Y. Active vertical
    # intervals must overlap throughout a cell; no invented solid joining gaps.
    X=sorted({v for w in A for v in w[:2]});Y=sorted({v for w in A for v in w[2:4]});cells={};overlap_volume=0;union_volume=0;primitive_volume=0
    for w in A:primitive_volume+=(w[1]-w[0])*(w[3]-w[2])*((w[6]-w[4])+(w[7]-w[5]))/2
    for i,(x,X1) in enumerate(zip(X,X[1:])):
        for j,(y,Y1) in enumerate(zip(Y,Y[1:])):
            W=[w for w in A if w[0]<=x and X1<=w[1] and w[2]<=y and Y1<=w[3]]
            if not W:continue
            assert len({w[8] for w in W})==1
            B=[(z_at(w,y,4),z_at(w,Y1,4)) for w in W];T=[(z_at(w,y,6),z_at(w,Y1,6)) for w in W]
            # Extremal line cannot switch inside cell: require same extremal
            # primitive at both edges. Existing geometry meets this exactly.
            b=tuple(min(v[k] for v in B) for k in (0,1));t=tuple(max(v[k] for v in T) for k in (0,1));assert b in B and t in T
            for k in (0,1):assert max(v[k] for v in B)<=min(v[k] for v in T),('disconnected intervals',W)
            assert all(t[k]>b[k] for k in (0,1));cells[(i,j)]=(b,t,W[0][8]);union_volume+=(X1-x)*(Y1-y)*sum(t[k]-b[k] for k in (0,1))/2
    # Four-neighbour components: corner-only vertical edge contacts split into
    # independent OBJ parts, never artificially thicken or remove geometry.
    pending=set(cells);components=[]
    while pending:
        seed=min(pending);pending.remove(seed);q=[seed];comp={seed}
        while q:
            i,j=q.pop()
            for k in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if k in pending:pending.remove(k);comp.add(k);q.append(k)
        components.append(comp)
    result=[]
    for comp in components:
        tris=[]
        def face(poly,mat):
            # Remove exact collapsed consecutive corners but no collinear cuts.
            p=[]
            for v in poly:
                if not p or v!=p[-1]:p.append(v)
            if len(p)>1 and p[0]==p[-1]:p.pop()
            if len(p)<3:return
            n=normal(*p[:3]);assert dot(n,n)>0,(poly,p)
            for t in triangulate_ring(p,n):tris.append((t,mat))
        for i,j in sorted(comp):
            x,X1=X[i],X[i+1];y,Y1=Y[j],Y[j+1];b,t,mat=cells[(i,j)]
            a,c,d,e=(x,y,b[0]),(X1,y,b[0]),(X1,Y1,b[1]),(x,Y1,b[1]);A,C,D,E=(x,y,t[0]),(X1,y,t[0]),(X1,Y1,t[1]),(x,Y1,t[1]);face((e,d,c,a),mat);face((A,C,D,E),mat)
            # Perimeter edges in CCW order. For shared edges keep only actual
            # exposed lower/upper differences. All profiles on X boundaries are
            # linear over Y; on constant-Y boundaries both endpoints equal.
            edges=[((i,j-1),((x,y),(X1,y)),(b[0],b[0]),(t[0],t[0]),0,0,1,1),((i+1,j),((X1,y),(X1,Y1)),b,t,0,1,0,1),((i,j+1),((X1,Y1),(x,Y1)),(b[1],b[1]),(t[1],t[1]),1,1,0,0),((i-1,j),((x,Y1),(x,y)),b[::-1],t[::-1],1,0,1,0)]
            def side(pts,lo,hi):
                assert all(hi[k]>=lo[k] for k in (0,1))
                p,q=pts;face(((*p,lo[0]),(*q,lo[1]),(*q,hi[1]),(*p,hi[0])),mat)
            for nb,pts,lo,hi,_,__,n0,n1 in edges:
                if nb not in comp:side(pts,lo,hi);continue
                bb,tt,_=cells[nb];nblo=(bb[n0],bb[n1]);nbhi=(tt[n0],tt[n1]);assert all(lo[k]<=nbhi[k] and nblo[k]<=hi[k] for k in (0,1))
                # To keep exact no crossing of lower/upper relative order within edge.
                for delta in ((nblo[0]-lo[0],nblo[1]-lo[1]),(hi[0]-nbhi[0],hi[1]-nbhi[1])):assert delta[0]*delta[1]>=0
                lower=tuple(max(lo[k],nblo[k]) for k in (0,1));higher=tuple(min(hi[k],nbhi[k]) for k in (0,1))
                if lower!=lo:side(pts,lo,lower)
                if higher!=hi:side(pts,higher,hi)
        tr,n=conform_triangles(tris);result.append((pack(tr),n))
    return result,{'cell_count':len(cells),'components':len(components),'primitive_sum_volume_m3':primitive_volume/Q**3,'exact_cell_union_volume_m3':union_volume/Q**3,'overlap_removed_m3':(primitive_volume-union_volume)/Q**3}

def verify_clean(a,name):
    bad=['zero_area_triangles','duplicate_triangles_geometric','boundary_edges','nonmanifold_edges','same_direction_shared_edges','disconnected_vertex_fans','uv_metric_mismatches','uv_zero_area_triangles']
    assert all(a[k]==0 for k in bad),(name,a)
OUT.mkdir();shutil.copyfile(SRC/'CivicUndercroft.mtl',OUT/'CivicUndercroft.mtl');parts=[];report={}
for p in manifest['parts']:
    path=SRC/p['file'];assert H(path)==p['sha256'];V,U,F=read(path);a,_=audit(V,U,F);name=p['name']
    if name in ARC:
        (v,u,f),n=arc_repair(V,F);dst=OUT/path.name;write(dst,v,u,f);v,u,f=read(dst);b,_=audit(v,u,f);verify_clean(b,name)
        assert a['bounds_local_quantized']==b['bounds_local_quantized'] and a['volume_six_quantized']==b['volume_six_quantized'] and abs(a['surface_area_m2']-b['surface_area_m2'])<1e-8
        p.update({'sha256':H(dst),'vertices':len(v),'triangles':len(f)});parts.append(p);report[name]={'before':a,'after':b,'split_boundary_edges':n,'exact_volume_bounds_area':True}
        print(name,a['triangles'],'->',b['triangles'],'closed',flush=True)
    elif name in WEDGES:
        result,proof=union_wedges(wedges(V,F));audits=[];volume=0;allV=[]
        for j,((v,u,f),n) in enumerate(result):
            nm=name if len(result)==1 else name+'_'+str(j+1);dst=OUT/(nm+'.obj');write(dst,v,u,f);v,u,f=read(dst);b,_=audit(v,u,f);verify_clean(b,nm);allV.extend(v);volume+=b['signed_volume_m3'];audits.append({'name':nm,'audit':b,'split_boundary_edges':n})
            parts.append({**p,'name':nm,'file':dst.name,'sha256':H(dst),'vertices':len(v),'triangles':len(f),'bounds_c1_m':[[min(q[k]+PIV[k] for q in v)/Q for k in range(3)],[max(q[k]+PIV[k] for q in v)/Q for k in range(3)]]})
        assert abs(volume-proof['exact_cell_union_volume_m3'])<1e-6,(name,volume,proof)
        assert a['bounds_local_quantized']==[[min(q[k] for q in allV) for k in range(3)],[max(q[k] for q in allV) for k in range(3)]]
        report[name]={'before':a,'after_components':audits,'proof':proof,'exact_union_bounds':True};print(name,a['triangles'],'->',sum(x['audit']['triangles'] for x in audits),'components',len(audits),'closed',flush=True)
    else:
        verify_clean(a,name);dst=OUT/path.name;shutil.copyfile(path,dst);assert H(dst)==H(path);parts.append(p);report[name]={'before':a,'after':a,'unchanged_sha256':H(dst)};print(name,a['triangles'],'unchanged clean',flush=True)
manifest['parts']=parts;manifest['scope']+='; V3 exact source topology repair; all separate parts closed manifold metric UV; no UE assembly proof'
manifest['topology_repair']={'V2_manifest_sha256':H(SRC/'manifest.json'),'audit':'topology_uv_audit.json','method':'arc existing vertex T-junction split; exact vertical envelope union; split edge-only disconnected guard parts; no shape change; actual UE collision still unverified'}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');(OUT/'topology_uv_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('OFFLINE SOURCE V3 COMPLETE',len(parts))
