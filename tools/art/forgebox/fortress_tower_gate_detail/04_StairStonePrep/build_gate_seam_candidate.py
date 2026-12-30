"""Future isolated source-only gate seam candidate. Not executed by staging.
Exact proof: 4 outer-face coplanar gate/wall overlaps, gate local terminal extends 3cm past wall endpoint.
Only 8 explicit gate side-parapet boxes are clipped from physical ±18.73 to ±18.70m;
all stairs, bridge, foundation, rails, source FBX and overall bounds remain unchanged.
"""
from pathlib import Path
from collections import Counter, defaultdict
import bpy as b, json, hashlib, math
ROOT=Path(__file__).resolve().parent
SRC=ROOT/'FBX_Candidate/SM_Fortress_GatehouseFinalLanding_StairStoneCandidate.fbx'
AUD=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationQA_CoplanarAudit.json')
OUT=ROOT/'GateSeamCandidate';assert not OUT.exists()
proof=json.loads(AUD.read_text());assert len(proof['gate_regions'])==4 and all(r['pair_count']>0 and r['seam_distance_cm']<.05 for r in proof['gate_regions'])
S=(3.,3500/1880,2500/1200)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SRC)==proof['source_hashes']['gate']

def load(p):
    b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(p));o,=[x for x in b.context.scene.objects if x.type=='MESH']
    assert o.location.length<1e-5 and max(abs(x-1) for x in o.scale)<1e-5
    return o

def physical(v):return tuple(float(v[i])*S[i] for i in range(3))
def bounds(o):return [[round(f(v.co[i] for v in o.data.vertices),6) for i in range(3)] for f in (min,max)]
def mat(o,p):return o.data.materials[p.material_index].name.split('.')[0]
def sig(o,p):
    m=o.data;uv=m.uv_layers.active.data
    return (mat(o,p),tuple(sorted((tuple(round(float(x),5) for x in m.vertices[m.loops[i].vertex_index].co),tuple(round(float(x),5) for x in uv[i].uv)) for i in p.loop_indices)))

o=load(SRC);m=o.data;assert len(m.polygons)==47724
orig={p.index:sig(o,p) for p in m.polygons};bb=bounds(o);local=[tuple(v.co) for v in m.vertices]
phys=[physical(v.co) for v in m.vertices];epsilon=.00008
boxes={};target=set()
for side in (-1,1):
    for rim in (-1,1):
        # Two vertically stacked source boxes; select their union so shared
        # interface top/bottom triangles at z24.3 cannot be counted twice.
        z,Z=23.,25.0
        lo,hi=sorted((side*17.50,side*18.73));x,X=sorted((rim*3.15,rim*3.84))
        selected=[]
        for p in m.polygons:
            if mat(o,p)!='Ashlar':continue
            if all(x-epsilon<=phys[i][0]<=X+epsilon and lo-epsilon<=phys[i][1]<=hi+epsilon and z-epsilon<=phys[i][2]<=Z+epsilon for i in p.vertices):selected.append(p.index)
        # 2 boxes ×6 quad faces ×2 triangles; reject any non-role ambiguity.
        assert len(selected)==24,('unexpected exact side box triangle count',side,rim,len(selected))
        assert not (target&set(selected)),('ambiguous side box boundary',side,rim)
        target.update(selected);boxes[str((side,rim))]=selected
assert len(target)==96
incident=defaultdict(set)
for p in m.polygons:
    for i in p.vertices:incident[i].add(p.index)
move=set()
for fi in target:
    for i in m.polygons[fi].vertices:
        if abs(abs(phys[i][1])-18.73)<epsilon:
            # Never move a vertex used by an unrelated foundation/step/rail face.
            assert incident[i]<=target,('shared non-target vertex',i,incident[i]-target)
            move.add(i)
assert move and len(move)<=32
for i in move:m.vertices[i].co.y=math.copysign(18.70,phys[i][1])/S[1]
m.update();assert bounds(o)==bb,'overall gate bounds changed'
for p in m.polygons:
    if p.index not in target:assert sig(o,p)==orig[p.index],('unrelated face changed',p.index)
for i,v in enumerate(m.vertices):
    if i not in move:assert tuple(v.co)==local[i]
    else:assert abs(physical(v.co)[1]-math.copysign(18.70,phys[i][1]))<epsilon and abs(physical(v.co)[0]-phys[i][0])<epsilon and abs(physical(v.co)[2]-phys[i][2])<epsilon
new=Counter(sig(o,p) for p in m.polygons)
OUT.mkdir();dest=OUT/'SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate.fbx'
b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
b.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,path_mode='STRIP',add_leaf_bones=False)
r=load(dest);assert bounds(r)==bb and Counter(sig(r,p) for p in r.data.polygons)==new and len(r.data.polygons)==47724
assert sha(SRC)==proof['source_hashes']['gate']
(OUT/'manifest.json').write_text(json.dumps({'status':'isolated_source_candidate_only','file':dest.name,'sha256':sha(dest),'source_sha256':sha(SRC),'audit_sha256':sha(AUD),'clip_physical_cm':3,'target_triangles':len(target),'moved_vertices':len(move),'bounds_m':bb,'faces':47724,'source_material_slots':[m.name for m in r.data.materials],'collision_proxy_to_remain_exact_original':True},indent=2))
print('GATE SEAM SOURCE PASS',len(target),len(move),bb,flush=True)

