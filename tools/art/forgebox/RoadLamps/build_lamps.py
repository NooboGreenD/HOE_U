"""Three independent roadside luminaire props for Forgebox road profiles. No gameplay or UE edits."""
import bpy,sys,math,json,numpy as np
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/'standard_rail'))
from build_core import *
reset();c=col('10 Road lamp variants')
def lantern(m,center,r,h,mat='BlackIron',n=6):
 x,y,z=center
 # Lower and upper metal perimeter rings, framed glazing, warm low-strength core.
 for k,rr in [(-.5,r*.80),(.34,r)]:
  m.lathe(mat,(x,y,z+k*h),[(-.018,rr*.83),(-.018,rr),(.018,rr),(.018,rr*.83)],'z',n)
 # Hexagonal tints as individual glass panes, not opaque silhouette.
 v=[]
 for dz,rr in [(-h*.46,r*.80),(h*.32,r)]:
  v.extend([(x+rr*cos(math.tau*j/n),y+rr*sin(math.tau*j/n),z+dz)for j in range(n)])
 m.add(v,[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)],'Glass')
 for j in range(n):
  a=math.tau*j/n;start=(x+r*.80*cos(a),y+r*.80*sin(a),z-h*.48);end=(x+r*cos(a),y+r*sin(a),z+h*.36)
  m.beam(mat,start,end,.019,.018)
 m.lathe('IronOxide',(x,y,z+h*.38),[(0,r*1.12),(.025,r*1.15),(.10,r*.66),(.14,.035),(.14,.018),(0,.018)],'z',n)
 m.tube('Brass',(x,y,z+h*.38+.12),(x,y,z+h*.38+.18),.033,.018,12)
 m.tube('Lamp',(x,y,z-h*.27),(x,y,z+h*.18),.035,.030,16)
def attach_bolts(m,r,z,n=4):
 for j in range(n):
  a=math.tau*j/n+math.pi/4;m.rivet('Steel',(r*cos(a),r*sin(a),z),(0,0,1),.020,.012,8)
# Intercity stone plinth and wrought iron neck, restrained period metal/detail.
m=Mesh()
m.lathe('StoneOre',(0,0,0),[(0,.245),(.075,.245),(.10,.211),(.21,.211),(.25,.177),(.25,0),(0,0)],'z',8)
m.lathe('BlackIron',(0,0,.25),[(0,.165),(.055,.170),(.085,.135),(.25,.116),(.34,.085),(.47,.067),(2.08,.044),(2.17,.064),(2.20,.064),(2.20,.028),(0,.028)],'z',24)
attach_bolts(m,.14,.29)
for z,r in [(.42,.12),(.58,.095),(2.40,.065),(.99,.068)]:
 m.ring('IronOxide',(0,0,z),0,r,.012,'z',24)
for s in (-1,1):
 m.path('IronOxide',[(s*.055,0,2.24),(s*.07,-.12,2.42),(s*.04,-.29,2.57),(0,-.40,2.65)],.026,12)
m.path('BlackIron',[(0,0,2.41),(0,0,2.67),(0,-.045,2.86),(0,-.15,3.015),(0,-.31,3.10),(0,-.48,3.08),(0,-.54,3.00)],.040,14)
m.tube('BlackIron',(0,-.54,3.05),(0,-.54,2.99),.032,n=12)
lantern(m,(0,-.54,2.73),.15,.42,'BlackIron',6)
m.tube('Brass',(0,-.54,2.51),(0,-.54,2.47),.038,.018,16)
cobble=m.obj('SM_Forgebox_RoadLamp_Cobbled',(0,0,0),c)
# Gravel: economical riveted steel pipe post, short elbow and hood, not a rescaled ornate lamp.
m=Mesh()
m.plate('IronOxide',(0,0,.045),(.26,.26,.09),.028);attach_bolts(m,.105,.093)
m.lathe('BlackIron',(0,0,.085),[(0,.092),(.09,.092),(.16,.064),(2.02,.049),(2.12,.049),(2.12,.027),(0,.027)],'z',20)
m.ring('IronOxide',(0,0,.22),0,.072,.012,'z',18)
m.path('BlackIron',[(0,0,2.205),(0,-.042,2.30),(0,-.11,2.38),(0,-.25,2.415),(0,-.34,2.415)],.037,14)
m.beam('IronOxide',(0,0,2.06),(0,-.29,2.39),.035,.035)
m.lathe('IronOxide',(0,-.34,2.38),[(0,.145),(.023,.16),(.055,.118),(.09,.055),(.11,.04),(.11,.025),(0,.025)],'z',24)
m.tube('Glass',(0,-.34,2.25),(0,-.34,2.38),.09,.12,24)
m.tube('Lamp',(0,-.34,2.27),(0,-.34,2.35),.043,.045,20)
m.ring('BlackIron',(0,-.34,2.25),0,.09,.013,'z',24)
gravel=m.obj('SM_Forgebox_RoadLamp_Gravel',(0,0,0),c)
# Dirt: cut timber, blackened iron band and rustic hanging cage. Smallest silhouette.
m=Mesh()
m.plate('StoneOre',(0,0,.035),(.25,.25,.07),.025)
m.plate('WoodDark',(0,0,1.005),(.18,.20,1.89),.021)
m.plate('IronOxide',(0,0,.16),(.205,.225,.15),.015)
m.plate('IronOxide',(0,0,1.83),(.205,.225,.088),.013)
for x in (-.105,.105):
 for z in (.12,.21,1.83):m.rivet('Steel',(x,0,z),(1 if x>0 else -1,0,0),.018,.010,8)
m.plate('Wood', (0,-.19,1.865),(.13,.49,.11),.014)
m.beam('WoodDark',(0,-.02,1.60),(0,-.32,1.82),.068,.068)
m.rivet('BlackIron',(0,-.40,1.92),(0,0,1),.021,.013,8)
m.tube('BlackIron',(0,-.40,1.86),(0,-.40,1.79),.022,n=12)
lantern(m,(0,-.40,1.57),.107,.34,'BlackIron',4)
rustic=m.obj('SM_Forgebox_RoadLamp_Dirt',(0,0,0),c)
# Freeze each separate rigid FBX at root. Conventional world-builder import axis matching narrow scene.
parts=[cobble,gravel,rustic];meta={}
emits=[(0,.54,2.73),(0,.34,2.31),(0,.40,1.57)]
for ob,pos,profile,base,roadwidth,shoulder in zip(parts,emits,['Cobbled','Gravel','Dirt'],[.49,.26,.25],[6,4.5,3.2],[.75,.50,.35]):
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 p=ROOT/(ob.name+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
 bb=[[float(fn(v.co[i]for v in ob.data.vertices))for i in range(3)]for fn in(min,max)]
 assert abs(bb[0][2])<.00001
 meta[profile]=dict(file=p.name,pivot_logical_cm=[0,0,0],bounds_source_m=bb,emitter_logical_cm=[round(v*100,3)for v in pos],emitter_source_m=[pos[0],-pos[1],pos[2]],logical_arm='local +Y points to road / source -Y',base_footprint_max_m=base,road_width_m=roadwidth,shoulder_width_m=shoulder,minimum_from_road_center_m=roadwidth/2+shoulder+base/2,material_slots=[m.name for m in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons),source_material_directory='../standard_rail/Textures',note='Lamp slot visual emissive only, glass separate material; engine handles Point/Rect light at emitter; no bloom baked')
(ROOT/'manifest.json').write_text(json.dumps(meta,indent=2))
# Actual visual lineup, keep source asset meshes at origin until display copies.
preview=col('99 Preview lineup')
for p in parts:p.hide_render=True
for i,o in enumerate(parts):
 d=o.copy();d.data=o.data;preview.objects.link(d);d.location.x=(i-1)*1.8;d.hide_render=False
cam=stage_scene(6,rail=False);bpy.data.objects['STUDIO_FLOOR'].location.z=.32
sc=bpy.context.scene;setcam(cam,(4.8,-7,4.2),(0,-.12,1.6),6.1)
sc.render.resolution_x=1200;sc.render.resolution_y=900
save_scene(ROOT,'RoadLamps');sc.render.filepath=str(ROOT/'variants.png');bpy.ops.render.render(write_still=True)
for j,o in enumerate(preview.objects):
 for q in preview.objects:q.hide_render=True
 o.hide_render=False
 x=o.location.x;setcam(cam,(x+2.6,-4.8,3),(x,-.15,meta[['Cobbled','Gravel','Dirt'][j]]['bounds_source_m'][1][2]/2),4.0)
 sc.render.resolution_x=780;sc.render.resolution_y=980;sc.render.filepath=str(ROOT/(['cobbled','gravel','dirt'][j]+'.png'));bpy.ops.render.render(write_still=True)
print('ROAD LAMPS SOURCE PASS',flush=True)
