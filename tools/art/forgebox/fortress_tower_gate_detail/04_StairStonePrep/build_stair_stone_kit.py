"""Blender-only future authoring; NEVER run concurrently with owner UE on critically full C:
Reassign only proven face roles on copies. No source overwrite, no geometry change.
Run from a Blender install after disk/temp paths have been made safe. Script is staged, unexecuted.
"""
from pathlib import Path
from collections import Counter
import bpy as b, json, hashlib, math
ROOT=Path(__file__).resolve().parent
KIT=ROOT.parent
OLD=KIT.parent.parent/'w04/city_tools/TowerPrototypeFBX'
GATE=KIT/'03_Compat/GatehouseFinalLanding_Detailed_Compat.fbx'
GATE_PARTS=KIT/'02_Gate'
OUT=ROOT/'FBX_Candidate'
assert not OUT.exists(), 'Refuse to replace any candidate'
OUT.mkdir()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
roles=['CurvedTread4deg','StraightTread','RadialLanding','MiddlePlatform']
inputs=[OLD/('SM_HOE_Tower_'+x+'_Proto.fbx') for x in roles]+[GATE]
parts=json.loads((GATE_PARTS/'manifest.json').read_text())
inputs.extend(GATE_PARTS/v['fbx'] for v in parts.values())
assert all(p.is_file() for p in inputs)
initial={str(p):sha(p) for p in inputs}
report={}

def blank():b.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    b.ops.object.select_all(action='DESELECT');b.ops.wm.fbx_import(filepath=str(p))
    obs=[o for o in b.context.selected_objects if o.type=='MESH'];assert len(obs)==1,p
    o=obs[0];assert o.location.length<1e-5 and max(abs(x-1) for x in o.scale)<1e-5 and o.rotation_euler.to_quaternion().angle<1e-5,p
    assert o.data.uv_layers.active is not None,p
    return o

def plain():
    m=b.data.materials.get('StairStone') or b.data.materials.new('StairStone');m.diffuse_color=(.5,.49,.465,1)
    return m

def material(o,p):return o.data.materials[p.material_index].name.split('.')[0]
def uvkey(o,p,with_uv=True):
    m=o.data;uv=m.uv_layers.active.data
    pos=lambda i:tuple(round(float(x),5) for x in m.vertices[m.loops[i].vertex_index].co)
    return tuple(sorted((pos(i),tuple(round(float(x),5) for x in uv[i].uv)) if with_uv else pos(i) for i in p.loop_indices))

def geom(o):return Counter(uvkey(o,p,False) for p in o.data.polygons)
def sig(o):return Counter((material(o,p),uvkey(o,p)) for p in o.data.polygons)
def bounds(o):return [[round(f(v.co[i] for v in o.data.vertices),6) for i in range(3)] for f in (min,max)]
def save(o,dest):
    assert not dest.exists();b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
    b.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,path_mode='STRIP',add_leaf_bones=False)

def check_roundtrip(dest,g,s,bb):
    blank();o=load(dest);assert geom(o)==g,(dest,'geometry changed');assert bounds(o)==bb,(dest,'bounds changed');assert sig(o)==s,(dest,'UV/slot/face assignment changed')
    return [m.name for m in o.data.materials]

# Four tower modules keep their prototype vertex positions, topology and pivots.
# Their raw planar UVs are in metres. Convert once to the same tile used on gate Paving faces.
for key in roles:
    blank();p=OLD/('SM_HOE_Tower_'+key+'_Proto.fbx');o=load(p)
    g=geom(o);bb=bounds(o);assert len(o.data.materials)==1
    o.data.materials.clear();o.data.materials.append(plain())
    for q in o.data.uv_layers.active.data:q.uv=(q.uv.x/6.1,q.uv.y/6.48)
    for face in o.data.polygons:face.material_index=0
    s=sig(o);dest=OUT/('SM_Fortress_Tower_'+key+'_StairStoneCandidate.fbx');save(o,dest)
    slots=check_roundtrip(dest,g,s,bb);assert slots==['StairStone'];report[key]={'file':dest.name,'bounds_m':bb,'faces':sum(g.values()),'slots':slots,'sha256':sha(dest)}

# Gate source part identity is authoritative. Only low stone tread/landing/bridge
# faces presently assigned Paving in GateStairs and GateDecks are selected.
# Tall central wedges (Dress), all Metal/rails and all unrelated masonry remain untouched.
blank();allparts=Counter();target=Counter();partcounts={}
for key,entry in parts.items():
    o=load(GATE_PARTS/entry['fbx']);s=sig(o);allparts.update(s)
    if key in ('GateStairs','GateDecks'):
        t=Counter((k,v) for (k,v),n in s.items() for _ in range(n) if k=='Paving')
        assert t,key;target.update(t);partcounts[key]=sum(t.values())
    b.data.objects.remove(o,do_unlink=True)
assert len(partcounts)==2
# Ambiguous identical faces from any different role fail closed; never recolor blindly.
assert all(allparts[k]==n for k,n in target.items()),'Ambiguous overlapping gate part signatures'
blank();o=load(GATE);g=geom(o);bb=bounds(o);before=sig(o)
assert before==allparts,'Assembled gate and individual part signature mismatch'
assert len(o.data.materials)==6 and 'StairStone' not in [m.name for m in o.data.materials]
o.data.materials.append(plain());newindex=len(o.data.materials)-1
used=Counter()
for p in o.data.polygons:
    key=(material(o,p),uvkey(o,p))
    if key in target:p.material_index=newindex;used[key]+=1
assert used==target
s=sig(o);untouched=Counter({k:v for k,v in before.items() if k not in target})
assert all(s[k]==v for k,v in untouched.items())
assert sum(v for (k,_),v in s.items() if k=='StairStone')==sum(target.values())
assert geom(o)==g and bounds(o)==bb
p=OUT/'SM_Fortress_GatehouseFinalLanding_StairStoneCandidate.fbx';save(o,p)
slots=check_roundtrip(p,g,s,bb)
assert len(slots)==7 and set(slots)=={'Ashlar','Foot','Crown','Dress','Paving','Metal','StairStone'}
report['Gate']={'file':p.name,'bounds_m':bb,'faces':sum(g.values()),'slots':slots,'reassigned_faces_by_role':partcounts,'sha256':sha(p),'bp_scale_once':[3,3500/1880,2500/1200]}
assert all(sha(Path(p))==h for p,h in initial.items()),'Source FBX changed'
(OUT/'manifest.json').write_text(json.dumps({'status':'offline_candidate_only','all_source_hashes':initial,'roles':report},indent=2));print(report,flush=True)
