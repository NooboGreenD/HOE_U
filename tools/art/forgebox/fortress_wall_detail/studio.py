def obj(n,data,p):
 o=b.data.objects.new(n,data);studio.objects.link(o);o.location=p;return o
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
def body(n,a,d,r,k):
 p=V(a);v=V(d)-p;bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=12,radius1=r,radius2=r*.89,depth=v.length)
 me=b.data.meshes.new(n);bm.to_mesh(me);bm.free();o=obj(n,me,p+v/2);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();me.materials.append(mats[k])
for x,y,h in [(1.04,-.35,23.4)]:
 for s in [-1,1]:
  body('Boot',(x+s*.161,y+s*.104,h),(x+s*.161,y+s*.104,h+.133),.081,'Boot')
  body('Leg',(x+s*.161,y+s*.104,h+.12),(x,y+s*.089,h+.928),.083,'Boot')
  body('Arm',(x,y+s*.185,h+1.394),(x-s*.13,y+s*.218,h+.879),.055,'Guide')
 body('Scale 1.80',(x,y,h+.853),(x,y,h+1.485),.194,'Guide')
 body('Collar',(x,y,h+1.455),(x,y,h+1.598),.076,'Boot')
 body('Head',(x,y,h+1.564),(x,y,h+1.8),.112,'Guide')
run('show.py')
