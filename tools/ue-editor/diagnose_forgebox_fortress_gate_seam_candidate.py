"""Further opt-in gate 3cm seam source import, staged/unexecuted. Requires coordinated native build.
No mutation of existing StairStone, Detailed, original, showcase or variation maps.
"""
import unreal as u, os, time, math, json, hashlib, traceback
from pathlib import Path
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1'
BASE='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall';SOURCE=BASE+'/BP_HOE_FortressWallSpline_Detailed_StairStoneCandidate';VAR=BASE+'/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate'
START='/Game/HOE/Maps/Forgebox_FortressVariationQA';DEST=BASE+'/StairStoneSeamCandidate/Meshes';NAME='SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate'
ART=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\fortress_tower_gate_detail\04_StairStonePrep\GateSeamCandidate');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((ART/'manifest.json').read_text());file=ART/manifest['file'];assert sha(file)==manifest['sha256'] and manifest['target_triangles']==96 and manifest['moved_vertices']==32 and manifest['faces']==47724
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();mse=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
w=ue.get_editor_world();assert w and START in w.get_path_name() and not level.is_in_play_in_editor()
assert not eal.does_asset_exist(VAR) and not eal.does_asset_exist(DEST+'/'+NAME)
api=u.HOEForgeboxFortressGateSeamAuthoring
old=u.load_asset(BASE+'/StairStoneCandidate/Meshes/SM_Fortress_GatehouseFinalLanding_StairStoneCandidate');assert old
w=u.EditorLoadingAndSavingUtils.new_blank_map(False);assert w and ('Untitled' in w.get_path_name() or 'Transient' in w.get_path_name())
ui=u.FbxImportUI()
for n,v in (('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,n,v)
d=G(ui,'static_mesh_import_data')
for n,v in (('combine_meshes',True),('import_uniform_scale',1.),('convert_scene_unit',True),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE)):S(d,n,v)
try:S(d,'build_nanite',False)
except Exception:pass
imp=u.AssetImportTask()
for k,v in (('filename',str(file)),('destination_path',DEST),('destination_name',NAME),('automated',True),('replace_existing',False),('save',False),('options',ui)):S(imp,k,v)
assets.import_asset_tasks([imp]);new=u.load_asset(DEST+'/'+NAME);assert isinstance(new,u.StaticMesh)
assert new.get_num_triangles(0)==old.get_num_triangles(0)==47724
bounds=lambda m: tuple(getattr(v,k) for v in (m.get_bounding_box().min,m.get_bounding_box().max) for k in ('x','y','z'))
assert max(abs(x-y) for x,y in zip(bounds(new),bounds(old)))<.25
oslots,nslots=G(old,'static_materials'),G(new,'static_materials');assert len(oslots)==len(nslots)==7
for i,(a,b) in enumerate(zip(oslots,nslots)):
    assert G(a,'material_slot_name')==G(b,'material_slot_name');new.set_material(i,G(a,'material_interface'))
proxy=G(old,'complex_collision_mesh');assert proxy and proxy.get_name()=='SM_HOE_GatehouseFinalLanding_Proto'
S(G(new,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);S(new,'complex_collision_mesh',proxy);assert G(new,'complex_collision_mesh')==proxy
ns=mse.get_nanite_settings(new)
if G(ns,'enabled'):S(ns,'enabled',False);mse.set_nanite_settings(new,ns,True)
variant=eal.duplicate_asset(SOURCE,VAR);assert variant;u.BlueprintEditorLibrary.compile_blueprint(variant)
def checked(r):assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r;return r
print('HOE GATE SEAM REFS BEFORE',checked(api.inspect_gate_seam_variant(variant,new,False)))
# No asset or map save. Read-only graph, transient render mesh copies.
print('HOE ROOF CONSTRUCTION GRAPH',checked(api.inspect_construction_graph(variant)))
try:
    from editor_toolset.toolsets.blueprint import BlueprintTools
    graph=BlueprintTools.get_graph(variant,'UserConstructionScript')
    print('HOE ROOF AVAILABLE NODE TYPES',BlueprintTools.find_node_types(graph,'PruneVerifiedRoofTreads'),BlueprintTools.find_node_types(graph,'Prune Verified Roof Treads'))
    print('HOE ROOF SELF NODE TYPES',BlueprintTools.find_node_types(graph,'Self'))
except Exception as exc:print('HOE ROOF GRAPH API DIAGNOSTIC',repr(exc))
from collections import Counter
req=u.GeometryScriptMeshReadLOD();req.set_editor_property('lod_type',u.GeometryScriptLODType.RENDER_DATA);req.set_editor_property('lod_index',0)
opts=u.GeometryScriptCopyMeshFromAssetOptions();opts.set_editor_property('request_tangents',False)
def mesh_rows(m):
    dyn=u.DynamicMesh()
    r=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(m,dyn,opts,req,False) if hasattr(u,'GeometryScript_AssetUtils') and hasattr(u.GeometryScript_AssetUtils,'copy_mesh_from_static_mesh_v2') else u.GeometryScriptLibrary_StaticMeshFunctions.copy_mesh_from_static_mesh_v2(m,dyn,opts,req,False)
    print('HOE DYNAMIC COPY',r, 'count',dyn.get_triangle_count(), 'query', [n for n in dir(dyn) if 'triangle' in n and ('position' in n or 'material' in n)])
    assert dyn.get_triangle_count()==47724
    rows=[]
    for i in range(dyn.get_triangle_count()):
        p=dyn.get_triangle_positions(i);mat=dyn.get_triangle_material_id(i)
        assert len(p)==4 and p[0] and len(mat)==2 and mat[1],(i,p,mat)
        rows.append((mat[0],[(float(v.x),float(v.y),float(v.z)) for v in p[1:]]))
    return rows
try:
    x,y=mesh_rows(old),mesh_rows(new)
    sy=3500./1880.;counts=Counter();moved=Counter()
    def selected(vs):return any(all(314.98<=r*x*3<=384.02 and 1749.98<=s*y*sy<=1873.02 and 2299.98<=z*2500/1200<=2500.02 for x,y,z in vs) for r in (-1,1) for s in (-1,1))
    def key(m,vs):return (m,tuple(sorted(tuple(math.floor(q*20+.5) for q in v) for v in vs)))
    match=Counter();actual=Counter(key(m,v) for m,v in y)
    for m,vs in x:
        if selected(vs):
            counts[m]+=1
            if m==0:
                vs=[(a,math.copysign(1870/sy,b),c) if abs(abs(b*sy)-1873)<.02 else (a,b,c) for a,b,c in vs];moved[m]+=1
        match[key(m,vs)]+=1
    print('HOE GATE ACTUAL RENDER TRIANGLE DIAGNOSTIC coordinate counts',counts,'Ashlar predicate',moved,'expected-only',sum((match-actual).values()),'actual-only',sum((actual-match).values()))
    print('HOE GATE DIFF SAMPLE',list((match-actual).items())[:12],list((actual-match).items())[:12])
    report=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\GateSeam_ActualTriangleDiagnostic.json');assert not report.exists();report.write_text(json.dumps({'counts_by_slot':counts,'moved':moved,'expected_only':sum((match-actual).values()),'actual_only':sum((actual-match).values()),'expected_sample':list((match-actual).items())[:12],'actual_sample':list((actual-match).items())[:12]},indent=2))
except Exception:print('HOE GATE TRIANGLE DIAGNOSTIC FAIL',traceback.format_exc())
print('HOE GATE DIAGNOSTIC COMPLETE NO SAVE')