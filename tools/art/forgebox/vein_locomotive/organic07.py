import random,bmesh
from math import *
for o in list(b.data.collections['Vein core'].objects):
 if o.name.split('.')[0] in ('Heart','Pulse','Fork','Spark','Filament'):b.data.objects.remove(o,do_unlink=True)
rng=random.Random(741)
verts=[];faces=[];data=[];uv=[]
def sweep(fn,width,phase,kind,N,M):
 prev=None;start=len(verts)
 for i in range(N+1):
  t=i/N;p=fn(t);ax=(fn(t+.0001)-fn(t-.0001)).normalized()
  if prev is None:prev=ax.cross(V((0,1,0))).normalized()
  u=(prev-ax*prev.dot(ax)).normalized();prev=u
  v=ax.cross(u);a=phase+(1.45 if kind==1 else .7)*sin(3*t+phase)
  side=u*cos(a)+v*sin(a);norm=ax.cross(side)
  grow=sin(pi*t)**.77
  w=width*([1-.82*t,.054+.96*grow*(1+.085*sin(t*24+phase)),1-.952*t][kind])
  for j in range(M):
   ang=tau*j/M;f=cos(ang)
   pos=p+side*w*f+norm*(w*sin(ang)*(.081 if kind==1 else 1)+(.19*w*f*f if kind==1 else 0))
   verts.append(pos)
   flex=[0,t**1.65,t**1.42][kind]
   light=[.04+.48*max(0,cos(ang*3+phase))**9*(.55+.45*sin(t*30+phase)),.065+.86*(1-abs(f))**5+.32*abs(f)**12,.08+.87*t**5][kind]
   data.append((flex,phase%tau/tau,light,1));uv.append((j/M,t))
   if i:
    k=start+i*M+j;l=start+i*M+(j+1)%M
    faces.append((k-M,l-M,l,k))
 faces.extend([tuple(reversed(range(start,start+M))),tuple(range(start+N*M,start+(N+1)*M))])
def polar(a):return V((cos(a),sin(a),0))
up=V((0,0,1))
for j in range(6):
 a=tau*j/6
 def stem(t):
  return polar(a+3.1*t+.32*sin(11*t+a))*(.069+.038*cos(7*t+2*a)) + up*(1.015*t)
 sweep(stem,.021,a,0,40,12)
 for m in range(5):
  h=.06+.155*m+rng.uniform(-.03,.03)
  origin=stem(h);ph=a+3.1*h+(-1)**m*.74
  length=rng.uniform(.135,.249)
  def blade(t):
   return origin+up*length*(t-.16*sin(4*t))+polar(ph)*(.111*sin(2.2*t))+polar(ph+pi/2)*(.032*sin(6*t+ph)*t)
  sweep(blade,rng.uniform(.022,.044),ph,1,22,12)
  def curl(t):
   return origin+up*(.214*t+.022*sin(7*t))+polar(ph+.46)*(.115*t)+polar(ph+1.98)*(.033*(sin(9*t+ph)-sin(ph)))
  sweep(curl,.006,ph+.46,2,27,7)
me=b.data.meshes.new('Vein_Filaments')
me.from_pydata(verts,[],faces);me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
assert all(e.is_manifold for e in bm.edges)
bm.to_mesh(me);bm.free()
for f in me.polygons:f.use_smooth=len(f.vertices)==4
attr=me.color_attributes.new(name='VeinFlex',type='FLOAT_COLOR',domain='POINT')
for i,c in enumerate(data):attr.data[i].color=c
layer=me.uv_layers.new()
for f in me.polygons:
 seam=min(uv[i][0] for i in f.vertices)==0 and max(uv[i][0] for i in f.vertices)>.8
 for k in f.loop_indices:
  u,v=uv[me.loops[k].vertex_index]
  layer.data[k].uv=(1 if seam and u==0 else u,v)
o=b.data.objects.new('Vein_WPO',me);b.data.collections['Vein core'].objects.link(o);o.location=(.154,-.666,1.30)
o['Vertex RGB']='R bend weight | G phase | B emission mask'
r=max(hypot(v.x,v.y) for v in verts)
print('Core:',len(verts),len(faces),'radius',r,'Z',min(v.z for v in verts),max(v.z for v in verts))
assert r<.275
mat=b.data.materials.new('Vein_Living');mat.use_nodes=True;me.materials.append(mat)
mat.diffuse_color=(.019,.15,.13,1)
t=mat.node_tree;new=t.nodes.new;link=t.links.new;p=t.nodes['Principled BSDF']
p.inputs['Roughness'].default_value=.31;p.inputs['Subsurface Weight'].default_value=.095;p.inputs['Subsurface Scale'].default_value=.003
vc=new('ShaderNodeVertexColor');vc.layer_name='VeinFlex';vc.location=(-900,0)
sep=new('ShaderNodeSeparateColor');sep.location=(-705,0);link(vc.outputs[0],sep.inputs[0])
ramp=new('ShaderNodeValToRGB');ramp.location=(-465,300);es=ramp.color_ramp.elements
es[0].color=(.003,.009,.012,1);es[1].color=(.08,.56,.47,1);es.new(.36).color=(.009,.095,.086,1)
link(sep.outputs[2],ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Base Color'])
load=new('ShaderNodeValue');load.name=load.label='EngineLoad';load.location=(-690,-230);load.outputs[0].default_value=.42
powr=new('ShaderNodeMath');powr.operation='POWER';powr.location=(-460,-80);powr.inputs[1].default_value=2.65;link(sep.outputs[2],powr.inputs[0])
gain=new('ShaderNodeMath');gain.operation='MULTIPLY_ADD';gain.location=(-450,-310);gain.inputs[1].default_value=4.5;gain.inputs[2].default_value=.22;link(load.outputs[0],gain.inputs[0])
mul=new('ShaderNodeMath');mul.operation='MULTIPLY';mul.location=(-240,-80);link(powr.outputs[0],mul.inputs[0]);link(gain.outputs[0],mul.inputs[1])
p.inputs['Emission Color'].default_value=(.025,.83,1,1);link(mul.outputs[0],p.inputs['Emission Strength'])

