"""Color-only preview for the measurement copy, not the production PBR migration."""
import unreal
dest="/Game/HOE/Editor/Tools/ForgeboxMeasurements"
mesh=unreal.load_asset(dest+"/SM_Forgebox_VeinLocomotive_Measure07_cm")
if not mesh:raise RuntimeError("Missing correct-scale test mesh")
pal={
"iron":("393b42",.79,.45),"edge":("646064",.74,.34),"dark":("18191f",.68,.46),
"rim":("92867a",.91,.29),"brass":("ba8644",.83,.32),"copper":("ac5c36",.79,.35),
"wood":("603621",0,.56),"seat":("3c2319",0,.52),"face":("eadab2",.05,.5),
"cyan":("20bbcd",.34,.26),"root":("193039",.58,.35),"glass":("428597",0,.18),
"floor":("958777",0,.81),"guide":("b77e45",.1,.55),"journal":("6f726e",.92,.3),
"vein_living":("13b4aa",.1,.31)
}
ml=unreal.MaterialEditingLibrary
def channel(v):
    c=v/255.
    return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def color(h):return unreal.LinearColor(*[channel(int(h[i:i+2],16)) for i in (0,2,4)],1)
for slot in mesh.get_editor_property("static_materials"):
    m=slot.get_editor_property("material_interface")
    if not m or not m.get_path_name().startswith(dest+"/"):continue
    name=m.get_name().lower()
    spec=pal.get(name)
    if not spec:
        print("HOE MEASURE PREVIEW UNKNOWN MAT",name)
        continue
    if not isinstance(m,unreal.Material):continue
    ml.delete_all_material_expressions(m)
    rgb,metal,rough=spec
    base=ml.create_material_expression(m,unreal.MaterialExpressionConstant3Vector,-300,-100)
    base.set_editor_property("constant",color(rgb))
    ml.connect_material_property(base,"",unreal.MaterialProperty.MP_BASE_COLOR)
    for prop,val,y in [(unreal.MaterialProperty.MP_METALLIC,metal,70),(unreal.MaterialProperty.MP_ROUGHNESS,rough,180)]:
        n=ml.create_material_expression(m,unreal.MaterialExpressionConstant,-300,y);n.set_editor_property("r",val);ml.connect_material_property(n,"",prop)
    if name=="glass":
        m.set_editor_property("blend_mode",unreal.BlendMode.BLEND_TRANSLUCENT)
        n=ml.create_material_expression(m,unreal.MaterialExpressionConstant,-300,280);n.set_editor_property("r",.16);ml.connect_material_property(n,"",unreal.MaterialProperty.MP_OPACITY)
    if name in ("vein_living","cyan"):
        ml.connect_material_property(base,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    ml.recompile_material(m);unreal.EditorAssetLibrary.save_loaded_asset(m,False)
    print("HOE MEASURE PREVIEW MAT",name)
unreal.EditorAssetLibrary.save_directory(dest,True,False)
print("HOE MEASURE PREVIEW SAVED")

