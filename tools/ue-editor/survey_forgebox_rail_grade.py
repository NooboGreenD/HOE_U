"""Read-only sample of the rail grade relative to the test Landscape, including sleeper width."""
import math, unreal
from pathlib import Path
src=Path(r"E:\HOE_5\HOE_U\tools\ue-editor\exercise_forgebox_testbed.py").read_text(encoding="utf-8")
exec(src.split('with unreal.ScopedEditorTransaction("HOE Forgebox: validate terrain layer"):',1)[0])
track=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_05_NarrowGauge_Measure")
s=track.get_components_by_class(unreal.SplineComponent)[0]
length=s.get_spline_length()
samples=[]
for i in range(math.ceil(length/100)+1):
    d=min(i*100,length)
    t=s.get_transform_at_distance_along_spline(d,unreal.SplineCoordinateSpace.WORLD,False)
    offsets=[]
    for y in (-72.,0.,72.):
        p=unreal.MathLibrary.transform_location(t,unreal.Vector(0,y,-1.))
        offsets.append(p.z-terrain_z(p.x,p.y))
    samples.append((d,min(offsets),max(offsets)))
print("HOE RAIL GRADE",len(samples),"min gap",min(v[1] for v in samples),"max gap",max(v[2] for v in samples),"negative",sum(v[1]<0 for v in samples))
print("HOE RAIL GRADE SAMPLES",[(round(d/100,1),round(lo,1),round(hi,1)) for d,lo,hi in samples if int(d)%1000==0 or lo<0])
