import bpy as b,bmesh,sys,json,random,math
from mathutils import Vector as V
from pathlib import Path
random.seed(90)
stage=int(sys.argv[-1]);fine=stage==2
folder=Path(__file__).parent/('02_Final' if fine else '01_Form');folder.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;studio=b.data.collections.new('Studio');sc.collection.children.link(studio)
manifest={};mats={};args=sys.argv[sys.argv.index("--")+1:-1];b.context.preferences.filepaths.save_version=0
for k,c in dict(Steel=(.072,.066,.059),Stone=(.35,.31,.26),Wall=(.24,.21,.17),Wet=(.172,.163,.123),Moss=(.151,.14,.12),Water=(.027,.073,.079),Bed=(.141,.135,.11),Guide=(.31,.206,.103),Boot=(.08,.067,.05)).items():
 m=mats[k]=b.data.materials.new(k);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=(*c,1)
 if fine and k not in ('Bed','Guide','Boot','Water'):exec((folder.parent/'surface.py').read_text(encoding='utf-8-sig'))
def start():
 global vs,fs,ms,axes
 vs=[];fs=[];ms=[];axes=[]
def prism(poly,y,w,k='Steel',axis=0):
 i=len(vs);n=len(poly);r=list(range(i,i+n));u=[j+n for j in r]
 vs.extend((x,y+dy,z) for dy in (-w/2,w/2) for x,z in poly)
 fs.extend([r,u[::-1]]+[(r[j],u[j],u[j-1],r[j-1]) for j in range(n)])
 ms.extend([k]*(n+2));axes.extend([(axis,random.random(),random.random())]*(n+2))
def box(x,y,z,l,w,h,k='Steel',a=None):
 prism([(x+i*l/2,z+j*h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],y,w,k,[l,w,h].index(max(l,w,h)) if a==None else a)
def save(name,rule,places):
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 keys=list(dict.fromkeys(ms))
 for j in keys:me.materials.append(mats[j])
 uv=me.uv_layers.new()
 for f,key,(a,du,dv) in zip(me.polygons,ms,axes):
  d=max(range(3),key=lambda j:abs(f.normal[j]))
  f.material_index=keys.index(key)
  for i in f.loop_indices:
   p=me.vertices[me.loops[i].vertex_index].co
   u=p[(d+1)%3];v=p[(d+2)%3]
   uv.data[i].uv=(p.x,p.z) if key in ('Wall','Wet') and d==1 else (u+du,v+dv)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 for i,(x,y,z,rot) in enumerate(places):
  o=b.data.objects.new(name,me);sc.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler.z=math.radians(rot)
  mod=o.modifiers.new('Edges','BEVEL');mod.width=(.0016 if 'Steel' in keys else .008) if fine else .003;mod.segments=1;mod.use_clamp_overlap=False;mod.harden_normals=True
 manifest[name]=dict(rule=rule,instances_xyz_m_yaw_deg=places,materials=keys,size_m=[round(max(p[i] for p in vs)-min(p[i] for p in vs),6) for i in range(3)])
C='SpanCenter';A='AllBoundaries';I='InteriorBoundary';S='Start';E='End'

exec((folder.parent/'parts.py').read_text(encoding='utf-8-sig'))



