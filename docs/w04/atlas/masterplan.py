"""Эскиз реконструкции. Python 3.10+ и Shapely 2. Только документация."""
from pathlib import Path
import math,csv,itertools,html,re
from shapely.geometry import box,Polygon,LineString
from shapely.affinity import rotate
root=Path(__file__).resolve().parent
def read(n):return list(csv.DictReader((root/(n+'.csv')).open(encoding='utf-8-sig')))
def save(n,rows):
 with (root/(n+'.csv')).open('w',newline='',encoding='utf-8-sig')as f:csv.writer(f).writerows(rows)
H={i['id']:i for i in read('addresses')}
D={}
for r in read('footprints'):
 if r['id'] in H:
  a,b,c=[tuple(map(float,p.split(',')))for p in r['polygonC1'].split()[:3]]
  D[r['id']]=sorted([math.ceil(math.dist(a,b)*100)/100,math.ceil(math.dist(b,c)*100)/100])
guild='B008 B034 B055 B071 B096 T012 T021 T051 T063 T079'.split()
colors={'Гильдия':'#eab65d','Продажа':'#d388ad','Аренда':'#c3a0dc','Жильё':'#92baa8','Производство':'#d48662','Гостевой':'#dbbe96','Склад':'#ad9585','Служба':'#8cb7dc','Лавка':'#ddce94'}
blocks=[
('K01','Подвоз и дымные дворы',-4,[[48,49,50,51,52,53,54,55],[56,57,58,59,60,61,122,123,124]]),
('K02','Торг и гильдия',2,[[7,8,9,10,22,23,24],[25,132,133,134,135,11,12]]),
('K03','Восточные возчики',5,[[80,81,82,83,84,85,86,87],[88,89,90,125,126,127,128,129]]),
('K04','Старые мастерские',-2,[[0,1,2,3,4,5,6,13],[14,15,16,17,18,19,20,21]]),
('K05','Дубовая улица',-5,[[62,63,64,65,66,67,68,69],[70,71,72,73,74,75,76,77]]),
('K06','Кожевенный двор',3,[[95,96,97,98,99,100,101],[102,103,104,105,106,107,130,131]]),
('K07','Пекарный ряд',4,[[26,27,28,29,30,31,32],[40,41,42,43,44,91,92]]),
('K08','Мебельные дворы',-2,[[120,33,34,35,36,37,38],[39,45,46,47,93,94,121]]),
('K09','Садовая слобода',-6,[[108,109,110,111,112,113,114],[115,116,117,118,119,78,79]])]
tiers=[
[[0,2],[1,3,4],[5],[6,7,8],[9],[10,11],[12],[13,14,15]],
[[16],[17,18],[19,20],[21],[22,23,24],[25],[26,27,28],[29,30,31]],
[[32],[33,34],[35],[36,37],[38,39],[40],[41],[42,43]],
[[44,45],[46,47],[48],[49,50],[51],[52,53],[54,55,56],[57,58]],
[[59,60],[61,62],[63],[64,65,66],[67],[68],[69,70],[71,72,73]],
[[74,75],[76,77],[78,80],[79],[81],[82],[83,84],[85,86]]]
ground=[]
def strip(q,width,color):
 ground.append(f'<polyline points="{points(q)}" stroke="{color}" stroke-width="{width}" fill="none" stroke-linejoin="round"/>')
def street(q,w):
 for t,c in [(w+3.2,'#907d63'),(w+.5,'#352f29'),(w,'#59564c')]:strip(q,t,c)
zones={};shapes={};rows=[['unit','district','addresses','uses','width','depth','floors','rotation','beds','people','staff','points_local_m','access']]
S=[];labels=[];paths=[];arches=[];seen={};doors=[]
def points(p):return ' '.join(f'{x:.3f},{y:.3f}'for x,y in p)
def area(p,c,t='',edge='#1b302f',sw=.23):
 S.append(f'<polygon points="{points(p.exterior.coords)}" fill="{c}" stroke="{edge}" stroke-width="{sw}"><title>{html.escape(t)}</title></polygon>')
def text(x,y,t,size=2,c='#17332e',a=0):
 labels.append(f'<text x="{x}" y="{y}" text-anchor="middle" fill="{c}" font-size="{size}" transform="rotate({a} {x} {y})">{t}</text>')
def line(q,col='#ffe8a6',w=.52,dash=''):
 paths.append(f'<polyline points="{points(q)}" stroke="{col}" stroke-width="{w}" fill="none" stroke-dasharray="{dash or "none"}"/>')
def add(ids,code,p,w,d,n,a,access):
 unit=ids[0] if len(ids)==1 else code+'-'+ids[0][1:]
 key=ids[0];kind=H[key]['kind'];tag='G%02d'%(guild.index(key)+1) if key in guild else key+('+' if len(ids)>1 else '')
 for i in ids:
  assert i not in seen;seen[i]=unit
 assert min(w,d)>=D[key][0] and max(w,d)>=D[key][1],key
 title=' / '.join(i+' '+H[i]['title'] for i in ids)
 area(p,colors[kind],title);shapes[unit]=p
 text(p.centroid.x,p.centroid.y+.7,tag,2.1 if key in guild else 1.8,a=a)
 rows.append([unit,code,' '.join(ids),title,w,d,n,a,*[sum(int(H[i][k])for i in ids)for k in ('beds','occupied','staff')],points(p.exterior.coords),access])
def dim(i):
 if i in guild:return 20,15
 if H[i]['kind']=='Продажа':return 15,14
 return D[i]
def arch(code,q):
 arches.append([code,points(q),3.6,4.2]);line(q,'#fff4c2',1.25)
 for x,y in [q[0],q[-1]]:paths.append(f'<circle cx="{x}" cy="{y}" r="1.2" fill="#ffda79"/>')
def turn(x,y):return (x*math.cos(rad)-y*math.sin(rad)+cx,y*math.cos(rad)+x*math.sin(rad)+cy)
for ylist in [
[(10,310),(76,308),(132,311),(225,309),(278,306),(336,309)],
[(9,371),(65,369),(123,367),(178,367),(225,368),(297,366),(336,367)],
[(9,426),(64,425),(129,426),(192,427),(232,427),(295,424),(336,424)],
[(10,480),(107,480),(172,481),(250,481),(336,484)],
[(125,310),(127,340),(117,368),(111,396),(110,416),(111,421),(117,426),(132,427),(136,459),(128,478)],
[(229,309),(230,349),(228,369),(227,401),(232,422),(240,431),(240,447),(240,477)]]:
 street(ylist,4.6)
street([(172,45),(172,76),(177,96),(177,115),(168,132),(168,155),(175,175),(175,209),(166,218),(166,235),(172,259),(172,310)],6)
for j,(code,name,a,groups)in enumerate(blocks):
 col=j%3;row=j//3;cx=[68,178,282][col]+[0,-3,0,-2,-4,5,6,2,2][j];cy=[340,396,453][row]+[0,2,-2,2,0,-1,-1,1,2][j]
 rad=math.radians(a)
 def poly(x,y,b,h):return Polygon([turn(x,y),turn(b,y),turn(b,h),turn(x,h)])
 lanes=[]
 for group in groups:
  keys=['B%03d'%i for i in group]
  widths=[dim(i)[0]for i in keys]
  # Permanent pedestrian arch between two independent properties.
  split=min(range(1,len(keys)),key=lambda k:abs(sum(widths[:k])-sum(widths[k:])))
  lanes.append((keys,split,sum(widths[:split]),sum(widths[split:])))
 left=max(k[2]for k in lanes);right=max(k[3]for k in lanes)
 dx=(left-right)/2+(-7 if row==1 else 6 if row==2 else 0)
 depth=40 if j in [0,1,2,5]else 38
 L=dx-left-2.4;R=dx+right+2.4
 area(poly(L,-depth/2,R,depth/2),'#476454',name)
 text(*turn(dx-19,.9),code,2.65,'#fff1c8',a);text(*turn(dx+17,.9),name,2.15,'#fff1c8',a)
 for b,(keys,split,l,r) in enumerate(lanes):
  sign=1 if b else -1;y=sign*depth/2;x=dx-2.4-l
  for k,key in enumerate(keys):
   if k==split:
    area(poly(x,y,x+4.8,y-sign*7),'#74705c','Свод над проходом')
    arch(code+('S' if b else 'N'),[turn(x+2.4,y),turn(x+2.4,y-sign*7)])
    x+=4.8
   w,d=dim(key);p=poly(x,y,x+w,y-sign*d)
   add([key],code,p,w,d,3 if key in guild else (3 if key=='B134' else 2 if key=='B135' else 2+(k+b+j)%2),a,'улица + двор')
   for yy in (y,y-sign*d):
    xx,yy=turn(x+w/2,yy);doors.append((xx,yy))
   x+=w
  for x1,x2 in [(L,dx-2.4-l),(dx+2.4+r,R)]:
   if x2-x1>.05:area(poly(x1,y,x2,y-sign*4),'#89785d','Торцевая стена двора с воротами')
 line([turn(dx,-depth/2+7),turn(dx,depth/2-7)],'#ffe6a3',.52,'1 1')
 zones[code]=poly(L,-depth/2,R,depth/2)
 print(code,[round(n,1)for n in zones[code].bounds])

 # Covered cross-block gallery, separate from the public courtyard path.
 if j in [1,3,7]:
  xx=R if j!=3 else L-6
  hall=poly(xx,-depth/2,xx+6,depth/2)
  area(hall,'#b3a581','Двухсторонний проходной корпус '+code)
  shapes[code+'P']=hall
  arch(code+'P',[turn(xx+3,-depth/2),turn(xx+3,depth/2)])

for j,groups in enumerate(tiers):
 code='U'+str(j+1);y=74+j*40+(12 if j>=3 else 0);off=[0,5,-4,3,-6,0][j]
 street([(33,y+6),(100,y+5),(181,y+6),(250,y+5),(310,y+6)],4.6)
 for side in [0,1]:
  sign=1 if side else -1
  x=172+off+sign*8
  for k in range(4):
   ids=['T%03d'%i for i in groups[side*4+k]]
   key=ids[0];w=21 if key in guild else 18+len(ids)*3+((j+k*2+side)%4)
   d=16 if key in guild else 15+(j+side*2+k)%6
   if k==2:
    area(box(min(x,x+sign*5),y-11,max(x,x+sign*5),y),'#837054','Каменный свод')
    xx1=x+sign*2.5;arch(code+('E'if side else 'W'),[(x+sign*2.5,y),(x+sign*2.5,y-11),(x+sign*2.5,y-29)])
    x+=sign*5
   p=box(min(x,x+sign*w),y-d,max(x,x+sign*w),y)
   add(ids,code,p,w,d,3 if key in guild else 3+(k+j)%2,0,'терраса + тыл')
   for yy in (y,y-d):doors.append((p.centroid.x,yy))
   x+=w*sign
  for l,r in [(min(x,172+off+sign*8),xx1-2.5),(xx1+2.5,max(x,172+off+sign*8))]:area(box(l,y-27,r,y-26),'#c4ab80','Подпорная стена')
  xx=x+sign*14
  if (j+side)%2:
   area(box(xx-10,y-23,xx+10,y),'#426c54','Сад')
   for tx in [-6,0,6]:
    for ty in [-18,-11,-4]:S.append(f'<circle cx="{xx+tx}" cy="{y+ty}" r="2.45" fill="#6c8c52"/>')
   text(xx,y-10,'сад',2.7,'#fff6d8')
  else:
   purpose=['Конюшни','Прачечная','Кузница','Пакгауз','Сушильня','Навес весов'][j]
   area(box(xx-10,y-23,xx+10,y),'#76644d',purpose)
   p=Polygon([(xx-10,y-23),(xx+10,y-23),(xx+10,y-14),(xx-2,y-14),(xx-2,y),(xx-10,y)])
   shapes[code+'X']=p;area(p,'#bd7956',purpose);text(xx,y-17,purpose,2.5,'#172721')
 text(172+off,y-7,code,3.8,'#fff5cf')
 text(200+off,y+6,['Палаты и архив','Лазарет и школа','Мастера печей','Торговый ярус','Ремёсла','Весовая и склады'][j],3.2,'#efe5c3')
 if j<5:line([(172+off,y),(172+off,y+7),(172+[0,5,-4,3,-6,0][j+1],y+12)],'#deb069',1.2)
for k,x,y,w,d,title in [('C0',143,6,58,18,'Замок · большой зал'),('C1',117,6,26,34,'Караул'),('C2',201,6,26,34,'Палаты'),('C3',145,33,23,7,'Галерея'),('C4',176,33,23,7,'Галерея'),('C5',162,165,26,9,'Ворота')]:
 if k=='C5':continue
 shapes[k]=box(x,y,x+w,y+d);area(shapes[k],'#bea585',title);text(x+w/2,y+d/2+1,title,2.9)
for x in [71,245]:
 area(box(x,8,x+29,39),'#406550','Верхний сад');text(x+14,24,'Сад',3,'#ecdfba')
for x in [14,330]:
 line([(x,43),(x,279)],'#d39f6e',1.8)
 text(x,159,'Служебные лестницы' if x==330 else 'Подъём и сады',3,'#fff5d5',-90)
for x in (136,185):
 area(box(x,159,x+23,166),'#ac9877','Пошлинный узел')
 shapes['Gate'+str(x)]=box(x,169,x+23,177)
text(172,163,'Пошлина',2.8,'#fff5d5')
for x in (8,336):line([(x,310),(x,480)],'#67966d',6)
text(202,300,'Площадь у весовой    ·    спуск в посад',5,'#ffdea9')
text(172,490,'Садовая кромка    /    огороды    /    выход к полям',4,'#c2daa3')
line([(15,486),(116,486),(228,487),(329,490)],'#60956c',3)
for x,y in doors:paths.append(f'<circle cx="{x}" cy="{y}" r=".53" fill="#263836"/>')
for k,p in shapes.items():
 for k2,q in shapes.items():
  if k<k2:assert p.intersection(q).area<1e-6,(k,k2)
assert set(seen)==set(H) and len(guild)==10 and all(H[k]['kind']=='Гильдия'for k in guild)
assert all(len(set(guild)&set(row[2].split()))==0 or len(row[2].split())==1 for row in rows[1:])
assert sum(row[8] for row in rows[1:])==462
save('lots',rows)
save('passages',[['id','path_m','width','height']]+arches)
save('move',[['address','actor','was','new_block','unit','old_use','people','beds','rights']]+[[i,h['actor'],h['zone'],next(r[1]for r in rows if r[0]==seen[i]),seen[i],h['title'],h['occupied'],h['beds'],('G%02d'%(guild.index(i)+1)) if i in guild else h['kind']]for i,h in H.items()])
save('walks',[['resident','home','home_unit','work','work_unit','shift','bed']]+[[i['id'],i['home'],seen[i['home']],i['work'],seen.get(i['work'],i['work']),i['shift'],i['bed']]for i in read('residents')])
def sheet(file,x,y,w,h,body):
 (root/(file+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*6}" height="{h*6}" viewBox="{x} {y} {w} {h}" font-family="Arial"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#203634"/>'+''.join(body)+'</svg>',encoding='utf8')
text(172,-10,'ЧЕРНОКОРЬЕ    /    ПРОЕКТ РЕКОНСТРУКЦИИ    01',6,'#ffdfa6')
text(172,-2,'Местная сетка в метрах  ·  направление сверху вниз от замка к посаду  ·  не координаты Unreal',3.3,'#c9dbce')
for j,(n,c)in enumerate(colors.items()):
 x=14+(j%5)*65;y=499+int(j/5)*7
 area(box(x,y,x+5,y+4),c);text(x+28,y+3,n,3.2,'#f2dfbe')
text(172,518,'G — дом гильдии    ·    + несколько адресов    ·    точки — входы    ·    светлые линии — проходы',3.35,'#ebdfbd')
line([(12,523),(62,523)],'white',.6);text(71,524,'50 м',3,'white')
sheet('plan',0,-20,345,550,ground+S+paths+labels)
sheet('lower',0,287,345,243,ground+S+paths+labels)
sheet('upper',0,-20,345,305,ground+S+paths+labels)
print('units',len(rows)-1,'passages',len(arches),'addresses',len(seen))

roads=[['name','axis_m','carriageway','sidewalk_each','min_margin','nearest']]
names=['Верхний торг','Улица носильщиков','Улица мастеров','Садовая','Пекарный ход','Восточный ход','Замковый подъём']+['Ярус '+str(n)for n in range(1,7)]
for n,l in enumerate(ground[::3]):
 q=LineString([list(map(float,x.split(',')))for x in l.split('"')[1].split()])
 m,k=min((p.distance(q),k)for k,p in shapes.items())
 w=6 if n==6 else 4.6
 assert m>=w/2+1.6,(n,m,k)
 roads.append([names[n],points(q.coords),w,1.6,round(m-w/2-1.6,3),k])
save('streets',roads)
save('volumes',[['name','polygon']]+[[k,points(p.exterior.coords)]for k,p in shapes.items()])
print(len(shapes),'контуров',min(row[4]for row in roads[1:]),'м минимальный остаток')

