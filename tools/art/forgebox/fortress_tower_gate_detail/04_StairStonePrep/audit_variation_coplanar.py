"""Read-only FBX + actual UE VariationQA transform audit, no Unreal, no mesh edits.
Computes coplanar projected triangle intersections on measured gate/roof joins.
Run in a coordinated Blender background slot only; writes one new JSON report on D.
"""
from pathlib import Path
import bpy as b, json, math, hashlib, sys
from mathutils import Vector, Quaternion
ROOT=Path(__file__).resolve().parent
Q=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationQA_Geometry.json')
SEAM='--seam-candidate' in sys.argv
OUT=Q.parent/('VariationQA_CoplanarAudit_SeamCandidate.json' if SEAM else 'VariationQA_CoplanarAudit.json');assert not OUT.exists()
L=json.loads(Q.read_text());assert L['map'].endswith('Forgebox_FortressVariationQA')
K=ROOT.parent;W=K.parent/'fortress_wall_detail'
paths={'gate':ROOT/'FBX_Candidate/SM_Fortress_GatehouseFinalLanding_StairStoneCandidate.fbx','wall':W/'02_Detail/FBX/SM_Parapet610_CurveA.fbx','roof':K/'01_Tower/FBX/SM_ObservationRoof.fbx','tread':ROOT/'FBX_Candidate/SM_Fortress_Tower_CurvedTread4deg_StairStoneCandidate.fbx'}
if SEAM:paths['gate']=ROOT/'GateSeamCandidate/SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate.fbx'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before={k:sha(p) for k,p in paths.items()}

def tris(p):
    b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(p));o,=[x for x in b.context.scene.objects if x.type=='MESH']
    assert o.location.length<1e-5 and max(abs(x-1) for x in o.scale)<1e-5
    m=o.data;m.calc_loop_triangles()
    # FBX conversion observed in exact UE bounds: Blender +Y becomes UE -Y.
    v=[Vector((q.co.x*100,-q.co.y*100,q.co.z*100)) for q in m.vertices]
    return [(tuple(v[i].copy() for i in t.vertices),m.materials[m.polygons[t.polygon_index].material_index].name.split('.')[0]) for t in m.loop_triangles]

def transform(t,p):
    q=t['rotation_xyzw'];r=Quaternion((q[3],q[0],q[1],q[2]));return Vector(t['translation'])+r@Vector(tuple(p[i]*t['scale'][i] for i in range(3)))
def into(t,p):
    q=t['rotation_xyzw'];return Quaternion((q[3],q[0],q[1],q[2])).inverted()@(p-Vector(t['translation']))
def area(poly):return .5*sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly))) if len(poly)>2 else 0.
def cross(a,q,v):return (q[0]-a[0])*(v[1]-a[1])-(q[1]-a[1])*(v[0]-a[0])
def clip(subject,boundary):
    P=list(subject);B=list(boundary)
    if area(B)<0:B.reverse()
    for i,a in enumerate(B):
        q=B[(i+1)%len(B)];N=[]
        if not P:return []
        for j,s in enumerate(P):
            e=P[(j+1)%len(P)];u=cross(a,q,s);v=cross(a,q,e)
            if u>=-1e-7:N.append(s)
            if (u>=-1e-7)!=(v>=-1e-7):
                f=u/(u-v);N.append((s[0]+(e[0]-s[0])*f,s[1]+(e[1]-s[1])*f))
        P=N
    return P

def plane(tr,axis,val,eps=.05):
    out=[];other=[i for i in range(3) if i!=axis]
    for i,(v,mat) in enumerate(tr):
        if max(abs(x[axis]-val) for x in v)>eps:continue
        p=[tuple(x[j] for j in other) for x in v]
        if abs(area(p))>1.e-6:out.append((i,p,mat))
    return out

def pairs(A,B,window=None):
    rows=[]
    for i,a,ma in A:
        if window:a=clip(a,window)
        if abs(area(a))<1e-6:continue
        ar=(min(p[0] for p in a),max(p[0] for p in a),min(p[1] for p in a),max(p[1] for p in a))
        for j,q,mb in B:
            if max(p[0] for p in q)<ar[0] or min(p[0] for p in q)>ar[1] or max(p[1] for p in q)<ar[2] or min(p[1] for p in q)>ar[3]:continue
            p=clip(a,q);n=abs(area(p))
            if n>1.e-4:rows.append({'a_triangle':i,'b_triangle':j,'a_material':ma,'b_material':mb,'area_cm2':n,'polygon':p})
    return rows

def report(rows):return {'pair_count':len(rows),'sum_projected_area_cm2':sum(x['area_cm2'] for x in rows),'examples':sorted(rows,key=lambda x:-x['area_cm2'])[:12]}

gt=L['gate_transform'];g=[(tuple(Vector(tuple(v[i]*gt['scale'][i] for i in range(3))) for v in t),m) for t,m in tris(paths['gate'])]
w0=tris(paths['wall']);xmin=min(v.x for t,m in w0 for v in t);xmax=max(v.x for t,m in w0 for v in t);assert abs(xmin+305)<.1 and abs(xmax-305)<.1
walls=[c for c in L['components'] if 'Parapet610_CurveA' in c['mesh'] and c.get('spline')]
assert walls
out={'source_hashes':before,'actual_ue_ledger_hash':sha(Q),'plane_tolerance_cm':.05,'gate_regions':[],'roof_regions':[]}
for side in [-1,1]:
    target=transform(gt,Vector((0,side*1870/gt['scale'][1],2300/gt['scale'][2])))
    def d(c):
        s=c['spline'];return min((transform(c['transform'],Vector(s[k]))-target).length for k in ('start','end'))
    c=min(walls,key=d);s=c['spline'];assert d(c)<.05,(side,d(c))
    start,end=Vector(s['start']),Vector(s['end']);st,et=Vector(s['start_tangent']),Vector(s['end_tangent']);axis=(end-start).normalized()
    assert (st-(end-start)).length<.05 and (et-(end-start)).length<.05
    assert s['start_scale']==s['end_scale']==[1.,1.] and s['start_roll']==s['end_roll']==0 and s['start_offset']==s['end_offset']==[0.,0.]
    right=Vector(s['up_direction']).cross(axis).normalized();up=axis.cross(right).normalized()
    def deform(v):return into(gt,transform(c['transform'],start+(end-start)*((v.x-xmin)/(xmax-xmin))+right*v.y+up*v.z))
    w=[(tuple(deform(v) for v in t),m) for t,m in w0]
    l,h=sorted((side*1870,side*1873));window=[(l,2299),(h,2299),(h,2501),(l,2501)]
    for rim in (-1,1):
        a=plane(g,0,rim*384);q=plane(w,0,rim*384);rows=pairs(a,q,window)
        out['gate_regions'].append({'side':side,'rim':rim,'wall_component':c['component'],'seam_distance_cm':d(c),'wall_triangles_on_plane':len(q),'gate_triangles_on_plane':len(a),**report(rows)})

roof0=tris(paths['roof']);tread0=tris(paths['tread'])
roofs=[t for c in L['components'] if 'ObservationRoof' in c['mesh'] for t in c.get('instances',[])]
treads=[t for c in L['components'] if 'CurvedTread4deg_StairStoneCandidate' in c['mesh'] for t in c.get('instances',[])]
for rt in roofs:
    local=[t for t in treads if (Vector(t['translation'])-Vector(rt['translation'])).xy.length<.05]
    if not local:continue
    tt=max(local,key=lambda t:t['translation'][2]);z=tt['translation'][2]-rt['translation'][2]
    if abs(z)>.05:continue
    rr=[(tuple(into(rt,transform(rt,v)) for v in t),m) for t,m in roof0]
    tr=[(tuple(into(rt,transform(tt,v)) for v in t),m) for t,m in tread0]
    a=plane(rr,2,0);q=plane(tr,2,0);rows=pairs(a,q)
    ta=sum(abs(area(p)) for i,p,m in q)
    out['roof_regions'].append({'center_cm':rt['translation'],'tread_top_delta_cm':z,'tread_top_area_cm2':ta,'roof_triangles_on_plane':len(a),'tread_triangles_on_plane':len(q),**report(rows)})
assert all(sha(paths[k])==h for k,h in before.items())
if SEAM:
    # FBX/Vector single-precision at ±1870cm leaves a sub-micron numerical
    # residual boundary width (~0.000122cm), not a 3cm visible overlap.
    for r in out['gate_regions']:
        width=max((max(p[0] for p in row['polygon'])-min(p[0] for p in row['polygon']) for row in r['examples']),default=0.)
        r['numerical_residual_max_width_cm']=width
        assert width<.005 and r['sum_projected_area_cm2']<.01,r
OUT.write_text(json.dumps(out,indent=2));print(json.dumps({'gate':[dict(side=x['side'],rim=x['rim'],pairs=x['pair_count'],area_cm2=x['sum_projected_area_cm2']) for x in out['gate_regions']],'roof':[dict(center=x['center_cm'],pairs=x['pair_count'],overlap_cm2=x['sum_projected_area_cm2'],tread_cm2=x['tread_top_area_cm2']) for x in out['roof_regions']]},indent=2),flush=True)


