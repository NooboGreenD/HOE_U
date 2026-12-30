import bpy as b,random,json,math
from mathutils import Vector,noise
from pathlib import Path
from math import sin,cos
root=Path(__file__).parent
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;random.seed(47)
def stone(name,col,wood=False):
 m=b.data.materials.new(name);m.use_nodes=True;t=m.node_tree;link=t.links.new
 bs=t.nodes.get('Principled BSDF')
 def node(k,x,y):
  o=t.nodes.new('ShaderNode'+k);o.location=(x,y);return o
 xyz=node('TexCoord',-1200,0)
 scale=node('VectorMath',-1000,0);scale.operation='MULTIPLY';scale.inputs[1].default_value=(.24,4,4) if wood else (1,1,1.35)
 link(xyz.outputs['Object'],scale.inputs[0])
 def tex(f,y):
  a=node('TexNoise',-780,y);a.inputs['Scale'].default_value=f;a.inputs['Detail'].default_value=6;a.inputs['Roughness'].default_value=.69;link(scale.outputs[0],a.inputs[0]);return a.outputs[0]
 mix=node('Math',-550,100);mix.operation='MULTIPLY';link(tex(5,400),mix.inputs[0]);fine=tex(115,-60);link(fine,mix.inputs[1])
 ramp=node('ValToRGB',-360,400)
 for e,k,u in zip(ramp.color_ramp.elements,[.22,2.4],[.135,.38]):
  e.position=u;e.color=(*[x*k for x in col],1)
 link(mix.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
 bump=node('Bump',-380,-150);bump.inputs['Strength'].default_value=.52;bump.inputs['Distance'].default_value=.006;link(mix.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal']);link(fine,bs.inputs['Roughness'])
 return m
mats=[stone('Slate',(.084,.083,.077)),stone('Granite',(.17,.154,.123)),stone('Silt',(.115,.083,.057)),stone('Drift',(.118,.067,.034),True)]
objs=[];data={}
def save(o,name,loc):
 o.name=name;m=o.data;m.update()
 v=[p.co for p in m.vertices];lo=Vector(map(min,zip(*v)));hi=Vector(map(max,zip(*v)))
 mid=(lo+hi)*.5;mid.z=lo.z
 for p in v:p-=mid
 m.update()
 uv=m.uv_layers.active or m.uv_layers.new()
 for f in m.polygons:
  a=max(range(3),key=lambda j:abs(f.normal[j]));i,j=[q for q in range(3) if q!=a]
  for l in f.loop_indices:
   p=v[m.loops[l].vertex_index];uv.data[l].uv=(p[i],p[j])
 b.ops.object.select_all(action='DESELECT');o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,mesh_smooth_type='FACE')
 data[name]=dict(size_m=list(hi-lo),tris=len(m.loop_triangles),slots=[x.name for x in m.materials])
 o.location=(*loc,0);objs.append(o)
def rock(size,n,mat,expo,seed):
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=n);o=b.context.object;o.data.materials.append(mats[mat])
 for p in o.data.vertices:
  u=p.co.copy();k=1+.22*noise.noise(u*1.6+Vector((seed,0,0)))+.066*noise.noise(u*5)
  a,c,h=[math.copysign(abs(x)**expo,x)*k for x in u]
  p.co=((a+.19*h)*size[0],c*size[1],(h+.16*a-.12*c)*size[2])
 for f in o.data.polygons:f.use_smooth=expo>.7
 return o
for i,(name,size,ex,loc) in enumerate([('Shelf',(.68,.4,.19),.55,(-.88,.59)),('Boulder',(.54,.44,.44),.9,(.46,.65)),('Shard',(.31,.24,.31),.62,(1.47,.65)),('Cobble',(.23,.18,.13),.94,(1.38,-.2))]):
 save(rock(size,4,i%3,ex,i),name,loc)
group=[];centers=[]
for i in range(140):
 x=random.uniform(-.58,.58);y=random.uniform(-.24,.24);r=random.uniform(.024,.108)
 if any(math.hypot(x-a,y-c)<1.14*(r+d) for a,c,d in centers):continue
 centers.append((x,y,r));o=rock((r,r*.76,r*.48),2,i%3,.9,i);o.location=(x,y,r*.54);group.append(o)
b.ops.object.select_all(action='DESELECT')
for o in group:o.select_set(True)
b.ops.object.join();o=b.context.object;b.ops.object.transform_apply(location=True,rotation=True,scale=True);save(o,'Shingle',(.22,-.29))
v=[];faces=[]
def twig(path):
 for i,(*p,r) in enumerate(path):
  u=(Vector(path[min(i+1,len(path)-1)][:3])-Vector(path[max(0,i-1)][:3])).normalized();a=u.cross(Vector((0,0,1))).normalized();d=u.cross(a);k=len(v)
  for j in range(14):
   t=j*math.tau/14;v.append(Vector(p)+r*(a*cos(t)+d*sin(t))*(1+.14*sin(t*5+i*.4))+u*(random.uniform(-.03,.03) if i==len(path)-1 else 0))
   if i:
    l=k+(j+1)%14;faces.append((k+j-14,l-14,l,k+j))
  if not i:faces.append(tuple(reversed(range(k,k+14))))
 faces.append(tuple(range(k,k+14)))
twig([(-.95,0,.16,.115),(-.78,.06,.12,.104),(-.41,.03,.095,.089),(-.2,.08,.105,.07),(.14,.02,.08,.076),(.42,-.07,.06,.053),(.71,-.09,.135,.041),(.98,-.21,.17,.019)])
twig([(-.45,.03,.1,.062),(-.34,.16,.21,.048),(-.13,.29,.26,.034),(.06,.32,.38,.015)])
twig([(.39,-.06,.07,.037),(.54,.08,.095,.028),(.83,.16,.08,.013)])
twig([(-.77,.06,.13,.06),(-.87,-.13,.14,.043),(-1.04,-.23,.22,.022)])
m=b.data.meshes.new('Snag');m.from_pydata(v,[],faces);m.materials.append(mats[3]);o=b.data.objects.new('Snag',m);sc.collection.objects.link(o);save(o,'Snag',(-.3,-1))
(root/'manifest.json').write_text(json.dumps(dict(pivot='bottom XY center',units='m',uv0='box 1m repeat',materials='Blender procedural object-space PBR, recreate separately in UE',modules=data),indent=2))
b.ops.mesh.primitive_plane_add(size=40,location=(0,0,-.002));floor=b.context.object;mat=b.data.materials.new('Studio');mat.diffuse_color=(.21,.196,.168,1);floor.data.materials.append(mat)
sc.world=b.data.worlds.new('Cloud');sc.world.color=(.48,.55,.64)
b.ops.object.light_add(type='AREA',location=(-2,-1,4));l=b.context.object;l.data.energy=430;l.data.size=3
b.ops.object.camera_add();cam=b.context.object;cam.data.type='ORTHO';sc.camera=cam;sc.render.engine='CYCLES';sc.cycles.samples=6;sc.render.resolution_x=900;sc.render.resolution_y=620;sc.render.resolution_percentage=100
for name,pos,target,w in [('kit',(1,-6,5),(0,0,.15),4.45),('detail',(1,-4,1.6),(-.12,-.55,.14),2.6)]:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=w
 sc.render.filepath=str(root/(name+'.png'))
 if name=='kit':b.ops.wm.save_as_mainfile(filepath=str(root/'RiverBank.blend'),compress=True)
 b.ops.render.render(write_still=True)
for k,e in data.items():
 b.ops.wm.read_factory_settings(use_empty=True);b.ops.wm.fbx_import(filepath=str(root/(k+'.fbx')))
 o,=b.context.selected_objects
 assert o.location.length<1e-5 and (o.dimensions-Vector(e['size_m'])).length<.0001 and o.data.uv_layers and len(o.data.loop_triangles)==e['tris']
print('PASS',len(data))
