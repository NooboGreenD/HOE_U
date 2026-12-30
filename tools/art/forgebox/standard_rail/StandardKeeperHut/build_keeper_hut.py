"""Optional independent keeper hut, source Y=-logical Y. Pivot ground center."""
import sys,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from build_core import *
reset();c=col('10 Standard turnout keeper hut');m=Mesh()
# X ±1.10, Y ±.925. Logical front -Y = source +Y. Floor near grade, authentic steel foundation.
m.plate('BlackIron',(0,0,.065),(2.20,1.85,.13),.04)
for x in (-.88,.88):
 for y in (-.72,.72):m.plate('IronOxide',(x,y,.04),(.24,.23,.08),.018)
for i in range(13):
 x=-1.05+i*.17;m.box('WoodDark',(x,0,.145),(.164,1.70,.03))
# Interior clear width 2.04m, depth 1.68m, door at X=-.44 width .86.
# Posts, actual openings and plank siding. No opaque dummy panels cover windows.
for x in (-1.05,1.05):
 for y in (-.875,.875):
  m.box('WoodDark',(x,y,1.245),(.11,.105,2.24))
  for z in (.37,1.98):m.rivet('Steel',(x,y+(.057 if y>0 else -.057),z),(0,1 if y>0 else -1,0),.019,.008,8)
# Back wall uninterrupted, two side windows, front door + observation window.
def xwall(y,x0,x1,z0,z1,openings=[]):
 edges=sorted({x0,x1,*[q for a,b,_,_ in openings for q in (a,b)]})
 for a,b in zip(edges,edges[1:]):
  mid=(a+b)/2;windows=[(lo,hi) for xlo,xhi,lo,hi in openings if xlo<mid<xhi]
  zspan=[(z0,z1)] if not windows else [(z0,windows[0][0]),(windows[0][1],z1)]
  for lo,hi in zspan:
   if hi-lo<.005:continue
   n=max(1,math.ceil((hi-lo)/.16))
   for j in range(n):
    z=lo+(hi-lo)*(j+.5)/n;m.box('Wood',((a+b)/2,y,z),(b-a-.006,.105,(hi-lo)/n-.004))
xwall(-.875,-1.0,1.0,.16,2.25)
# Door lower threshold .16, upper2.14, width .88. Window .74×.74 on adjacent front wall.
xwall(.875,-1,1,.16,2.25,[(-.89,-.01,.16,2.14),(.20,.94,1.12,1.86)])
for s in (-1,1):
 x=s*1.05
 # side window at near front y+.20 (source); genuine aperture toward external route.
 for a,b in [(-.82,-.15),(.55,.82)]:
  for j in range(13):m.box('Wood',(x,(a+b)/2,.24+j*.155),(.11,b-a-.006,.15))
 for lo,hi in [(.16,1.16),(1.88,2.25)]:
  n=math.ceil((hi-lo)/.155)
  for j in range(n):m.box('Wood',(x,.20,lo+(hi-lo)*(j+.5)/n),(.11,.694,(hi-lo)/n-.004))
 for y in (-.15,.55):m.box('IronOxide',(x+s*.065,y,1.52),(.045,.044,.77))
 for z in (1.12,1.91):m.box('IronOxide',(x+s*.065,.20,z),(.045,.765,.055))
 m.box('WoodDark',(x+s*.07,.2,1.10),(.19,.82,.078))
 m.box('Glass',(x+s*.016,.2,1.52),(.02,.66,.68))
 m.box('WoodDark',(x+s*.065,.20,1.52),(.045,.038,.72))
# Door jamb/threshold, front observation frame.
for x in (-.91,.01):m.box('IronOxide',(x,.944,1.15),(.045,.10,2.02))
m.box('IronOxide',(-.45,.944,2.165),(.96,.10,.055))
for x in (.17,.97):m.box('IronOxide',(x,.944,1.50),(.045,.10,.79))
for z in (1.10,1.90):m.box('IronOxide',(.57,.944,z),(.84,.10,.048))
m.box('Glass',(.57,.888,1.49),(.71,.02,.71));m.box('WoodDark',(.57,.944,1.50),(.035,.07,.74))
m.box('WoodDark',(.57,.99,1.095),(.91,.18,.065))
# Metal base band and roof trim. Don't cover entrance.
for y in (-.925,.925):
 for x,a in [(-.975,.05),(.50,1.0)] if y>0 else [(0,2.0)]:
  m.box('IronOxide',(x,y,.225),(a,.05,.13))
for x in (-1.106,1.106):m.box('IronOxide',(x,0,.225),(.05,1.75,.13))
# Ribbed iron gabled roof, ridge along X, canopy over door. Max height2.72.
for s in (-1,1):
 for j in range(12):
  x=-1.22+j*.215
  m.beam('BlackIron',(x,0,2.66),(x,s*1.11,2.26),.218,.06)
  m.beam('IronOxide',(x-.10,0,2.70),(x-.10,s*1.13,2.30),.025,.038)
m.tube('IronOxide',(-1.28,0,2.695),(1.28,0,2.695),.045,n=16)
for s in (-1,1):
 m.beam('WoodDark',(-1.24,s*1.12,2.25),(1.24,s*1.12,2.25),.09,.075)
for x in (-1.065,1.065):
 m.add([(x,-.85,2.25),(x,.85,2.25),(x,0,2.57)],[(0,1,2)],'WoodDark')
# Awning projects to 1.23m source +Y, no posts blocking footpath.
for i in range(5):
 x=-.93+i*.20;m.beam('BlackIron',(x,.91,2.20),(x,1.23,2.10),.205,.045)
for x in (-.99,.09):m.beam('IronOxide',(x,.95,2.0),(x,1.22,2.10),.047,.047)
# Shallow entry tread less than 15cm rise; roof gutters and downpipe.
m.plate('WoodDark',(-.45,1.06,.06),(.95,.29,.12),.03)
m.path('IronOxide',[(1.18,-1.08,2.25),(1.18,-1.08,1.85),(1.15,-.98,1.7),(1.15,-.98,.28)],.039,12)
# Interior sparse desk and bench at back/right, leaving standing area and clear entry.
m.plate('WoodDark',(.58,-.58,.87),(.75,.52,.07),.022)
for x in (.27,.86):
 for y in (-.77,-.40):m.box('WoodDark',(x,y,.51),(.065,.065,.69))
m.plate('WoodDark',(-.54,-.58,.48),(.75,.38,.07),.020)
for x in (-.80,-.28):m.box('IronOxide',(x,-.58,.28),(.055,.25,.35))
# Small exterior lantern bracket, not rail signal; warm restrained lamp visual.
m.beam('BlackIron',(-.02,.99,1.96),(-.02,1.13,1.91),.028,.028)
m.plate('IronOxide',(-.02,1.12,1.80),(.11,.11,.14),.018)
m.box('Lamp',(-.02,1.18,1.80),(.075,.018,.095))
body=m.obj('SM_StdTurnout_KeeperHut_Body',(0,0,0),c)
# Separate hinged door default closed; opening rotates inward out of passage.
door=Mesh();xhinge=-.872;y=.89
for i in range(7):
 x=-.852+i*.119;door.box('WoodDark',(x,y,1.15),(.116,.065,1.96))
for z in (.31,1.97):door.box('IronOxide',(-.45,y+.040,z),(.81,.028,.075))
door.beam('Wood',(-.82,y+.043,.35),(-.09,y+.043,1.92),.06,.035)
for z in (.40,1.86):door.tube('Steel',(xhinge,y+.045,z-.065),(xhinge,y+.045,z+.065),.021,n=12)
door.tube('Brass',(-.12,y+.055,1.18),(-.12,y+.12,1.18),.034,n=16)
d=door.obj('SM_StdTurnout_KeeperHut_Door',(xhinge,y,.16),c)
meta=dict(role='Optional keeper hut, later NPC/post; no NPC logic',axis_contract='Source Blender Y=-logical Y; X forward, Z up',root_pivot_logical_m=[5.95,4.35,0],footprint_m=[2.20,1.85],max_awning_local_front_m=1.23,door_forward_logical='-Y',door_pivot_source_m=[xhinge,y,.16],door_open_source_deg=-90,door_open_logical_deg=90,door_nominal_clear_m=[.88,1.98],lever_interact_logical_m=[4.15,2.55,.10],standing_clearance_target_m=[.70,1.80],signals='Independent signal props; reserve walking approach and door clearance')
dest=export_modules(ROOT.name,[body,d],meta)
cam=stage_scene(4,rail=False);bpy.data.objects['STUDIO_FLOOR'].location.z=.32
setcam(cam,(4.5,6.1,4.5),(0,0,1.2),4)
sc=bpy.context.scene;sc.render.resolution_x=1024;sc.render.resolution_y=820
save_scene(dest,'StandardKeeperHut');sc.render.filepath=str(dest/'three.png');bpy.ops.render.render(write_still=True)
d.rotation_euler.z=-math.pi/2
setcam(cam,(-4,5,3.2),(0,.2,1.2),3.7);sc.render.filepath=str(dest/'open.png');bpy.ops.render.render(write_still=True)
print('KEEPER HUT BUILD PASS',flush=True)
