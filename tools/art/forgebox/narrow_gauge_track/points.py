group('00 Switch control')
control=empty('Turnout',(0,0,0));control['branch']=0.;control.id_properties_ui('branch').update(min=0.,max=1.)
for frame,val in [(1,0.),(41,1.)]:
 control['branch']=val;control.keyframe_insert(data_path='["branch"]',frame=frame)
sc.frame_end=41;sc.frame_set(1)
socket('In',0,0,0);socket('Through',end,0,0);socket('Diverge',*center(end))
group('01 Stocks')
rail('Straight stock',lambda x:main(-1,x),0,end)
rail('Diverging stock',lambda x:outer(1,x),0,end-.425*sin(A))
for s in (1,-1):
 path=(lambda x:main(1,x)) if s==1 else (lambda x:outer(-1,x))
 group('02 Blades')
 pivot=empty('Blade straight' if s==1 else 'Blade branch',(heel+s*H*sin(path(heel)[2]),path(heel)[1]-s*H*cos(path(heel)[2]),.066))
 rail('Taper',path,tip,heel,pivot,s)
 driver(pivot,'rotation_euler',2,str(asin(throw/(heel-tip)))+('*a' if s==1 else '*(a-1)'))
 group('03 Closures')
 t=0 if s==1 else A
 rail('Closure',path,heel,cross-span*cos(t))
 rail('Exit rail',path,cross+span*cos(t),end if s==1 else end+.425*sin(A))
group('04 Frog')
frog=empty('Swing crossing',(cross,.425,.066))
rail('Transfer rail',lambda x:main(1,x),cross-span,cross+span,frog)
driver(frog,'rotation_euler',2,'a*.16')
group('05 Sleepers')
for j in range(44):
 x=j*.5+.25;y=center(x)[1]
 if y<1.53:sleeper(x,y/2,0,1.52+y)
 else:
  sleeper(x,0,0,1.52);sleeper(x,y,0,1.52)
 for s in [-1,1]:
  yy=outer(s,x)[1]
  plate(x,-.425 if s==-1 else yy,0,tip-.3<x<heel)
  if x>=4.75 and abs(x-cross)>span+.1:plate(x,.425 if s==1 else yy,0,x<heel)
group('06 Mechanism')
lever=empty('Lever',(2.,-1.155,.294))
bar('Handle',(2.,-1.155,.127),(2.,-1.155,1.202),.026,'iron',lever)
ball('Grip',(2.,-1.155,1.202),.066,'brass',lever)
for dx in [-.081,.081]:box('Stand',(2.+dx,-1.155,.173),(.058,.184,.302),'edge')
driver(lever,'rotation_euler',0,'.58*(1-2*a)')
tie=empty('Stretcher',(2.,0,.045))
box('Throw bar',(2.,-.965,.045),(.073,2.781,.038),'edge',par=tie)
driver(tie,'location',1,'.124*sin(.58*(1-2*a))')
if not draft:
 run('switch_detail')
 for name in ['06 Mechanism','07 Manual stand']:
  for o in b.data.collections[name].objects:
   if not o.parent and o.location.y<-.8:o.location.y-=1.2
   elif o.parent==tie and o.name.startswith(('Fork','Clevis')):o.location.y-=1.2
 for x in (1.75,2.25):box('Timber bridge',(x,-1.364,.0275),(.218,1.219,.055),'wood')
 for x in (cross-span,cross+span):box('Splice seat',(x,.425,.046),(.122,.182,.027),'iron')

