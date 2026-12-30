group('015 • Press')
desk(1.47,-.673,2.489,.952,.911,'Wool')
paper(.881,-.664,.911)
def book(x,y,z,w,d,h,k):
 for t in (0,1):box('Boards',k,(x,y,z+.009+t*(h-.018)),(w,d,.018))
 box('Text block','Flax',(x,y-.005,z+h/2),(w-.019,d-.017,h-.032))
 box('Leather spine',k,(x,y+d/2-.009,z+h/2),(w,.026,h),.009)
 for t in (-1,1):
  box('Gold tooling','gold',(x+t*w*.372,y+d/2+.005,z+h/2),(.013,.006,h-.012))
box('Bed','Beam',(1.95,-.624,.971),(1.044,.674,.12),.012)
for x in (1.533,2.367):
 box('Press cheek','Oak',(x,-.624,1.518),(.131,.17,1.206),.011)
 for z in (1.055,1.853,2.066):
  box('Band','Pewter',(x,-.624,z),(.15,.193,.06))
  pin((x,-.522,z),(0,1,0),.017,'gold')
box('Crosshead','Cut',(1.95,-.624,1.965),(1.169,.197,.173),.008)
box('Platen','Oak',(1.95,-.624,1.253),(.708,.59,.131),.012)
for i in range(2):book(1.95,-.624,1.031+i*.078,.501,.375,.078,['Wine','Wool'][i])
lathe('Wood screw','Beam',(1.95,-.624,1.318),[(0,.111),(.03,.113),(.067,.064),(.772,.064),(.783,.094),(.924,.094),(.947,.066)],16)
tube('Thread','Cut',[(1.95+.064*cos(t*.393),-.624+.064*sin(t*.393),1.389+t*.0027) for t in range(178)],.013,False,5)
lathe('Lever','Oak',(1.95,-.624,2.178),[(-.622,.048),(-.58,.054),(-.56,.026),(.428,.026),(.434,.051),(.476,.043)],12,(1,.254,0))
group('015 • Stock')
for x in (-1.333,.046,1.472):
 box('Stile','Beam',(x,-3.488,1.165),(.082,.478,2.33))
for j in range(6):
 z=.099+.435*j
 box('Shelf','Oak',(.07,-3.488,z),(2.896,.484,.063))
 if j==5:break
 for i in range(2):
  x=-.644+i*1.394
  for l in range(7):
   a=x+(l-3)*.153;h=rng.uniform(.251,.339);k=rng.choice(['Wine','Beam','Wool','Oak','Clay'])
   box('Volume',k,(a,-3.46,z+.0315+h/2),(.146,.331,h))
   for q in (.20,.74):box('Spine band','gold',(a,-3.289,z+.032+h*q),(.115,.015,.015))
for j in range(3):book(.422,-.412,.911+.072*j,.282,.209,.072,['Wine','Beam','Wool'][j])
group('015 • Sewing')
desk(-2.086,-1.295,1.45,.779,.818,'Oak')
for t in (-1,1):
 x=-2.095+t*.482
 lathe('Sewing post','Cut',(x,-1.292,.818),[(0,.073),(.046,.065),(.062,.035),(.725,.035),(.77,.047),(.794,.024)],14)
box('Sewing beam','Beam',(-2.095,-1.292,1.508),(1.163,.095,.082))
for j in range(4):beam('Hemp cord','Straw',(-2.382+j*.188,-1.292,.818),(-2.382+j*.188,-1.292,1.48),.007)
for j in range(6):box('Folded signatures','Flax',(-2.095,-1.122,.832+j*.028),(.751,.327,.027))
group('015 • Book sign')
x=1.419;y=4.926;z=1.953
box('Mount','Pewter',(x,4.217,2.332),(.127,.218,.732))
beam('Arm','Pewter',(x,4.21,2.592),(x,5.51,2.592),.062)
beam('Brace','Pewter',(x,4.243,2.121),(x,4.792,2.592),.048)
for side in [-1,1]:
 beam('Link','Pewter',(x,y+side*.322,z+.281),(x,y+side*.322,2.59),.022)
 for t in (-1,1):
  box('Leather board','Wine',(x+t*.019,y+side*.23,z),(.056,.464,.632),.012,(side*.093,0,0))
  fabric('Open folio','Straw',lambda u,v:(x+t*(.054+.042*sin(pi*u)),y+side*(.012+u*.425),z+t*side*(v-.5)*.557+.035*u),12,3,.009,0)
  for j in range(7):tube('Script','Beam',[(x+t*(.057+.042*sin(pi*u/12)),y+side*(.012+u*.425/12),z-.181+.059*j+.035*u/12)for u in range(2,11)],.006)


