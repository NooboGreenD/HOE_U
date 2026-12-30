"""Broken skerries under the tidal road and the fragments of the old outer ward."""
from plan_w06_cape import *
stair=saved('cape_stair')
paths=saved('cape_walk')
protection=g.union_all([g.LineString(p).buffer(r) for p,r in [(stair,2.1),(paths['bridge'],3.1),(paths['foot'],2),(paths['trail'],3.2)]])
g.prepare(protection)
q.seed(44746)
rim=[];stones=[]
for j in range(940):
    x=q.uniform(-31,53);y=q.uniform(-64,-31)
    z=h(x,y)
    if z<-32.05 or z>0:continue
    if y>-35 and x<24 or x<-17 and y>-48:continue
    if x>21 and y<-46:continue
    v=1.5*sin(x*.267+y*.1)+cos(.57*y)+sin(.24*y-.13*x)
    if v<.4:continue
    w=q.uniform(.61,2.22)
    if protection.distance(g.Point(x,y))<w*1.6:continue
    rim.append([x,y,z,w,q.uniform(.6,1.58)*w])
for a,b,r in [(-7.65,2.25,2.2),(-9.68,4.7,1.46),(5.14,3.8,1.63),(7.94,.37,1.65),(16.5,-6.69,2.14),(-6,-18,2.4),(4.48,-22,1.86),(5.15,-7,1.75),(30,-10,2.56),(-6.5,-6,2.1),(39,-17,3.23)]:
    for i in range(41):
        x=a+q.gauss(0,r*.58);y=b+q.gauss(0,r*.63)
        if g.contains_xy(protection,x,y) or x>9 and y>0 or abs(x)<3.54:continue
        w=q.uniform(.17,.82)*(1+.43*cos(x*.61+y*.28))
        stones.append([x,y,h(x,y),w])
print(len(rim),len(stones))
store('cape_broken',dict(rim=rim,stones=stones))
