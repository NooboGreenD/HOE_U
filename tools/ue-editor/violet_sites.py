"""Site coordinates in metres (east, south) from each live W06 survey origin."""
import json,array,math
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Violet'
sites=json.loads((src/'sites.json').read_text())
dest='/Game/HOE/World/West/Violet'
cache={}
def xy(k,x,y):
    a,b,p,n=sites[k]
    return a+x*100,b+y*100
def height(k,x,y):
    a,b,p,n=sites[k]
    if k not in cache:
        cache[k]=array.array('f',(src/(k+'.f32')).read_bytes())
    X=n+x*100/p;Y=n+y*100/p
    i,j=int(X),int(Y)
    assert 0<=i<2*n and 0<=j<2*n,(k,x,y)
    def row(j):
        o=j*(2*n+1)+i
        return cache[k][o]*(1-X+i)+cache[k][o+1]*(X-i)
    return row(j)*(1-Y+j)+row(j+1)*(Y-j)
def polar(r,a):
    return r*math.cos(math.radians(a)),-r*math.sin(math.radians(a))
# Leave the shipping throat, ferries, existing air masts, castle, radial roads and church open.
districts=[(27,1),(44,-1),(78,1),(106,-1),(124,1),(143,-1)]
# Saddle-backed fungi sit outside the water cut. The smaller fans form their offspring.
groves={'marsh':[(37,-83,1.3),(-42,-134,.89),(71,-54,.59),(51,61,.96),(-59,109,1.1),(26,153,.67),(-112,-90,.63),(103,126,.66)],
'eastbank':[(67,-96,1.18),(98,-61,.62),(-23,-53,.96),(-16,117,1.27),(-101,89,.63),(33,46,.78),(-46,161,.57)]}
clearings=[('marsh',-34,-13,36),('marsh',-44,29,30),('marsh',-77,2,26),('marsh',27,8,19),
 ('eastbank',-59,20,36),('eastbank',-102,18,24),('eastbank',-150,7,18),('weigh',7,-4,18),
 ('ruins',0,0,31),('cove',-248,244,28),('heath',0,0,14)]
for angle,hand in districts:
    for r in [319,370]:clearings.append(('harbour',*polar(r,angle),53))
