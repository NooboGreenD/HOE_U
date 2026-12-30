"""Staged, unexecuted. New unified per-profile road/shoulder variants; stable 0.29 materials read-only."""
import unreal as u
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
BASE="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials"
old="/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles/Textures/T_RoadProfile_"
river="/Game/HOE/Art/Environment/Forgebox/RiverLookdev/Textures/T_RiverLookdev_FlowNoise"
noise=u.load_asset(river);assert noise
materials={}
class Graph:
    def __init__(self,name):
        assert not eal.does_asset_exist(BASE+"/"+name)
        self.m=assets.create_asset(name,BASE,u.Material,u.MaterialFactoryNew());assert self.m;self.i=0
    def n(self,k):
        i=self.i;self.i+=1;a=ml.create_material_expression(self.m,getattr(u,"MaterialExpression"+k),-2800+i%10*240,i//10*190-300);assert a;return a
    def link(self,a,b,k="",o=""):assert ml.connect_material_expressions(a,o,b,k)
    def v(self,x):a=self.n("Constant");S(a,"r",float(x));return a
    def c(self,r,g,b):a=self.n("Constant3Vector");S(a,"constant",u.LinearColor(r,g,b,1.));return a
    def mask(self,a,channels):
        n=self.n("ComponentMask")
        for k in "rgba":S(n,k,k in channels)
        self.link(a,n);return n
    def pair(self,k,a,b):n=self.n(k);self.link(a,n,"A");self.link(b,n,"B");return n
    def add(self,a,b):return self.pair("Add",a,b)
    def sub(self,a,b):return self.pair("Subtract",a,b)
    def mul(self,a,b):return self.pair("Multiply",a,b)
    def lerp(self,a,b,t):n=self.pair("LinearInterpolate",a,b);self.link(t,n,"Alpha");return n
    def unary(self,k,a):n=self.n(k);self.link(a,n);return n
    def sat(self,a):return self.unary("Saturate",a)
    def coord(self,i):n=self.n("TextureCoordinate");S(n,"coordinate_index",i);return n
    def sample(self,asset,uv,sampler):
        n=self.n("TextureSample");assert asset;S(n,"texture",asset);S(n,"sampler_type",getattr(u.MaterialSamplerType,"SAMPLERTYPE_"+sampler));self.link(uv,n,"UVs");return n
    def prop(self,a,k):assert ml.connect_material_property(a,"",getattr(u.MaterialProperty,"MP_"+k))
    def tex(self,key,part,uv):
        sampler={"BaseColor":"COLOR","NormalDX":"NORMAL","ORM":"MASKS"}[part]
        return self.sample(u.load_asset(old+key+"_"+part),uv,sampler)
for key in ("Cobble","Gravel","Dirt","Footpath"):
    g=Graph("M_RoadNatural_"+key);v=g.v;c=g.c
    uv=g.coord(0);world=g.mask(g.n("WorldPosition"),"rg");vc=g.n("VertexColor");shoulder=g.mask(vc,"g")
    n1=g.mask(g.sample(noise,g.mul(world,v(.0008)),"MASKS"),"r");n2=g.mask(g.sample(noise,g.mul(world,v(.0031)),"MASKS"),"g")
    macro=g.add(g.mul(n1,v(.66)),g.mul(n2,v(.34)))
    # Exact same shader over both strips; continuous shoulder opacity/material blend as G goes 0→1.
    edge=g.sat(g.add(shoulder,g.mul(g.sub(macro,v(.5)),g.mul(shoulder,v(.42)))))
    color=g.lerp(g.mask(g.tex(key,"BaseColor",uv),"rgb"),g.mask(g.tex("Shoulder","BaseColor",uv),"rgb"),edge)
    color=g.mul(color,g.lerp(v(.80),v(1.13),macro))
    rough=g.lerp(g.mask(g.tex(key,"ORM",uv),"g"),g.mask(g.tex("Shoulder","ORM",uv),"g"),edge)
    normal=g.lerp(g.tex(key,"NormalDX",uv),g.tex("Shoulder","NormalDX",uv),edge)
    if key=="Dirt":
        cross=g.unary("Abs",g.mask(g.coord(1),"r"));rut=g.sat(g.sub(v(1.),g.mul(g.unary("Abs",g.sub(cross,v(.667))),v(6.))))
        color=g.lerp(color,g.mul(color,c(.72,.76,.70)),g.mul(rut,v(.6)))
        rough=g.lerp(rough,g.mul(rough,v(.82)),g.mul(rut,v(.65)))
    # Texture treatment only: geometry handles actual ruts and contact. No WPO collision discrepancy.
    g.prop(color,"BASE_COLOR");g.prop(rough,"ROUGHNESS");g.prop(normal,"NORMAL")
    g.prop(g.lerp(g.mask(g.tex(key,"ORM",uv),"r"),g.mask(g.tex("Shoulder","ORM",uv),"r"),edge),"AMBIENT_OCCLUSION")
    g.prop(v(.23),"SPECULAR");ml.recompile_material(g.m);assert eal.save_loaded_asset(g.m,False)
    materials[key]=g.m;print("HOE ROAD NATURAL MATERIAL STAGED",key,g.m.get_path_name())
