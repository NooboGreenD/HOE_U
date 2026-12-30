run('studio')
floor.location.z=-1.273
for o in col.objects:
 if o.type=='LIGHT':o.location*=1.51;o.data.energy*=2.38
def view(n,t,eye,w):
 cam=b.data.cameras.new(n);cam.type='ORTHO';cam.ortho_scale=w
 o=b.data.objects.new(n,cam);col.objects.link(o);o.location=V(t)+V(eye);aim(o,t);return o
cams=[view('top',(0,0,0),(0,0,14),14.7),view('scale',(0,0,.67),(-5,-10,5),11.1)]
if not draft:
 cams+=[view('side',(0,0,.78),(0,-14,0),11.1),view('quarter',(0,0,.16),(-5,-10,9),11.7),view('console',(2.95,-2.95,.915),(-3,-4,1.25),2.864),view('mechanism',(2.29,-.83,-.614),(1,-5,1.04),3.72)]
out=root/args[0];out.mkdir(exist_ok=True)
sc.camera=cams[1];sc.render.engine='CYCLES';sc.cycles.samples=3 if draft else 4;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
sc.render.resolution_x=1024 if draft else 1120;sc.render.resolution_y=int(sc.render.resolution_x*.718)
sc.view_settings.look='AgX - Medium High Contrast'
for o in col.objects:o.hide_set(True)
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
sc.render.filepath='//scale.png'
b.ops.wm.save_as_mainfile(filepath=str(out/(args[0]+'.blend')))
for cam in cams:
 n=cam.name
 if len(args)>1 and n not in args[1:]:continue
 sc.camera=cam;sc.frame_set(61 if n=='quarter' else 31 if n in ('console','mechanism') else 1)
 b.data.collections['90 Scale checks'].hide_render=n not in ('scale','side')
 b.data.collections['01 Pit'].hide_render=n in ('mechanism','side')
 b.data.collections['03 Ports'].hide_render=n in ('mechanism','side')
 if n in ('side','mechanism'):
  for o in b.data.collections['04 Fixed drive race'].objects:
   if o.name.startswith(('Paving','Coping')):o.hide_render=True
  for o in b.data.collections['01 Pit'].objects:
   o.hide_render=o.name.startswith(('Masonry','Apron','Pit floor'))
  b.data.collections['01 Pit'].hide_render=False
 if n=='quarter':
  for cname in ['01 Pit','04 Fixed drive race']:
   for o in b.data.collections[cname].objects:o.hide_render=False
 if n=='mechanism':
  sc.frame_set(11)
  b.data.collections['08 Console'].hide_render=True
 sc.render.filepath=str(out/(n+'.png'));b.ops.render.render(write_still=True)

