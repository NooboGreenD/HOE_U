"""Independent exact C1-aligned undercroft FBX importer/readback, no actor/map placement.
Explicit root-exclusive editor slot required. Save new packages only after all
19 meshes RenderData/triangles/material/metric UV and collision settings pass.
"""
import unreal as u,os,json,hashlib,math,itertools,collections
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');SRC=D/'CivicUndercroftFBXV3_C1Aligned';OBJ=D/'CivicUndercroftSourceV3'
H=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert os.environ.get('HOE_CIVIC_UNDERCROFT_C1ALIGNED_IMPORT_AUTHORIZED')=='1'
MODE=os.environ.get('HOE_CIVIC_UNDERCROFT_C1ALIGNED_IMPORT_MODE');assert MODE in ('IMPORT','READBACK')
OUT=Path(os.environ['HOE_CIVIC_UNDERCROFT_C1ALIGNED_IMPORT_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap');old=H(FILE);assert old==os.environ['HOE_CIVIC_UNDERCROFT_C1ALIGNED_IMPORT_EXPECTED_MAP_SHA256'].lower()
assert H(SRC/'manifest.json')==os.environ['HOE_CIVIC_UNDERCROFT_C1ALIGNED_IMPORT_EXPECTED_FBX_MANIFEST_SHA256'].lower()
assert H(OBJ/'manifest.json')=='94be972e227c1ea5baff40212e4eca35b086cd4621a818eb41e18b0b61529d5a'
assert H(OBJ/'topology_uv_audit.json')=='26701dda559002420a5d388601cd89dec530a738d10015763da456df62849978'
man=json.loads((SRC/'manifest.json').read_text());assert man['v3_manifest_sha256']==H(OBJ/'manifest.json') and man['v3_topology_sha256']==H(OBJ/'topology_uv_audit.json') and len(man['parts'])==19
assert man['common_pivot_c1_m']==[55,28.5,.30] and man['source_to_ue_axis']=={'x':1,'y':-1,'z':1,'meters_to_cm':100}
assert man['original_c1_obj_to_ue_axis']=={'x':1,'y':1,'z':1,'meters_to_cm':100} and man['preexport_y_reflected'] is True
for p in man['parts']:
    assert H(SRC/p['file'])==p['sha256'] and H(OBJ/p['source_obj'])==p['source_obj_sha256'] and p['actual_FBXReread']=='PASS' and max(p['max_position_error_m'],p['max_uv0_error_m'])<.00002 and p['pivot_source_m']==[0,0,0]
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
labels=sorted(a.get_actor_label() for a in sub.get_all_level_actors());assert len(labels)==int(os.environ['HOE_CIVIC_UNDERCROFT_C1ALIGNED_IMPORT_EXPECTED_ACTORS'])
e=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/CivicUndercroftC1AlignedV3';FOLDER=BASE+'/Meshes'
if MODE=='IMPORT':assert not(e.does_directory_exist(BASE) and e.list_assets(BASE,recursive=True)),'Existing independent U1 package: stop; never overwrite'
else:assert e.does_directory_exist(BASE) and len(e.list_assets(BASE,recursive=True))==19
# Existing exact read-only materials. V3 has no wooden component/slot; do not
# introduce wood into large stone structural elements. World-aligned maps retain
# physical scale; distinct existing civic cut ashlar for voussoirs/guards.
MBASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/'
paths={'Ashlar':MBASE+'StreetLookdev/Materials/M_W04_Pilot_FoundationStone','ArchVoussoir':MBASE+'UpperCivicHall/Materials/M_W04_CivicAshlar','Paving':MBASE+'StreetLookdev/Materials/M_W04_Pilot_SidewalkPaver','GuardStone':MBASE+'UpperCivicHall/Materials/M_W04_CivicAshlar'}
mats={k:u.load_asset(v) for k,v in paths.items()};assert all(isinstance(m,u.MaterialInterface) for m in mats.values())

def imp(p):
    n=p['name'];assert not e.does_asset_exist(FOLDER+'/'+n)
    opts=u.FbxImportUI()
    for k,v in [('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)]:S(opts,k,v)
    d=G(opts,'static_mesh_import_data')
    for k,v in [('combine_meshes',True),('import_uniform_scale',100.),('auto_generate_collision',False),('one_convex_hull_per_ucx',True),('remove_degenerates',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE),('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),('build_nanite',False)]:S(d,k,v)
    t=u.AssetImportTask()
    for k,v in [('filename',str(SRC/p['file'])),('destination_path',FOLDER),('destination_name',n),('automated',True),('replace_existing',False),('save',False),('options',opts),('factory',u.FbxFactory())]:S(t,k,v)
    assets.import_asset_tasks([t]);m=u.load_asset(FOLDER+'/'+n);assert isinstance(m,u.StaticMesh),(n,G(t,'imported_object_paths'));return m

def expected(p):
    V=[];U=[];F=[];mat=None
    for line in (OBJ/p['source_obj']).open(encoding='utf-8'):
        t=line.split()
        if not t:continue
        if t[0]=='v':x,y,z=map(float,t[1:4]);V.append((100*x,100*y,100*z))
        elif t[0]=='vt':U.append(tuple(map(float,t[1:3])))
        elif t[0]=='usemtl':mat=t[1]
        elif t[0]=='f':
            q=[s.split('/') for s in t[1:]];assert len(q)==3 and mat in mats
            F.append(([V[int(v[0])-1] for v in q],[U[int(v[1])-1] for v in q],mat))
    assert len(F)==p['triangles'];return V,F

def setup(m,p):
    ns=smes.get_nanite_settings(m)
    if G(ns,'enabled'):S(ns,'enabled',False);smes.set_nanite_settings(m,ns,True)
    b=smes.get_lod_build_settings(m,0);k=None
    for q in ('use_full_precision_u_vs','use_full_precision_uvs'):
        try:S(b,q,True);assert G(b,q);k=q;break
        except Exception:pass
    assert k;smes.set_lod_build_settings(m,0,b)
    slots=G(m,'static_materials');ids=[]
    for i,slot in enumerate(slots):
        names=(str(G(slot,'material_slot_name')),str(G(slot,'imported_material_slot_name')));n=next((x for x in names if x in p['material_slots']),None);assert n,(p['name'],names,p['material_slots']);ids.append(n);m.set_material(i,mats[n])
    assert len(ids)==len(set(ids)) and set(ids)==set(p['material_slots'])
    S(m,'lod_for_collision',0);bs=G(m,'body_setup');assert bs
    if p['collision_policy']=='UCX_SIMPLE':
        assert p['simple_ucx_count']>0;S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
    else:
        assert p['collision_policy']=='EXACT_COMPLEX_STATIC' and p['simple_ucx_count']==0
        smes.remove_collisions(m);S(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)

def collision(m,p):
    bs=G(m,'body_setup');assert bs;actual=G(bs,'collision_trace_flag')
    if p['collision_policy']=='UCX_SIMPLE':
        assert actual==u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX
        # Must inspect actual convex hulls; no fallback to one huge box or no
        # collision. Expected hull AABBs from authored exact measured UCX boxes.
        agg=G(bs,'agg_geom');hulls=G(agg,'convex_elems');assert len(hulls)==p['simple_ucx_count'],(p['name'],len(hulls),p['simple_ucx_count'])
        exp=[]
        for x,X,y,Y,z,Z in p['simple_ucx_boxes_c1_m']:exp.append((100*(x-55),100*(y-28.5),100*(z-.30),100*(X-55),100*(Y-28.5),100*(Z-.30)))
        # Engine 5.8 native GeometryScript API converts actual BodySetup
        # aggregate shapes (including convex transforms) into separated meshes.
        # FKConvexElem VertexData lacks EditAnywhere and is not Python-reflected.
        # Use actual collision triangles, not a count-only waiver.
        sc=u.GeometryScript_Collision.get_simple_collision_from_static_mesh(m)
        n=sc.get_simple_collision_shape_count() if hasattr(sc,'get_simple_collision_shape_count') else u.GeometryScript_Collision.get_simple_collision_shape_count(sc)
        assert n==len(exp)==len(hulls)
        cd=u.DynamicMesh();u.GeometryScript_Primitives.append_simple_collision_shapes(cd,u.GeometryScriptPrimitiveOptions(),u.Transform(),sc,u.GeometryScriptSimpleCollisionTriangulationOptions())
        assert cd.get_triangle_count()==12*n,(p['name'],'actual simple collision triangles',cd.get_triangle_count(),n)
        # Each actual hull is appended as independent topology (native
        # ConvertSimpleCollisionToDynamicMeshes + AppendPrimitiveMesh). Use
        # vertex-index connectivity, never coordinate weld touching hulls.
        vertex_to_tri=collections.defaultdict(list);tri_ids=[];tri_pos=[]
        for i in range(cd.get_triangle_count()):
            v=cd.get_triangle_indices(i);assert len(v)==2 and any(x is True for x in v),(i,v)
            ids=next(x for x in v if hasattr(x,'x') and hasattr(x,'y') and hasattr(x,'z'));ids=(ids.x,ids.y,ids.z);tri_ids.append(ids)
            t=cd.get_triangle_positions(i);assert len(t)==4 and t[0];tri_pos.append([(x.x,x.y,x.z) for x in t[1:]])
            for k in ids:vertex_to_tri[k].append(i)
        remaining=set(range(len(tri_ids)));groups=[]
        while remaining:
            seed=remaining.pop();stack=[seed];g=[seed]
            while stack:
                for v in tri_ids[stack.pop()]:
                    for i in vertex_to_tri[v]:
                        if i in remaining:remaining.remove(i);stack.append(i);g.append(i)
            groups.append(g)
        assert len(groups)==n,(p['name'],'actual connected hull components',len(groups),n)
        used=set();err=0.
        for g in groups:
            pts=[q for i in g for q in tri_pos[i]];unique={tuple(round(x,5) for x in q) for q in pts};assert len(g)==12 and len(unique)==8,(p['name'],len(g),len(unique))
            now=tuple(fn(v[k] for v in pts) for fn in (min,max) for k in range(3))
            cand=next(((i,max(abs(x-y) for x,y in zip(now,q))) for i,q in enumerate(exp) if i not in used and max(abs(x-y) for x,y in zip(now,q))<.10),None);assert cand,(p['name'],now)
            q=exp[cand[0]];corners=list(itertools.product(*[(q[k],q[k+3]) for k in range(3)]))
            assert all(min(math.dist(v,c) for c in corners)<.10 for v in unique)
            assert all(min(math.dist(v,c) for v in unique)<.10 for c in corners)
            used.add(cand[0]);err=max(err,cand[1])
        assert len(used)==len(exp);return {'policy':'UCX_SIMPLE','convex_count':len(hulls),'actual_collision_triangles':cd.get_triangle_count(),'actual_independent_hull_components':len(groups),'max_hull_bounds_error_cm':err}
    assert actual==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    return {'policy':'EXACT_COMPLEX_STATIC','collision_lod':G(m,'lod_for_collision'),'render_triangles':m.get_num_triangles(0)}

uv_convention=None

def validate(m,p):
    global uv_convention
    assert not G(smes.get_nanite_settings(m),'enabled')
    bs=smes.get_lod_build_settings(m,0);ok=False
    for k in ('use_full_precision_u_vs','use_full_precision_uvs'):
        try:ok=bool(G(bs,k));break
        except Exception:pass
    assert ok
    slots=G(m,'static_materials');ids=[]
    for i,s in enumerate(slots):
        n=next((t for t in (str(G(s,'material_slot_name')),str(G(s,'imported_material_slot_name'))) if t in p['material_slots']),None);assert n and G(s,'material_interface')==mats[n] and m.get_material(i)==mats[n];ids.append(n)
    assert len(ids)==len(set(ids)) and set(ids)==set(p['material_slots'])
    V,F=expected(p);bb=m.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];target=[fn(v[k] for v in V) for fn in (min,max) for k in range(3)];be=max(abs(x-y) for x,y in zip(actual,target));assert be<.03,(p['name'],actual,target)
    req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0)
    o=u.GeometryScriptCopyMeshFromAssetOptions();S(o,'request_tangents',False);dm=u.DynamicMesh();u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(m,dm,o,req,False)
    assert dm.get_triangle_count()==m.get_num_triangles(0)==len(F)==p['triangles']
    def key(V):return tuple(math.floor(sum(v[k] for v in V)/3) for k in range(3))
    bins=collections.defaultdict(list)
    for i,(V,Q,mat) in enumerate(F):bins[(mat,key(V))].append(i)
    used=set();pe=ue0=0.
    for i in range(len(F)):
        t=dm.get_triangle_positions(i);assert len(t)==4 and t[0];V=[(v.x,v.y,v.z) for v in t[1:]]
        mid=dm.get_triangle_material_id(i);assert len(mid)==2 and mid[1] and mid[0]<len(ids);mat=ids[mid[0]]
        q=dm.get_triangle_u_vs(0,i);Q=[(v.x,v.y) for v in q if isinstance(v,u.Vector2D)];assert len(Q)==3 and any(v is True for v in q)
        center=key(V);found=None
        # FBX engine convention may flip V. A single global exact convention
        # must fit all numeric UV0 corners; no per-part/triangle model fitting.
        for d in itertools.product((-1,0,1),repeat=3):
            for k in bins.get((mat,tuple(x+y for x,y in zip(center,d))),[]):
                if k in used:continue
                P,T,_=F[k]
                for perm in itertools.permutations(range(3)):
                    pp=max(math.dist(V[j],P[perm[j]]) for j in range(3))
                    if pp>=.03:continue
                    for mode in ([uv_convention] if uv_convention else ['IDENTITY','FBX_V_FLIP']):
                        tt=[T[j] if mode=='IDENTITY' else (T[j][0],1-T[j][1]) for j in perm]
                        uv=max(math.dist(Q[j],tt[j]) for j in range(3))
                        if uv<.00010:found=(k,pp,uv,mode);break
                    if found:break
                if found:break
            if found:break
        assert found,('RenderData exact geometry/material/UV mismatch',p['name'],i,V,Q,mat,uv_convention)
        used.add(found[0]);pe=max(pe,found[1]);ue0=max(ue0,found[2]);uv_convention=found[3]
    assert len(used)==len(F)
    return {'asset':m.get_path_name(),'bounds_cm':actual,'bounds_error_cm':be,'actual_render_triangles':len(F),'actual_uv0_corners':3*len(F),'max_render_position_error_cm':pe,'max_uv0_error_m':ue0,'uv_convention':uv_convention,'material_slots':{k:mats[k].get_path_name() for k in ids},'collision':collision(m,p)}
new=[];report={}
for p in man['parts']:
    if MODE=='IMPORT':m=imp(p);new.append(m);setup(m,p)
    else:m=u.load_asset(FOLDER+'/'+p['name']);assert isinstance(m,u.StaticMesh)
    report[p['name']]=validate(m,p);print('CIVIC UNDERCROFT RENDERDATA PASS',p['name'],report[p['name']]['actual_render_triangles'],report[p['name']]['collision'])
assert H(FILE)==old and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
if MODE=='IMPORT':
    assert os.environ.get('HOE_CIVIC_UNDERCROFT_C1ALIGNED_ASSET_SAVE_AUTHORIZED')=='1','no asset save without distinct permission'
    for m in new:assert e.save_loaded_asset(m,False),m.get_path_name()
assert H(FILE)==old and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'status':'PASS','mode':MODE,'asset_destination':BASE,'map_sha256':old,'actor_count':len(labels),'actor_changes':0,'map_saved':False,'fbx_manifest_sha256':H(SRC/'manifest.json'),'parts':report,'asset_packages_saved':len(new),'scope':'new asset import/readback only; actual placement and collision traces pending'},indent=2),encoding='utf-8');print('CIVIC UNDERCROFT IMPORT/READBACK PASS',MODE,len(report))
