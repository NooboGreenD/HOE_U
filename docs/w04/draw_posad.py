"""Rebuild the C1 lower suburb sheet from existing local exports. Python 3, no UE."""
from pathlib import Path
import math
import json
import hashlib
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'HOE' / 'Saved' / 'Zasevye'


def sheet():
    digests = {}
    def get(name):
        data = (DATA / (name + '.json')).read_bytes()
        digests[name] = hashlib.sha256(data).hexdigest()
        return json.loads(data.decode('utf-8-sig'))

    roads, houses, walks = map(get, ('suburbways', 'blocks', 'aprons'))
    origin, angle = get('survey')['C1_StoneGate_01'][:2]
    axis = get('axis')
    saved = get('inventory')['actors']
    ids = {f'W04_Burgess_{j:03d}' for j in range(len(houses))}
    if len(houses) != len(walks) or ids != {k for k in saved if k.startswith('W04_Burgess_')}:
        raise ValueError('Inventory and building export disagree')
    scale, x0, y0 = 3, 300, -182
    def xy(x, y):
        return 55 + scale*(x-x0), 145 + scale*(y-y0)
    el = ET.SubElement
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width='1390', height='1330', viewBox='0 0 1390 1330')
    el(svg, 'title').text = 'Чернокорье · Нижний посад'
    el(svg,'metadata').text = json.dumps(dict(origin_cm=origin,yaw_deg=angle,source_sha256=digests,
        local_min_m=[x0,y0],offset=[55,145],units_per_m=scale))
    ink, brass = '#322f24', '#926431'
    def text(x,y,label,size=18,color=ink,face='Georgia,serif'):
        el(svg,'text',x=str(x),y=str(y),fill=color,**{'font-family':face,'font-size':str(size)}).text = label
    def rect(g,x,y,w,h,fill,stroke='none',sw=1):
        return el(g,'rect',x=str(x),y=str(y),width=str(w),height=str(h),fill=fill,stroke=stroke,**{'stroke-width':str(sw)})
    rect(svg,0,0,1390,1330,'#eaddbd')
    for inset in (18,23):
        rect(svg,inset,inset,1390-inset*2,1330-inset*2,'none',brass)
    text(55,70,'Ч Е Р Н О К О Р Ь Е',35)
    text(55,109,'Засевье    /    Нижний посад    /    Землемерный лист  I',23,brass)
    text(1050,77,'W04   ·   C1',24)
    text(1050,108,'Местный план',18,brass)
    clip = el(el(svg,'defs'),'clipPath',id='crop')
    rect(clip,55,145,930,1092,'white')
    g = el(svg,'g',**{'clip-path':'url(#crop)'})
    rect(g,55,145,930,1092,'#efe5c9')
    for x in range(300,611,50):
        rect(g,xy(x,0)[0],145,0.7,1092,'#d7cba8')
    for y in range(-150,181,50):
        rect(g,55,xy(0,y)[1],930,0.7,'#d7cba8')
    def coords(pts):
        return ' '.join('%.4f,%.4f'%xy(*p[:2]) for p in pts)
    for name,p in roads.items():
        edges = [[x-side*w*math.sin(t),y+side*w*math.cos(t)] for side in (1,-1)
                 for x,y,t,w,*_ in (p if side==1 else p[::-1])]
        road = el(g,'polygon',points=coords(edges),fill='#c19a6c' if name in ('ore','porters','supply','oakstreet') else '#d9c39b',stroke='#9b805f',id='way-'+name)
        el(road,'title').text = name
    # Match the lower road and the blend into the existing province route.
    main = [(300,0,0,5.5),(420,0,0,5.5)] + [
        (x,y*min(1,(x-420)/66),0,5) for x,y,*_ in axis if 420<=x<=610]
    edges = [[x,y+side*w] for side in (1,-1) for x,y,t,w in (main if side==1 else main[::-1])]
    el(g,'polygon',points=coords(edges),fill='#b78754',stroke=ink,id='main')
    for j,(row,walk) in enumerate(zip(houses,walks)):
        typ,(x,y,z),yaw,s,*_ = row
        px,py = xy(x,y)
        el(g,'polyline',points=coords(walk),stroke='#84664a',fill='none',**{'stroke-width':'3'})
        tag = f'W04_Burgess_{j:03d}'
        house = el(g,'g',id=tag,transform=f'translate({px} {py}) rotate({yaw}) scale({scale*s})')
        el(house,'title').text = f'{tag} · {z:.1f} м'
        rect(house,-4.785,-4.8515,9.57,9.703,'#9b5039' if typ>=8 else '#736346',ink,.35)
        rect(house,-4.25,-.15,8.5,.3,'#e9cfa2')
        rect(house,-1,4.35,2,1.05,'#fff5cd',ink,.16)
    rect(svg,55,145,930,1092,'none',ink,2)
    for n,key in enumerate(('ore','oakstreet','southfield','square','porters','main')):
        if key=='main':
            roads[key]=main
        p=roads[key]
        x,y=xy(*p[int(.82*len(p)) if key=='ore' else len(p)//2][:2])
        el(svg,'circle',cx=str(x),cy=str(y),r='13',fill='#244c48',stroke='#fcf1d8')
        text(x-5,y+6,str(n+1),17,'white')
    text(1012,190,'Уличные ориентиры',23)
    for j,t in enumerate(('1   Рудный тракт','2   Дубовая улица','3   Южные поля','4   Торговый изгиб','5   Улица носильщиков','6   Пошлинный тракт')):
        text(1012,243+j*40,t,19)
    text(1012,486,'Условные знаки',22)
    for j,(name,c) in enumerate([('Дом на террасе','#9b5039'),('Дом посада','#736346'),('Мощёный проезд','#c19a6c'),('Улица','#d9c39b'),('Подход','#84664a'),('Сторона крыльца','#fff5cd')]):
        rect(svg,1012,521+j*39,24,16,c,ink)
        text(1046,535+j*39,name)
    text(1012,824,'Масштаб',22)
    for j in range(5):
        rect(svg,1012+j*30,851,30,8,ink if j%2==0 else '#fcf1d8',ink)
    text(1012,884,'0                         50 м',17)
    text(1012,959,f'{len(houses)} домов · {len(walks)} подходов',19)
    for j,t in enumerate(('Ось листа — по тракту.', 'Сетка через 50 метров.', 'За рамкой план продолжается.', 'Названия улиц рабочие.', 'Службы и входы требуют', 'сверки с текущей сценой.')):
        text(1012,1004+j*31,t,17,brass)
    text(55,1285,'Лист по выгрузке генератора   ·   Условный срез застройки, без указателя игрока и закрытых помещений',18)
    return ET.ElementTree(svg)


if __name__ == '__main__':
    sheet().write(HERE/'chernokorye-posad.svg',encoding='utf-8',xml_declaration=True)
