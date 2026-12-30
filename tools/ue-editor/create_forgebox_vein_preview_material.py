"""Separate material preview: living VeinFlex RGB mask + replicated VeinPower scalar."""
import unreal
base="/Game/HOE/Editor/Tools/ForgeboxMeasurements/RigidPreview"
name="M_Forgebox_Vein_AnimatedPreview"
path=base+"/"+name
ml=unreal.MaterialEditingLibrary
m=unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name,base,unreal.Material,unreal.MaterialFactoryNew())
assert m
ml.delete_all_material_expressions(m)
def node(kind,x,y):
    cls=getattr(unreal,"MaterialExpression"+kind)
    return ml.create_material_expression(m,cls,x,y)
def constant(v,x,y):
    c=node("Constant",x,y);c.set_editor_property("r",v);return c
def link(a,out,b,inp):
    assert ml.connect_material_expressions(a,out,b,inp),(a.get_name(),out,b.get_name(),inp)
def pair(kind,a,oa,b,ob,x,y):
    c=node(kind,x,y);link(a,oa,c,"A");link(b,ob,c,"B");return c
def prop(a,out,p):
    assert ml.connect_material_property(a,out,getattr(unreal.MaterialProperty,p)),p
v=node("VertexColor",-1400,-300)
t=node("Time",-1400,0)
power=node("ScalarParameter",-1400,200);power.set_editor_property("parameter_name","VeinPower");power.set_editor_property("default_value",0.)
freq=pair("Add",pair("Multiply",power,"",constant(.35,-1400,390),"",-1100,250),"",constant(.18,-1100,450),"",-850,200)
phase=pair("Add",pair("Multiply",t,"",freq,"",-650,0),"",v,"G",-400,-100)
sn=node("Sine",-150,-200);link(phase,"",sn,"")
cs=node("Cosine",-150,0);link(phase,"",cs,"")
amp=pair("Add",pair("Multiply",power,"",constant(1.4,-1300,620),"",-1000,620),"",constant(.6,-1000,780),"",-760,620)
mask=pair("Multiply",amp,"",v,"R",-520,620)
dx=pair("Multiply",sn,"",mask,"",100,-220)
dy=pair("Multiply",cs,"",mask,"",100,0)
xy=pair("AppendVector",dx,"",dy,"",320,-110)
offset=pair("AppendVector",xy,"",constant(0,320,100),"",560,-110)
prop(offset,"","MP_WORLD_POSITION_OFFSET")
col=node("Constant3Vector",-400,900);col.set_editor_property("constant",unreal.LinearColor(.015,.36,.33,1))
prop(col,"","MP_BASE_COLOR")
strength=pair("Add",pair("Multiply",power,"",constant(2.,-1350,1000),"",-1100,1000),"",constant(.3,-1100,1200),"",-800,1000)
em=pair("Multiply",pair("Multiply",v,"B",strength,"",-500,1200),"",col,"",20,1120)
prop(em,"","MP_EMISSIVE_COLOR")
prop(constant(.28,0,1400),"","MP_ROUGHNESS")
ml.recompile_material(m)
assert unreal.EditorAssetLibrary.save_loaded_asset(m,False)
mesh=unreal.load_asset(base+"/SM_Forgebox_Loco07_Preview_Vein")
assert mesh
mesh.set_material(0,m)
assert unreal.EditorAssetLibrary.save_loaded_asset(mesh,False)
print("HOE VEIN MATERIAL SAVED",m.get_path_name(),"nodes",ml.get_num_material_expressions(m))

