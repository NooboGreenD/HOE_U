from pathlib import Path
D=Path(__file__).parent
src=(D.parent/'trade/build.py').read_text(encoding='utf-8-sig')
exec(src[:src.index('def parcel')])
def books(x,y,n=3):
 for j in range(n+1):
  box('Pier','Beam',(x+j*.873,y,1.208),(.068,.407,2.416))
 for j in range(6):
  z=.124+j*.447
  box('Shelf','Oak',(x+n*.4365,y,z),(.873*n+.119,.448,.056))
  if j==5:break
  for i in range(n):
   for t in range(6):
    X=x+i*.873+.115+t*.127;h=rng.uniform(.268,.38)
    box('Register',rng.choice(['Wine','Wool','Beam','Clay','Oak']),(X,y+.021,z+.028+h/2),(.119,.331,h))
    for f in (.256,.851):box('Gilt band','gold',(X,y+.19,z+.028+h*f),(.09,.013,.012))
def bench(x,y):
 for t in (-1,1):
  for q in (-1,1):
   h=1.062 if q>0 else .44
   box('Leg','Oak',(x+t*.689,y+q*.196,h/2),(.096,.096,h))
  box('Rail','Beam',(x+t*.689,y,.389),(.091,.46,.107))
 for j in range(3):
  box('Seat','Cut',(x,y-.233+j*.156,.474),(1.602,.149,.078))
  box('Back','Oak',(x,y+.227,.733+j*.116),(1.589,.091,.108))
def scroll(x,y,z):
 lathe('Letter','Flax',(x,y,z+.046),[(-.21,.046),(.21,.046)],14,(1,0,0))
 lathe('Ribbon','Wine',(x,y,z+.046),[(-.033,.048),(.033,.048)],16,(1,0,0))
def light(x,y,z):
 lathe('Socket','gold',(x,y,z),[(0,.13),(.035,.124),(.05,.063),(.24,.032),(.283,.091),(.304,.083)],16)
 lathe('Tallow','Flax',(x,y,z+.304),[(0,.047),(.203,.041)],16)
 lathe('Wick','Beam',(x,y,z+.507),[(0,.005),(.027,.005)],7)
def banner(x,y):
 for j in range(28):
  h=1.58-.396*abs(j-13.5)/13.5
  box('Pennant','Wool',(x+(j-13.5)*.056,y,2.418-h*.5),(.056,.026,h),.001)
  box('Trim','gold',(x+(j-13.5)*.056,y+.019,2.453-h),(.056,.018,.047))
 lathe('Pole','Cut',(x,y,2.457),[(-1,.042),(1,.042)],14,(1,0,0))
 for t in (-1,1):beam('Hook','Pewter',(x+t*.843,y,2.457),(x+t*.843,y-.213,2.457),.068)
 emblem(x,y+.046,1.729,1.55)
def emblem(x,y,z,s):
 def pt(a,b):return (x+s*a,y,z+s*b)
 tube('Key bow','gold',[pt(-.167+.068*cos(j*tau/22),.149+.068*sin(j*tau/22))for j in range(22)],.017*s,True)
 beam('Key shaft','gold',pt(-.128,.104),pt(.177,-.117),.032*s)
 for t in (.089,.152):beam('Ward','gold',pt(t,.014-t*.74),pt(t+.048,.083-t*.74),.033*s)
 beam('Parchment','Flax',pt(-.181,-.198),pt(.142,-.077),.084*s,.083*s)
 for t in (-.122,.096):beam('Tie','Wine',pt(t,-.129+.375*t),pt(t+.014,-.124+.375*t),.091*s,.09*s,.001)
group('Reception')
desk(1.252,-.664,2.825,.868,1.027,'Wool')
paper(.841,-.619,1.027)
for j in range(3):scroll(1.748,-.899+j*.157,1.027)
light(2.421,-.718,1.027)
books(.684,-6.056,5)
banner(-.588,-6.238)
# Waiting bench faces the reception desk from the entrance wall.
bench(4.361,3.845)
for j in range(4):
 box('Mail slot','Beam',(6.016,1.21,.633+j*.283),(.386,1.51,.045))
for t in (-1,1):box('Wall rack','Oak',(6.016,1.21+.708*t,1.052),(.381,.074,.919))
for j in range(3):
 for t in (-1,1):box('Bundle','Flax',(5.986,1.21+.313*t,.717+j*.283),(.288,.471,.106))
bench(-7.215,3.911)
desk(-6.421,.594,2.978,.883,.919,'Oak')
paper(-6.72,.57,.919)
light(-7.609,.714,.919)
for j in range(3):scroll(-5.644,.295+j*.184,.919)
books(-6.861,-6.036,5)
for x in (-7.176,2.643):
 for y in (-3.743,-2.899):
  box('Dispatch case','Oak',(x,y,.416),(1.047,.778,.832))
  box('Lid','Cut',(x,y,.849),(1.088,.81,.077))
  for t in (-1,1):box('Straps','Pewter',(x+t*.376,y,.509),(.066,.837,.79))
  pin((x,y+.395,.719),(0,1,0),.049,'gold')
group('Council')
for i in range(7):box('Board','Oak' if i%2 else 'Cut',(.978+(i-3)*.233,0,.812),(.23,3.684,.099),.008)
for t in (-1,1):
 y=t*1.319
 box('Trestle','Beam',(.978,y,.711),(1.562,.157,.114))
 for sign in (-1,1):
  a=.978+sign*.638
  box('Turned foot','Oak',(a,y,.363),(.137,.151,.726))
  beam('Brace','Cut',(a,y,.284),(.978,y,.741),.073)
 box('End rail','Beam',(.978,y,.227),(1.334,.108,.107))
box('Long tie','Oak',(.978,0,.218),(.108,2.863,.133))
box('Table runner','Wool',(.978,0,.871),(.58,3.624,.019))
for t in (-1,1):
 box('Trim','gold',(.978+.267*t,0,.883),(.013,3.612,.006))
 light(.978,t*.998,.881)
 for j in range(4):
  x=.978+1.236*t;y=(j-1.5)*.887
  for q in (-1,1):
   for z in (-1,1):
    h=.45 if z<0 else 1.153
    box('Chair leg','Oak',(x+t*.22*z,y+q*.217,h/2),(.07,.063,h))
   pin((x+t*.22,y+q*.217,1.152),(0,0,1),.039,'gold')
  box('Seat rail','Cut',(x,y,.459),(.531,.541,.067))
  fabric('Cushion','Wine',lambda u,v:(x-t*.033+.422*(u-.5),y+.453*(v-.5),.543+.04*sin(pi*u)*sin(pi*v)),9,9,.051,0)
  for m in range(4):box('Splat','Beam',(x+t*.22,y+(m-1.5)*.1,.843),(.045,.081,.679))
  box('Crest','Oak',(x+t*.22,y,1.117),(.086,.524,.116))
  box('Minutes','Flax',(.978+t*.542,y,.867),(.346,.405,.011))
  for r in range(6):box('Ink','Beam',(.978+t*.542,y-.113+r*.044,.874),(.205+.044*cos(r),.005,.002))
  lathe('Goblet','Glaze',(.978+t*.551,y+.311,.862),[(0,.049),(.014,.047),(.061,.019),(.082,.049),(.152,.065),(.153,.057),(.096,.042)],14)
banner(.94,-5.391)
for x in (-2.519,4.323):books(x-.886,-5.178,2)
for x in (-2.542,4.341):
 bench(x,4.828)
 desk(x,-2.978,1.948,.812,.929,'Wine')
 paper(x,-2.889,.929)
 light(x+.737,-3.037,.929)
for t in (-1,1):
 for j in range(4):
  box('Ceremonial border','Ochre',(.978+t*(1.834+j*.031),0,.009),(.017,4.287,.008))
box('Carpet','Wool',(.978,0,.001),(3.923,4.3,.008))

group('Archive')
desk(1.308,-.699,2.44,1.083,.837,'Wine')
paper(.896,-.619,.837);light(2.296,-.759,.837)
for j in range(3):scroll(1.751,-.939+j*.183,.837)
books(-5.117,-6.033,5);books(.222,-6.033,5)
bench(1.861,3.916)
for j in range(3):
 x=2.991;y=-1.945+j*.827
 box('Deed chest','Oak',(x,y,.383),(.71,.772,.766))
 box('Lid','Cut',(x,y,.804),(.728,.788,.083))
 for t in (-1,1):box('Hinge','Pewter',(x,y+t*.231,.487),(.749,.078,.744))
 pin((x-.367,y,.671),(-1,0,0),.071,'gold')
desk(-5.889,.183,2.745,.904,.923,'Wool')
paper(-6.057,.211,.923)
light(-4.896,.184,.923)
for j in range(5):scroll(-6.849,-.104+.149*j,.923)
books(-6.838,-2.151,4)
bench(4.759,3.84)
banner(4.198,-6.19)
group('Title')
# Independent sale sign and unassigned shield.
box('Bracket','Beam',(2.788,4.728,2.775),(1.782,.116,.107))
for x in (2.062,3.492):
 beam('Support','Pewter',(x,4.094,2.784),(x,4.745,2.784),.077)
 beam('Cantilever','Pewter',(x,4.109,2.318),(x,4.681,2.778),.056)
for j in range(2):
 x=2.362+.831*j
 for t in (-1,1):beam('Chain','Pewter',(x+t*.216,4.726,2.776),(x+t*.216,4.726,2.524),.026)
 for n in range(13):
  h=.812-.204*(abs(n-6)/6)**1.54
  box('Escutcheon','Wool'if not j else 'Oak',(x+(n-6)*.054,4.724,2.546-h/2),(.054,.092,h),.002)
  box('Edge','gold',(x+(n-6)*.054,4.779,2.566-h),(.054,.019,.032))
 for t in (-1,1):pin((x+t*.289,4.771,2.492),(0,1,0),.023)
 if not j:emblem(x,4.821,2.226,1.094)
box('Notice','Beam',(2.788,4.72,1.55),(1.552,.083,.32))
for x in (2.32,3.245):beam('Link','Pewter',(x,4.711,1.692),(x,4.711,1.841),.026)
letters={'П':['00065650'],'Р':['0006465303'],'О':['100105164655514010'],'Д':['011415455101','00016160'],'А':['003660','1454'],'Е':['56060050','0343'],'Т':['0656','3630'],'С':['561605011050'],'Я':['002353','50561605041353']}
letters['П']=['00065650']
letters['Д']=['11164651','00016160']
for i,c in enumerate('ПРОДАЕТСЯ'):
 for path in letters[c]:
  pts=[(2.788+(i-4)*.154+(int(a)-3)*.019,4.772,1.476+int(b)*.024)for a,b in zip(path[::2],path[1::2])]
  for p,q in zip(pts,pts[1:]):
   if p!=q:beam('Letter','Flax',p,q,.015,.013,.001)
for o in bpy.data.objects:
 c=o.users_collection[0].name
 if c=='Council':o.location+=V((-3.128,-.892,0))
 if c=='Title':o.location+=V((.332,.996,.154))
for c in bpy.data.collections:
 if not c.name.startswith('Reception'):c.hide_viewport=c.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Guild008.blend'),compress=True)
runpy.run_path(str(D/'export.py'))
