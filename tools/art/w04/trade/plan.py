from pathlib import Path
import math,json,gzip,hashlib
D=Path(__file__).parent
V=D.parents[3]/'HOE/Saved/Zasevye/C1Review'
out=V/'T03'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
blocks=read(V.parent/'blocks.json')
sur=read(V/'T01.json')
actors=read(V/'T02-live.json')
models=read(D/'models.json')
report={}
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 1200 850"><rect width="100%" height="100%" fill="#f3eddf"/><g font-family="Segoe UI, sans-serif" fill="#253c3a" font-size="17">']
for i,k in enumerate(['132','133']):
 b=blocks[int(k)];s=b[3];R=[4.26,4.12][i];w=(R-.421)*s;d=4.78*s;z=.067*s-.04
 origin=[*sur[k]['loc'][:2],sur[k]['loc'][2]+6.7*s]
 stair=[[-3.14,-1.7,-3.48,2.52],[-3.54,-1.85,-3.83,2.85]][i]
 m=[r for r in models if r['collection'].startswith(k)]
 data=json.load(gzip.open(D/(k+'.json.gz')))
 assert sum(len(v[3])for v in data.values())==sum(r['triangles']for r in m)
 X=300+600*i;Y=414
 def rect(a,b,c,e,color,stroke='none'):
  svg.append(f'<rect x="{X-a*65-(b-a)*65}" y="{Y-e*65}" width="{(b-a)*65}" height="{(e-c)*65}" fill="{color}" stroke="{stroke}"/>')
 def label(x,y,t,size=16):
  svg.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="{size}">{t}</text>')
 label(X,43,['132   /   Почта','133   /   Аукцион'][i],27)
 label(X,77,'Вход  '+['1,77 × 2,34','2,07 × 2,73'][i]+' м')
 rect(-w,w,-4.437*s,4.463*s,'#fffaf0','#294744')
 rect(-1.04*s,1.04*s,4.463*s,d,'#95c3aa')
 rect(*stair,'#e0c3a2')
 label(X-65*(stair[0]+stair[1])/2,Y,'Резерв',15)
 for r in m:
  (a,c,h),(b1,e,l)=r['bounds']
  assert a>=-w and b1<=w and c>=-4.437*s and e<=4.463*s and l<3.498*s
  assert b1<=stair[0] or a>=stair[1] or e<=stair[2] or c>=stair[3]
  rect(a,b1,c,e,'#785849' if h<.7 else '#a48257')
 paths=([[(0,d),(0,1.48),(-.88,.59)],[(0,d),(0,1.48),(.93,.59)],[(0,d),(0,2.11),(1.49,2.11),(1.49,1.76)],[(1.37,.362),(2.419,.362),(2.419,-1.444),(1.945,-1.666),(.27,-1.99)]] if not i else [[(0,d),(.336,2.756),(.336,-.846),(-.47,-1.09)],[(0,d),(.336,2.756),(.336,-.846),(2.19,-.846)],[(0,d),(0,3.55),(-2.39,3.55)]])
 if not i:paths.append([(0,d),(0,3.22),(-2.33,3.22)])
 clear=[]
 for path in paths:
  best=10
  for p,q in zip(path,path[1:]):
   for j in range(101):
    x,y=[u+(v-u)*j/100 for u,v in zip(p,q)]
    for r in m:
     (a,c,h),(b1,e,l)=r['bounds']
     best=min(best,math.hypot(max(0,a-x,x-b1),max(0,c-y,y-e)))
    best=min(best,w-abs(x),y+4.437*s,math.hypot(max(0,1.04*s-abs(x)),max(0,4.463*s-y)))
  clear.append(round(best,3))
  pts=' '.join(f'{X-x*65},{Y-y*65}'for x,y in path)
  svg.append(f'<polyline points="{pts}" fill="none" stroke="#35886d" stroke-width="4" stroke-linecap="round"/>')
 label(X,756,'Стойка и сортировка' if not i else 'Восемь мест  /  лот VII  /  ведущий',19)
 print(k,clear)
 report[k]=dict(mesh=sur[k]['mesh'],floorWorldCm=origin,floorLocalM=[*b[1][:2],b[1][2]+z],yawWorld=actors[i]['yaw'],yawLocal=b[2],scale=1,axis='X,Y as house, +Y toward street, Z up. Geometry in cm. Clockwise UE indices.',door=[0,d,0],wall=[-w,w,-4.437*s,4.463*s],stairReserve=stair,paths=paths,minClearanceRadiusM=clear,objects=len(m),triangles=sum(r['triangles']for r in m),materials=list(data),removeFromLocalShell=['counter + 4 kegs','counter + bed'][i],floorContactMin=min(r['bounds'][0][2]for r in m))
label(600,807,'Вид сверху   ·   улица сверху   ·   зелёные линии — оси движения   ·   бежевый — место для лестницы   ·   65 пикселей на метр')
svg.append('</g></svg>')
(out/'plan.svg').write_text(''.join(svg),encoding='utf8')
(D/'anchors.json').write_text(json.dumps(report,indent=2),encoding='utf8')

