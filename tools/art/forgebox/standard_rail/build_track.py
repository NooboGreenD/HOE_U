"""Independent straight rail profile, rigid sleeper and single-side fastener. Ground datum, metres.
Spline places one rail/fastener per side with dynamic gauge offsets; no fixed gauge baked into objects.
"""
import bpy,math,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_core import *
reset();c=col('10 Standard Track Parts');parts=[]
# Cross-section in YZ: 150 mm foot; 18mm web, 70mm flat head, exact top z.28.
cross=[(-.075,.100),(.075,.100),(.075,.112),(.064,.119),(.029,.125),(.014,.138),(.009,.151),(.009,.224),(.022,.238),(.035,.249),(.035,.280),(-.035,.280),(-.035,.249),(-.022,.238),(-.009,.224),(-.009,.151),(-.014,.138),(-.029,.125),(-.064,.119),(-.075,.112)]
n=len(cross); rings=17;verts=[(-2+4*i/(rings-1),y,z) for i in range(rings) for y,z in cross]
rail=Mesh()
# Per face strip explicit material, uniform X segments preserve spline bending.
for j in range(n):
    k=(j+1)%n; yy,zz=cross[j]; y2,z2=cross[k]
    mat='Steel' if min(zz,z2)>=.249 and max(zz,z2)>=.28 else ('BlackIron' if max(zz,z2)<.139 else 'IronOxide')
    # use shared indexing by building material assignments together below
    pass
rail.v=verts
for i in range(rings-1):
    for j in range(n):
        k=(j+1)%n; zz=cross[j][1];z2=cross[k][1]
        mat='Steel' if min(zz,z2)>=.249 and max(zz,z2)>=.28 else ('BlackIron' if max(zz,z2)<.139 else 'IronOxide')
        rail.f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j));rail.m.append(mat);rail.s.append(False)
rail.f.append(tuple(reversed(range(n))));rail.m.append('IronOxide');rail.s.append(False)
rail.f.append(tuple(range((rings-1)*n,rings*n)));rail.m.append('IronOxide');rail.s.append(False)
parts.append(rail.obj('SM_StdTrack_Rail4m',(0,0,0),c))
# Sleepers: independent rigid timber tie, full 2.6 x .25 x .10. Chamfered plan, grain along Y.
sl=Mesh(); sl.plate('WoodDark',(0,0,.05),(.25,2.60,.10),.018)
# broad surface grain and dark end cracks are material only, no raised geometry in running clearance.
parts.append(sl.obj('SM_StdTrack_Sleeper65',(0,0,0),c))
# Single side rail plate and two clips; same mesh repeats at each dynamic offset. All z .10-.16.
f=Mesh(); f.plate('IronOxide',(0,0,.104),(.21,.255,.008),.018)
for side in (-1,1):
    y=side*.095
    # cheek brackets flank the foot; curved steel retaining clip extends just over edge.
    f.plate('BlackIron',(0,y,.126),(.18,.032,.040),.008)
    f.path('Steel',[(-.052,side*.112,.114),(-.052,side*.112,.151),(-.028,side*.088,.151),(0,side*.058,.135),(.048,side*.065,.133),(.062,side*.104,.142)],.012,10)
    for x in (-.068,.068):
        f.tube('IronOxide',(x,y,.10),(x,y,.141),.022,n=14)
        f.tube('Steel',(x,y,.140),(x,y,.155),.0175,n=6)
        f.rivet('BlackIron',(x,y,.155),(0,0,1),.012,.003,8)
parts.append(f.obj('SM_StdTrack_FastenerSingle',(0,0,0),c))
man={'role':'Independent standard rail visual profile/sleeper/single fastener','datum':'spline ground Z=0, head Z=0.28m','rail_top_z_m':.28,'rail_head_width_m':.07,'rail_min_z_m':.1,'rail_height_m':.18,'rail_length_m':4,'rail_longitudinal_intervals':16,'nominal_gauge_inner_m':1.435,'dynamic_offset_formula_m':'±(gauge_inner + head_width)/2','sleeper_dims_m':[.25,2.6,.1],'sleeper_interval_m':.65,'fastener':'one side centered y=0, same component repeated twice using dynamic offsets'}
dest=export_modules('StandardTrack',parts,man)
m=json.loads((dest/'manifest.json').read_text(encoding='utf-8'));m['rail_top_z_m']=.28;m.pop('coupler_z_m',None);m.pop('flange_center_y_m',None);m.pop('flange_outer_gap_m',None)
(dest/'manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False),encoding='utf-8')
# Real preview geometry instances, keep base assets hidden only for render and inspector in collection 10.
st=col('99 Preview - exclude export')
for o in parts:o.hide_render=True
railobj, sleeper, fastener=parts
for s in (-1,1):
    o=railobj.copy();o.data=railobj.data;st.objects.link(o);o.hide_render=False;o.location.y=s*.7525
for i in range(7):
    x=(i-3)*.65
    o=sleeper.copy();o.data=sleeper.data;st.objects.link(o);o.hide_render=False;o.location.x=x
    for s in (-1,1):
        o=fastener.copy();o.data=fastener.data;st.objects.link(o);o.hide_render=False;o.location=(x,s*.7525,0)
cam=stage_scene(4,rail=False)
bpy.data.objects['STUDIO_FLOOR'].location.z=.32
cam.location=(3,-4.8,3.8);setcam(cam,(3,-4.8,3.8),(0,0,.12),5.8)
s=bpy.context.scene;s.render.resolution_x=1440;s.render.resolution_y=900
save_scene(dest,'StandardTrack')
s.render.filepath=str(dest/'three.png');bpy.ops.render.render(write_still=True)
setcam(cam,(0,-3,.98),(0,0,.14),.86)
s.render.resolution_x=1050;s.render.resolution_y=800;s.render.filepath=str(dest/'fastener.png');bpy.ops.render.render(write_still=True)
# Stand-alone rail cross section end view, hidden other parts and preview.
for o in st.objects:o.hide_render=True
railobj.hide_render=False
setcam(cam,(4,0,.19),(0,0,.19),.33);s.render.resolution_x=800;s.render.resolution_y=800;s.render.filepath=str(dest/'profile.png');bpy.ops.render.render(write_still=True)
