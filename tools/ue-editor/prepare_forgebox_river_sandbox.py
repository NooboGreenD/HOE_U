"""Isolated Forgebox river/stream preview. New assets and new test map only; no Landscape sculpting."""
import math
import unreal as u
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor()
path="/Game/HOE/Maps/Forgebox_RiverSplineTest"
REFINE_ONLY=bool(globals().get("REFINE_ONLY",False))
if REFINE_ONLY:
    assert ue.get_editor_world() and path in ue.get_editor_world().get_path_name(),"Refine only the isolated river sandbox"
    assert u.EditorAssetLibrary.does_asset_exist(path)
else:assert not u.EditorAssetLibrary.does_asset_exist(path),"Refusing to overwrite an existing river test map"
base="/Game/HOE/Art/Environment/Forgebox/RiverPrototype"
ml=u.MaterialEditingLibrary; at=u.AssetToolsHelpers.get_asset_tools()
def new_mat(name):
    target=base+"/"+name
    if u.EditorAssetLibrary.does_asset_exist(target):
        m=u.load_asset(target);assert isinstance(m,u.Material)
        assert ml.get_num_material_expressions(m)>10,(target,"existing asset incomplete; inspect, do not overwrite")
        print("HOE RIVER EXISTING PREVIEW MATERIAL",name,ml.get_num_material_expressions(m))
        if REFINE_ONLY:
            assert name in {"M_Forgebox_River_Water","M_Forgebox_River_Shallow","M_Forgebox_River_Bed","M_Forgebox_River_WetBank","M_Forgebox_River_Bank"}
            ml.delete_all_material_expressions(m);return m,True
        return m,False
    m=at.create_asset(name,base,u.Material,u.MaterialFactoryNew());assert m;return m,True
def graph(m):
    i=0
    def node(k):
        nonlocal i
        n=ml.create_material_expression(m,getattr(u,"MaterialExpression"+k),-2000+(i%7)*260,-200+(i//7)*180);i+=1
        assert n,k;return n
    def link(a,b,inp="",out=""):
        assert ml.connect_material_expressions(a,out,b,inp),(a.get_name(),out,b.get_name(),inp)
    def val(v):
        n=node("Constant");S(n,"r",float(v));return n
    def color(rgb):
        n=node("Constant3Vector");S(n,"constant",u.LinearColor(*rgb,1.));return n
    def part(a,channel):
        n=node("ComponentMask")
        for q in "rgba":S(n,q,q==channel)
        link(a,n);return n
    def pair(k,a,b,left="A",right="B"):
        n=node(k);link(a,n,left);link(b,n,right);return n
    def mul(a,b):return pair("Multiply",a,b)
    def add(a,b):return pair("Add",a,b)
    def sub_(a,b):return pair("Subtract",a,b)
    def lerp(a,b,c):
        n=pair("LinearInterpolate",a,b);link(c,n,"Alpha");return n
    def sin(a):
        n=node("Sine");link(a,n);return n
    def saturate(a):
        n=node("Saturate");link(a,n);return n
    def prop(n,k):assert ml.connect_material_property(n,"",getattr(u.MaterialProperty,"MP_"+k)),k
    def coord(index):
        n=node("TextureCoordinate");S(n,"coordinate_index",index);return n
    return locals()
def material(key,water=False,shallow=False,palette=None):
    m,created=new_mat("M_Forgebox_River_"+key)
    if not created:return m
    g=graph(m)
    node=g["node"];v=g["val"];c=g["color"];part=g["part"];add=g["add"];mul=g["mul"]
    sub_=g["sub_"];lerp=g["lerp"];sine=g["sin"];prop=g["prop"];pair=g["pair"];sat=g["saturate"]
    uv=g["coord"](0);ux=part(uv,"r");vy=part(uv,"g");vc=node("VertexColor");depth=part(vc,"r");rapid=part(vc,"g")
    if water:
        # UV.x grows downstream, UV1.x = authored tile widths per second. Advect waves by subtracting time; no WPO or collision.
        speed=part(g["coord"](1),"r");time=node("Time")
        x=sub_(ux,mul(time,speed))
        wa=sine(add(mul(x,v(2.6)),mul(sine(mul(vy,v(1.13))),v(.27))))
        wb=sine(add(mul(x,v(5.2)),mul(vy,v(2.9))))
        ripple=sat(add(v(.5),add(mul(wa,v(.33)),mul(wb,v(.17)))))
        power=node("Power");g["link"](ripple,power,"Base");S(power,"const_exponent",5.)
        rapid_fx=sat(mul(sub_(rapid,v(.75)),v(4.)))
        foam=sat(mul(power,add(mul(rapid_fx,v(.8)),mul(sub_(v(1.),depth),v(.1)))))
        if shallow:
            color=lerp(c((.045,.16,.12)),c((.025,.11,.13)),depth)
            S(m,"blend_mode",u.BlendMode.BLEND_TRANSLUCENT)
            S(m,"translucency_lighting_mode",u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
            prop(lerp(v(.38),v(.83),depth),"OPACITY")
        else:
            color=lerp(c((.025,.11,.13)),c((.009,.055,.085)),depth)
        color=lerp(color,c((.46,.65,.63)),foam)
        color=mul(color,add(v(.93),mul(ripple,v(.14))))
        prop(color,"BASE_COLOR")
        prop(add(v(.27),mul(foam,v(.15))),"ROUGHNESS")
        prop(v(.32),"SPECULAR")
        xy=pair("AppendVector",mul(wa,add(v(.008),mul(rapid_fx,v(.055)))),mul(wb,add(v(.015),mul(rapid_fx,v(.085)))))
        prop(pair("AppendVector",xy,v(1.)),"NORMAL")
    else:
        assert palette
        a=sine(add(mul(ux,v(6.7)),mul(vy,v(3.9))))
        b=sine(sub_(mul(ux,v(11.9)),mul(vy,v(8.7))))
        grain=sat(add(v(.5),add(mul(a,v(.12)),mul(b,v(.06)))))
        prop(lerp(c(palette[0]),c(palette[1]),grain),"BASE_COLOR")
        prop(v(palette[2]),"ROUGHNESS")
        prop(v(.25),"SPECULAR")
        xy=pair("AppendVector",mul(a,v(.035)),mul(b,v(.035)))
        prop(pair("AppendVector",xy,v(1.)),"NORMAL")
    ml.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
    print("HOE RIVER PREVIEW MATERIAL",key,ml.get_num_material_expressions(m))
    return m
materials={
"water_material":material("Water",water=True),
"shallow_material":material("Shallow",water=True,shallow=True),
"bed_material":material("Bed",palette=((.055,.046,.032),(.18,.15,.096),.78)),
"wet_bank_material":material("WetBank",palette=((.035,.037,.026),(.13,.105,.068),.46)),
"bank_material":material("Bank",palette=((.08,.087,.045),(.21,.17,.092),.87))}
if REFINE_ONLY:
    print("HOE RIVER REFINED MATERIALS ONLY PASS; no map save")
else:
    assert level.new_level(path,False)
    w=ue.get_editor_world();assert w and path in w.get_path_name()
    def spawn(cls,label,p,rot=u.Rotator()):
        a=sub.spawn_actor_from_class(cls,p,rot);assert a
        a.set_actor_label(label);a.set_folder_path("Forgebox_RiverTest");return a
    def floor(label,p,scale):
        a=spawn(u.StaticMeshActor,label,p);a.set_actor_scale3d(scale);c=a.get_components_by_class(u.StaticMeshComponent)[0]
        c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"));c.set_collision_profile_name("BlockAll")
        c.set_material(0,materials["bank_material"])
        return a
    cls=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERiverSplineActor");assert cls
    cases=[
    ("Stream",u.HOERiverPreset.STREAM,V(0,-1500,100),
     [(0,0,0,1.,1.),(900,150,-15,1.12,1.1),(1800,50,-30,1.5,1.2),(2700,-140,-45,1.15,.85),(3600,100,-60,1.,1.)]),
    ("Torrent",u.HOERiverPreset.MOUNTAIN_TORRENT,V(0,150,500),
     [(0,0,0,1.,1.),(900,-120,-130,.9,.8),(1800,80,-265,1.23,1.15),(2700,220,-400,.84,.9),(3600,120,-530,1.1,1.)]),
    ("Wide",u.HOERiverPreset.WIDE_RIVER,V(0,2500,100),
     [(0,0,0,1.,1.),(2200,140,-33,1.08,.95),(4500,600,-67,1.28,1.16),(6800,450,-102,1.12,1.03),(9000,0,-135,.92,.9)])
    ]
    with u.ScopedEditorTransaction("Forgebox new isolated river cross sections"):
        settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)))
        S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
        # Background slab WELL below all channel bed meshes. It is not a Landscape and may not count as one in survey.
        floor("Forgebox_River_Background",V(4300,1050,-800),V(110,75,1))
        key=spawn(u.DirectionalLight,"Forgebox_River_Key",V(0,0,1400),u.Rotator(pitch=-45,yaw=-30))
        S(key.get_components_by_class(u.DirectionalLightComponent)[0],"intensity",4.)
        fill=spawn(u.DirectionalLight,"Forgebox_River_Fill",V(0,0,1400),u.Rotator(pitch=-55,yaw=145))
        fc=fill.get_components_by_class(u.DirectionalLightComponent)[0];S(fc,"intensity",.85);S(fc,"cast_shadows",False)
        for name,preset,origin,points in cases:
            a=spawn(cls,"Forgebox_River_"+name,origin);S(a,"rebuild_on_construction",False)
            s=G(a,"path_spline");s.clear_spline_points(False)
            s.set_closed_loop(False,False)
            for i,(x,y,z,ws,ds) in enumerate(points):
                s.add_spline_point(V(x,y,z),u.SplineCoordinateSpace.LOCAL,False)
                s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
                s.set_scale_at_spline_point(i,V(1.,ws,ds),False)
            s.update_spline()
            for prop,mat in materials.items():S(a,prop,mat)
            assert a.apply_preset(preset),G(a,"generation_status")
            S(a,"rebuild_on_construction",True)
            assert G(a,"last_build_valid"),G(a,"generation_status")
            print("HOE RIVER CREATED",name,G(a,"generation_status"))
    sub.set_selected_level_actors([])
    aim=V(3900,1000,0);cam=V(-2600,7300,6700)
    u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
    assert level.save_current_level()
    print("HOE RIVER FIXTURE SAVED",path,len(sub.get_all_level_actors()))
