import bpy as b,bmesh,sys,json,random,math
from mathutils import Vector as V
from pathlib import Path
random.seed(90)
stage=int(sys.argv[-1]);fine=stage==2
folder=Path(__file__).parent/('02_Final' if fine else '01_Form');folder.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene;studio=b.data.collections.new('Studio');sc.collection.children.link(studio)
manifest={};mats={};args=sys.argv[sys.argv.index("--")+1:-1];b.context.preferences.filepaths.save_version=0
for k,c in dict(Wood=(.34,.219,.12),Oak=(.235,.143,.076),End=(.27,.156,.085),Stone=(.24,.232,.199),Hemp=(.324,.199,.092),Iron=(.084,.062,.047),Bed=(.141,.135,.11),Guide=(.31,.206,.103),Boot=(.08,.067,.05)).items():
 m=mats[k]=b.data.materials.new(k);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=(*c,1)
 if fine and k not in ('Bed','Guide','Boot'):exec((folder.parent/'surface.py').read_text(encoding='utf-8-sig'))
def start():
 global vs,fs,ms,axes
 vs=[];fs=[];ms=[];axes=[]
def prism(poly,y,w,k='Oak',axis=0):
 i=len(vs);n=len(poly);r=list(range(i,i+n));u=[j+n for j in r]
 vs.extend((x,y+dy,z) for dy in (-w/2,w/2) for x,z in poly)
 fs.extend([r,u[::-1]]+[(r[j],u[j],u[j-1],r[j-1]) for j in range(n)])
 ms.extend([k]*(n+2));axes.extend([(axis,random.random(),random.random())]*(n+2))
def box(x,y,z,l,w,h,k='Oak',a=None):
 prism([(x+i*l/2,z+j*h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],y,w,k,[l,w,h].index(max(l,w,h)) if a==None else a)

exec((folder.parent/'geometry.py').read_text(encoding='utf-8-sig'))
