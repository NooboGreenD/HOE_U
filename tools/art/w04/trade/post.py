group('132 • Letters and collection')
desk(.137,-.686,3.271,.848,1.049,'Wool')
paper(-.953,-.655,1.049)
parcel(1.379,-.669,1.049,.547,.413,.264)
# Post scale: suspension chains, hollow pans and pointer
x=.341;y=-.739;h=1.049
lathe('Balance foot','Beam',(x,y,h),[(0,.146),(.036,.146),(.057,.111),(.062,.066)],20)
lathe('Brass standard','gold',(x,y,h+.058),[(0,.061),(.07,.058),(.093,.029),(.428,.021),(.461,.046),(.524,.022),(.562,.003)],16)
box('Balance arm','Pewter',(x,y+.039,h+.54),(.878,.039,.037))
pin((x,y+.064,h+.54),(0,1,0),.035,'gold')
beam('Needle','gold',(x,y+.071,h+.53),(x,y+.071,h+.341),.013)
for t in (-1,1):
 a=x+t*.394
 lathe('Hammered tray','gold',(a,y+.039,h+.131),[(0,.071),(.024,.135),(.069,.181),(.074,.174),(.034,.129),(.012,.068)],24)
 for j in range(3):
  b=j*tau/3
  beam('Suspension','Pewter',(a,y+.039,h+.539),(a+.177*cos(b),y+.039+.177*sin(b),h+.198),.006,None,.001)
 pin((a,y+.061,h+.54),(0,1,0),.017)
for i in range(3):
 lathe('Weight','gold',(.201+i*.116,-.42,h),[(0,.041),(.051+i*.012,.039),(.061+i*.012,.02),(.076+i*.012,.027)],12)
for a in (-1.396,-.31,1.666):
 box('Screen stile','Beam',(a,-1.013,1.621),(.075,.078,1.144))
 pin((a,-.968,2.088),(0,1,0),.023,'gold')
box('Window lintel','Oak',(.135,-1.013,2.163),(3.266,.134,.186))
for a,w in [(-.856,.889),(.67,1.534)]:
 box('Header','Wool',(a,-.935,2.164),(w,.031,.138))
 for t in (1,-1):pin((a+t*(w/2-.05),-.911,2.164),(0,1,0),.014,'gold')
for t in (-1,1):beam('Letter flap','Flax',(-.856+t*.112,-.914,2.208),(-.856,-.914,2.13),.012)
box('Package symbol','Straw',(.67,-.914,2.165),(.177,.018,.104))
box('Package stripe','Wine',(.67,-.901,2.165),(.018,.014,.108))
group('132 • Sorting')
for j in range(7):
 x=-1.372+j*.482
 box('Pigeonhole stile','Beam',(x,-3.402,1.095),(.041,.548,2.19))
for j in range(7):
 z=.064+j*.347
 box('Shelf','Oak',(.074,-3.398,z),(2.943,.561,.039))
 if j==6:break
 for i in range(6):
  x=-1.131+i*.482
  box('Brass frame','gold',(x,-3.109,z+.002),(.128,.022,.038))
  box('Number label','Flax',(x,-3.095,z+.002),(.098,.007,.023))
  if (j*5+i)%4==1:continue
  if (j+i)%2:parcel(x,-3.367,z+.0195,.37,.398,.157+.034*(i%3),'Straw')
  else:
   for q in range(3):box('Bundle','Flax' if q!=1 else 'Cut',(x,-3.346,z+.042+q*.044),(.357,.357,.043),.004,(0,0,.063*q))
box('Back','Beam',(.074,-3.688,1.092),(2.924,.027,2.184))
for i in range(3):sack(2.551,-3.355+i*.546,0,[1.11,.96,.89][i])
for j in range(3):box('Luggage rack','Oak',(2.659,.993+j*.224,.386),(.893,.216,.082))
for t in (-1,1):
 for j in (0,1):box('Rack leg','Beam',(2.659+t*.366,.987+j*.464,.175),(.087,.087,.35))
sack(2.67,1.217,.427,.84)


