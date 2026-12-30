from pathlib import Path as P
import json
import xml.etree.ElementTree as ET
d=P(__file__).resolve().parent
plan=json.loads((d/'H03-plan.json').read_text('utf-8-sig'))
a,b=plan['stairs']
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1650" height="940" viewBox="0 0 1650 940"><rect width="1650" height="940" fill="#efe6d1"/><g font-family="Georgia, serif">']
def txt(x,y,t,k=20,c='#382c21',align='start'):
 svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{k}" fill="{c}">{t}</text>')
txt(46,66,'Чернокорье    /    Дом колёсного мастера',38)
txt(47,108,'W04   ·   №000     /     Рабочий план     ·     Улица носильщиков внизу листа     ·     Высоты от основания дома',21)
def rect(x,y,X,Y,c,stroke='#694f37',sw=1):
 svg.append(f'<rect x="{ox+x*s}" y="{oy+y*s}" width="{(X-x)*s}" height="{(Y-y)*s}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>')
s=34;oy=413
def stairs(t):
 x,y,z=t['start'];X,Y,Z=t['end'];n=t['n'];w=t['width']/2
 for j in range(n):
  if x==X:rect(x-w,y-(j+1)*t['going'],x+w,y-j*t['going'],'#d79953')
  else:rect(x+j*t['going'],y-w,x+(j+1)*t['going'],y+w,'#d79953')
def path(pts):
 st=' '.join(f'{ox+x*s},{oy+y*s}' for x,y in pts)
 svg.append(f'<polyline points="{st}" fill="none" stroke="#14685f" stroke-width="5" stroke-dasharray="9 5" stroke-linejoin="round"/>')
def door(x,y):
 X=ox+x*s;Y=oy+y*s
 svg.append(f'<path d="M{X} {Y-10}l10 19h-20Z" fill="#ab3f22"/>')
labels={'bench':'1','planks':'2','work_orders':'3','stock':'4','assembly':'5','table':'1','stools':'2','shelves':'3','range':'4','pantry':'5','bed':'1','linen':'2','chest':'3','desk':'4'}
for i,t in enumerate(plan['storeys']):
 ox=[318,872,1388][i];left=[48,600,1170][i]
 txt(left,183,['I    Мастерская','II    Общая комната','III    Спальня'][i],27)
 txt(left,215,('Пол   +%.3f м'%t['z']).replace('.',','),17)
 rect(*t['clear_bounds'],['#e1c39b','#f9efd6','#f9efd6'][i],'#47372d',5)
 for k,(x,y,X,Y) in t['furniture'].items():
  rect(x,y,X,Y,'#74503a' if k!='bed' else '#34615d')
  txt(ox+(x+X)*s/2,oy+(y+Y)*s/2+5,labels[k],15,'white','middle')
 if i<2:
  stairs(a);rect(*a['landing'],'#e7b874')
 if i==0:
  path([(0,7.5),(0,3.2),(-2,3.2)]);door(0,4.85);path([(-6.72,7.5),(-6.72,-2)])
 if i==1:
  stairs(b);path(plan['route'][2:7]);door(-4.79,-2)
 if i==2:
  rect(-4.1235,-.8615,-.9365,-.7405,'#47372d');rect(*b['opening'],'#88633d');path([(0,3.47),*plan['route'][6:]])
  txt(ox+20,oy+3.47*s+5,'Проём ко II',16,'white','middle')
 for j,line in enumerate([['1   Верстак      2   Доски','3   Заказы       4   Запас      5   Сборка','С улицы прямо в мастерскую.','К жилью — по наружной лестнице.'],['1   Стол      2   Табуреты      3   Полки','4   Печь      5   Кладовая','24 ступени с улицы до II этажа.','Отсюда 21 ступень до III этажа.'],['1   Кровать      2   Бельё','3   Сундук       4   Письменный стол','Вход через жилую часть.','Спуск тем же путём.']][i]):
  txt(left,714+j*36,line,20)
txt(48,893,'Красный треугольник — вход снаружи.   Зелёный пунктир — путь.   Охра — лестница.   Мебель показана по габаритам.',19)
svg.append('<path d="M1390 884h170" stroke="#493927" stroke-width="5"/></g>')
txt(1454,868,'5 м',18)
svg.append('</svg>')
res=''.join(svg);ET.fromstring(res);(d/'H03.svg').write_text(res,encoding='utf8')

