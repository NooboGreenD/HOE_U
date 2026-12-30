"""Чернокорье. Проектная вместимость, не выгрузка NPC. Запуск python -B docs/w04/atlas/build.py."""
from pathlib import Path as P
import json,math,collections
out=P(__file__).resolve().parent
src=out.parents[2]/'HOE/Saved/Zasevye'
def load(n):return json.loads((src/(n+'.json')).read_bytes())
ways=load('suburbways');blocks=load('blocks')
def near(b):return min((math.dist(b[7:9],pt[:2]),n,i)for n,q in ways.items()for i,pt in enumerate(q))
groups=collections.defaultdict(list)
for i,b in enumerate(blocks):groups[near(b)[1]].append(i)

import csv
upper=load('city')
assert (len(blocks),len(upper))==(136,87)
homes={}; people=[]; facilities={}
def key(i):return ('B' if i<136 else 'T')+f'{i if i<136 else i-136:03}'
def setuse(i,kind,title,beds=0):
 homes[key(i)].update(kind=kind,title=title,beds=beds)
for j,b in enumerate(blocks+upper):
 if j<136:
  _,area,station=near(b);pos=b[1];actor=f'W04_Burgess_{j:03}'
 else:
  area='Ярус '+str(b[0]+1);pos=b[2];actor=f'W04_Ward_{b[0]}_{j-136:03}';station=''
 homes[key(j)]=dict(id=key(j),actor=actor,zone=area,axis=station,x=round(pos[0],3),y=round(pos[1],3),z=round(pos[2],3))
 setuse(j,'Жильё','Дом жителей',3)
def setup(indices,kind,title,beds=0):
 for j in indices:setuse(j,kind,title,beds)
def terrace(*ids):return [136+i for i in ids]
setup([8,34,71,55,96,*terrace(12,21,51,63,79)],'Гильдия','Готовый дом гильдии')
setup([1],'Аренда','Съёмная контора')
setup([6,20,29,44,50,68,76,89,102,112,74,129,*terrace(5,25,48,68)],'Продажа','Личный дом игрока')
setup([134,135],'Жильё','Квартиры торговой улицы',4)
setup([9,22,32,38,47,83,84,104,111,118,123,126,*terrace(17,26,38,39,40,42,43,56,70,83)],'Жильё','Доходный дом',5)
setup([13,58,87,117,*terrace(19,52,81)],'Гостевой','Постоялый двор')
# Адреса — кандидаты. Владелец и работник не наследуют права друг друга.
D='08–16';E='14–22';A='06–14';N='22–06'
def job(id,role,shift=D,stay=False):
 people.append(dict(id=f'N{len(people)+1:03}',work=id,role=role,shift=shift,home=id if stay else '',bed='',path=''))
def shop(i,title,role,helper='',stay=True,kind='Лавка'):
 assert homes[key(i)]['kind']=='Жильё'
 setuse(i,kind,title,2 if stay else 0)
 job(key(i),role,D,stay)
 if helper:job(key(i),helper)
for j in [13,58,87,117,*terrace(19,52,81)]:
 for sh in (A,E,N):job(key(j),'Хозяин смены',sh)
 job(key(j),'Повар',A)
for j in [0,15,2,7,18,24,27,30,36,41,49,56,61,64,69,75,78,80,85,91,93,95,98,101,107,114,120,121,122,125,130]:
 title,role={0:('Колёсная мастерская','Колёсный мастер'),15:('Переплётная','Переплётчик'),2:('Ременная','Шорник'),7:('Плетение корзин','Корзинщик'),18:('Пошив одежды','Портной'),24:('Изготовление тары','Бондарь'),27:('Пекарня','Пекарь'),30:('Крупорушка','Мельник'),36:('Сушильня плодов','Заготовитель'),41:('Маслобойня','Маслобойщик'),49:('Кузница осей','Кузнец'),56:('Ремонт упряжи','Шорник'),61:('Тарная мастерская','Бондарь'),64:('Резьба','Резчик'),69:('Оконные рамы','Столяр'),75:('Мастерская замков','Слесарь'),78:('Гончарная','Гончар'),80:('Канатная','Канатчик'),85:('Тележная','Столяр'),91:('Свечная','Свечник'),93:('Лампы','Жестянщик'),95:('Дубильня','Дубильщик'),98:('Кожевенная','Кожевник'),101:('Обувная','Сапожник'),107:('Седельная','Седельник'),114:('Ремонт обуви','Сапожник'),120:('Мебельная','Столяр'),121:('Обивочная','Обойщик'),122:('Коптильня','Коптильщик'),125:('Ткацкая','Ткач'),130:('Валяльная','Валяльщик')}[j]
 shop(j,title,role,'Подмастерье',j not in (15,30,36,41,49,78,95,98,120,121,122,130),'Производство')
for i,name in {4:'Писчие товары',16:'Медная посуда',19:'Ткани',26:'Семена',39:'Продовольствие',59:'Инструменты',72:'Керамика',94:'Масла',105:'Галантерея',127:'Шерсть'}.items():shop(i,name,'Лавочник')
for i in [3,23,48,54,57,65,81,90,108,119,124,131]:
 shop(i,'Склад и отправка','Кладовщик','Носильщик',False,'Склад')
for j,title,roles in [(132,'Почта',['Писарь','Сортировщик']),(133,'Аукцион',['Ведущий','Оценщик'])]:
 setuse(j,'Служба',title)
 for sh in (A,E):
  for role in roles:
   job(key(j),role,sh)
   people[-1]['home']=key(134 if j==132 else 135)
for t,ids in enumerate([[0,2,9],[16,23,29],[32,35,41],[44,46,53,57],[59,61,67,71,74],[75,77,82,85]]):
 for j in ids:
  title,role={0:('Управа','Писарь'),2:('Картографическая','Картограф'),9:('Городской архив','Архивист'),16:('Лазарет','Лекарь'),23:('Аптека','Аптекарь'),29:('Школа','Наставник'),32:('Кухня караула','Повар'),35:('Ремонт инструмента','Слесарь'),41:('Пробирная','Пробирщик'),44:('Обменная контора','Меняла'),46:('Мастерская мер','Мастер мер'),53:('Постоялый стол','Повар'),57:('Книги','Книготорговец'),59:('Стекло','Лавочник'),61:('Печати','Гравёр'),67:('Шерсть','Лавочник'),71:('Хлеб','Пекарь'),74:('Швейная','Портной'),75:('Ткани','Лавочник'),77:('Посуда','Лавочник'),82:('Весовая','Весовщик'),85:('Склад форм','Кладовщик')}[j]
  shop(136+j,title,role,'Помощник',j in (2,23,46,57,59,61,67,71,74,75,77),'Служба' if t<3 or j in (44,53,82,85) else 'Производство' if j in (46,61,71,74) else 'Лавка')
assert sum(k.startswith('T') and h['kind'] in ('Служба','Лавка','Производство') for k,h in homes.items())==22
def site(code,label,x,y,z,roles,shifts):
 facilities[code]=dict(id=code,title=label,x=x,y=y,z=z,kind='Узел',zone='Ярус '+str(1 if code=='KEEP' else 3))
 for sh in shifts:
  for role in roles:job(code,role,sh)
site('KEEP','Верхний двор',0,0,0,['Страж','Дежурный двора'],(A,E,N))
site('GATE','Ворота',194,0,-26.5,['Караульный','Дозорный'],(A,E,N))
site('TOLL','Пошлинный пост',194,0,-26.5,['Сборщик','Проверяющий'],(A,E))
for i,x in enumerate((126,143,160,177)):
 site('F'+str(i+1),'Плавильня '+str(i+1),x,54,-26.5,['Плавильщик','Подручный'],(A,E,N))

# Зарезервированные места не пересекаются со спальными местами мирных жителей.
for j in [17,26,38,39,42,43]:homes[key(136+j)]['title']='Жильё смен крепости'
units={**homes,**facilities}
import heapq,functools,itertools
links=[]
adj=collections.defaultdict(list)
def node(p):
 x,y,_,_,_,z,*_=ways[p[0]][p[1]]
 return (x,y,z)
def connect(u,v):
 cost=math.dist(node(u),node(v))
 adj[u].append((cost,v));adj[v].append((cost,u))
for name,q in ways.items():
 for i in range(len(q)-1):connect((name,i),(name,i+1))
for a,b in itertools.combinations(ways,2):
 gap,i,j=min((math.hypot(u[0]-v[0],u[1]-v[1]),i,j)for i,u in enumerate(ways[a])for j,v in enumerate(ways[b]))
 dz=abs(ways[a][i][5]-ways[b][j][5])
 if gap<=3.1 and dz<=.30:
  connect((a,i),(b,j));links.append(dict(street=a,i=i,other=b,j=j,gap=round(gap,2),dz=round(dz,2)))
@functools.lru_cache(None)
def paths(start):
 queue=[(0,start)];dist={start:0};prev={}
 while queue:
  d,u=heapq.heappop(queue)
  if d>dist[u]:continue
  for c,v in adj[u]:
   if d+c<dist.get(v,math.inf):
    prev[v]=u;dist[v]=d+c;heapq.heappush(queue,(d+c,v))
 return dist,prev
def end(h):return h['zone'],h['axis']
def axispath(w,h):
 dist,prev=paths(end(w));p=[end(h)]
 while p[-1]!=end(w):p.append(prev[p[-1]])
 return p[::-1],round(dist[end(h)],1)

used=collections.Counter()
def occupy(p,k):
 h=homes[k];assert used[k]<h['beds'],k
 used[k]+=1;p['home']=k;p['bed']=k+'-'+str(used[k])
for p in people:
 if p['home']:occupy(p,p['home'])
for p in people:
 if p['bed']:continue
 w=units[p['work']]
 crew={key(136+i)for i in [38,39,40,42,43]}
 def score(k):
  h=homes[k]
  if k.startswith("B"):return paths(end(w))[0][end(h)]+6*used[k]
  return math.hypot(w['x']-h['x'],w['y']-h['y'])+3*abs(w['z']-h['z'])+45*(w['zone']!=h['zone'])+6*used[k]
 candidates=[k for k,h in homes.items() if h['kind']=='Жильё' and used[k]<h['beds'] and (k[0]=='T')==(p['work'][0]!='B')]
 candidates=[k for k in candidates if (k in crew)==p['work'].startswith('F')]
 occupy(p,min(candidates,key=score))
workers=len(people)
for k,h in homes.items():
 if h['beds'] and h['kind']!='Жильё' and used[k]:
  job(k,'Член семьи','Дом');occupy(people[-1],k)
 if h['kind']=='Жильё':
  # Оставить свободные комнаты. Для незанятых домов моделировать самостоятельный двор.
  if not used[k]:
   job(k,'Надомное хозяйство','Дом');occupy(people[-1],k)
  if used[k]==1:
   job(k,'Член семьи','Дом');occupy(people[-1],k)
 h['occupied']=used[k];h['free']=h['beds']-used[k]
for p in people:
 p["axis_m"]=""
 w=units[p['work']];h=homes[p['home']]
 if p['shift']=='Дом':route='Домохозяйство'
 elif h==w:route='Отдельная лестница в жильё'
 elif p['work'].startswith('F'):route='Шлюз цеха → галерея → служебный подъём → '+h['zone']
 elif p['work'] in facilities:route=w['title']+' → служебный ход → '+h['zone']
 elif p['work'][0]=='B':
  line,p['axis_m']=axispath(w,h)
  route=' → '.join(n+' '+str(g[0][1])+'…'+str(g[-1][1]) for n,it in itertools.groupby(line,lambda v:v[0]) for g in [list(it)])
 elif h['zone']==w['zone']:route=w['zone']+' '+str(w['axis'])+' → '+str(h['axis']) if h['axis']!='' else w['zone']+' → поперечная улица → жилой вход'
 else:route=w['zone']+' → '+h['zone']+' · проверить связку'
 p['path']=route
assert len({p['bed']for p in people})==len(people)
assert all(homes[p['home']]['kind'] not in ['Продажа','Гильдия','Аренда','Гостевой']for p in people)
assert sum(h['kind']=='Гильдия' for h in homes.values())==10
assert all(not h['occupied'] for h in homes.values() if not h['beds'])
for h in homes.values():h['staff']=sum(p['work']==h['id'] and p['shift']!='Дом' for p in people)
for f in facilities.values():f['staff']=sum(p['work']==f['id'] for p in people)
def write(name,items):
 with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
write('junctions',links)
write('addresses',list(homes.values()));write('residents',people);write('posts',list(facilities.values()))

# Движение по осям — ориентир для проверки, не маршрут NavMesh.
lines={}
for p in people:
 if p['axis_m']!='':
  line,_=axispath(units[p['work']],homes[p['home']])
  lines[p['id']]=[list(node(t)[:2]) for t in line]
assert sum(h['occupied'] for h in homes.values())==len(people)
assert all(h['free']>=0 for h in homes.values())
assert all(p['home']=={'B132':'B134','B133':'B135'}[p['work']] for p in people if p['work'] in ('B132','B133'))
data=dict(h=units,p=people,r=lines,w={k:[u[:2]for u in q] for k,q in ways.items()})
(out/'index.html').write_text((out/'template.html').read_text('utf8').replace('/*DATA*/null',json.dumps(data,ensure_ascii=False,separators=(',',':'))),encoding='utf8')
with (out/'balance.md').open('w',encoding='utf8') as f:
 print('# Расчётная ведомость Чернокорья\n\n[Атлас](index.html) · [Условия расчёта](README.md)\n\nМеста и смены проектные. Столбец смен учитывает работников за сутки. Четыре печных поста, караулы и пошлинная служба вынесены в отдельную строку.\n',file=f)
 print('| Район | Адреса | Смены | Мест | Жителей | Запас |\n|---|---:|---:|---:|---:|---:|',file=f)
 for n in list(ways)+['Ярус '+str(i)for i in range(1,7)]:
  q=[v for v in homes.values() if v['zone']==n]
  print('|',n,'|',len(q),'|',*(str(sum(v[k]for v in q))+' |'for k in ('staff','beds','occupied','free')),file=f)
 print('| Вне домов | — |',sum(v['staff']for v in facilities.values()),'| — | — | — |',file=f)
 print('| **Город** |',len(homes),'|',workers,'|',sum(h['beds'] for h in homes.values()),'|',len(people),'|',sum(h['free']for h in homes.values()),'|',file=f)
print('addresses, workers, residents, beds, crossings, routed',len(homes),workers,len(people),sum(h['beds']for h in homes.values()),len(links),len(lines))
