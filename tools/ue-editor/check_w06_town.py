from violet_sites import *
from math import *
from collections import Counter
import json
exec(open('plan_w06_town.py',encoding='utf-8-sig').read().split('homes={}')[0])
report,blocked,ground=read('town_check')
print('doors',len(blocked),blocked[:15],'grade',ground[:15])
from itertools import combinations
def check(report):
    boxes={}
    for k,(p,t,lo,hi,name) in report.items():
        x,y=town(p)
        dx,dy=[(lo[i]+hi[i])/200 for i in [0,1]]
        w,h=[(hi[i]-lo[i])/200 for i in [0,1]]
        c=cos(radians(t));s=sin(radians(t))
        boxes[k]=rect(x+c*dx-s*dy,y+s*dx+c*dy,t,w,h)
    return [(u,v,round(gap(boxes[u],boxes[v]),2))for u,v in combinations(boxes,2)if gap(boxes[u],boxes[v])<0]
pairs=check(report)
print(Counter(r[4]for r in report.values()).most_common(10))
print(len(pairs),pairs[:28])

if __name__=='__main__' and (src/'town_all.json').exists():
    full=read('town_all')
    pairs=check(full)
    print('All footprints',len(full),'overlaps',len(pairs),pairs[:8])
    print('Counts',Counter('market' if 'PortYard' in v[4]or 'NetFrame' in v[4] else 'beacon' if 'HeadLight' in v[4] else 'building'for v in full.values()))
