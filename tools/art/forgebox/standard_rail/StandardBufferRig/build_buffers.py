"""Prepared source: split original baked buffer cap islands into independent visual heads.
Only executes after Blender slot release; originals loaded read-only.
"""
import bpy,bmesh,sys,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from build_core import *
specs=[('Locomotive_232','StdLoco_232',7.52,-7.97,1.82),('Tender','StdTender',3.73,-3.73,1.82),('DayCoach','StdDayCoach',10.26,-10.26,1.85),('CompartmentCoach','StdCompartmentCoach',10.26,-10.26,1.85),('MailCoach','StdMailCoach',8.76,-8.76,1.85),('Boxcar','StdBoxcar',7.26,-7.26,1.85),('Flatcar','StdFlatcar',7.76,-7.76,1.85),('Gondola','StdGondola',6.26,-6.26,1.85)]
summary={}
for asset,prefix,front,rear,width in specs:
 bpy.ops.wm.open_mainfile(filepath=str(ROOT.parent/asset/(asset+'.blend')))
 bpy.context.preferences.filepaths.save_version=0
 MATS.clear()
 for k in PALETTE:
  if k in bpy.data.materials:MATS[k]=bpy.data.materials[k]
 src=bpy.data.objects['SM_'+prefix+'_Body'];me=src.data;uv=me.uv_layers[0]
 group=col('11 QA movable buffer heads')
 # Original source primitives are independent closed mesh islands, not welded.
 adj=[[] for v in me.vertices]
 for e in me.edges:
  a,b=e.vertices;adj[a].append(b);adj[b].append(a)
 components=[];seen=set()
 for i in range(len(adj)):
  if i in seen:continue
  seen.add(i);stack=[i];vs=[]
  while stack:
   j=stack.pop();vs.append(j)
   for k in adj[j]:
    if k not in seen:seen.add(k);stack.append(k)
  components.append(vs)
 def search(x,s,y,what):
  za=1.03
  a,b,r=(.10,.15,.145) if what=='Cap' else (.149,.163,.035)
  hits=[]
  for vs in components:
   p=[me.vertices[i].co for i in vs]
   l=min(s*(q.x-x) for q in p);h=max(s*(q.x-x) for q in p)
   if abs(l-a)>2e-5 or abs(h-b)>2e-5:continue
   lo=[min(q[k]for q in p)for k in (1,2)];hi=[max(q[k]for q in p)for k in (1,2)]
   if abs((lo[0]+hi[0])/2-y)>.0005 or abs((lo[1]+hi[1])/2-za)>.0005:continue
   if abs(max(hi[0]-lo[0],hi[1]-lo[1])/2-r)>.0005:continue
   hits.append(vs)
  assert len(hits)==1,(asset,what,x,y,len(hits))
  return hits[0]
 remove=set();parts=[];heads=[]
 for s,x,end in [(1,front,'Front'),(-1,rear,'Rear')]:
  for side,y in [('Left',-width/2),('Right',width/2)]:
   cap=search(x,s,y,'Cap');riv=search(x,s,y,'Rivet')
   remove.update(cap+riv)
   # Match original cap geometry exactly, plus a recessed sliding shaft (5–8cm travel visually).
   m=Mesh();z=1.03;pin=x+s*.10
   m.tube('Steel',(pin,y,z),(x+s*.15,y,z),.145,.145,24)
   m.rivet('BlackIron',(x+s*.153,y,z),(s,0,0),.035,.010,12)
   m.tube('BlackIron',(pin-s*.16,y,z),(pin+s*.010,y,z),.071,.071,20)
   ob=m.obj('SM_'+prefix+'_BufferHead_'+end+side,(pin,y,z),group)
   parts.append(ob);heads.append(dict(name=ob.name,pivot_m=[pin,y,z],travel_axis='X',outward_sign=s,min_travel_m=0,max_travel_m=.08,nominal_demo_travel_m=.065,original_cap_vertices=len(cap),original_rivet_vertices=len(riv)))
 # Duplicate body with original UVs/materials, remove *only* the 8 exact cap/rivet islands.
 copy=me.copy();bm=bmesh.new();bm.from_mesh(copy);bm.verts.ensure_lookup_table()
 bmesh.ops.delete(bm,geom=[bm.verts[i]for i in remove],context='VERTS')
 bm.to_mesh(copy);bm.free();copy.update()
 assert len(copy.vertices)==len(me.vertices)-len(remove)
 body=bpy.data.objects.new('SM_'+prefix+'_Body_BufferRig',copy);group.objects.link(body)
 body.location=src.location;body.rotation_euler=src.rotation_euler
 assert body.location.length<1e-5
 src.hide_render=True;src.hide_set(True)
 meta=dict(role='Visual-only detachable buffer plunger/heads',source_body_unchanged=True,source_vertices=len(me.vertices),removed_cap_vertices=len(remove),heads=heads,all_pivots_body_relative_m=True,travel_is_visual_only=True)
 dest=export_modules('StandardBufferRig/'+asset,[body]+parts,meta)
 save_scene(dest,asset+'_BufferRig')
 summary[asset]=dict(manifest=str((dest/'manifest.json').relative_to(ROOT)).replace('\\','/'),heads=heads,removed_vertices=len(remove))
 # Only one close-up per representative asset to save rendering/time.
 if asset in ('Locomotive_232','DayCoach','Boxcar'):
  cam=bpy.context.scene.camera
  x=rear if asset=='Locomotive_232' else front
  setcam(cam,(x-2.7 if x<0 else x+2.7,-3.1,2.1),(x,0,1.15),3.7)
  sc=bpy.context.scene;sc.render.resolution_x=1000;sc.render.resolution_y=680
  sc.render.filepath=str(dest/'rest.png');bpy.ops.render.render(write_still=True)
  for ob,h in zip(parts,heads):ob.location.x+=h['outward_sign']*.065
  sc.render.filepath=str(dest/'extended.png');bpy.ops.render.render(write_still=True)
 print(asset,'PASS EXACT ISLAND SPLIT',len(remove),flush=True)
(ROOT/'manifest.json').write_text(json.dumps(summary,indent=2))
