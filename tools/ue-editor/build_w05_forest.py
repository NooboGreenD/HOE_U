"""W05 only. New branch cards and multi-distance woodland, retaining native HOE planting and trunk positions."""
import math,random,sys,json
from math import cos,sin,pi
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import dress_borpassazh_level as base
from build_west_banks import setprops
src=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail'
dest='/Game/HOE/World/West/Ashwood'
eal=u.EditorAssetLibrary
if not eal.does_directory_exist(dest):eal.make_directory(dest)

def material(cards,atlas='W05_Bough'):
    name='M_'+atlas if cards else 'M_W05_Timber'
    if eal.does_asset_exist(dest+'/'+name):return u.load_asset(dest+'/'+name)
    base.MAT_DIR=dest
    m=base._new_material(name)
    setprops(m,used_with_instanced_static_meshes=True)
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    vc=e(m,u.MaterialExpressionVertexColor,-1080,-200)
    rnd=e(m,u.MaterialExpressionPerInstanceRandom,-1100,0)
    mul=u.MaterialExpressionMultiply
    lum=op(m,u.MaterialExpressionLinearInterpolate,-860,0,None,None,rnd,const_a=.63,const_b=1.27)
    tint=op(m,mul,-580,-40,vc,lum)
    if cards:
        path=dest+'/T_'+atlas
        if not eal.does_asset_exist(path):
            task=setprops(u.AssetImportTask(),filename=str(src/('T_'+atlas+'.tga')),destination_path=dest,automated=True,replace_existing=False,save=False)
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex=u.load_asset(path)
        assert tex
        setprops(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS,
                 address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP)
        assert eal.save_loaded_asset(tex,False)
        setprops(m,blend_mode=u.BlendMode.BLEND_MASKED,two_sided=True,opacity_mask_clip_value=.39)
        t=e(m,u.MaterialExpressionTextureSample,-830,220,texture=tex,sampler_type=base._sampler(tex))
        tint=op(m,mul,-340,-60,tint,(t,'R'))
        assert link(t,'G',prop.MP_OPACITY_MASK)
    else:
        t=u.load_asset('/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq')
        noise=e(m,u.MaterialExpressionTextureSample,-850,220,texture=t,sampler_type=base._sampler(t))
        grain=op(m,u.MaterialExpressionLinearInterpolate,-620,200,None,None,(noise,'R'),const_a=.59,const_b=1.36)
        tint=op(m,mul,-340,-60,tint,grain)
    assert link(tint,'',prop.MP_BASE_COLOR)
    assert link(e(m,u.MaterialExpressionConstant,-320,390,r=.83),'',prop.MP_ROUGHNESS)
    assert link(e(m,u.MaterialExpressionConstant,-320,490,r=.18),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def scaled(c,f):return tuple(max(.002,min(.94,x*f)) for x in c)
def rgb(*q):return tuple((a/255.)**2.2 for a in q)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def times(a,s):return tuple(x*s for x in a)
def diff(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def unit(d):return times(d,1/max(1e-6,math.hypot(*d)))
bark=rgb(89,64,47)
foliage=[rgb(179,86,39),rgb(197,119,50),rgb(62,81,66),rgb(124,68,42),rgb(146,85,40)]

class Model:
    def __init__(self,seed):
        self.r=random.Random(seed)
        self.parts={}
    def face(self,points,color,inside=None,card=False,uv=None,normal=None):
        pts,nrm,col,uvs,idx=self.parts.setdefault(card,([],[],[],[],[]))
        n=unit(cross(diff(points[2],points[0]),diff(points[1],points[0])))
        if inside is not None and sum(x*y for x,y in zip(n,diff(points[0],inside)))<0:
            points=points[::-1]
            n=times(n,-1)
        j=len(pts)
        pts.extend(points)
        nrm.extend([normal or n]*len(points))
        col.extend([color]*len(points))
        uvs.extend(uv or [((p[0]-.427*p[1])/381,(p[2]+.57*p[1])/1120) for p in points])
        for i in range(1,len(points)-1):idx.append((j,j+i,j+i+1))
    def pole(self,a,b,r,t,c=bark,n=6):
        d=unit(diff(b,a))
        u0=unit(cross(d,(0,1,0) if abs(d[1])<.9 else (0,0,1)))
        v=cross(d,u0)
        e=[add(times(u0,cos(i*2*pi/n)),times(v,sin(i*2*pi/n))) for i in range(n)]
        for i in range(n):
            self.face([add(a,times(e[i-1],r)),add(a,times(e[i],r)),add(b,times(e[i],t)),add(b,times(e[i-1],t))],
                      scaled(c,self.r.uniform(.78,1.15)),a)
    def publish(self,name,materials,prefix='SM_W05_'):
        path=dest+'/'+prefix+name
        if eal.does_asset_exist(path):return
        dyn=u.new_object(u.DynamicMesh)
        slots=[]
        for card,(pts,nrm,col,uvs,idx) in self.parts.items():
            b=u.GeometryScriptSimpleMeshBuffers()
            b.vertices=[u.Vector(*p) for p in pts]
            b.normals=[u.Vector(*n) for n in nrm]
            b.vertex_colors=[u.LinearColor(*c,1) for c in col]
            b.uv0=[u.Vector2D(*q) for q in uvs]
            b.triangles=[u.IntVector(*q) for q in idx]
            dyn.append_buffers_to_mesh(b,len(slots))
            slots.append(card)
        c=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        c.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,c)
        asset=u.load_asset(path)
        opts=setprops(u.GeometryScriptCopyMeshToAssetOptions(),replace_materials=True,new_materials=[materials[k] for k in slots],
                      new_material_slot_names=['Needles' if k else 'Wood' for k in slots],enable_recompute_normals=False,
                      enable_recompute_tangents=True,emit_transaction=False)
        u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opts,u.GeometryScriptMeshWriteLOD())
        assert eal.save_loaded_asset(asset,False)
        print('W05_MESH',name,dyn.get_triangle_count())

def bough(m,base0,a,l,drop,c):
    # The long axis follows a live branch. The two planes meet at its central stem.
    rng=m.r
    along=(cos(a),sin(a),0)
    side=(-sin(a),cos(a),0)
    end=add(add(base0,times(along,l)),(0,0,l*drop))
    mid=add(add(base0,times(along,.56*l)),(0,0,(drop*.46-.105)*l))
    for angle in [rng.uniform(.24,.86),rng.uniform(-1.3,-.56)]:
        axis=add(times(side,cos(angle)),(0,0,sin(angle)))
        def p(o,s):return add(o,times(axis,s*l*.335))
        for p0,p1,x0,x1,b in [(base0,mid,0,.56,.81),(mid,end,.56,1,1.08)]:
            m.face([p(p0,-1),p(p0,1),p(p1,1),p(p1,-1)],scaled(c,b),card=True,
                    uv=[(x0,0),(x0,1),(x1,1),(x1,0)],normal=unit(add(times(along,.58),(0,0,1))))

def specimen(k,h,rad):
    m=Model(902+k)
    r=m.r
    green=k==2
    low=.19 if green else .31 if k!=4 else .18
    drift=[r.uniform(-.041,.041)*h for _ in range(2)]
    def at(f):return (drift[0]*f*f,drift[1]*f*f,h*f)
    for i in range(6):
        a,b=i/6,(i+1)/6
        m.pole(at(-.045 if i==0 else a),at(b),rad*(1-a*.93),rad*(1-b*.93),bark,8)
    for j in range(7):
        a=j*.8976
        m.pole((0,0,rad*2),(cos(a)*rad*3.1,sin(a)*rad*3.1,-rad*.46),rad*.56,rad*.15,bark,5)
    layers=12 if k==4 else 16
    for i in range(layers):
        f=i/layers
        z=low+(.987-low)*f
        for j in range(6 if k!=4 else 5):
            a=2*pi*j/(5 if k==4 else 6)+i*2.39+r.uniform(-.29,.29)
            length=h*(.155 if green else .135)*(.102+(1-f)**.7)*r.uniform(.67,1.13)
            start=at(z+r.uniform(-.016,.016))
            tilt=(-.21 if green else -.055)+.46*f+r.uniform(-.25,.25)
            c=scaled(foliage[k],r.uniform(.7,1.21)*(.74+.44*f))
            if j%2==0:
                m.pole(start,add(start,(cos(a)*length*.77,sin(a)*length*.77,length*(tilt*.73-.07))),
                       max(3,rad*.28*(1-f)),1.6,bark,3)
            bough(m,start,a,length,tilt,c)
    for i in range(16):
        a=i*2.395
        f=low*(.4+.62*i/16)
        l=h*r.uniform(.019,.084)
        m.pole(at(f),add(at(f),(l*cos(a),l*sin(a),-.25*l)),rad*.2,1.8,bark,4)
    for i in range(5):bough(m,at(.939),i*1.257,h*.029,2.25,foliage[k])
    return m

def group(k,far):
    m=Model(1831+int(far)*7+k)
    rng=m.r
    size=16000 if far else 4000
    count=232 if far else 39
    for i in range(count):
        a=i*2.39996+rng.uniform(-.23,.23)
        radius=size*(.515+.087*sin(a*3+2*k)+.054*cos(a*7+k))*(i/count)**.54
        x=cos(a)*radius+rng.uniform(-115,115)
        y=sin(a)*radius+rng.uniform(-115,115)
        if i%7==3 and cos(a*2-k)>.3:continue
        species=rng.choices([0,1,2,3],weights=[38,27,24,11])[0]
        c=scaled(foliage[species],rng.uniform(.65,1.16))
        h=rng.uniform(1540,3350)*(1.0+.12*sin(2*a+k))*(1-.18*radius/size)
        if not far:m.pole((x,y,-590),(x,y,.58*h),42,19,bark,3)
        for tier in range(1 if far else 3):
            n=5 if far else 6
            r=(610 if far else 414)*(1-tier*.201)*rng.uniform(.71,1.19)
            z=h*((.1 if far else .204)+.196*tier)
            top=(x+38*cos(a),y+46*sin(a),h*(1.0 if far else .59+tier*.207))
            edge=[]
            for j in range(n):
                b=j*2*pi/n+a
                edge.append((x+cos(b)*r,y+sin(b)*r,z+rng.uniform(-149,156)))
            for j in range(n):
                m.face([edge[j],edge[j-1],top],scaled(c,rng.uniform(.74,1.17)),(x,y,z+92))
    return m

def build():
    materials={False:material(False),True:material(True)}
    for k,(n,h,r) in enumerate([('Rust',2900,44),('Honey',3500,54),('Pine',1650,26),('Bronze',2700,40),('Sapling',520,9)]):
        specimen(k,h,r).publish(n,materials)
    for far in [False,True]:
        for k in [0,1]:group(k,far).publish(('Far' if far else 'Mid')+str(k),materials)
    print('W05_FOREST_BUILT')

if __name__=='__main__':build()
