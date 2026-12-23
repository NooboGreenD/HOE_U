"""Shared W06 kit. Coordinates in centimetres, +Y faces out from each facade."""
from pathlib import Path
import math,json,sys
from math import sin,cos,pi,hypot,atan2,degrees
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
import unreal as u
from build_west_forecourts import art,Mesh,butt,ring,curved_pipe,shoe,crate,lamp,awning
from build_w05_yards import merge,tug
eal=u.EditorAssetLibrary
art.pal['lime']=u.load_asset('/Game/HOE/World/West/Ashwood/M_W05_Lime')
assert art.pal['lime']
rows={}
def publish(name,m):
    asset=dest+'/SM_W06_'+name
    if eal.does_asset_exist(asset):return
    dy,slots=art.base.to_dynamic(m)
    assert dy.get_triangle_count() and all(art.pal[k] for k in slots)
    opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opt.enable_recompute_normals=False
    u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dy,asset,opt)
    sm=u.load_asset(asset)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[art.pal[k] for k in slots]
    opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False
    opt.enable_recompute_tangents=True
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dy,sm,opt,u.GeometryScriptMeshWriteLOD())
    sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(sm,False)
    print('VIOLET_MESH',name,dy.get_triangle_count(),len(slots))
def put(name,k,x=0,y=0,z=None,yaw=0,solid=True,label=None):
    if z is None:z=height(k,x,y)
    key='W06_'+(label or name)
    assert key not in rows,key
    rows[key]=[name,(*xy(k,x,y),z),yaw,solid]
def finish(name):
    (src/(name+'.json')).write_text(json.dumps(rows,indent=1))
    print('VIOLET_BUILT',name,len(rows))
def beam(m,k,a,b,w,h=None):
    x,y,z=[v-u for u,v in zip(a,b)]
    m.box(k,[(u+v)/2 for u,v in zip(a,b)],(hypot(x,y,z)+1,w,h or w),degrees(atan2(y,x)),degrees(atan2(z,hypot(x,y))))
def plankway(m,line,width=260,high=True,rails=True):
    # Slightly irregular joints over two buried longitudinal bearers. Maximum gap 1.8 cm.
    for a,b in zip(line,line[1:]):
        x,y,z=a;dx,dy,dz=[v-u for u,v in zip(a,b)];length=hypot(dx,dy)
        yaw=degrees(atan2(dy,dx));n=round(length/32)
        def p(t,w,h=0):return (x+t*dx-w*dy/length,y+t*dy+w*dx/length,z+dz*t+h)
        for i in range(n):
            m.box(m.rng.choice(['fir','grey','oak','grey','wood']),p((i+.5)/n,0,-8),(length/n-1.6,width+m.rng.uniform(-6,11),16),yaw)
        for s in (-1,1):
            w=s*(width*.5-29)
            beam(m,'dark',p(0,w,-21),p(1,w,-21),27)
            if not high:continue
            cnt=max(1,round(length/310))
            for i in range(cnt):
                t=i/cnt;t1=(i+1)/cnt
                px,py,pz=p(t,w)
                art.post(m,px,py,pz+(105 if rails else 11),pz-820,13)
                if i%2==0:beam(m,'wood',p(t,w,-230),p(t1,w,-30),13)
                if rails:
                    m.tube('wood',p(t,w,90),p((t+t1)/2,w,68),4,4,5)
                    m.tube('wood',p((t+t1)/2,w,68),p(t1,w,90),4,4,5)
def cable(m,a,b,sag=50,r=4,k='wood',n=9):
    def p(t):return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t,a[2]*(1-t)+b[2]*t-4*t*(1-t)*sag)
    for i in range(n):m.tube(k,p(i/n),p((i+1)/n),r,r,5)
def wild(m,line,rad,depth=0):
    # Thicker outer charcoal sheath and narrow fissures, with veins branching from the main shoot.
    q=m.rng
    for j,(a,b) in enumerate(zip(line,line[1:])):
        r=rad*(1-.83*j/(len(line)-1))
        m.tube('obsidian',a,b,r,r*.9,8)
        m.tube('vein',(a[0],a[1]+r*.92,a[2]+r*.38),(b[0],b[1]+r*.83,b[2]+r*.38),r*.102,r*.082,5)
        if not depth and j%2==1:
            f=q.choice([1,-1]);x,y,z=a
            wild(m,[a,(x+f*r*2,y+2,z+r*1.1),(x+f*r*3.1,y-2,z+r*4),(x+f*r*6,y+1,z+r*5.2)],r*.43,1)
def stonepath(m,k,line,w=330,bias=0):
    # Chipped, separate courses and muddy shoulders following the actual PCG terrain.
    for (x,y),(X,Y) in zip(line,line[1:]):
        dx=X-x;dy=Y-y;d=hypot(dx,dy);n=max(1,round(d*100/96))
        a=degrees(atan2(dy,dx));q=m.rng
        for j in range(n):
            count=3+(j%2)
            step=w/count
            for i in range(count):
                off=(i+.5-count*.5)*step+q.uniform(-2,2)
                px=x+dx*(j+.5)/n-off*dy/(100*d)
                py=y+dy*(j+.5)/n+off*dx/(100*d)
                h=height(k,px,py)
                dh=height(k,px+dx/(2*n),py+dy/(2*n))-height(k,px-dx/(2*n),py-dy/(2*n))
                m.box(q.choice(['rock','rock','stone']),(px*100,py*100,h+bias-15+q.uniform(-1,1)),(100*d/n-2,step-1,39),a+q.uniform(-1,1),degrees(atan2(dh,100*d/n)))
def turn(m,part,k,x,y,z,yaw):
    merge(m,part,(100*x,100*y,z),yaw)
