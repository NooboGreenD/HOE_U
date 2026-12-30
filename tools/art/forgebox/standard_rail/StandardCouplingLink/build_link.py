"""Rigid separate link eyes and adjustable stem, independent from original standard bodies."""
import sys,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from build_core import *
reset();c=col('10 Standard coupling link')
# Pivot exactly at original pin center, link eye horizontal just above original socket.
# A forged eye with center Z+.12, inner R.060 and outer R.100 (original pin R.055).
eye=Mesh();eye.lathe('Steel',(0,0,.12),[(-.02,.060),(-.02,.093),(-.014,.100),(.014,.100),(.02,.093),(.02,.060)],'z',40)
eye.plate('BlackIron',(.102,0,.12),(.055,.105,.04),.009)
eye.tube('Steel',(.084,0,.12),(.125,0,.12),.048,.033,20)
for s in (-1,1):eye.rivet('IronOxide',(.094,s*.037,.145),(0,0,1),.012,.006,10)
head=eye.obj('SM_StdCoupling_LinkEye',(0,0,0),c)
# Adjustable stem only: nominal 26cm from X=-.13 to+.13, eye lug starts .12m from each pin.
stem=Mesh();stem.tube('BlackIron',(-.13,0,.12),(.13,0,.12),.028,.028,24)
stem.tube('Steel',(-.073,0,.12),(.073,0,.12),.043,.043,18)
for x in (-.07,.07):stem.tube('IronOxide',(x-.008,0,.12),(x+.008,0,.12),.044,.044,16)
for s in (-1,1):
 for j in range(5):stem.ring('Steel',(s*(.082+j*.009),0,.12),0,.030,.004,'x',20)
shaft=stem.obj('SM_StdCoupling_LinkStem',(0,0,0),c)
meta=dict(role='Standard rail visible shared pin link (visual only)',nominal_pin_span_m=.50,accepted_pin_span_m=[.25,.75],eye_pivot='each actual world coupling pin, same eye yaw opposite 180deg',eye_center_offset_m=[0,0,.12],eye_inner_radius_m=.06,eye_outer_radius_m=.10,original_pin_radius_m=.055,eye_lug_offset_m=.12,stem_pivot='midpoint actual pin transforms',nominal_stem_span_m=.26,stem_x_scale_formula='(pin_distance_m - 0.24)/0.26; clamp at [0.25,0.75] distance only; do not scale fixed eye',no_collision=True)
dest=export_modules(ROOT.name,[head,shaft],meta)
# Actual nominal linked pair and representative existing-pin proxies (preview only).
pcol=col('99 Preview')
h2=head.copy();h2.data=head.data;pcol.objects.link(h2);head.location.x=-.25;h2.location.x=.25;h2.rotation_euler.z=math.pi
pins=Mesh()
for x in (-.25,.25):
 pins.tube('IronOxide',(x,0,-.16),(x,0,.16),.055,.052,16)
 pins.ring('BlackIron',(x,0,0),0,.085,.02,'z',24)
pins.obj('Preview existing vertical pin geometry',(0,0,0),pcol)
cam=stage_scene(2,rail=False);bpy.data.objects['STUDIO_FLOOR'].location.z=.11
setcam(cam,(.48,-.77,.73),(0,0,.025),1.05);sc=bpy.context.scene;sc.render.resolution_x=900;sc.render.resolution_y=700
save_scene(dest,'StandardCouplingLink')
sc.render.filepath=str(dest/'linked_nominal.png');bpy.ops.render.render(write_still=True)
print('LINK BUILD PASS',flush=True)
