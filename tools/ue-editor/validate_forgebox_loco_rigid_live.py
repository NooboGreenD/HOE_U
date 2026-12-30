"""Measure live wheel phase, synchronized connecting rods and power in simulation."""
import unreal,math
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert world,"No current PIE/SIE world"
cls=unreal.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype")
v=unreal.GameplayStatics.get_all_actors_of_class(world,cls)[0]
m=v.get_editor_property("motion")
travel=m.get_editor_property("signed_travel_cm")
power=m.get_editor_property("power")
r=v.get_editor_property("wheel_radius_cm");c=v.get_editor_property("crank_radius_cm")
a=math.fmod(-travel/r,2*math.pi)
for prop in ("wheel_front","wheel_rear"):
    q=v.get_editor_property(prop).get_relative_transform().rotation
    err=1-abs(q.y*math.sin(a/2)+q.w*math.cos(a/2))
    assert abs(err)<1e-4,(prop,err)
    print("HOE RIGID WHEEL PASS",prop,travel,a,err)
for prop,piv in (("rod_left","left_rod_pivot"),("rod_right","right_rod_pivot")):
    p=v.get_editor_property(prop).get_relative_transform().translation
    origin=v.get_editor_property(piv)
    expected=origin+unreal.Vector(c*(math.cos(a)-1),0,-c*math.sin(a))
    err=unreal.MathLibrary.vector_distance(p,expected)
    assert err<.1,(prop,p,expected,err)
    print("HOE RIGID ROD PASS",prop,p,err)
vein=v.get_editor_property("vein");mat=vein.get_material(0)
assert mat and isinstance(mat,unreal.MaterialInstanceDynamic),mat
if hasattr(mat,"get_scalar_parameter_value"):
    val=mat.get_scalar_parameter_value("VeinPower")
    assert abs(val-power)<.01,(val,power)
    print("HOE VEIN MATERIAL POWER PASS",val,power)
else:
    print("HOE VEIN DYNAMIC MATERIAL",mat.get_name(), "power state",power)
print("HOE RIGID LIVE PASS",m,v.get_actor_location())
