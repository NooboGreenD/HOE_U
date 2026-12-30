"""Staged, unexecuted. Creates only a new unified natural water material; existing lookdev assets read only."""
import unreal as u
G=lambda a,p:a.get_editor_property(p); S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
BASE="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/Materials";NAME="M_RiverNatural_unified"
assert not eal.does_asset_exist(BASE+"/"+NAME),"Refuse replacing natural water asset"
look="/Game/HOE/Art/Environment/Forgebox/RiverLookdev/Textures/T_RiverLookdev_"
tex={k:u.load_asset(look+k) for k in ("FlowNoise","FlowNormal")};assert all(tex.values())
class Graph:
    def __init__(self):
        self.m=assets.create_asset(NAME,BASE,u.Material,u.MaterialFactoryNew());assert self.m;self.i=0
    def n(self,k):
        i=self.i;self.i+=1;a=ml.create_material_expression(self.m,getattr(u,"MaterialExpression"+k),-3500+i%12*240,i//12*180-350);assert a;return a
    def link(self,a,b,k="",o=""):assert ml.connect_material_expressions(a,o,b,k),(a.get_name(),b.get_name(),k,o)
    def v(self,x):a=self.n("Constant");S(a,"r",float(x));return a
    def c(self,r,g,b):a=self.n("Constant3Vector");S(a,"constant",u.LinearColor(r,g,b,1.));return a
    def param(self,name,x):
        a=self.n("ScalarParameter");S(a,"parameter_name",name);S(a,"default_value",float(x));return a
    def vecparam(self,name,x):
        a=self.n("VectorParameter");S(a,"parameter_name",name);S(a,"default_value",u.LinearColor(*x));return a
    def mask(self,a,channels):
        n=self.n("ComponentMask")
        for k in "rgba":S(n,k,k in channels)
        self.link(a,n);return n
    def pair(self,k,a,b):n=self.n(k);self.link(a,n,"A");self.link(b,n,"B");return n
    def add(self,a,b):return self.pair("Add",a,b)
    def sub(self,a,b):return self.pair("Subtract",a,b)
    def mul(self,a,b):return self.pair("Multiply",a,b)
    def div(self,a,b):return self.pair("Divide",a,b)
    def max(self,a,b):return self.pair("Max",a,b)
    def dot(self,a,b):return self.pair("DotProduct",a,b)
    def app(self,a,b):return self.pair("AppendVector",a,b)
    def lerp(self,a,b,t):n=self.pair("LinearInterpolate",a,b);self.link(t,n,"Alpha");return n
    def unary(self,k,a):n=self.n(k);self.link(a,n);return n
    def sat(self,a):return self.unary("Saturate",a)
    def abs(self,a):return self.unary("Abs",a)
    def coord(self,i):n=self.n("TextureCoordinate");S(n,"coordinate_index",i);return n
    def sample(self,key,uv):
        n=self.n("TextureSample");S(n,"texture",tex[key]);S(n,"sampler_type",getattr(u.MaterialSamplerType,"SAMPLERTYPE_"+("NORMAL" if key.endswith("Normal") else "MASKS")));self.link(uv,n,"UVs");return n
    def prop(self,a,k):assert ml.connect_material_property(a,"",getattr(u.MaterialProperty,"MP_"+k)),k
g=Graph();v=g.v;c=g.c
uv=g.coord(0);x=g.mask(uv,"r");y=g.mask(uv,"g");time=g.n("Time")
vc=g.n("VertexColor");rapid=g.mask(vc,"g");depth_cm=g.mask(g.coord(1),"g")
# Two advected coordinate fields have constant phase velocities across the WHOLE river.
# Blend by local slope; not time * locally varying speed, which stretches phase around transitions.
slow=g.param("SlowTilesPerSecond",.20);fast=g.param("FastTilesPerSecond",.95)
u1=g.app(g.sub(x,g.mul(slow,time)),y)
u2=g.app(g.add(g.mul(g.sub(x,g.mul(fast,time)),v(1.47)),v(.37)),g.add(g.mul(y,v(1.71)),v(.23)))
s1=g.sample("FlowNoise",u1);s2=g.sample("FlowNoise",u2)
n1=g.mask(s1,"r");n2=g.mask(s2,"g")
blend=g.sat(g.mul(g.sub(rapid,v(.08)),v(1.10)))
blend=g.mul(g.mul(blend,blend),g.sub(v(3.),g.mul(v(2.),blend)))
noise=g.lerp(n1,n2,blend)
crest=g.sat(g.mul(g.sub(noise,v(.62)),v(3.5)))
foam=g.mul(g.mul(blend,blend),crest)
# Bounded analytic obstacle slots. Default strength=0. Only fixture authoring may enable after crossing test.
# Parameters: XY center in world cm, tangent (normalized XY), along and cross silhouette half-extents in cm.
wp=g.mask(g.n("WorldPosition"),"rg")
for idx in range(4):
    name="Obstacle"+str(idx)
    center=g.mask(g.vecparam(name+"_Center",(0.,0.,0.,0.)),"rg")
    T=g.mask(g.vecparam(name+"_Direction",(1.,0.,0.,0.)),"rg")
    N=g.app(g.mul(g.mask(T,"g"),v(-1.)),g.mask(T,"r"))
    rx=g.max(g.param(name+"_AlongRadiusCm",40.),v(5.));ry=g.max(g.param(name+"_AcrossRadiusCm",30.),v(5.))
    strength=g.sat(g.param(name+"_Strength",0.))
    rel=g.sub(wp,center);dx=g.div(g.dot(rel,T),rx);dy=g.div(g.dot(rel,N),ry)
    radius2=g.add(g.mul(dx,dx),g.mul(dy,dy));ring=g.sat(g.sub(v(1.),g.mul(g.abs(g.sub(radius2,v(1.1))),v(1.9))))
    # Positive x downstream. Broad wake fades smoothly over 5 along radii and widens across flow.
    forward=g.sat(g.mul(dx,v(4.)));tail=g.sat(g.sub(v(1.),g.mul(dx,v(.18))))
    spread=g.add(v(.8),g.mul(g.max(dx,v(0.)),v(.28)))
    side=g.sat(g.sub(v(1.),g.div(g.abs(dy),spread)))
    wake=g.mul(g.mul(forward,tail),g.mul(side,side))
    turbulent=g.mul(g.sat(g.add(g.mul(crest,v(.65)),v(.15))),g.lerp(v(.20),v(.78),blend))
    foam=g.max(foam,g.mul(strength,g.mul(g.max(ring,g.mul(wake,v(.72))),turbulent)))
foam=g.sat(foam)
# Consistent one-pass optical model all three strips; actual depth cm from dense bed.
# Translucent surface fallback deliberately used first: no opaque-center vs transparent-edge discontinuity.
S(g.m,"blend_mode",u.BlendMode.BLEND_TRANSLUCENT)
S(g.m,"translucency_lighting_mode",u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
d=g.sat(g.div(depth_cm,g.param("OpticalDepthCm",145.)))
d=g.mul(d,g.sub(v(2.),d))
color=g.lerp(c(.10,.15,.11),c(.015,.043,.039),d)
color=g.mul(color,g.lerp(v(.85),v(1.12),noise))
g.prop(g.lerp(color,c(.51,.60,.56),foam),"BASE_COLOR")
g.prop(g.sat(g.add(g.lerp(v(.075),v(.75),d),g.mul(foam,v(.23)))),"OPACITY")
g.prop(g.sat(g.add(g.lerp(v(.12),v(.28),blend),g.mul(foam,v(.15)))),"ROUGHNESS")
g.prop(v(.46),"SPECULAR")
n1=g.mask(g.sample("FlowNormal",u1),"rg");n2=g.mask(g.sample("FlowNormal",u2),"rg")
xy=g.mul(g.lerp(n1,n2,blend),g.lerp(v(.17),v(.65),blend));g.prop(g.app(xy,v(1.)),"NORMAL")
ml.recompile_material(g.m);assert eal.save_loaded_asset(g.m,False)
print("HOE NATURAL UNIFIED WATER MATERIAL STAGED",g.m.get_path_name(),ml.get_num_material_expressions(g.m))
