"""Plot measured routes in the coordinate system of Province_West."""
from plan_w06_network import *
from plan_w06_way import world
from PIL import Image,ImageDraw,ImageFont
S=2
W,H=2010,1320
ox,oy=80,115
def font(h,b=False,serif=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('georgia' if serif else 'segoeui')+('b' if b else '')+'.ttf',int(h*S))
def scaled(p):return tuple(int(round(v*S)) for v in p)
def uv(p):return ox+(p[0]-A)*.00177,oy+(p[1]-B)*.00177
navy='#111f25';iv='#F4E8CE';gold='#F0C47B';pale='#B7CBCD';aqu='#74d1d1';red='#ff8863'
im=Image.new('RGB',(W*S,H*S),navy)
# Hypsometry and directional hillshade from the live W06 elevation survey.
dy,dx=np.gradient(z,800)
shade=np.clip(.61+1.52*dx+2.06*dy,.0,1.3)
land=zone[ry[:,None],rx[None,:]]==2
stone=np.clip((z+4000)/16300,0,1.)
heights=np.stack([52+stone*104,72+62*stone,58+53*stone],axis=2)
field=heights*(.77+.34*shade[:,:,None])
field+=np.random.default_rng(1408).normal(size=stone.shape)[:,:,None]*1.7
field[(z<-4400)|~land]=[21,40,47]
field[~land&(z>-4300)]=[31,47,51]
a=Image.fromarray(np.uint8(field)).resize(scaled((len(xx)*1.416,len(yy)*1.416)),Image.Resampling.BICUBIC)
im.paste(a,scaled((ox,oy)))
draw=ImageDraw.Draw(im)
def text(x,y,t,col=iv,h=19,b=False,f=False,m='lm',outline=2):
    draw.text(scaled((x,y)),t,font=font(h,b,f),fill=col,anchor=m,stroke_width=S*outline,stroke_fill=navy)
def line(pts,col,width):
    draw.line([scaled(p)for p in pts],fill=col,width=round(width*S),joint='curve')
def path(ps,col,w,border=True):
    points=[uv(p)for p in ps]
    if border:line(points,'#28312f',w+3.1)
    line(points,col,w)
def dot(p,col,r=5):
    x,y=p
    draw.ellipse(scaled((x-r,y-r,x+r,y+r)),fill=col,outline=navy,width=2*S)
def label(p,t,x,y,c=iv,h=19):
    a,b=uv(p)
    line([(a,b),(a+x*.76,b+y),(a+x,b+y)],c,1.3)
    dot((a,b),c,6 if h>16 else 5)
    text(a+x+(5 if x>0 else -5),b+y,t,c,h,h>16,False,'lm'if x>0 else 'rm')
for j in range(37,41):
    path(routes['rivers'][j],'#3e94a6',5.5,False)
for j in ('sea','fork'):path(read('wild_delta')[j],'#3e94a6',6,False)
from plan_w06_roves import lanes
network=lanes()
for k,row in network.items():
    if 'style' in row:continue
    path(row['path'],gold,3.8 if row['width']>2.42 else 2.8)
for k,row in network.items():
    if 'style' not in row:continue
    p=row['path'];path(p,iv if row['style']=='dirt' else gold,2.4 if row['style']=='dirt'else 3.2)
    if 'span'in row:
        l,r=row['span']
        path(p[l:r+1],aqu,5.6)
        for q in (p[l],p[r]):dot(uv(q),aqu,3)
for k,v in [('synod','pilgrim'),('heath','croft')]:
    path([xy(k,x,y)for x,y,z0 in read('moor_paths')[v]['path']],iv,2.3)
path([xy('weigh',x,y)for x,y,z0 in read('moor_span')['cause0']],gold,3.6)
path([(-1356000+100*x,617600+100*y)for x,y,*_ in read('bends_walk')['trail']],iv,2.6)
ax=read('way_axis')
path([world(x,y)for x,y,z in ax],gold,4.4)
path(read('clear_entry')['road'],gold,4.1)
path([world(x,y)for x,y,z in ax if -52<=y<=54],red,7.3)
for k,t,x,y in [('Q10','Соль',-25,19),('Q11','Соль',-13,45),('Q12','Мёд',-55,44),('Q13','Мёд',-18,-40),('Q14','Мёд',18,18),('Q15','Дуб',-35,3),('Q16','Дуб',40,-27),('Q17','Споры',-26,65),('Q18','Споры',-25,24),('Q19','Рыба',-28,32),('Z09','Латунь',44,-33),('Z12','Латунь',59,-26),('Z11','Святилище',-13,-67)]:
    label(center(k),t+'  '+k,x,y,'#e7d2ab',17)
for k,t,x,y in [('weigh','Баронская застава',60,-12),('heath','Пасека',-45,-25),('ford','Посад у брода',11,-93),('synod','Осколок',54,-23),('marsh','Грибные низины',32,-2),('eastbank','Деревня на сваях',40,8),('cove','Бухта контрабандистов',-47,-9),('bluff','Утёс',12,45)]:
    label(sites[k],t,x,y)
label([-1356000,617600],'Руины на мысе',35,-48)
label([-496877,965420],'Полукружье',39,9,gold,23)
label(world(-13,0),'Тоннель',44,-28,red)
label([-506300,939000],'Станция',-55,9)
label([-990730,950448],'Причал',-37,34,aqu)
draw.rectangle(scaled((0,0,W,112)),fill=navy)
draw.rectangle(scaled((0,1218,W,H)),fill=navy)
text(77,59,'W06',gold,32,True)
text(202,56,'Лиловая Прибрежь',iv,45,True,True)
text(1940,61,'Дороги и промыслы   /   Западный континент',pale,24,False,False,'rm')
for x,t,c in [(83,'Тракт и мощение',gold),(427,'Тропа',iv),(649,'Мост и настил',aqu),(952,'Тоннель',red),(1198,'Добыча и святилище','#e7d2ab')]:
    if x==1198:dot((x+15,1268),c,6)
    else:line([(x,1268),(x+40,1268)],c,5)
    text(x+56,1267,t,pale,21)
line([(1757,1269),(1934,1269)],iv,3)
for x in [1757,1934]:line([(x,1260),(x,1277)],iv,2)
text(1739,1267,'1 км',iv,20,m='rm')
def output(name,preview):
    frame=im.resize((W,H),Image.Resampling.LANCZOS)
    frame.save(src/(name+'.png'));frame.resize((1005,660)).save(src/(preview+'.png'))
output('W06Routes','downs_chart')
if '--woods' in sys.argv:
    # Plot final PCG roots, with the same post-jitter border test as in Unreal.
    # This map shows additions only. The existing native forest is left out.
    canopy=read('rove_valid_Bower');edges=read('rove_valid_Braids')
    shrubs=read('rove_valid_Sward')
    coverage=np.zeros(land.shape,dtype=float)
    for group in ('Brush','Heather','Bog'):
        pos=np.asarray(shrubs[group])
        ia,ja=index(*pos[:,:2].T)
        np.add.at(coverage,(ja,ia),1)
    from PIL import ImageFilter
    field2=field*.67
    colour=np.array([113.,136.,80.])
    haze=Image.fromarray(np.uint8(np.clip(coverage,0,1)*255)).filter(ImageFilter.GaussianBlur(radius=2.61))
    alpha=np.clip(np.asarray(haze).astype(np.float32)/32.,0,1)*land
    base=field2*(1-alpha[:,:,None]*.63)+colour[None,None,:]*alpha[:,:,None]*.63
    draw.rectangle((0,0,W*S,H*S),fill=navy)
    im.paste(Image.fromarray(np.uint8(base)).resize(a.size,Image.Resampling.BICUBIC),scaled((ox,oy)))
    for j in range(37,41):path(routes['rivers'][j],'#4892a7',4,False)
    for j in ('sea','fork'):path(read('wild_delta')[j],'#4892a7',5,False)
    for k,row in network.items():path(row['path'],'#8b856a',1.45,False)
    path([world(x,y)for x,y,z in ax],gold,2.4,False)
    cols=['#9da049','#e3b962','#65b583','#62b9bf','#eb8b6a']
    for group,idx in [('Nursery',0),('Oak',1),('Scot',2),('Pine',2),('Alder',3),('Osier',3),('Fungi',4)]:
        for x,y,z0,az,size,*_ in (canopy.get(group)or edges[group]):
            if not inside(x,y):continue
            u0,v0=uv((x,y));r0=(2.65 if idx==4 else 1.77)*size+.42
            draw.ellipse(scaled((u0-r0,v0-r0,u0+r0,v0+r0)),fill=cols[idx])
    for k,t,x,y in [('weigh','Застава',60,-12),('ford','Посад у брода',11,-93),('synod','Осколок',54,-23),('marsh','Грибные низины',32,-2),('eastbank','Деревня на сваях',40,8),('cove','Бухта контрабандистов',-47,-9)]:
        label(sites[k],t,x,y)
    label([-1356000,617600],'Руины на мысе',35,-48)
    label([-1318289,633119],'Переправа',61,40)
    label([-496877,965420],'Полукружье',39,9,gold,23)
    draw.rectangle(scaled((0,0,W,112)),fill=navy)
    draw.rectangle(scaled((0,1218,W,H)),fill=navy)
    text(77,59,'W06',gold,32,True)
    text(202,56,'Новые рощи и подлесок',iv,45,True,True)
    text(1940,61,'Контуры дорог и рек   /   Посадки PCG',pale,24,False,False,'rm')
    for idx,(left,title)in enumerate([(90,'Молодняк'),(377,'Дубравы'),(642,'Сосны и смешанный лес'),(1112,'Ольшаники'),(1397,'Крупные грибы')]):
        dot((left,1268),cols[idx],9)
        text(left+25,1268,title,pale,22)
    line([(1757,1269),(1934,1269)],iv,3)
    for x in [1757,1934]:line([(x,1260),(x,1277)],iv,2)
    text(1739,1267,'1 км',iv,20,m='rm')
    output('W06Woods','downs_resulting_woods')


