def label(txt,p,size,k):
 font=b.data.curves.new('Engraving','FONT');font.body=txt;font.size=size;font.extrude=.0009;font.align_x='CENTER';font.align_y='CENTER'
 o=b.data.objects.new(txt,font);col.objects.link(o);o.location=p;o.rotation_euler.x=pi/2;font.materials.append(mats[k])
for x in (-.194,.194):
 for y in (-.174,.174):bolt((x,y,.139),Z,.029,'rim')
 for z in [.176,.773,.933]:
  box('Brass band',(0,0,z),(.371,.293,.029),'brass')
 box('Fillet',(x*.82,-.136,.471),(.019,.028,.61),'edge')
box('Pedestal',(0,0,1.008),(.452,.311,.112),'iron')
cyl('Mast',(0,0,1.161),.056,.269,'brass')
ring('Bezel',(0,-.074,1.412),.178,.014,'brass')
for i in range(32):
 a=tau*i/32
 bar('Scale tick',(.155*cos(a),-.074,1.412+.155*sin(a)),((.126 if i%8==0 else .144)*cos(a),-.074,1.412+(.126 if i%8==0 else .144)*sin(a)),.003,'iron')
 if i%8==0:label(str(1+i//8),(.109*cos(a),-.077,1.412+.109*sin(a)),.042,'iron')
needle=empty('Indicator',(0,-.093,1.412))
bar('Pointer',(-.041,-.093,1.412),(.144,-.093,1.412),.008,'dark',needle)
cyl('Needle pin',(0,-.094,1.412),.019,.025,'brass',Y,par=needle)
spin(needle,-1,1)
box('Valve shelf',(.322,0,1.043),(.36,.224,.059),'edge')
for x in (.287,.423):
 cyl('Valve',(x,0,1.165),.036,.203,'brass')
 for z in [1.124,1.226]:cyl('Nut',(x,0,z),.052,.039,'copper',N=8)
cyl('Gauge',(.287,0,1.36),.091,.068,'brass',Y)
cyl('Scale',(.287,-.039,1.36),.073,.015,'face',Y)
bar('Needle',(.287,-.052,1.36),(.326,-.052,1.406),.004,'iron')
ring('Tap',(.423,0,1.317),.069,.012,'signal',Y)
for a in [0,pi/2,pi,pi*1.5]:bar('Spoke',(.423,0,1.317),(.423+.068*cos(a),0,1.317+.068*sin(a)),.007,'brass')
pipe('Line',[(.423,0,1.061),(.423,0,.949),(.229,0,.949),(.229,0,.217),(.113,0,.217)],.019)
for z in [.202,.692]:bar('Collar',(.227,0,z),(.227,0,z+.065),.028,'brass')
hub=V((0,-.265,.774))
lever=empty('Selector lever',hub)
bar('Lever',hub,hub+V((0,0,.387)),.017,'brass',lever)
ball('Grip',hub+V((0,0,.389)),.048,'wood',lever)
cyl('Pivot',hub,.057,.249,'rim',Y,par=lever)
cyl('Pivot bolt',hub+V((0,-.134,0)),.033,.036,'brass',Y,par=lever,N=6)
pipe('Quadrant',[(.24*sin(i*.072),-.176,.774+.24*cos(i*.072)) for i in range(-11,12)],.046,'brass')
for j in range(4):
 t=(j-1.5)*.443
 label(str(j+1),(.247*sin(t),-.226,.774+.247*cos(t)),.054,'dark')
 cyl('Notch',(.199*sin(t),-.186,.774+.199*cos(t)),.014,.042,'dark',Y)
key(lever,'rotation_euler',1,[(60*j+f,(((j+v)%4)-1.5)*.443) for j in range(4) for f,v in [(1,0),(10,1),(61,1)]])
flag=empty('Lock flag',(-.272,0,1.04))
bar('Link',(-.272,0,.961),(-.272,0,1.188),.017,'edge',flag)
box('Signal',(-.272,0,1.202),(.091,.027,.077),'signal',.007,flag)
cyl('Boss',(-.272,0,1.04),.054,.151,'brass',Y)
bar('Mount',(-.272,0,1.04),(-.18,0,1.04),.027,'iron')
lift(flag,'rotation_euler',1,-1.52,0)

