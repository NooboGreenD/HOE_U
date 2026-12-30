"""Actual assembled passenger and freight preview from saved vehicle meshes, not a concept image."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_core import *
reset(); s=bpy.context.scene
def append_asset(asset,center,y):
    path=BASE/asset/(asset+'.blend')
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.collections=[c for c in src.collections if c.startswith('10 ')]
    for c in dst.collections:
        s.collection.children.link(c)
        for o in c.all_objects: o.location.x+=center; o.location.y+=y
    return json.loads((BASE/asset/'manifest.json').read_text(encoding='utf-8'))
consists=[
    ('Passenger',6.2,['Locomotive_232','Tender','DayCoach','MailCoach','CompartmentCoach']),
    ('Freight',-6.2,['Locomotive_232','Tender','Boxcar','Flatcar','Gondola'])
]
coords={}
for title,y,types in consists:
    lengths=[json.loads((BASE/a/'manifest.json').read_text(encoding='utf-8'))['length_pin_to_pin_m'] for a in types]
    total=sum(lengths); pos=total/2; rows=[]
    for a,l in zip(types,lengths):
        center=pos-l/2; append_asset(a,center,y);rows.append({'asset':a,'center_m':[center,y,0],'front_pin_x_m':pos,'rear_pin_x_m':pos-l});pos-=l
    coords[title]={'length_m':total,'cars':rows}
# Append original rail mesh parts exactly, hide source and create preview linked mesh instances.
path=BASE/'StandardTrack'/'StandardTrack.blend'
with bpy.data.libraries.load(str(path),link=False) as(src,dst):
    dst.objects=[n for n in src.objects if n in ('SM_StdTrack_Rail4m','SM_StdTrack_Sleeper65','SM_StdTrack_FastenerSingle')]
track={o.name.split('.')[0]:o for o in dst.objects}; c=col('97 Track preview - exclude export')
for title,y,types in consists:
    total=coords[title]['length_m']; span=math.ceil((total+5)/4)*4
    for i in range(round(span/4)):
        x=-span/2+2+4*i
        for sign in (-1,1):
            o=track['SM_StdTrack_Rail4m'].copy();o.data=track['SM_StdTrack_Rail4m'].data;c.objects.link(o);o.hide_render=False;o.location=(x,y+sign*.7525,-.28)
    for i in range(math.floor(span/.65)):
        x=-span/2+.325+i*.65
        ob=track['SM_StdTrack_Sleeper65'].copy();ob.data=track['SM_StdTrack_Sleeper65'].data;c.objects.link(ob);ob.hide_render=False;ob.location=(x,y,-.28)
        for sign in (-1,1):
            ob=track['SM_StdTrack_FastenerSingle'].copy();ob.data=track['SM_StdTrack_FastenerSingle'].data;c.objects.link(ob);ob.hide_render=False;ob.location=(x,y+sign*.7525,-.28)
cam=stage_scene(87,rail=False); bpy.data.objects['STUDIO_FLOOR'].scale.y=2.0;bpy.data.objects['STUDIO_FLOOR'].location.z=.04
light=bpy.data.lights.new('Long studio sun','SUN');light.energy=1.5;light.angle=math.radians(12);lo=bpy.data.objects.new('Long studio sun',light);s.collection.objects.link(lo);lo.rotation_euler=(math.radians(28),math.radians(-18),math.radians(-38))
# Even broad light across the full 85m lineup; no dark far-end stock.
for x in (-30,0,30):
    ld=bpy.data.lights.new('Long studio fill','AREA');ld.energy=35000;ld.shape='DISK';ld.size=19;ld.color=(.97,.91,.84)
    lob=bpy.data.objects.new('Long studio fill',ld);s.collection.objects.link(lob);lob.location=(x,-17,18);lob.rotation_euler=(Vector((x,0,1.8))-lob.location).to_track_quat('-Z','Y').to_euler()
ld=bpy.data.lights.new('Broad front sun','SUN');ld.energy=1.8;ld.angle=math.radians(25)
lob=bpy.data.objects.new('Broad front sun',ld);s.collection.objects.link(lob)
lob.rotation_euler=Vector((.12,1,-1.2)).to_track_quat('-Z','Y').to_euler()
for im in bpy.data.images:
    if im.source=='FILE':
        name=Path(im.filepath.replace('\\','/')).name
        p=BASE/'Textures'/name
        if p.exists():im.filepath=str(p)
s.render.resolution_x=2048;s.render.resolution_y=960
setcam(cam,(23,-95,75),(0,0,1.9),95)
s.render.filepath=str(BASE/'Family_Consists.png')
bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'Family_Consists.blend'),compress=True)
bpy.ops.render.render(write_still=True)
setcam(cam,(0,-100,33),(0,0,1.9),91); s.render.resolution_y=670;s.render.filepath=str(BASE/'Family_Side.png');bpy.ops.render.render(write_still=True)
(BASE/'Family_Consists.json').write_text(json.dumps({'scope':'technical visual on exact FBX/source pin datums; no coupling physics/collision acceptance',**coords},indent=2),encoding='utf-8')
