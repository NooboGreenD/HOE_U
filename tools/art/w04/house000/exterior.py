
group('10 • Exterior stair and joinery')
pitch=-atan(3.863/8.391)
for x,y,z in base['pads']:
 side=-1 if x<-7 else 1
 h=min(3.851,.064+(7.5-y)*.452)
 if h-z>.46:
  box('Shoe cap','Paver',(x,y,z+.242),(.472,.449,.096),.018)
  for t in (-1,1):
   box('Shoe straps','Pewter',(x+t*.11,y,z+.389),(.02,.131,.224),.004)
   for a in (.339,.446):pin((x+t*.121,y,z+a),(t,0,0),.021)
 if h-z>1:
  box('Shouldered capital','Beam',(x,y,h-.211),(.319,.343,.17),.014)
  pin((x+side*.162,y,h-.211),(side,0,0),.049,'Cut')
 for j in range(6):
  a=j*tau/6;d=rng.uniform(.248,.319)
  box('Footing rubble','Paver',(x+cos(a)*d,y+sin(a)*d,z+sin(a)*d*.144-.018),(.123,.101,.077),.024,(.12,.13,a))
for X,side in [(-7.552,-1),(-5.888,1)]:
 for j in range(10):
  y=7.49-(j+.5)*8.391/10;z=.284+(j+.5)*3.863/10
  for t in range(6):
   dy=(t-2.5)*.123
   box('Riven baluster','Oak' if t%3 else 'Beam',(X+side*.076,y+dy,z+.516+dy*tan(pitch)),(.046,.110,.828),.005,(pitch,0,0))
  for high in (.156,.875):
   box('Lapped rail','Cut' if high>.5 else 'Oak',(X+side*.109,y,z+high),(.054,.916,.087),.008,(pitch,0,0))
   for dy in (-.357,.357):pin((X+side*.137,y+dy,z+high+dy*tan(pitch)),(side,0,0),.014)
 for j in range(11):
  y=7.49-j*8.391/10;z=.284+j*3.863/10
  box('Iron saddle','Pewter',(X+side*.098,y,z+.521),(.089,.114,.89),.007)
  for h in (.18,.72,.879):pin((X+side*.148,y,z+h),(side,0,0),.028,'Cut' if h<.8 else 'Pewter')
  pin((X+side*.114,y,z-.188),(side,0,0),.044)
  if j in (0,10):
   lathe('Newel finial','Oak',(X,y,z+1.071),[(0,.073),(.023,.081),(.068,.056),(.086,.042),(.143,.069),(.193,.041),(.224,.005)],8)
 box('Burnished handrail','Oak',(X,3.2945,3.31),(.174,9.451,.092),.017,(pitch,0,0))
 for j in range(24):
  y=7.325-j*.35;z=.2+(j+1)*3.88/24
  box('Riser end grain','Cut',(X+side*.106,y,z-.076),(.035,.25,.081),.006)
  pin((X+side*.123,y,z-.074),(side,0,0),.018)
# Corner returns at the upper landing
for y in (-2.97,-1.02):
 for t in (-1,1):pin((-7.618,-3.054 if y<-2 else -.876,6.732+t*.051),(-1,0,0),.032)
 for j in range(4):
  box('Slate course','Slate',(-7.46+j*.604,y,6.996+j*.077),(.642,.436,.059),.009,(0,-.116,0))
for j in range(11):
 box('Landing panel','Oak',(-7.641,-1.045-.178*j,4.604),(.047,.16,.795),.009)
box('Landing apron','Beam',(-7.664,-2,3.983),(.081,2.214,.22),.008)
for j in range(9):pin((-7.71,-1.04-.232*j,4),(-1,0,0),.021)
group('11 • Porch • strap hinges and threshold')
for side in (-1,1):
 x=side*1.308
 box('Door reveal','Oak',(x,5.611,1.53),(.213,.19,2.995),.014)
 for z in (.397,1.885,2.879):
  box('Blacksmith strap','Pewter',(x,5.717,z),(.247,.034,.099),.007)
  for dx in (-.078,.078):pin((x+dx,5.736,z),(0,1,0),.021)
  lathe('Hinge barrel','Pewter',(side*1.176,5.727,z-.088),[(0,.029),(.021,.036),(.153,.036),(.174,.027)],12)
 for j in range(5):
  box('Plinth capstone','Paver',(side*(1.654+.706*j),5.41,.627),(.692,.201,.102),.016)
 for j in range(3):
  box('Splice block','Oak',(side*2.193,5.454,2.997+.169*j),(.244,.178,.168),.015)
  pin((side*2.193,5.548,2.987+.169*j),(0,1,0),.03,'Cut')
 for z in (4.11,7.642,11.115):
  for dx in (1.145,4.052):
   box('Scarf joint','Beam',(dx*side,5.809,z),(.375,.07,.217),.011)
   for t in (-1,1):pin((dx*side+.104*t,5.848,z),(0,1,0),.035,'Cut')
for j in range(17):
 for row in range(3):
  box('Eave shingle','Slate',(-2.409+j*.301+.023*(row%2),5.567+row*.443,3.995-row*.213),(.293,.521,.063),.008,(-.454,0,0))
# Wrought wall bracket and leaded glass
for side in (-1,1):
 for j in range(8):
  x=side*3.366+(j-3.5)*.16
  for z in (1.738,2.069,2.408):
   for t in (-1,1):beam('Lead came','Pewter',(x-.076,5.31,z-t*.156),(x+.076,5.31,z+t*.156),.009,.008,.001)
for t in (-1,1):
 x=2.92+t*.554
 box('Sign lug','Pewter',(x,6.309,3.651),(.064,.064,.242),.006)
 pin((x,6.35,3.549),(0,1,0),.022)

