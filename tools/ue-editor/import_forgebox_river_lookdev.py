"""New opt-in materials only; stable RiverPrototype assets are never edited."""
import unreal as u
from pathlib import Path
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;at=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
BASE="/Game/HOE/Art/Environment/Forgebox/RiverLookdev"
SRC=Path(r"E:\HOE_5\HOE_U\tools\art\forgebox\river_lookdev")
assert not eal.does_directory_exist(BASE) or not eal.list_assets(BASE,recursive=True),"Lookdev folder already used; inspect partial result, do not replace"
tex={};assets=[]
for key,kind in (("FlowNoise","masks"),("FlowNormal","normal"),("Gravel_BaseColor","color"),("Gravel_Normal","normal"),("Gravel_Roughness","masks")):
    n="T_RiverLookdev_"+key;task=u.AssetImportTask()
    for k,v in (("filename",str(SRC/(n+".png"))),("destination_path",BASE+"/Textures"),("destination_name",n),("automated",True),("replace_existing",False),("save",False)):S(task,k,v)
    at.import_asset_tasks([task]);t=u.load_asset(BASE+"/Textures/"+n);assert isinstance(t,u.Texture2D),(key,G(task,"imported_object_paths"))
    S(t,"srgb",kind=="color")
    if kind=="normal":
        S(t,"compression_settings",u.TextureCompressionSettings.TC_NORMALMAP);S(t,"flip_green_channel",False)
    elif kind=="masks":S(t,"compression_settings",u.TextureCompressionSettings.TC_MASKS)
    tex[key]=t;assets.append(t)
    print("HOE RIVER LOOKDEV TEXTURE",key,t.get_path_name(),G(t,"srgb"),G(t,"compression_settings"))
class Graph:
    def __init__(self,name):
        self.m=at.create_asset(name,BASE+"/Materials",u.Material,u.MaterialFactoryNew());assert self.m
        self.i=0;assets.append(self.m)
    def node(self,key):
        i=self.i;self.i+=1
        n=ml.create_material_expression(self.m,getattr(u,"MaterialExpression"+key),-3000+i%10*250,-300+i//10*190);assert n,key;return n
    def link(self,a,b,input_="",out=""):
        assert ml.connect_material_expressions(a,out,b,input_),(a.get_name(),out,b.get_name(),input_)
    def value(self,x):
        a=self.node("Constant");S(a,"r",float(x));return a
    def color(self,*x):
        a=self.node("Constant3Vector");S(a,"constant",u.LinearColor(*x,1.));return a
    def vec2(self,x,y):
        return self.append(self.value(x),self.value(y))
    def mask(self,a,channels,out=""):
        n=self.node("ComponentMask")
        for c in "rgba":S(n,c,c in channels)
        self.link(a,n,"",out);return n
    def pair(self,k,a,b,ap="A",bp="B"):
        n=self.node(k);self.link(a,n,ap);self.link(b,n,bp);return n
    def add(self,a,b):return self.pair("Add",a,b)
    def sub(self,a,b):return self.pair("Subtract",a,b)
    def mul(self,a,b):return self.pair("Multiply",a,b)
    def append(self,a,b):return self.pair("AppendVector",a,b)
    def lerp(self,a,b,t):
        n=self.pair("LinearInterpolate",a,b);self.link(t,n,"Alpha");return n
    def sat(self,a):
        n=self.node("Saturate");self.link(a,n);return n
    def coord(self,index):
        n=self.node("TextureCoordinate");S(n,"coordinate_index",index);return n
    def sample(self,key,uv,sampler):
        t=self.node("TextureSample");S(t,"texture",tex[key]);S(t,"sampler_type",getattr(u.MaterialSamplerType,sampler));self.link(uv,t,"UVs");return t
    def prop(self,a,k,out=""):
        assert ml.connect_material_property(a,out,getattr(u.MaterialProperty,"MP_"+k)),(self.m.get_name(),k,out)
    def finish(self):
        ml.recompile_material(self.m)
        print("HOE RIVER LOOKDEV MATERIAL",self.m.get_name(),ml.get_num_material_expressions(self.m))
        return self.m
def water(name,shallow=False):
    g=Graph(name);v=g.value;c=g.color
    uv=g.coord(0);x=g.mask(uv,"r");y=g.mask(uv,"g")
    speed=g.mask(g.coord(1),"r");time=g.node("Time");offset=g.mul(speed,time)
    u1=g.append(g.sub(x,offset),y)
    u2=g.add(g.append(g.mul(g.sub(x,g.mul(offset,v(.51))),v(1.37)),g.mul(y,v(1.81))),g.vec2(.31,.17))
    # Two independent nonperiodic-looking periodic noise maps, advected at unequal speed/scale.
    s1=g.sample("FlowNoise",u1,"SAMPLERTYPE_MASKS");s2=g.sample("FlowNoise",u2,"SAMPLERTYPE_MASKS")
    n1=g.mask(s1,"r");n2=g.mask(s2,"g")
    noise=g.add(g.mul(n1,v(.58)),g.mul(n2,v(.42)))
    vc=g.node("VertexColor");depth=g.mask(vc,"r");rapid=g.mask(vc,"g")
    rapid_fx=g.sat(g.mul(g.sub(rapid,v(.76)),v(4.17)))
    edge=g.sat(g.mul(g.sub(v(.25),depth),v(4.)))
    crest=g.sat(g.mul(g.sub(noise,v(.56)),v(3.2)))
    foam=g.sat(g.mul(crest,g.add(g.mul(rapid_fx,v(.78)),g.mul(edge,v(.30)))))
    if shallow:
        color=g.lerp(c(.027,.073,.052),c(.012,.036,.035),depth)
        S(g.m,"blend_mode",u.BlendMode.BLEND_TRANSLUCENT)
        S(g.m,"translucency_lighting_mode",u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        g.prop(g.sat(g.add(g.lerp(v(.30),v(.78),depth),g.mul(foam,v(.20)))),"OPACITY")
    else:
        color=g.lerp(c(.017,.048,.039),c(.004,.020,.023),depth)
    color=g.mul(color,g.add(v(.87),g.mul(noise,v(.25))))
    g.prop(g.lerp(color,c(.34,.44,.40),foam),"BASE_COLOR")
    g.prop(g.sat(g.add(g.lerp(v(.19),v(.32),rapid_fx),g.mul(foam,v(.15)))),"ROUGHNESS")
    g.prop(v(.46),"SPECULAR")
    ns1=g.sample("FlowNormal",g.mul(u1,v(1.28)),"SAMPLERTYPE_NORMAL")
    ns2=g.sample("FlowNormal",g.mul(u2,v(1.63)),"SAMPLERTYPE_NORMAL")
    blended=g.lerp(g.mask(ns1,"rg"),g.mask(ns2,"rg"),v(.48))
    xy=g.mul(blended,g.lerp(v(.14),v(.68),rapid_fx))
    g.prop(g.append(xy,v(1.)),"NORMAL")
    return g.finish()
def ground(name,kind):
    g=Graph(name);v=g.value;c=g.color
    if kind=="landscape":
        wp=g.node("WorldPosition");uv=g.mul(g.mask(wp,"rg"),v(1./210.))
    else:uv=g.mul(g.coord(0),v(1.55))
    col=g.sample("Gravel_BaseColor",uv,"SAMPLERTYPE_COLOR")
    nor=g.sample("Gravel_Normal",uv,"SAMPLERTYPE_NORMAL")
    rough=g.sample("Gravel_Roughness",uv,"SAMPLERTYPE_MASKS")
    drift=g.sample("FlowNoise",g.mul(uv,v(.19)),"SAMPLERTYPE_MASKS")
    rock=g.mask(col,"rgb");r=g.mask(rough,"r");noise=g.mask(drift,"g")
    if kind=="landscape":
        # Separate terrain material has no LandscapeGrassOutput. It supports the existing create_landscape Track layer.
        green=g.mul(rock,c(.63,1.10,.38));soil=g.mul(rock,c(1.04,.93,.80))
        color=g.lerp(green,soil,g.sat(g.mul(g.sub(noise,v(.3)),v(2.2))))
        track=g.node("LandscapeLayerSample");S(track,"parameter_name","Track")
        g.prop(g.lerp(color,rock,track),"BASE_COLOR");g.prop(g.sat(g.add(r,v(.13))),"ROUGHNESS")
        g.prop(g.append(g.mul(g.mask(nor,"rg"),v(.40)),v(1.)),"NORMAL")
    else:
        vc=g.node("VertexColor");depth=g.mask(vc,"r")
        wet=g.sat(g.add(g.mul(depth,v(2.6 if kind=="wet" else 1.8)),g.mul(noise,v(.12))))
        dry=g.mul(rock,c(1.03,.96,.78));damp=g.mul(rock,c(.52,.61,.57))
        g.prop(g.lerp(dry,damp,wet),"BASE_COLOR")
        g.prop(g.lerp(r,g.mul(r,v(.64)),wet),"ROUGHNESS")
        g.prop(g.append(g.mul(g.mask(nor,"rg"),g.lerp(v(.70),v(.52),wet)),v(1.)),"NORMAL")
    g.prop(v(.27),"SPECULAR")
    return g.finish()
materials={
"water_material":water("M_RiverLookdev_Water"),
"shallow_material":water("M_RiverLookdev_Shallow",True),
"bed_material":ground("M_RiverLookdev_Bed","bed"),
"wet_bank_material":ground("M_RiverLookdev_WetBank","wet"),
"bank_material":ground("M_RiverLookdev_Bank","dry"),
"landscape":ground("M_RiverLookdev_Landscape","landscape")}
for a in assets:assert eal.save_loaded_asset(a,False),a
print("HOE RIVER LOOKDEV IMPORT PASS",len(tex),len(materials))
