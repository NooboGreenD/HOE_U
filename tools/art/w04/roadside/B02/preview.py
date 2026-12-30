for o in objects:
 o.hide_render=not o.name.startswith('Shop')
 if not o.hide_render:
  i=int(o.name[-1]);o.location=((i%2-.5)*2.46,0,.98*(1-i//2))
start()
for h in [0,98]:box(0,0,h-2,494,46,4,'Oak')
box(0,25,87,495,3,200,'Beam')
studio=finish('Studio')
def render(name,target,offset,width,w,h):
 cam.location=Vector(target)+Vector(offset)
 cam.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=width
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
 s.render.filepath='//'+name+'.png';b.ops.render.render(write_still=True)
render('Shops',(0,0,.875),(.25,-5,1),5.18,1260,576)
studio.hide_render=True
for o in objects:o.hide_render=o.name.startswith('Shop')
start()
box(1354,-659,-20.6,104,136,6,'Oak')
for x in [1312.6,1395.4]:
 for y in [-716.9,-601.1]:
  z=yard(y)
  box(x,y,(z-23.6)/2,10,10,-23.6-z,'Beam')
for j in range(60):
 y=-1000+j*8
 box(1260,y,yard(y)-5,333,8.1,10,'Slate',0)
box(1134.2,-992,60,21.7,21.7,295,'Beam')
finish('Studio')
render('Yard',(12.38,-7.53,-.05),(-5,2,4),5.99,952,670)

