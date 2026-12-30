from pathlib import Path as P
import csv,math,json,re
from shapely.geometry import Polygon, MultiPoint, LineString
out=P(__file__).resolve().parent
z=out.parents[2]/'HOE/Saved/Zasevye'
v=z/'C1Review'
a=json.loads((v/'B05/C1-UE.json').read_bytes())['components'];h=list(csv.DictReader((out/'addresses.csv').open(encoding='utf-8-sig')));u={i['label']:i for i in a};
import itertools
D={r['id']:u[r['actor']] for r in h}
g={k:MultiPoint([p[:2]for p in d['corners']]).convex_hull for k,d in D.items()}
for n in ('B01','B03'):
 for k,pts in json.loads((v/n/(n+'-mask.json')).read_bytes())['C1metres'].items():
  if k.startswith(('opposite','wing')) or k in ('shed','west','portal'):
   g[n+'-'+k]=Polygon(pts).buffer(0)
def clash(g):
 return [(i,j,round(g[i].intersection(g[j]).area,3))for i,j in itertools.combinations(g,2) if g[i].intersects(g[j]) and g[i].intersection(g[j]).area>.001]

import html
from shapely.ops import unary_union
from shapely.geometry import mapping
from shapely import STRtree
w=json.loads((z/'suburbways.json').read_bytes())
r={p['id']:p for p in h}
assert len(D)==223
pairs=clash(g)
active={k for i,j,_ in pairs for k in (i,j)}
def xy(p):return ' '.join(f'{x:.3f},{y:.3f}'for x,y,*_ in p)
def save(name,lines):
 with (out/name).open('w',newline='',encoding='utf-8-sig')as f:csv.writer(f).writerows(lines)
save('pairs.csv',[['first','second','areaXY_m2','check']]+[[i,j,a,'перестановка целых зданий'if j.startswith('B03-')else 'проверка стыка B01']for i,j,a in pairs])
save('footprints.csv',[['id','origin','mesh','lowZ','highZ','polygonC1']]+[[k,'UE'if k in D else 'mask',D[k]['mesh'].split('.')[-1]if k in D else '',D[k]['min'][2]if k in D else '',D[k]['max'][2]if k in D else '',xy(p.exterior.coords)]for k,p in g.items()])
ns=[['id','roadA','i','roadB','j','X','Y','arms','angle','dz']]
for n,t in enumerate(csv.DictReader((out/'junctions.csv').open(encoding='utf-8-sig')),1):
 a1,b1=t['street'],t['other'];i,j=int(t['i']),int(t['j']);a2,b2=w[a1],w[b1]
 x,y=[round((f+g)/2,3)for f,g in zip(a2[i][:2],b2[j][:2])]
 arms=sum(int(k>=4)+int(len(p)-1-k>=4)for p,k in [(a2,i),(b2,j)])
 ang=abs(math.degrees(a2[i][2]-b2[j][2]))%180
 ns.append([f'J{n:02}',a1,i,b1,j,x,y,arms,round(min(ang,180-ang),1),t['dz']])
save('nodes.csv',ns)
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="2900" height="1840" viewBox="0 -240 725 460" style="background:#122326;font-family:Arial">']
for name,pts in w.items():
 parts.append(f'<polyline points="{xy(pts)}" fill="none" stroke="#516562" stroke-width="{2*pts[0][3]}"><title>{name}</title></polyline>')
for row in ns[1:]:
 n,a1,i,b1,j,x,y,*_=row
 parts.append(f'<circle cx="{x}" cy="{y}" r="2" fill="#77c1ec"><title>{n} {a1} × {b1}</title></circle><text x="{x+2}" y="{y}" fill="#9ad7ff" font-size="2">{n}</text>')
for k,p in g.items():
 x,y=p.centroid.coords[0];c='#d99361' if k in active else '#78a99b' if k in D else '#9c9172'
 desc=k+' '+r[k]['title']+' · '+r[k]['zone'] if k in r else k
 label=k if k in D else k.replace('wing','').replace('opposite','o')
 parts.append(f'<polygon points="{xy(p.exterior.coords)}" fill="{c}" stroke="#162327" stroke-width=".14"><title>{html.escape(desc)}</title></polygon><text x="{x}" y="{y+.46}" text-anchor="middle" fill="#071919" font-size="{1.55 if k in D else .86}" pointer-events="none">{label}</text>')
for i,j,_ in pairs:
 p=g[i].intersection(g[j]);parts.append(f'<polygon points="{xy(p.exterior.coords)}" fill="#fa3550"><title>{i} × {j}</title></polygon>')
parts+=['<g fill="#e2dfc8"><text x="20" y="-207" font-size="11">Чернокорье · C1</text><text x="20" y="-193" font-size="5">223 здания · дополнительные контуры B01/B03 · узлы J</text><text x="20" y="-182" font-size="4">Красный — пересечение проекций. Габариты неизменны.</text><path d="M20 -170 h50" stroke="white"/><text x="73" y="-169" font-size="4">50 м</text></g></svg>']
svg=''.join(parts)
(out/'footprints.svg').write_text(svg,encoding='utf8')
(out/'join.svg').write_text(svg.replace('2900','1550',1).replace('1840','1400',1).replace('0 -240 725 460','500 108 62 56'),encoding='utf8')
print(len(g),len(pairs),ns[9])

