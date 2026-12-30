"""Staged, unexecuted. Original aquatic leaf materials; root-fixed UV V mask, per-instance custom current data.
HISM custom floats: 0 flow tangent X, 1 Y, 2 normalized speed, 3 stable phase, 4 strength/stiffness.
No physics simulation; no foam automatically assigned.
"""
import unreal as u
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary;assets=u.AssetToolsHelpers.get_asset_tools();ml=u.MaterialEditingLibrary
BASE="/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/AquaticPlants/Materials"
class Graph:
    def __init__(self,name):
        assert not eal.does_asset_exist(BASE+"/"+name)
        self.m=assets.create_asset(name,BASE,u.Material,u.MaterialFactoryNew());assert self.m;self.i=0
    def n(self,k):
        i=self.i;self.i+=1;a=ml.create_material_expression(self.m,getattr(u,"MaterialExpression"+k),-2000+i%8*240,i//8*190-300);assert a;return a
    def link(self,a,b,k="",o=""):assert ml.connect_material_expressions(a,o,b,k)
    def v(self,x):a=self.n("Constant");S(a,"r",float(x));return a
    def c(self,r,g,b):a=self.n("Constant3Vector");S(a,"constant",u.LinearColor(r,g,b,1.));return a
    def mask(self,a,channels):
        n=self.n("ComponentMask")
        for k in "rgba":S(n,k,k in channels)
        self.link(a,n);return n
    def pair(self,k,a,b):n=self.n(k);self.link(a,n,"A");self.link(b,n,"B");return n
    def mul(self,a,b):return self.pair("Multiply",a,b)
    def add(self,a,b):return self.pair("Add",a,b)
    def app(self,a,b):return self.pair("AppendVector",a,b)
    def lerp(self,a,b,t):n=self.pair("LinearInterpolate",a,b);self.link(t,n,"Alpha");return n
    def unary(self,k,a):n=self.n(k);self.link(a,n);return n
    def instance(self,i,default):
        n=self.n("PerInstanceCustomData");S(n,"data_index",i);S(n,"const_default_value",float(default));return n
    def prop(self,a,k):assert ml.connect_material_property(a,"",getattr(u.MaterialProperty,"MP_"+k))
for name,color in (("Olive",(.065,.13,.048)),("Deep",(.025,.075,.046)),("Rust",(.13,.105,.038))):
    g=Graph("M_RiverAquatic_"+name);v=g.v
    S(g.m,"two_sided",True)
    local=g.n("PreSkinnedPosition");mask=g.unary("Saturate",g.mul(g.mask(local,"b"),v(1./35.)));mask=g.mul(mask,mask)
    tx=g.instance(0,1.);ty=g.instance(1,0.);speed=g.unary("Saturate",g.instance(2,.2));phase=g.instance(3,0.);strength=g.unary("Saturate",g.instance(4,.6))
    flow=g.app(g.app(tx,ty),v(0.));side=g.app(g.app(g.mul(ty,v(-1.)),tx),v(0.))
    time=g.n("Time")
    wave=g.unary("Sine",g.add(g.mul(time,g.lerp(v(.35),v(1.7),speed)),phase))
    wave2=g.unary("Sine",g.add(g.mul(time,g.lerp(v(.58),v(2.3),speed)),g.mul(phase,v(1.7))))
    # Root local Z=0 always no WPO, independent of potential FBX UV V flip. Tip leans downstream and sways across local tangent.
    down=g.mul(flow,g.mul(g.lerp(v(1.5),v(13.),speed),strength))
    lateral=g.mul(side,g.mul(g.add(g.mul(wave,v(.7)),g.mul(wave2,v(.3))),g.mul(g.lerp(v(1.),v(5.),speed),strength)))
    g.prop(g.mul(g.add(down,lateral),mask),"WORLD_POSITION_OFFSET")
    g.prop(g.c(*color),"BASE_COLOR");g.prop(v(.54),"ROUGHNESS");g.prop(v(.29),"SPECULAR")
    ml.recompile_material(g.m);assert eal.save_loaded_asset(g.m,False)
    print("HOE AQUATIC CURRENT MATERIAL STAGED",name,g.m.get_path_name())
