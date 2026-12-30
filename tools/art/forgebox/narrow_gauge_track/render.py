run('studio')
folder=root/args[0];folder.mkdir(exist_ok=True)
sc.render.engine='CYCLES';sc.cycles.samples=4 if draft else 6;sc.cycles.max_bounces=4;sc.cycles.use_denoising=True
sc.render.resolution_x=1440;sc.render.resolution_y=810;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
def view(n,x,y,z,w,v):
 cam=b.data.cameras.new(n);cam.type='ORTHO';cam.ortho_scale=w
 o=b.data.objects.new(n,cam);col.objects.link(o);o.location=V((x,y,z))+V(v);aim(o,(x,y,z));return o
if args[0]=='Straight':cams=[view('three',2,0,0,5.25,(-3,-8,6)),view('head',.28,-.38,.092,.66,(-4,-2,2))]
elif args[0]=='Curve':cams=[view('three',4,.26,0,9,(-2,-6,9))]
else:
 cams=[view('plan',11,1.43,0,23.2,(0,0,25)),view('points',2.93,-.78,.24,6.51,(-2,-4,6)),view('crossing',cross,.425,.07,3.98,(0,-2,7))]
 if draft:cams=cams[:2]
 else:cams.append(view('lever',2.15,-1.95,.523,3.98,(-4,-3,2)))
for o in list(col.objects):
 if o.type=='LIGHT':
  o.location.x+=2
  if len(cams)>=2 and args[0]!='Straight':
   clone=o.copy();col.objects.link(clone);clone.location.x+=9
   clone=o.copy();col.objects.link(clone);clone.location.x+=17
for o in col.objects:o.hide_set(True)
sc.camera=cams[0];sc.frame_set(1)
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
sc.render.filepath='//'+cams[0].name+'.png'
b.ops.wm.save_as_mainfile(filepath=str(folder/(args[0]+'.blend')))
if 'buildonly' in args: cams=[]
if 'frog' in args:cams=[c for c in cams if c.name=='crossing']
for cam in cams:
 for frame in ([1,41] if cam.name in ['points','crossing','lever'] and not draft else [1]):
  sc.frame_set(frame);sc.camera=cam;sc.render.filepath=str(folder/(cam.name+('_B' if frame==41 else '')+'.png'));b.ops.render.render(write_still=True)

