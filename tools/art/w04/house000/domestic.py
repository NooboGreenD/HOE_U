group('30 • Supper')
def jug(x,y,z,s=1):
 lathe('Slipware','Clay',(x,y,z),[(a*s,b*s)for a,b in [(0,.068),(.018,.075),(.098,.102),(.161,.091),(.224,.05),(.265,.047),(.275,.059),(.291,.058),(.292,.049),(.273,.04),(.216,.04),(.14,.08)]],36)
 for h,r in [(.162,.091),(.177,.083),(.269,.054)]:
  lathe('Slip band','Flax',(x,y,z+h*s),[(0,r*s),(.005*s,r*s)],32)
 tube('Pulled handle','Clay',[(x+s*(.063+.088*sin(i*pi/18)-.015*cos(i*pi/18)),y,z+s*(.181+.065*cos(i*pi/18)))for i in range(19)],.013*s)
def runner(u,v):
 t=(v-.5)*1.8;f=max(0,abs(t)-.564)
 return 2.32+(u-.5)*.51,-3.28+copysign(min(.564,abs(t))+.026*(1-exp(-f*32))+.022*f*sin(u*29),t),4.92-f+.005*sin(21*u+v*5)
fabric('Runner','Flax',runner,30,70,.007)
for u in (.065,.1,.91,.945):
 tube('Embroidery','Wine',[runner(u,j/70)for j in range(71)],.003)
for i in range(24):
 x,y,z=runner(i/24,1);beam('Fringe','Flax',(x,y,z),(x+.008,y,z-rng.uniform(.04,.068)),.005,.004,0)
jug(2.28,-3.5,4.921)
for x in [1.71,2.78]:
 y=-3.064
 lathe('Turned bowl','Glaze',(x,y,4.906),[(0,.066),(.013,.072),(.025,.069),(.043,.112),(.105,.156),(.116,.155),(.117,.147),(.1,.141),(.052,.105),(.029,.049)],40)
 tube('Painted rim','Straw',[(x+.152*cos(j*tau/44),y+.152*sin(j*tau/44),5.022)for j in range(44)],.003,True)
 lathe('Cup','Clay',(x,-3.53,4.906),[(0,.048),(.104,.064),(.11,.061),(.11,.055),(.012,.042)])
 beam('Spoon','Cut',(x+.204,y-.042,4.92),(x+.216,y+.153,4.912),.02,.011)
 fabric('Spoon bowl','Cut',lambda u,v:(x+.204+.033*(2*u-1)*sin(pi*v),y-.136+.104*v,4.925-.015*sin(pi*u)*sin(pi*v)),9,11,.004)
lathe('Bread board','Cut',(2.32,-3.02,4.922),[(0,.183),(.019,.181),(.023,.177)],40)
lathe('Loaf','Ochre',(2.32,-3.02,4.945),[(0,.113),(.026,.142),(.072,.13),(.103,.091),(.117,.044)],32)
for d in (-.053,0,.053):
 tube('Score','Straw',[(2.32+d,-3.02+j*.01,5.067-.00035*j*j-4*d*d)for j in range(-8,9)],.006)
group('40 • Loft')
def quilt(u,v):
 a=(u-.5)*2.435;b=v*2.08
 l=max(0,abs(a)-.844);f=max(0,b-1.626)
 r=.017*sin(17*a+sin(7*b))+.013*sin(9*a-4*b)+.01*cos(b*18+a*5)+.011*sin(34*a+3*b)*exp(-b)
 x=-2.56+copysign(min(abs(a),.844)+.138*(1-exp(-l*17))+l*.071*sin(14*b),a)
 y=-3.39+min(b,1.626)+.132*(1-exp(-f*14))+.07*f*sin(24*a)
 return x,y,8.568+.069*exp(-((abs(a)-.86)/.154)**2-((b-1.602)/.139)**2)+r-hypot(l,f)+.042*exp(-((b-.137)/.082)**2)
fabric('Woven counterpane','Wool',quilt,70,54,.034)
for v in (.04,.09,.872,.9,.917,.974):
 tube('Braided trim','Straw' if v<.91 else 'Flax',[quilt(i/90,v) for i in range(91)],.007)
for side in [-1,1]:
 x=-2.56+side*.416
 def pillow(u,v):
  a=u-.5;b=v-.5
  return x+a*.793+.034*sin(6*v),-3.764+.635*b+.032*sin(7*u),8.493+(.175+.012*cos(29*u+v*9))*pow(max(0,sin(u*pi)*sin(v*pi)),.55)-b*.051
 fabric('Linen bolster','Flax',pillow,34,24,.071)
 tube('Piping','Ochre',[pillow(i/36,1) for i in range(37)],.006)
jug(-4.249,-2.516,8.453,.68)


