from math import *
from pathlib import Path
exec(Path(__file__).with_name('layout.py').read_text())
print('Diverge',center(end),'cross',cross)
fleet=[('Locomotive',1.461,4.514,-.3405),('Ore',1.396,3.132,0),('Water',1.706,3.442,0),('Timber',2.656762,5.038,0),('Freight',1.94884,3.832,0),('Passenger',1.554,3.29,0)]
print('Total buffer length',sum(f[2] for f in fleet))
for name,base,length,offset in fleet:
 half=base/2;reach=length/2+abs(offset)
 c=sqrt(R**2-half**2)
 lead=sqrt(.504**2-.479**2)
 err=max(abs(hypot(c+side,half+dx)-(R+side)) for side in (-.3715,.3715,-.3465,.3465) for dx in (-lead,0,lead))
 print(name,'chord inset mm',round((R-c)*1000,3),'end swing mm',round((hypot(c,reach)-R)*1000,3),'flange error mm',round(1000*err,3))
 assert err<.005

