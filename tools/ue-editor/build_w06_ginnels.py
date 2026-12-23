from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *
if __name__=='__main__':
    init()
    m=Mesh(5139)
    for i,line in enumerate(read('streets')['streets']):
        stonepath(m,'harbour',line,331 if i<2 else 461)
        if i<2:
            for x,y in line[1::2]:lamp(m,x*100+235,y*100,height('harbour',x,y),1,'rust')
    for k,(p,q,y)in read('streets')['moves'].items():
        if not k.startswith('L1_Cabin') or math.dist(p,q)<1700:continue
        x=(q[0]+496877)/100;t=(q[1]-995104)/100
        a=math.radians(y)
        stonepath(m,'harbour',[(x+cos(a)*d,t+sin(a)*d)for d in [3.7,7,10]],178)
        m.box('Reef',(x*100,t*100,q[2]-146),(790,568,264),y)
    save('CrookedLanes',m,[-496877,995104,0],0,False)
    (src/'lanes.json').write_text(json.dumps(records))
    print('VIOLET_LANES_READY')
