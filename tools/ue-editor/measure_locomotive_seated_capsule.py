"""Read-only capsule clearance analysis of the approved 07 reference model."""
import bpy as b, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=b.context.evaluated_depsgraph_get()
verts=[]; faces=[]; names=[]
for o in b.context.scene.objects:
    if o.type!='MESH' or any(c.name.startswith(('98 ','99 ')) for c in o.users_collection):continue
    ev=o.evaluated_get(dg)
    corners=[ev.matrix_world@Vector(p) for p in ev.bound_box]
    if max(p.x for p in corners)<.4 or min(p.x for p in corners)>2.3 or max(p.z for p in corners)<.72:continue
    me=ev.to_mesh(); n=len(verts)
    verts.extend([ev.matrix_world@v.co for v in me.vertices])
    faces.extend([tuple(n+i for i in p.vertices) for p in me.polygons])
    names.extend([o.name]*len(me.polygons));ev.to_mesh_clear()
tree=BVHTree.FromPolygons(verts,faces,all_triangles=False)
print("HOE CAB TRIANGLES",len(faces))
for x,y in [(1.15,0),(1.35,0),(1.55,0),(1.75,0)]:
    hit=tree.ray_cast(Vector((x,y,1.10)),Vector((0,0,-1)),.5)
    print("HOE CAB FLOOR",x,y,hit[0],names[hit[2]] if hit[2] is not None else None)
R=.22
def score(x,y,foot,height):
    z0=foot+R;z1=foot+height-R
    n=max(1,math.ceil((z1-z0)/.01))
    best=(99,None)
    for i in range(n+1):
        p=Vector((x,y,z0+(z1-z0)*i/n))
        pos,normal,idx,d=tree.find_nearest(p)
        if d<best[0]:best=(d,names[idx])
    return best
for h in (1.35,1.2,1.0,.9):
    best=[]
    for i in range(13):
        x=1.04+i*.06
        for j in range(11):
            y=-.30+j*.06
            # At .91m feet are just above top of the original platform.
            d,name=score(x,y,.91,h)
            best.append((d,x,y,name))
    best.sort(reverse=True)
    print("HOE CAPSULE BEST",h,[tuple(round(v,3) if isinstance(v,float) else v for v in t) for t in best[:5]],"passes",sum(q[0]>=R-.005 for q in best))


