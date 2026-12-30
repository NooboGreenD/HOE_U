"""Opt-in StairStone candidate import. Staged source, not run without native build and handoff.
Only new independent packages; no original BP/mesh/accepted map writes. Actual geometry guard,
source effective collision proxy, delayed collider parity, transaction Undo/Redo before save.
"""
import unreal as u, os, time, math, json, hashlib, traceback
from pathlib import Path
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1','Exclusive handoff required'
BASE='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall'
SOURCE=BASE+'/BP_HOE_FortressWallSpline_Detailed'
VAR=SOURCE+'_StairStoneCandidate'
START='/Game/HOE/Maps/Forgebox_FortressWallDetailTest'
KIT=BASE+'/StairStoneCandidate';MAT=KIT+'/Materials';TXT=KIT+'/Textures';MESH=KIT+'/Meshes'
PROTO='/Game/HOE/Editor/Tools/TowerPrototype/'
ART=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\fortress_tower_gate_detail\04_StairStonePrep')
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);eal=u.EditorAssetLibrary
assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary;mse=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
w=ue.get_editor_world();assert w and START in w.get_path_name() and not level.is_in_play_in_editor()
api=u.HOEForgeboxFortressStairStoneAuthoring
assert not eal.does_asset_exist(VAR),'Refuse to replace candidate BP'
sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((ART/'FBX_Candidate/manifest.json').read_text());maps=json.loads((ART/'Maps_Candidate/manifest.json').read_text())
assert all(sha(p)==h for p,h in manifest['all_source_hashes'].items())
assert all(sha(ART/'Maps_Candidate'/n)==h for n,h in maps['sha256'].items())
keys=('CurvedTread4deg','StraightTread','RadialLanding','MiddlePlatform','Gate')
entries=[manifest['roles'][k] for k in keys]
assert entries[-1]['faces']==47724 and entries[-1]['reassigned_faces_by_role']=={'GateDecks':84,'GateStairs':12444}
old=[u.load_asset(PROTO+'SM_HOE_Tower_'+k+'_Proto') for k in keys[:-1]]+[u.load_asset(BASE+'/Meshes/SM_Fortress_GatehouseFinalLanding_Detailed_Compat')]
assert all(old)
for e in entries:assert sha(ART/'FBX_Candidate'/e['file'])==e['sha256'] and not eal.does_asset_exist(MESH+'/'+Path(e['file']).stem)
assert not eal.does_asset_exist(MAT+'/M_Fortress_StairStone_Candidate')
# Fresh throwaway world, preserve fixture package exactly. No existing level actor edited.
w=u.EditorLoadingAndSavingUtils.new_blank_map(False);assert w and ('Untitled' in w.get_path_name() or 'Transient' in w.get_path_name())
assert not level.is_in_play_in_editor()
new_assets=[]
def import_new(file,path,name,ui=None):
    assert file.is_file() and not eal.does_asset_exist(path+'/'+name)
    t=u.AssetImportTask()
    for k,v in (('filename',str(file)),('destination_path',path),('destination_name',name),('automated',True),('replace_existing',False),('save',False)):S(t,k,v)
    if ui:S(t,'options',ui)
    assets.import_asset_tasks([t]);a=u.load_asset(path+'/'+name);assert a;new_assets.append(a);return a

stone=assets.create_asset('M_Fortress_StairStone_Candidate',MAT,u.Material,u.MaterialFactoryNew());assert stone;new_assets.append(stone)
nodes={}
for i,k in enumerate(('BaseColor','NormalDX','ORM')):
    tex=import_new(ART/'Maps_Candidate'/('StairStone_'+k+'.png'),TXT,'T_Fortress_StairStone_'+k+'_Candidate')
    if k=='NormalDX':S(tex,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);S(tex,'srgb',False);S(tex,'flip_green_channel',False)
    elif k=='ORM':S(tex,'compression_settings',u.TextureCompressionSettings.TC_MASKS);S(tex,'srgb',False)
    else:S(tex,'srgb',True)
    n=ml.create_material_expression(stone,u.MaterialExpressionTextureSample,-700,200*i-250);S(n,'texture',tex)
    S(n,'sampler_type',getattr(u.MaterialSamplerType,{'BaseColor':'SAMPLERTYPE_COLOR','NormalDX':'SAMPLERTYPE_NORMAL','ORM':'SAMPLERTYPE_MASKS'}[k]));nodes[k]=n
for k,out,p in (('BaseColor','RGB','MP_BASE_COLOR'),('NormalDX','RGB','MP_NORMAL'),('ORM','R','MP_AMBIENT_OCCLUSION'),('ORM','G','MP_ROUGHNESS'),('ORM','B','MP_METALLIC')):
    assert ml.connect_material_property(nodes[k],out,getattr(u.MaterialProperty,p))
S(stone,'used_with_instanced_static_meshes',True);S(stone,'used_with_spline_meshes',True);ml.recompile_material(stone)

def slotname(s):return str(G(s,'material_slot_name'))
def xyz(v):return (v.x,v.y,v.z)
def bounds(m):
    b=m.get_bounding_box();return xyz(b.min)+xyz(b.max)
new=[]
for i,(k,e,b) in enumerate(zip(keys,entries,old)):
    ui=u.FbxImportUI()
    for n,v in (('import_mesh',True),('import_as_skeletal',False),('import_materials',False),('import_textures',False),('automated_import_should_detect_type',False),('mesh_type_to_import',u.FBXImportType.FBXIT_STATIC_MESH)):S(ui,n,v)
    d=G(ui,'static_mesh_import_data')
    for n,v in (('combine_meshes',True),('import_uniform_scale',1.),('convert_scene_unit',True),('auto_generate_collision',False),('vertex_color_import_option',u.VertexColorImportOption.REPLACE)):S(d,n,v)
    try:S(d,'build_nanite',False)
    except Exception:pass
    m=import_new(ART/'FBX_Candidate'/e['file'],MESH,Path(e['file']).stem,ui);assert isinstance(m,u.StaticMesh)
    assert max(abs(p-q) for p,q in zip(bounds(m),bounds(b)))<.25,(k,bounds(m),bounds(b))
    assert m.get_num_triangles(0)==b.get_num_triangles(0),(k,m.get_num_triangles(0),b.get_num_triangles(0))
    oldslots=G(b,'static_materials');rows=G(m,'static_materials')
    assert [slotname(x) for x in rows]==e['slots'],(k,[slotname(x) for x in rows],e['slots'])
    assert len(rows)==(7 if k=='Gate' else 1)
    if k=='Gate':assert [slotname(x) for x in oldslots]==e['slots'][:-1]
    for j,s in enumerate(rows):
        if slotname(s)=='StairStone':m.set_material(j,stone)
        else:
            assert k=='Gate' and slotname(s)==slotname(oldslots[j]);m.set_material(j,G(oldslots[j],'material_interface'))
    assert G(G(b,'body_setup'),'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    assert G(m,'complex_collision_mesh') is None
    proxy=G(b,'complex_collision_mesh') or b
    S(G(m,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);S(m,'complex_collision_mesh',proxy)
    assert G(m,'complex_collision_mesh')==proxy
    ns=mse.get_nanite_settings(m)
    if G(ns,'enabled'):S(ns,'enabled',False);mse.set_nanite_settings(m,ns,True)
    new.append(m);print('HOE STAIRSTONE IMPORT',k,'tris',m.get_num_triangles(0),'bounds',bounds(m),'slot count',len(rows),'collision proxy',proxy.get_name())

# Fresh duplicated BP, never mutate current Detailed. Native helper checks every
# actual LOD0 triangle-position key, exact material-role and collision pointer before edit.
variant=eal.duplicate_asset(SOURCE,VAR);assert variant and variant.get_path_name()==VAR+'.'+VAR.rsplit('/',1)[1]
u.BlueprintEditorLibrary.compile_blueprint(variant)
def checked(r):assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r;return r
print('HOE STAIRSTONE REFS BEFORE',checked(api.inspect_stair_stone_variant(variant,*new,False)))
print('HOE STAIRSTONE CONFIGURE',checked(api.configure_stair_stone_variant(variant,*new,False)))
print('HOE STAIRSTONE REFS AFTER',checked(api.inspect_stair_stone_variant(variant,*new,True)))
u.SystemLibrary.execute_console_command(w,'TRANSACTION UNDO');print('HOE STAIRSTONE UNDO',checked(api.inspect_stair_stone_variant(variant,*new,False)))
u.SystemLibrary.execute_console_command(w,'TRANSACTION REDO');print('HOE STAIRSTONE REDO',checked(api.inspect_stair_stone_variant(variant,*new,True)))

# Actual collision parity on separately spawned meshes, one delayed frame set.
fixtures=[]
for i,(a,b) in enumerate(zip(old,new)):
    pair=[]
    for j,m in enumerate((a,b)):
        p=V(i*12000,j*12000,0);actor=sub.spawn_actor_from_class(u.StaticMeshActor,p);actor.set_actor_location(p,False,True)
        c=actor.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(m);c.set_collision_profile_name('BlockAll')
        if i==4:actor.set_actor_scale3d(V(3,3500/1880,2500/1200))
        pair.append((actor,c.get_world_transform()))
    fixtures.append(pair)
control=sub.spawn_actor_from_class(u.StaticMeshActor,V(-12000,-10000,0));control.set_actor_location(V(-12000,-10000,0),False,True)
c=control.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll')

def trace(actor,p,q,capsule=False):
    ignore=[v for v in sub.get_all_level_actors() if v!=actor]
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    result=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args)
    h=result[1] if isinstance(result,tuple) else result
    return h.to_tuple() if h and h.to_tuple()[0] else None

def same(a,at,b,bt,p,q,capsule=False):
    ap,aq=at.transform_location(V(*p)),at.transform_location(V(*q));bp,bq=bt.transform_location(V(*p)),bt.transform_location(V(*q))
    x,y=trace(a,ap,aq,capsule),trace(b,bp,bq,capsule);assert (x is None)==(y is None),(p,q,x,y)
    if x and not capsule:assert abs((x[5]-ap).length()-(y[5]-bp).length())<.2,(p,q,x,y)
    return x

def validate():
    known=trace(control,V(-12000,-10000,150),V(-12000,-10000,-150));assert known and abs(known[5].z-50)<1.,'Physics control failed; do not save candidate'
    for i,((a,at),(b,bt)) in enumerate(fixtures):
        k=keys[i];bb=old[i].get_bounding_box();hits=0;N=0
        if i<4:
            for x in [bb.min.x+(bb.max.x-bb.min.x)*j/10 for j in range(1,10)]:
                for y in [bb.min.y+(bb.max.y-bb.min.y)*j/10 for j in range(1,10)]:
                    h=same(a,at,b,bt,(x,y,bb.max.z+100),(x,y,bb.min.z-100));hits+=h is not None;N+=1
            assert hits>10,(k,hits)
        else:
            scale=(3.,3500/1880,2500/1200)
            physical=lambda p:tuple(100*x/s for x,s in zip(p,scale))
            # Original verified central gate passage, edge classifications. Compare 324 true helical stair datums.
            for y in (-4.45,-2.,0.,2.,4.45):
                h=same(a,at,b,bt,physical((-14.3,y,1)),physical((14.3,y,1)),True);N+=1
                if abs(y)<=2:assert h is None
            def samples(mirror):
                for side in (-1,1):
                    for j in range(180 if side<0 else 144):
                        ang=-math.pi/2+(j+.5)*math.pi/18;z=(j+1)*.1625 if j<144 else 23.4+(j-143)*6.15/36
                        yield (6.9+1.96*math.sin(ang),mirror*(side*11.5+1.96*math.cos(ang)),z+.1)
            def count(sg):
                n=0
                for p in samples(sg):
                    q=(p[0],p[1],p[2]-.5);ap=at.transform_location(V(*physical(p)));aq=at.transform_location(V(*physical(q)));h=trace(a,ap,aq)
                    n+=bool(h and abs((h[5]-ap).length()-10)<1.)
                return n
            counts={sg:count(sg) for sg in (-1,1)};sg=max(counts,key=counts.get);assert counts[sg]==324,counts
            for p in samples(sg):
                h=same(a,at,b,bt,physical(p),physical((p[0],p[1],p[2]-.5)));assert h;hits+=1;N+=1
        print('HOE STAIRSTONE COLLISION PARITY',k,N,'probes',hits,'matching hits')
    # Save only independent candidate packages after all checks.
    checked(api.inspect_stair_stone_variant(variant,*new,True))
    for a in new_assets:assert eal.save_loaded_asset(a,False),a.get_path_name()
    assert eal.save_loaded_asset(variant,False)
    print('HOE STAIRSTONE CANDIDATE PASS',len(new),len(new_assets),VAR,'source and maps untouched')

u.EditorPythonScripting.set_keep_python_script_alive(True);when=time.monotonic();handle=None

def tick(dt):
    global handle
    if time.monotonic()-when<3.:return
    # Unregister BEFORE saving: Unreal save pumps nested Slate ticks.
    if handle is None:return
    h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
    try:validate()
    except Exception:print('HOE STAIRSTONE CANDIDATE FAIL NO SAVE',traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)

