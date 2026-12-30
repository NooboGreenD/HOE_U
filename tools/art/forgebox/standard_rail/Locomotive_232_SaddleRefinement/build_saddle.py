"""Prepared additive patch, not yet executed while manual game QA occupies desktop.
Use Blender background on user's authorized E drive only after integration owner releases slot.
Original locomotive scene loaded read-only; export a single independent body-origin rigid mesh.
"""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from build_core import *
bpy.ops.wm.open_mainfile(filepath=str(ROOT.parent/'Locomotive_232'/'Locomotive_232.blend'))
bpy.context.preferences.filepaths.save_version=0
for k in PALETTE:
 if k in bpy.data.materials:MATS[k]=bpy.data.materials[k]
patch=col('11 QA - additive smokebox and boiler structure')
m=Mesh()
def extrude_yz(mat,x0,x1,poly):
 n=len(poly);m.add([(x,y,z) for x in (x0,x1) for y,z in poly],
  [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat)
def seat_profile(radius,width,bottom,web=.49,center_z=2.78):
 # Solid saddle section; direct support path from seat to the two longitudinal frame girders.
 # Top follows real cylinder radius and intersects underside about 20mm for a closed joint.
 n=14
 points=[(-web,bottom),(web,bottom),(width-.07,bottom+.26),(width,center_z-math.sqrt(radius*radius-width*width)+.023)]
 for i in range(1,n+1):
  y=width-2*width*i/n
  points.append((y,center_z-math.sqrt(radius*radius-y*y)+.023))
 points.append((-width+.07,bottom+.26))
 return points
# Close the under-running-board visual gap with two girder risers actually overlapping original frame.
# Keep all lower structure inside ±.50m Y, away from driver flange/tread. 
for side in (-1,1):
 y=side*.41
 m.box('BlackIron',(.82,y,1.534),(10.46,.18,.39))
 m.box('IronOxide',(.82,y,1.705),(10.46,.20,.060))
 m.box('Steel',(.82,y,1.365),(10.46,.19,.055))
 for x in (-4.2,-3.3,-2.36,-1.45,-.50,.44,1.38,2.34,3.28,4.22,5.16,5.93):
  for z in (1.43,1.64):m.rivet('Steel',(x,side*.500,z),(0,side,0),.026,.012,10)
# Load-bearing cast saddle directly beneath smokebox, above front bogie motion envelope.
extrude_yz('BlackIron',4.48,5.88,seat_profile(.998,.81,1.32,.50))
for x in (4.49,5.86):
 extrude_yz('IronOxide',x-.04,x+.04,seat_profile(.998,.82,1.32,.50))
 for side in (-1,1):
  for y,z in ((side*.43,1.43),(side*.56,1.68),(side*.73,1.96)):
   m.rivet('Steel',(x-.045 if x<5 else x+.045,y,z),(-1 if x<5 else 1,0,0),.033,.016,10)
for side in (-1,1):
 # Large flanged diagonal webs read as proper cast structure in side three-quarter view.
 extrude_yz('BlackIron',4.80,5.53,[(side*.46,1.34),(side*.57,1.34),(side*.87,2.12),(side*.78,2.18)])
 m.box('BlackIron',(5.13,side*.56,1.42),(.91,.18,.10))
 for x in (4.73,5.02,5.34,5.63):m.rivet('Steel',(x,side*.56,1.48),(0,0,1),.033,.013,10)
# Cylinder chest and cross-frame member, no moving rod/piston sweep (x<2.997 at rest).
# At cylinder centers x≈3.72 and |Y|=1.03, blend into existing fixed casting inside its upper volume.
extrude_yz('BlackIron',3.30,4.46,seat_profile(.985,.73,1.31,.48))
for side in (-1,1):
 m.plate('IronOxide',(3.80,side*.77,1.48),(1.05,.34,.29),.055)
 m.box('BlackIron',(3.83,side*.79,1.68),(.76,.27,.15))
 m.beam('BlackIron',(3.40,side*.50,1.47),(3.72,side*.76,1.76),.16,.19)
 m.plate('Steel',(3.79,side*.82,1.63),(.64,.22,.07),.022)
 for x in (3.53,3.80,4.06):
  m.rivet('Steel',(x,side*.915,1.54),(0,side,0),.033,.016,10)
# Braced fixed intermediate saddles; low sections inside the wheel flange clearance.
# Distinct broad shapes, not a fully boxed chassis: openings retain visual suspension and wheel detail.
for x,r,w in [(-2.95,1.013,.57),(-.65,1.001,.57),(2.45,.99,.61),(3.92,.985,.64)]:
 extrude_yz('BlackIron',x-.34,x+.34,seat_profile(r,w,1.36,.45))
 for q in (-.31,.31):
  extrude_yz('IronOxide',x+q-.025,x+q+.025,seat_profile(r,w+.022,1.36,.46))
 for side in (-1,1):
  for dx in (-.22,.22):m.rivet('Steel',(x+dx,side*.475,1.52),(0,side,0),.027,.013,10)
body=m.obj('SM_StdLoco_232_BoilerSaddleStructure',(0,0,0),patch)
old=bpy.data.objects['SM_StdLoco_232_Body']
# Assert addon stays within original Body AABB and leaves cab/door region completely unchanged.
bpy.context.view_layer.update()
for c in range(3):
 assert min(v.co[c] for v in body.data.vertices)>=min(v.co[c]for v in old.data.vertices)-1e-5
 assert max(v.co[c]for v in body.data.vertices)<=max(v.co[c]for v in old.data.vertices)+1e-5
assert min(v.co.x for v in body.data.vertices)>-4.46
assert min(v.co.z for v in body.data.vertices)>1.30
manifest=dict(role='Additive static boiler/smokebox saddle; no original Body or pivots modified',attachment='Locomotive Body rigid origin',rail_top_datum_m=0,source_body='Locomotive_232/FBX/SM_StdLoco_232_Body.fbx',source_unchanged=True,verification_planned='FBX roundtrip + actual same-camera render + moving wheel/bogie/connecting rod clearances')
dest=export_modules(ROOT.name,[body],manifest)
# Save only the separate refinement copy.
save_scene(dest,'Locomotive_232_SaddleRefinement')
cam=bpy.context.scene.camera
body.hide_render=True
render_views(dest,cam,16.8,['side','three'])
for name in ('side','three'):(dest/(name+'.png')).rename(dest/(name+'_before.png'))
body.hide_render=False
render_views(dest,cam,16.8,['side','three','detail'])
for name in ('side','three','detail'):(dest/(name+'.png')).rename(dest/(name+'_after.png'))
print('SADDLE ADDON GENERATED; RENDER AND ROUNDTRIP REVIEW REQUIRED',flush=True)
