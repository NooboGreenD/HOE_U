from w06_right_of_way import *
from shapely.ops import nearest_points
import copy

def fixed(k):
    return k in town or k.startswith(('W06_Fixture','W06_Bazaar','W06_Yard_','W06_UpperStreet','W06_Planter','W06_DockWorks','W06_Watch','W06_Bastion'))
def loose(k):
    return k.startswith(('W06_Fixture','W06_StreetLife')) or (k.startswith('W06_Fishers') and 'PortYard' in live[k][4])
def position(k,x,y,t):
    v=copy.deepcopy(live[k])
    v[0]=[*xy('harbour',x,y),height('harbour',x,y)]
    v[1]=t
    return v
def siting():
    existing={k:footprint(v) for k,v in live.items() if fixed(k)}
    moved={}
    roads['axis']=LineString([(0,-285),(0,-186)]).buffer(2.5)
    major=union_all([roads[n] for n in ('road','lane','high','ring0','ring1','axis','bend','net','quarter','yard')])
    prepare(major)
    for k,x,y,t in [('W06_Close003',13.6,-304.7,173),('W06_Close001',12.3,-381.24,97),('W06_Close015',-11.4,-377.2,-99)]:
        v=position(k,x,y,t)
        p=footprint(v)
        clashes=[n for n,b in existing.items() if k!=n and b.distance(p)<.88]
        print(k,clashes,[n for n,r in roads.items() if p.intersects(r)])
        assert not clashes and not major.intersects(p)
        moved[k]=v
        existing[k]=p
    # Protect the new entrances and all stoops when finding room for carts and pumps.
    for k,v in town.items():
        p,t,lo,hi,n=moved.get(k,v)[:5]
        x,y=site(p)
        if 'Rookery'in n:
            length=hi[0]/100+3.1
        elif 'Infill'in k or 'Merchant'in k:
            t+=90;length=hi[1]/100+2
        else:continue
        existing[k+'-approach']=LineString([(x,y),(x+length*cos(radians(t)),y+length*sin(radians(t)))]).buffer(1.45)
    for k in sorted(live):
        if not loose(k) or existing[k].distance(major)>.28:continue
        old=existing.pop(k)
        x,y=site(live[k][0]); t=live[k][1]
        obstacles=STRtree(list(existing.values()))
        found=False
        for i in range(1,38):
            for j in range(24):
                dx=i*.56*cos(j*pi/12);dy=i*.56*sin(j*pi/12)
                p=translate(old,dx,dy)
                if major.intersects(p) or p.distance(major)<.38:continue
                if len(obstacles.query(p,predicate='dwithin',distance=.82)):continue
                X=x+dx;Y=y+dy
                if not 186<hypot(X,Y)<400:continue
                z=height('harbour',X,Y)
                if abs(z-live[k][0][2])>52 or any(abs(z-height('harbour',u,v))>12 for u,v in p.exterior.coords):continue
                moved[k]=position(k,X,Y,t);existing[k]=p
                found=True
                break
            if found:break
        if not found:existing[k]=old;print('not moved',k)
    print('moves',len(moved))
    (src/'road_moves.json').write_text(json.dumps(moved,indent=1))
if __name__=='__main__':siting()
