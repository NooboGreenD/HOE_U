from mathutils.bvhtree import BVHTree
def tree(v,f): return BVHTree.FromPolygons(v,f,all_triangles=True)
sets=[]
for obj,rows in zip(objs,layouts):
 d=obj.data
 bm=bmesh.new();bm.from_mesh(d)
 assert all(e.is_manifold for e in bm.edges)
 unseen=set(bm.verts);parts=[]
 while unseen:
  todo=[unseen.pop()];part=set()
  while todo:
   u=todo.pop();part.add(u)
   for e in u.link_edges:
    w=e.other_vert(u)
    if w in unseen:todo.append(w);unseen.remove(w)
  parts.append(sorted(u.index for u in part))
 parts.sort()
 points=[u.co.copy() for u in d.vertices]
 tiers=[]
 for row in rows:
  tier=[]
  for _ in row[1:]:
   ids=set(parts.pop(0))
   f=[tuple(p.vertices) for p in d.polygons if p.vertices[0] in ids]
   t=tree(points,f)
   if tiers and not any(t.overlap(k[0]) for k in tiers[-1]):print('unsupported',obj.name,len(tiers),len(tier))
   tier.append((t,tree([u+Vector((1.999,0,0)) for u in points],f)))
  tiers.append(tier)
 sets.append(tiers)
for i in range(2):
 for j in range(3):
  print('joint',i,j,[bool(a[-1][0].overlap(c[0][1])) for a,c in zip(sets[i],sets[j])])
