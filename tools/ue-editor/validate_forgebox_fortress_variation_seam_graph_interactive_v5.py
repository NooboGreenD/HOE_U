"""Candidate-only manual prune/Undo/Redo and optional persistent graph hook.
Requires exact seam map/class, native gate trim verified and new isolated package saved.
Never writes original maps/BPs. Fails closed if construction physics unavailable.
"""
import unreal as u, os, re, math, time, json, traceback
from collections import Counter
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as B, _get_node_type_id
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1'
BASE='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall';VAR=BASE+'/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';TEST='/Game/HOE/Maps/Forgebox_FortressVariationSeamQA'
OUT=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationSeamQA_PruneProof.json');assert not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);eal=u.EditorAssetLibrary
w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
variant=u.load_asset(VAR);gate=u.load_asset(BASE+'/StairStoneSeamCandidate/Meshes/SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate');assert variant and gate
A=u.HOEForgeboxFortressGateSeamAuthoring;R=u.HOEForgeboxFortressRoofPrune

def checked(r):
    assert isinstance(r,str) or r is True or (isinstance(r,tuple) and r[0] is True),r
    return r
print('HOE SEAM READBACK',checked(A.inspect_gate_seam_variant(variant,gate,True)))
G=lambda o,n:o.get_editor_property(n);V=u.Vector
# Exact Unreal BP authored property name first; same tested fallback as map builder.
def bp_prop(a,n,v=None):
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:a.set_editor_property(key,v,notify_mode=u.PropertyAccessChangeNotifyMode.ALWAYS)
            result=a.get_editor_property(key)
            print('HOE BP REFLECTED PROPERTY',n,key,result)
            return result
        except Exception as e:last=e
    raise last

# Do not identify a re-instanced editor actor by label or transient wrapper identity.
ROUTE=((0,0,0),(8000,0,0),(16000,600,200),(23000,2200,800),(30000,-1200,300),(37000,-2800,-200),(45500,-1000,900),(52000,1400,400))
def main():
    found=[];seen=[]
    for a in sub.get_all_level_actors():
        c=a.get_class().get_path_name();loc=a.get_actor_location();seen.append((a.get_actor_label(),c,[loc.x,loc.y,loc.z]))
        if c!=VAR+'.'+VAR.rsplit('/',1)[1]+'_C' or loc.length()>.05:continue
        ss=a.get_components_by_class(u.SplineComponent)
        if len(ss)!=1 or ss[0].get_number_of_spline_points()!=len(ROUTE):continue
        if all((ss[0].get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)-V(*p)).length()<.05 for i,p in enumerate(ROUTE)):found.append(a)
    assert len(found)==1,('exact candidate class/local route at origin must be unique',seen)
    return found[0]

def comp(a,n):
    c,=[x for x in a.get_components_by_class(u.InstancedStaticMeshComponent) if x.get_name()==n];return c

def k(t):return tuple(round(float(x),4) for x in (t.translation.x,t.translation.y,t.translation.z,t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w,t.scale3d.x,t.scale3d.y,t.scale3d.z))
def contents(a):
    out=Counter()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        m=G(c,'static_mesh')
        if m is None or c.get_name()=='ModularTreads':continue
        base=(m.get_path_name(),str(c.get_collision_enabled()),str(c.get_collision_profile_name()),k(c.get_world_transform()))
        if isinstance(c,u.InstancedStaticMeshComponent):
            for i in range(c.get_instance_count()):out[base+(k(c.get_instance_transform(i,True)),)]+=1
        elif isinstance(c,u.SplineMeshComponent):
            xyz=lambda v:(round(v.x,3),round(v.y,3),round(v.z,3))
            out[base+(xyz(c.get_start_position()),xyz(c.get_end_position()),xyz(c.get_start_tangent()),xyz(c.get_end_tangent()),round(c.get_start_roll(),5),round(c.get_end_roll(),5))]+=1
        else:out[base]+=1
    return out

def treadset(a):
    c=comp(a,'ModularTreads');return Counter(k(c.get_instance_transform(i,True)) for i in range(c.get_instance_count()))
def counts(a):return sum(treadset(a).values())
def same(a,expected):assert treadset(a)==expected and contents(a)==other,('Exact generated survivor or surrounding geometry changed',counts(a),sum(expected.values()))

def graph_state():
    graph=B.get_graph(variant,'UserConstructionScript');nodes=B.find_nodes(graph);rows={}
    for n in nodes:
        slots=[]
        for p in n.list_all_pins():
            slots.append((str(p.get_pin_name()),str(p.get_pin_direction()),str(p.get_pin_type_display_string()),str(p.get_pin_value()),tuple(sorted((q.get_owning_node().get_name(),str(q.get_pin_name())) for q in p.list_connected_pins()))))
        rows[n.get_name()]=(n.get_class().get_name(),tuple(slots))
    return graph,{n.get_name():n for n in nodes},rows

def pin(n,name):
    p,=[p for p in n.list_all_pins() if str(p.get_pin_name()).lower()==name.lower()];return p

def pin_key(p):return (p.get_owning_node().get_name(),str(p.get_pin_name()))

def connect(a,b):
    assert a.try_create_connection(b) and pin_key(b) in [pin_key(x) for x in a.list_connected_pins()],(pin_key(a),pin_key(b))

def wire():
    graph,nodes,before=graph_state();entry=nodes['K2Node_FunctionEntry_0'];first=nodes['K2Node_CallFunction_87'];template=nodes['K2Node_ExecutionSequence_0']
    assert 'SetClosedLoop' in first.get_node_title();e=pin(entry,'then');f=pin(first,'execute');assert [pin_key(x) for x in e.list_connected_pins()]==[pin_key(f)],([pin_key(x) for x in e.list_connected_pins()],pin_key(f))
    assert not any('PruneVerifiedRoofTreads' in n.get_node_title() for n in nodes.values())
    exists=B.find_node_types(graph,'PruneVerifiedRoofTreads');assert exists==['HOE|Forgebox|Fortress|PruneVerifiedRoofTreads']
    xpos=entry.get_node_pos();pos=u.IntPoint(xpos.x+160,xpos.y-260)
    with u.ScopedEditorTransaction('HOE: Candidate construction roof support prune'):
        variant.modify()
        seq_id=_get_node_type_id(template); menu=B.find_node_types(graph,template.get_node_title()); print('HOE GRAPH SEQUENCE PALETTE',seq_id,menu)
        if seq_id not in menu:
            tail=seq_id.rsplit('|',1)[-1]; candidates=[x for x in menu if x.rsplit('|',1)[-1]==tail]; assert len(candidates)==1,(seq_id,candidates);seq_id=candidates[0]
        seq=B.create_node(graph,seq_id,pos)
        prune=B.create_node(graph,exists[0],u.IntPoint(pos.x+300,pos.y+180),u.HOEForgeboxFortressRoofPrune.static_class())
        assert seq.get_class().get_name()=='K2Node_ExecutionSequence' and prune.get_class().get_name()=='K2Node_CallFunction'
        e.break_single_pin_link(f);assert not e.list_connected_pins() and not f.list_connected_pins()
        connect(e,pin(seq,'execute'));connect(pin(seq,'then_0'),f);connect(pin(seq,'then_1'),pin(prune,'execute'))
        assert pin(prune,'bApply').set_pin_value('true')
        # Runtime helper now declares DefaultToSelf="Wall"; keep the Wall input implicit self.
        assert not pin(prune,'Wall').list_connected_pins()
    graph,nodes2,after=graph_state();new_names=set(after)-set(before);assert new_names=={seq.get_name(),prune.get_name()};assert set(before)<=set(after)
    for n in before:
        if n not in (entry.get_name(),first.get_name()):assert before[n]==after[n],('Unrelated existing graph node changed',n)
    # The only edited old links are entry.then and first.execute. Preserve all other pin fields/defaults.
    for n,pname in ((entry.get_name(),'then'),(first.get_name(),'execute')):
        c,old=before[n];cc,new=after[n];assert c==cc and len(old)==len(new)
        for a,b in zip(old,new):
            assert a==b if a[0]!=pname else a[:-1]==b[:-1],('Unexpected old pin other than link changed',n,a,b)
    print('HOE PERSISTENT HOOK GRAPH EXACT',len(before),'old nodes, new',sorted(new_names),checked(A.inspect_gate_seam_variant(variant,gate,True)))
    # Compile outside the graph-only transaction; actor reinstancing must not enter Undo record.
    B.compile_blueprint(variant)
    return before,after

phase=0;when=time.monotonic();handle=None;busy=False;data={};other=None;original=None;expected=None;before_graph=None;after_graph=None
# Explicitly open the candidate Blueprint editor (interactive session, not silent graph tab context).
asset_editor=u.get_editor_subsystem(u.AssetEditorSubsystem);assert asset_editor.open_editor_for_assets([variant])
u.EditorPythonScripting.set_keep_python_script_alive(True)
def nextphase():
    global phase,when
    phase+=1;when=time.monotonic()

def tick(dt):
    global phase,when,handle,busy,other,original,expected,before_graph,after_graph
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        a=main()
        if phase==0:
            other=contents(a);original=treadset(a);assert counts(a)==2140 and comp(a,'ModularObservationRoofs').get_instance_count()==8
            data['preview']=str(checked(A.apply_roof_prune_transaction(a,False)));same(a,original)
            data['apply']=str(checked(A.apply_roof_prune_transaction(a,True)));expected=treadset(a);assert sum(expected.values())==2132 and sum((original-expected).values())==8 and not (expected-original);same(a,expected)
            data['repeated']=str(checked(A.apply_roof_prune_transaction(a,True)));same(a,expected)
            # Prior manual transaction Redo was explicitly observed to reconstruct
            # all 2140 old instances. Record that limitation and test graph-level
            # persistence separately; never label manual Redo as PASS.
            data['manual_redo']='FAIL in prior actual session: construction rebuilt 2140; graph hook required'
            print('HOE MANUAL PRUNE EXACT',data['preview'],data['apply'],data['repeated'])
            assert bp_prop(a,'WallHeightCm',2500.)==2500.
            phase=3;when=time.monotonic()
        elif phase==3:
            same(a,original);before_graph,after_graph=wire();nextphase()
        elif phase==4:
            # Compilation should regenerate the actor, proving true construction execution.
            same(a,expected);data['after_compile']=2132
            data['roof_support_after_compile']=str(checked(R.prune_verified_roof_treads(a,False)));print('HOE GRAPH COMPILE REBUILT EXACT',a.get_actor_label(),counts(a),data['roof_support_after_compile'])
            u.SystemLibrary.execute_console_command(w,'TRANSACTION UNDO');nextphase()
        elif phase==5:
            if counts(a)!=2140:B.compile_blueprint(variant)
            a=main();same(a,original);assert graph_state()[2]==before_graph;data['graph_undo']=2140;print('HOE GRAPH UNDO EXACT',a.get_actor_label(),counts(a));u.SystemLibrary.execute_console_command(w,'TRANSACTION REDO');nextphase()
        elif phase==6:
            if counts(a)!=2132:B.compile_blueprint(variant)
            a=main();same(a,expected);assert graph_state()[2]==after_graph;data['graph_redo']=2132;print('HOE GRAPH REDO EXACT',a.get_actor_label(),counts(a))
            v=bp_prop(a,'WallHeightCm');assert v==2500.;assert bp_prop(a,'WallHeightCm',v)==v;nextphase()
        elif phase==7:
            same(a,expected);data['regeneration1']=2132;assert bp_prop(a,'WallHeightCm',2500.)==2500.;nextphase()
        elif phase==8:
            same(a,expected);data['regeneration2']=2132;data['roof_support_final']=str(checked(R.prune_verified_roof_treads(a,False)))
            # No manual geometry patch: only save after actual compile and standard rebuild pass.
            h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
            if a.get_actor_label()!='VariationQA_DetailedWall':a.set_actor_label('VariationQA_DetailedWall')
            assert eal.save_loaded_asset(variant,False) and level.save_current_level()
            OUT.write_text(json.dumps(data,indent=2));print('HOE PERSISTENT ROOF PRUNE CANDIDATE PASS',data,'independent reload still required')
            u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception:
        print('HOE ROOF PRUNE CANDIDATE FAIL NO FURTHER SAVE',traceback.format_exc())
        if handle is not None:h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
        u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)