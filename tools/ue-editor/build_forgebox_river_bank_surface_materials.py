"""Optional less-periodic ground variants for artist-dressed map ONLY. Reuses existing original textures; no existing material edits."""
import unreal as u
BASE="/Game/HOE/Art/Environment/Forgebox/RiverBankArt";LOOK="/Game/HOE/Art/Environment/Forgebox/RiverLookdev"
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
names={"landscape":"LandscapeBlend","bank_material":"BankBlend","wet_bank_material":"WetBankBlend","bed_material":"BedBlend"}
paths={k:BASE+"/SurfaceVariants/M_RiverBankArt_"+n for k,n in names.items()}
if all(eal.does_asset_exist(p) for p in paths.values()):variants={k:u.load_asset(p) for k,p in paths.items()}
else:
    assert not any(eal.does_asset_exist(p) for p in paths.values()),"Refuse partial variant replacement"
    maps={}
    for slot in ("Slate","Silt"):
        for k in ("BaseColor","NormalDX","ORM"):
            maps[slot+"_"+k]=u.load_asset(BASE+"/Textures/T_RiverBankArt_"+slot+"_"+k);assert maps[slot+"_"+k]
    maps["Noise"]=u.load_asset(LOOK+"/Textures/T_RiverLookdev_FlowNoise");assert maps["Noise"]
    class Graph:
        def __init__(self,n):self.m=assets.create_asset("M_RiverBankArt_"+n,BASE+"/SurfaceVariants",u.Material,u.MaterialFactoryNew());assert self.m;self.i=0
        def n(self,k):
            i=self.i;self.i+=1;a=ml.create_material_expression(self.m,getattr(u,"MaterialExpression"+k),-2000+i%8*240,i//8*190-300);assert a;return a
        def link(self,a,b,k="",o=""):assert ml.connect_material_expressions(a,o,b,k),(a.get_name(),b.get_name(),k,o)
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
        def app(self,a,b):return self.pair("AppendVector",a,b)
        def lerp(self,a,b,t):n=self.pair("LinearInterpolate",a,b);self.link(t,n,"Alpha");return n
        def sat(self,a):n=self.n("Saturate");self.link(a,n);return n
        def sample(self,key,uv):
            n=self.n("TextureSample");S(n,"texture",maps[key]);sampler="NORMAL" if key.endswith("NormalDX") else ("COLOR" if key.endswith("BaseColor") else "MASKS");S(n,"sampler_type",getattr(u.MaterialSamplerType,"SAMPLERTYPE_"+sampler));self.link(uv,n,"UVs");return n
        def prop(self,a,k):assert ml.connect_material_property(a,"",getattr(u.MaterialProperty,"MP_"+k))
        def finish(self):ml.recompile_material(self.m);assert eal.save_loaded_asset(self.m,False);print("HOE RIVER BANK ART SURFACE",self.m.get_name(),ml.get_num_material_expressions(self.m));return self.m
    def surf(name,kind):
        g=Graph(name);v=g.v;c=g.c;wp=g.mask(g.n("WorldPosition"),"rg");uv=g.mul(wp,v(.0085))
        # Two unequally scaled nonperiodic-looking noise fields suppress the prior visible repeated pebble checker.
        na=g.mask(g.sample("Noise",g.mul(wp,v(.0017))),"r");nb=g.mask(g.sample("Noise",g.mul(wp,v(.00043))),"g")
        noise=g.add(g.mul(na,v(.61)),g.mul(nb,v(.39)));mix=g.sat(g.mul(g.sub(noise,v(.29)),v(2.4)))
        u2=g.mul(uv,v(.65));silt=g.mask(g.sample("Silt_BaseColor",uv),"rgb");slate=g.mask(g.sample("Slate_BaseColor",u2),"rgb")
        normals=g.lerp(g.mask(g.sample("Silt_NormalDX",uv),"rg"),g.mask(g.sample("Slate_NormalDX",u2),"rg"),mix)
        r=g.lerp(g.mask(g.sample("Silt_ORM",uv),"g"),g.mask(g.sample("Slate_ORM",u2),"g"),mix)
        dirt=g.lerp(silt,slate,mix)
        if kind=="landscape":
            # Natural subdued moss/soil breakup, not a carpet of large identical gravel circles. Track support preserves the copied material layer.
            green=g.mul(silt,c(.59,1.02,.47));brown=g.mul(dirt,c(1.02,.97,.85));blend=g.sat(g.mul(g.sub(nb,v(.32)),v(2.5)))
            track=g.n("LandscapeLayerSample");S(track,"parameter_name","Track")
            g.prop(g.lerp(g.lerp(green,brown,blend),brown,track),"BASE_COLOR");g.prop(g.sat(g.add(r,v(.20))),"ROUGHNESS");strength=v(.34)
        else:
            depth=g.mask(g.n("VertexColor"),"r");wet=g.sat(g.add(g.mul(depth,v(2.1)),v(.30 if kind!="bank_material" else .08)))
            g.prop(g.lerp(g.mul(dirt,c(1.02,.98,.89)),g.mul(dirt,c(.53,.67,.60)),wet),"BASE_COLOR")
            g.prop(g.lerp(g.sat(g.add(r,v(.09))),g.mul(r,v(.67)),wet),"ROUGHNESS");strength=g.lerp(v(.80),v(.49),wet)
        g.prop(g.app(g.mul(normals,strength),v(1.)),"NORMAL");g.prop(v(.23),"SPECULAR");return g.finish()
    variants={k:surf(n,k) for k,n in names.items()}
assert all(variants.values());print("HOE RIVER BANK ART SURFACE VARIANTS PASS",len(variants))
