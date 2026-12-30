"""Descent to the two marks, 12c Field journal, W06, west cape."""
from plan_w06_cape import *
grid=saved('cape_relief')
def peak(x,y):
    # Ignore the top of the curtain in the opening carved out for the postern.
    z=[grid[j+91][i+58] for i in range(floor(x-.81),ceil(x+.81)+1)for j in range(floor(y-.81),ceil(y+.81)+1) if abs(x-i)**2+abs(y-j)**2<2.1]
    return max(z) if y<-29 or y>-21 else h(x,y)
path=[(0,-14,-.146),(0,-18,.41),(0,-24,1.56),(0,-29,1.72),(-2,-32,1.57),(-6,-34,1.04),(-11,-35,.42),(-18,-35,-.84),(-22,-38,-2.61),(-22,-42,-4.06),(-18,-46,-6.47),(-11,-47,-9.6),(-7,-51,-11.99),(-8,-55,-13.93),(-14,-58,-17.01),(-24,-59,-21.89),(-33,-58,-26.31),(-38,-55,-29.04),(-39.6,-53,-30.04),(-42.45,-52.66,-31.28),(-44.15,-52.66,-31.68)]
def roundturns(pts):
    result=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        for t in (0,.25,.5,.75,1):
            result.append(tuple(y+.25*((x-y)*(1-t)**2+(z-y)*t*t) for x,y,z in zip(a,b,c)))
    return result+[pts[-1]]
route=g.LineString(roundturns(path))
run=ceil(route.length/.348)
rows=[route.interpolate(i/run,normalized=True).coords[0]for i in range(run+1)]
# Ease the nosings around the tightest inside turn without moving either landing.
for j in range(165,200):
    x,y,z=rows[j]
    rows[j]=(x,y,z+float(np.interp(j,[165,178,183,199],[0,-.099,.088,0])))
print('length',route.length,'rise',max(abs(a[2]-b[2])for a,b in zip(rows,rows[1:])))
for j,(x,y,z)in enumerate(rows):
    top=peak(x,y)
    if j%24==0 or z-top<-.09:print(j,*[round(float(e),1)for e in (x,y,z,top,z-top)])
store('cape_stair',rows)

