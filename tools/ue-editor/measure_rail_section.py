import bpy as b
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.fbx(filepath=r"E:\HOE_5\HOE_U\tools\art\forgebox\measure_export\ExistingNarrowGauge.fbx")
allv=[]
for o in b.context.scene.objects:
    if o.type=='MESH':
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        allv.extend(pts)
        print("RAIL OBJECT",o.name,tuple(round(x,4) for x in o.dimensions),[(round(min(p[i] for p in pts),4),round(max(p[i] for p in pts),4)) for i in range(3)])
z=max(p.z for p in allv)
top=[p for p in allv if p.z>z-.005]
print("RAIL TOP",z,len(top), sorted(set(round(p.x,4) for p in top)),sorted(set(round(p.y,4) for p in top)))

