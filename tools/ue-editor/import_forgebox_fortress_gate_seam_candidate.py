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
print('HOE GATE SEAM CONFIGURE',checked(api.configure_gate_seam_variant(variant,new,False)))
print('HOE GATE SEAM REFS AFTER',checked(api.inspect_gate_seam_variant(variant,new,True)))
u.SystemLibrary.execute_console_command(w,'TRANSACTION UNDO');print('HOE GATE SEAM UNDO',checked(api.inspect_gate_seam_variant(variant,new,False)))
u.SystemLibrary.execute_console_command(w,'TRANSACTION REDO');print('HOE GATE SEAM REDO',checked(api.inspect_gate_seam_variant(variant,new,True)))
# Inspect actual construction graph for future persistent roof hook. This is read-only.
print('HOE ROOF CONSTRUCTION GRAPH',checked(api.inspect_construction_graph(variant)))
fixtures=[]
for i,m in enumerate((old,new)):
    p=V(0,i*12000,0);a=sub.spawn_actor_from_class(u.StaticMeshActor,p);a.set_actor_location(p,False,True);a.set_actor_scale3d(V(3,3500/1880,2500/1200));c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(m);c.set_collision_profile_name('BlockAll');fixtures.append((a,c.get_world_transform()))
(a,at),(b,bt)=fixtures
scale=(3.,3500/1880,2500/1200);physical=lambda p:tuple(100*x/s for x,s in zip(p,scale))
def trace(actor,p,q,capsule=False):
    ignore=[v for v in sub.get_all_level_actors() if v!=actor];args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args);h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None

def same(p,q,capsule=False):
    p,q=physical(p),physical(q);ap,aq=at.transform_location(V(*p)),at.transform_location(V(*q));bp,bq=bt.transform_location(V(*p)),bt.transform_location(V(*q));x,y=trace(a,ap,aq,capsule),trace(b,bp,bq,capsule)
    assert (x is None)==(y is None),(p,q,x,y)
    if x and not capsule:assert abs((x[5]-ap).length()-(y[5]-bp).length())<.2
    return x

def validate():
    for y in (-4.45,-2.,0.,2.,4.45):
        h=same((-14.3,y,1.),(14.3,y,1.),True)
        if abs(y)<=2:assert h is None
    # 324 verified helical datums, plus threshold landing floor and side guard probes.
    def samples(sg):
        for side in (-1,1):
            for i in range(180 if side<0 else 144):
                ang=-math.pi/2+(i+.5)*math.pi/18;z=(i+1)*.1625 if i<144 else 23.4+(i-143)*6.15/36
                yield (6.9+1.96*math.sin(ang),sg*(side*11.5+1.96*math.cos(ang)),z+.1)
    def count(sg):
        n=0
        for p in samples(sg):
            q=(p[0],p[1],p[2]-.5);ap,aq=at.transform_location(V(*physical(p))),at.transform_location(V(*physical(q)));h=trace(a,ap,aq);n+=bool(h and abs((h[5]-ap).length()-10)<1.)
        return n
    counts={sg:count(sg) for sg in (-1,1)};sg=max(counts,key=counts.get);assert counts[sg]==324
    for p in samples(sg):assert same(p,(p[0],p[1],p[2]-.5))
    n=0
    for side in (-1,1):
        for y in (17.55,18.05,18.2,18.65,18.71):
            for x in (-3.5,0,3.5):
                same((x,side*y,25.5),(x,side*y,22.5));n+=1
    checked(api.inspect_gate_seam_variant(variant,new,True));assert eal.save_loaded_asset(new,False) and eal.save_loaded_asset(variant,False)
    print('HOE GATE SEAM CANDIDATE PASS',324,'stair datums',n,'threshold probes, exact proxy, source unchanged',VAR)

u.EditorPythonScripting.set_keep_python_script_alive(True);when=time.monotonic();handle=None

def tick(dt):
    global handle
    if time.monotonic()-when<3.:return
    if handle is None:return
    h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
    try:validate()
    except Exception:print('HOE GATE SEAM CANDIDATE FAIL NO SAVE',traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)
