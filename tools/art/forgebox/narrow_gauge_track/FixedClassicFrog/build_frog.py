"""Classic fixed common crossing, visual substitute for existing moving Swing crossing only."""
import bpy as b,bmesh,sys,math,json
from math import *
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).parent
exec((root.parent/'layout.py').read_text())
b.ops.wm.open_mainfile(filepath=str(root.parent/'Turnout'/'Turnout.blend'))
b.context.preferences.filepaths.save_version=0
sc=b.context.scene;sc.frame_set(1);b.context.view_layer.update()
old=b.data.objects['Swing crossing']
def is_old(o):
 p=o.parent
 while p:
  if p==old:return True
  p=p.parent
 return False
for o in sc.objects:
 if is_old(o):o.hide_render=True
prof=[(-.0354,.066),(.0354,.066),(.0354,.075),(.009,.082),(.009,.125),(.0354,.134),(.0354,.152),(.0324,.155),(-.0324,.155),(-.0354,.152),(-.0354,.134),(-.009,.125),(-.009,.082),(-.0354,.075)]
n=len(prof);vs=[];fs=[];ms=[]
def add(verts,faces,mat):
 k=len(vs);vs.extend(verts);fs.extend([tuple(k+i for i in p)for p in faces]);ms.extend(mat if isinstance(mat,list) else [mat]*len(faces))
def box(a,d,l,r,z,Z,mat):
 add([(x,y,v)for v in(z,Z)for x,y in[(a,l),(d,l),(d,r),(a,r)]],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
def union(it):
 out=[]
 for a,d in sorted(it):
  if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],d))
  else:out.append((a,d))
 return out
def subtract(it,cut):
 for a,d in cut:
  out=[]
  for l,r in it:
   if d<=l or a>=r:out.append((l,r));continue
   if l<a:out.append((l,a))
   if d<r:out.append((d,r))
  it=out
 return it
def ybranch(x):return outer(-1,x)[1]
# Use exact source closure end cuts and common vertical station for integral cast region.
half=.88;lo=cross-half;hi=cross+half
def transition(branch,left):
 t=A if branch else 0
 xc=cross+(-1 if left else 1)*span*cos(t)
 yc=ybranch(xc) if branch else .425
 xmid=lo if left else hi
 ym=ybranch(xmid) if branch else .425
 rings=[]
 for j in range(7):
  u=j/6;rr=[]
  for q,z in prof:
   cut=(sqrt(span*span-q*q)-span)*(1 if xc>cross else -1)
   xv=xc-q*sin(t)+cut*cos(t);yv=yc+q*cos(t)+cut*sin(t)
   x2=xmid;y2=ym+q/cos(t)
   rr.append((xv*(1-u)+x2*u,yv*(1-u)+y2*u,z))
  rings.extend(rr)
 faces=[];mat=[]
 for i in range(6):
  for j in range(n):
   k=(j+1)%n;faces.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
   mat.append('Track' if min(prof[j][1],prof[k][1])>=.1519 else 'edge')
 faces.extend([tuple(reversed(range(n))),tuple(range(6*n,7*n))]);mat+=['edge']*2
 add(rings,faces,mat)
for branch in (False,True):
 for left in (True,False):transition(branch,left)
# Flange corridor in source Y: straight + rail toward center, branch - rail toward center.
# Top 64.8mm, cast lower head max 70.8mm, remove common 42mm flangeways.
M=ceil((hi-lo)/.0075)
for j in range(M):
 a=lo+(hi-lo)*j/M;d=lo+(hi-lo)*(j+1)/M;x=(a+d)*.5
 y=ybranch(x)
 cuts=[(.425-.066-.021,.425-.066+.021),(y+.066/cos(A)-.021/cos(A),y+.066/cos(A)+.021/cos(A))]
 for l,r in subtract(union([(.425-.0324,.425+.0324),(y-.0324/cos(A),y+.0324/cos(A))]),cuts):
  if r-l>.00015:box(a,d,l,r,.134,.155,'Track')
 # recessed lower common casting ensures clearance below flange bottom.
 for l,r in union([(.425-.0354,.425+.0354),(y-.0354/cos(A),y+.0354/cos(A))]):
  box(a,d,l,r,.066,.127,'Casting')
# Check rails: two tapered rails lower than running head with 50mm nominal clear groove.
sep=.0708+.050
def guard(branch):
 a=cross-1.42;d=cross+1.42;N=ceil((d-a)/.10);v=[]
 for j in range(N+1):
  x=a+(d-a)*j/N
  path=outer(1,x) if branch else main(-1,x)
  xc,yc,t=path
  # outward-curving tips increase guard clearance (do not enter flange corridor).
  taper=min(1.,.55+min(x-a,d-x)/.30)
  offset=-(sep+.025*(1-taper)) if branch else sep+.025*(1-taper)
  for q,z in prof:
   q=q*taper+offset;v.append((xc-q*sin(t),yc+q*cos(t),z-.009))
 f=[];mat=[]
 for i in range(N):
  for j in range(n):
   k=(j+1)%n;f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j));mat.append('Track' if min(prof[j][1],prof[k][1])>=.1519 else 'edge')
 f.extend([tuple(reversed(range(n))),tuple(range(N*n,(N+1)*n))]);mat.extend(['edge']*2)
 add(v,f,mat)
 # chairs sit on existing timber at z.055, under guard foot z.057.
 for x in [cross-1.06,cross-.56,cross-.06,cross+.44,cross+.94]:
  y=(outer(1,x)[1]-sep/cos(A)) if branch else -.425+sep
  box(x-.071,x+.071,y-.065,y+.065,.055,.064,'Casting')
guard(False);guard(True)
me=b.data.meshes.new('SM_Forgebox_TurnoutPreview_ClassicFrog');me.from_pydata(vs,[],fs);me.update()
mats=list(dict.fromkeys(ms))
for m in mats:me.materials.append(b.data.materials[m])
uv=me.uv_layers.new(name='UVMap')
for p,m in zip(me.polygons,ms):
 p.material_index=mats.index(m)
 axis=max(range(3),key=lambda j:abs(p.normal[j]));a,c=[i for i in range(3)if i!=axis]
 for l in p.loop_indices:
  v=me.vertices[me.loops[l].vertex_index].co;uv.data[l].uv=(v[a],v[c])
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
part=b.data.objects.new(me.name,me);sc.collection.objects.link(part)
def tree(frame):
 sc.frame_set(frame);b.context.view_layer.update()
 vv=[];ff=[];names=[]
 for o in sc.objects:
  if o.type!='MESH' or o.name.startswith('Studio')or is_old(o) or any(c.name.startswith(('90','99'))for c in o.users_collection):continue
  k=len(vv);vv.extend(o.matrix_world@v.co for v in o.data.vertices)
  for p in o.data.polygons:ff.append(tuple(k+i for i in p.vertices));names.append(o.name)
 return BVHTree.FromPolygons(vv,ff),names
report={}
for frame in (1,41):
 T,names=tree(frame);rows=[]
 for s in (-1,1):
  missing=[];flange=[]
  for j in range(int((cross-1.52)*500),int((cross+1.52)*500)+1):
   u=j*.002
   if frame==41:
    x,y,t=center(u);x-=s*.425*sin(t);y+=s*.425*cos(t)
   else:x,y,t=main(s,u)
   def hit(q,h):
    p,n,i,d=T.ray_cast((x-q*sin(t),y+q*cos(t),.15505),(0,0,-1),h+.00006)
    return names[i] if p is not None else ''
   if not any(hit(q,.0001)for q in (0,-.005,.005,-.01,.01,-.015,.015,-.02,.02,-.025,.025,-.03,.03)):missing.append(u)
   for k in (.3415,.3465,.359,.3715,.3765):
    q=s*(k-.425);name=hit(q,.025)
    if name:flange.append((u,name))
  rows.append(dict(side=s,missing_samples=len(missing),missing_span=[min(missing),max(missing)] if missing else None,flange_hits=len(flange),flange_object_names=sorted(set(n for _,n in flange)),flange_span=[min(q for q,_ in flange),max(q for q,_ in flange)]if flange else None))
 report[str(frame)]=rows
(root/'verification.json').write_text(json.dumps(report,indent=2))
assert not any(r['missing_samples'] or r['flange_hits']for rows in report.values()for r in rows),report
sc.frame_set(1);b.context.view_layer.update()
lohi=[[float(fn(v.co[i]for v in me.vertices))for i in range(3)]for fn in(min,max)]
meta=dict(file=part.name+'.fbx',bounds_m=lohi,rest_pivot_ue_cm=[0,0,0],parent='Root',vertices=len(me.vertices),materials=mats,replaces_visual_only='Swing crossing / Transfer rail; retain fixed closure/blades/lever',cross_x_m=cross,source_cross_y_m=.425,logical_cross_y_m=-.425,rail_top_z_m=.155,gauge_center_spacing_m=.85,head_max_width_m=.0708,flange_groove_nominal_m=.042,check_gap_nominal_m=.05,source_unchanged=True,verification='0 misses and 0 flange hits at 2mm longitudinal and ±30mm/5mm lateral sampling over crossing; both selected blade poses')
b.ops.object.select_all(action='DESELECT');part.select_set(True);b.context.view_layer.objects.active=part
b.ops.export_scene.fbx(filepath=str(root/meta['file']),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
(root/'manifest.json').write_text(json.dumps(meta,indent=2))
b.ops.wm.save_as_mainfile(filepath=str(root/'Turnout_ClassicFrog.blend'),compress=True)
for k,frame in [('straight',1),('branch',41)]:
 sc.frame_set(frame)
 cam=b.data.objects.get('crossing')
 if cam is None:cam=next(o for o in sc.objects if o.type=='CAMERA')
 sc.camera=cam;sc.render.resolution_x=1024;sc.render.resolution_y=740;sc.cycles.samples=4
 sc.render.filepath=str(root/(k+'.png'));b.ops.render.render(write_still=True)
print('FIXED FROG SOURCE PASS',meta,flush=True)

