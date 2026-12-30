import bpy as b,math,sys,json
from pathlib import Path
from mathutils import Vector
root=Path(__file__).parent;src=root.parent.parent/'w04/city_tools/TowerPrototypeFBX'
out=root/'00_Reference';refs=json.loads((out/'manifest.json').read_text())
b.ops.wm.read_factory_settings(use_empty=True);sc=b.context.scene;b.context.preferences.filepaths.save_version=0
def obj(name,data,p):
 o=b.data.objects.new(name,data);sc.collection.objects.link(o);o.location=p;return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def lights():
 sc.world=b.data.worlds.new('North');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.51,.59,.72,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.84
 sun=b.data.lights.new('Sun','SUN');sun.energy=3.68;sun.angle=.107;sun.color=(1,.828,.629);aim(obj('Sun',sun,(-12,-9,16)),(0,0,0))
 for P,T in [((19,-12,32),(5,0,21)),((-25,9,24),(-9,0,11))]:
  L=b.data.lights.new('Sky','AREA');L.energy=2490;L.size=16;aim(obj('Sky',L,P),T)
 sc.render.engine='CYCLES';sc.cycles.samples=2;sc.cycles.use_denoising=True;sc.cycles.max_bounces=2;sc.render.resolution_percentage=100;sc.view_settings.look='AgX - Medium High Contrast'
def camera(n,p,t,w):
 m=b.data.cameras.new(n)
 if w:m.type='ORTHO';m.ortho_scale=w
 else:m.lens=32
 o=obj(n,m,p);aim(o,t);return o
def render(cam,x,y):
 sc.camera=cam;sc.render.resolution_x=x;sc.render.resolution_y=y;sc.render.filepath=str(out/(cam.name+'.png'));b.ops.render.render(write_still=True)
def source(k):
 prev=set(sc.objects)
 b.ops.wm.fbx_import(filepath=str(src/('SM_HOE_'+k+'_Proto.fbx')))
 o=next(o for o in sc.objects if o not in prev and o.type=='MESH');o.rotation_euler=(0,0,0)
 return o
def plain(name,v):
 m=b.data.materials.new(name);m.diffuse_color=(*v,1);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=m.diffuse_color;return m
def study():
 lights();parts={k:source(k) for k in refs};stone=plain('Shell',(.36,.337,.297));amber=plain('Door',(.55,.292,.11));slate=plain('Crown',(.217,.284,.319))
 for k,o in parts.items():
  o.data.materials.clear();o.data.materials.append(amber if 'Door' in k or 'Landing' in k and 'Tower' in k else slate if 'Roof' in k else stone)
  o.hide_render=True
 for i in range(12):
  k='Tower_DoorSector30' if i in (0,6) else 'Tower_ShellSector30'
  o=obj('Ring',parts[k].data,(0,0,0));o.rotation_euler.z=i*math.pi/6
  if i in (0,6):obj('Step',parts['Tower_RadialLanding'].data,(0,0,0)).rotation_euler.z=i*math.pi/6
 obj('Crown',parts['Tower_ObservationRoof'].data,(0,0,8))
 gate=parts['GatehouseFinalLanding'];gate.location=(60,0,0);gate.scale=refs['GatehouseFinalLanding']['bp_scale'];gate.hide_render=False
 # separate view layers by clipping other objects
 views=[('tower',(30,-20,22),(0,0,4),26),('hatch',(0,0,44),(0,0,8),23),('gate',(8,0,7),(60,0,7),54),('gate_top',(60,0,65),(60,0,0),43)]
 cams=[camera(*v) for v in views];sc.camera=cams[0]
 b.ops.wm.save_as_mainfile(filepath=str(out/'PrototypeViews.blend'))
 for i,cam in enumerate(cams):
  for o in sc.objects:
   if o.type=='MESH':o.hide_render=(o!=gate if i>=2 else o in parts.values())
  render(cam,650,590)
if __name__=='__main__':study()
