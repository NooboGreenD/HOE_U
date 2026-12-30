"""Blender background C1-aligned source converter. Explicit authorization only. No UE/map I/O.
V3 exact geometry, common pivot, original UV/slots, actual FBX reread; simple UCX
support hulls generated from same measured boxes, not one bounding hull.
"""
import bpy as b, os, sys, json, hashlib, math, collections, itertools
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');SRC=D/'CivicUndercroftSourceV3';OUT=D/'CivicUndercroftFBXV3_C1Aligned'
H=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert os.environ.get('HOE_CIVIC_UNDERCROFT_C1ALIGNED_FBX_AUTHORIZED')=='1';assert not OUT.exists()
assert H(SRC/'manifest.json')=='94be972e227c1ea5baff40212e4eca35b086cd4621a818eb41e18b0b61529d5a'
assert H(SRC/'topology_uv_audit.json')=='26701dda559002420a5d388601cd89dec530a738d10015763da456df62849978'
L=D/'CivicUndercroftMeasuredLayoutV1.json';assert H(L)=='328f9601fa75a35c3496d3ecf19c8eb781060cf26e993ba7629241f7bf0abbe2';layout=json.loads(L.read_text());man=json.loads((SRC/'manifest.json').read_text());assert len(man['parts'])==19
b.ops.wm.read_factory_settings(use_empty=True);b.context.scene.unit_settings.system='NONE';b.context.scene.unit_settings.scale_length=1.0
PIV=(55,28.5,.30);colors={'Ashlar':(.28,.25,.22,1),'ArchVoussoir':(.36,.32,.27,1),'Paving':(.39,.36,.32,1),'GuardStone':(.31,.29,.25,1)}
def read_obj(path):
    V=[];U=[];F=[];mat=None
    for line in path.open(encoding='utf-8'):
        t=line.split()
        if not t:continue
        if t[0]=='v':V.append(tuple(map(float,t[1:4])))
        elif t[0]=='vt':U.append(tuple(map(float,t[1:3])))
        elif t[0]=='usemtl':mat=t[1]
        elif t[0]=='f':
            assert mat in colors and len(t)==4
            ids=[s.split('/') for s in t[1:]];F.append((tuple(int(x[0])-1 for x in ids),tuple(int(x[1])-1 for x in ids),mat))
    return V,U,F

def boxspecs(r,top=None):
    x,X,y,Y=r['bounds_xy'];t=r['bearing_top'] if top is None else top;f=min(r['foot_top'],t);rows=[]
    for q in r['foot_step_strips']:
        z=min(f,t)
        if q['bottom']<z:rows.append((*q['x'],*q['y'],q['bottom'],z))
    if t>f:rows.append((x,X,y,Y,f,t))
    return rows

def collision_boxes(name):
    if name=='HallFoundation':
        R=[p for p in layout['measured_supports'] if not p['name'].startswith('ServicePier')];B=[q for p in R for q in boxspecs(p)]
        B += [(43.2,43.8,17.5,39.5,.04,.30),(66.2,66.8,17.5,39.5,.04,.30),(43.2,66.8,17.5,18.1,.04,.30),(43.2,66.8,38.9,39.5,.04,.30),(43.2,66.8,20.5,21.1,.0,.26)]
        for x in (44.2,50.,56.,62.,65.8):B.append((x-.32,x+.32,17.5,39.5,-.05,.26));B.append((x-.30,x+.30,15.75,18.5,.01,.30))
        for y in (18.5,23.5,28.5,33.5,37.8):B.append((43.2,66.8,y-.32,y+.32,-.05,.26))
        B.append((43.2,66.8,15.4,16.1,.01,.30));return B
    if name=='PublicRibs':return [q for p in layout['public_approach']['rib_footings'] for q in boxspecs(p,p['bearing_top']-.12)]
    if name=='ServiceSupports':return [q for p in layout['measured_supports'] if p['name'].startswith('ServicePier') for q in boxspecs(p,.17)]+[(43.4,64.8,40.95,41.65,-.10,.17)]
    return []

def create(name,V,F):
    m=b.data.meshes.new(name);m.from_pydata(V,[],[x[0] for x in F]);m.update();o=b.data.objects.new(name,m);b.context.collection.objects.link(o)
    assert len(m.polygons)==len(F) and all(len(p.vertices)==3 for p in m.polygons);return o

def hull(name,box):
    x,X,y,Y,z,Z=box;assert min(X-x,Y-y,Z-z)>1e-6
    V=[(a-PIV[0],-(c-PIV[1]),e-PIV[2]) for a,c,e in [(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]]
    m=b.data.meshes.new(name);m.from_pydata(V,[],[tuple(reversed(q)) for q in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]]);m.update();o=b.data.objects.new(name,m);b.context.collection.objects.link(o);return o

def bounds(V):return [[min(x[k] for x in V) for k in range(3)],[max(x[k] for x in V) for k in range(3)]]
def key(v):return tuple(math.floor(x*100) for x in v)
def one_to_one(expected,actual):
    bins=collections.defaultdict(list)
    for i,(V,U,mat) in enumerate(expected):bins[(mat,key(tuple(sum(v[k] for v in V)/3 for k in range(3))))].append(i)
    used=set();pe=ue=0.
    for V,U,mat in actual:
        q=key(tuple(sum(v[k] for v in V)/3 for k in range(3)));hit=None
        for delta in itertools.product((-1,0,1),repeat=3):
            for i in bins.get((mat,tuple(x+y for x,y in zip(q,delta))),[]):
                if i in used:continue
                A,B,_=expected[i]
                for perm in itertools.permutations(range(3)):
                    p=max(math.dist(V[k],A[perm[k]]) for k in range(3));uv=max(math.dist(U[k],B[perm[k]]) for k in range(3))
                    if p<.00002 and uv<.00002:hit=(i,p,uv);break
                if hit:break
            if hit:break
        assert hit,(mat,V,U);used.add(hit[0]);pe=max(pe,hit[1]);ue=max(ue,hit[2])
    assert len(used)==len(expected)==len(actual);return pe,ue

OUT.mkdir();records=[]
for p in man['parts']:
    path=SRC/p['file'];assert H(path)==p['sha256'];V,U,F=read_obj(path);assert len(V)==p['vertices'] and len(F)==p['triangles']
    # Original OBJ is authored in C1 coordinates, not native architecture
    # coordinates. FBX importer reflects Y; pre-reflect positions and winding
    # so final UE local mesh = original measured C1 XY with positive actor scale.
    V=[(x,-y,z) for x,y,z in V];F=[(tuple(reversed(v)),tuple(reversed(uv)),mat) for v,uv,mat in F]
    b.ops.object.select_all(action='SELECT');b.ops.object.delete(use_global=False)
    name='SM_W04_CivicUndercroft_'+p['name'];ob=create(name,V,F);m=ob.data
    mats=sorted({x[2] for x in F});assert set(mats)==set(p['material_slots'])
    for k in mats:
        mat=b.data.materials.get(k) or b.data.materials.new(k);mat.diffuse_color=colors[k];m.materials.append(mat)
    UV=m.uv_layers.new(name='UVMap')
    for poly,(vs,us,mat) in zip(m.polygons,F):
        assert tuple(poly.vertices)==vs;poly.material_index=mats.index(mat);poly.use_smooth=False
        for li,ui in zip(poly.loop_indices,us):UV.data[li].uv=U[ui]
    boxes=[q for q in collision_boxes(p['name']) if min(q[1]-q[0],q[3]-q[2],q[5]-q[4])>1e-6]
    for i,q in enumerate(boxes):hull('UCX_'+name+'_%03d'%i,q)
    for o in b.context.scene.objects:o.select_set(True)
    b.context.view_layer.objects.active=ob
    f=OUT/(name+'.fbx');b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
    b.ops.object.select_all(action='SELECT');b.ops.object.delete(use_global=False)
    # Keep material names exact on reread: clear orphan material data only in
    # this ephemeral Blender process, no existing scene/file opened.
    for mesh in list(b.data.meshes):
        if mesh.users==0:b.data.meshes.remove(mesh)
    for mat in list(b.data.materials):
        if mat.users==0:b.data.materials.remove(mat)
    b.ops.import_scene.fbx(filepath=str(f));objects=[o for o in b.context.scene.objects if o.type=='MESH'];main=[o for o in objects if o.name==name];assert len(main)==1
    ob=main[0];R=ob.rotation_euler.to_matrix();rot=max(abs(R[i][j]-(1 if i==j else 0)) for i in range(3) for j in range(3));print('FBX ACTUAL TRANSFORM',ob.name,tuple(ob.location),tuple(ob.rotation_euler),tuple(ob.scale),'rotation_matrix_error',rot,flush=True);assert ob.location.length<1e-6 and rot<1e-6 and max(abs(x-1) for x in ob.scale)<1e-6 and ob.data.uv_layers
    vv=[tuple(ob.matrix_world@v.co) for v in ob.data.vertices];M=ob.data;layer=M.uv_layers.active;actual=[]
    for q in M.polygons:
        assert len(q.vertices)==3;actual.append(([vv[i] for i in q.vertices],[tuple(layer.data[i].uv) for i in q.loop_indices],M.materials[q.material_index].name))
    expected=[([V[i] for i in vs],[U[i] for i in us],mat) for vs,us,mat in F];pe,ue=one_to_one(expected,actual)
    assert len(objects)==1+len(boxes)
    for i,q in enumerate(boxes):
        h=[o for o in objects if o.name=='UCX_'+name+'_%03d'%i];assert len(h)==1;h=h[0];bv=bounds([tuple(h.matrix_world@v.co) for v in h.data.vertices]);assert len(h.data.vertices)==8 and max(abs(x-y) for x,y in zip(bv[0]+bv[1],[q[0]-55,-(q[3]-28.5),q[4]-.3,q[1]-55,-(q[2]-28.5),q[5]-.3]))<.00002
    records.append({'name':name,'role':p['name'],'file':f.name,'sha256':H(f),'source_obj':p['file'],'source_obj_sha256':p['sha256'],'vertices':len(V),'triangles':len(F),'bounds_local_m':bounds(V),'pivot_source_m':[0,0,0],'material_slots':mats,'actual_FBXReread':'PASS','max_position_error_m':pe,'max_uv0_error_m':ue,'simple_ucx_count':len(boxes),'simple_ucx_boxes_c1_m':boxes,'collision_policy':'UCX_SIMPLE' if boxes else 'EXACT_COMPLEX_STATIC'})
    print('CIVIC FBX REREAD',name,len(F),'UCX',len(boxes),'errors',pe,ue,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'scope':'exact Blender FBX conversion/readback; no UE packages or map placement','v3_manifest_sha256':H(SRC/'manifest.json'),'v3_topology_sha256':H(SRC/'topology_uv_audit.json'),'common_pivot_c1_m':list(PIV),'source_to_ue_axis':{'x':1,'y':-1,'z':1,'meters_to_cm':100},'original_c1_obj_to_ue_axis':{'x':1,'y':1,'z':1,'meters_to_cm':100},'preexport_y_reflected':True,'parts':records},indent=2),encoding='utf-8');print('CIVIC UNDERCROFT FBX EXACT PASS',len(records))
