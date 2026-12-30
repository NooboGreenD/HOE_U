import json,math,pathlib,html,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');pilot=json.load(open(D/'manual_posad_pilot_result.json'));east=json.load(open(R/'chernokorye-lower-posad-stage2-porch-options.json'));east_saved=json.load(open(D/'manual_posad_stage2a_saved.json'));assert east_saved['status']=='STAGE2A_SAVED_PASS' and len(pilot['homes'])+len(east)==14
rear=json.load(open(R/'chernokorye-rear-court-plan-v3.json'));street=json.load(open(R/'chernokorye-lower-street-network-v3.json'));sq=json.load(open(R/'chernokorye-public-square-b055-platform.json'));S=4.8;X0=416.;Y0=325.;out=[]
def xy(p):return X0+S*p[0],Y0-S*p[1]
def coord(p):return ','.join(f'{v:.2f}'for v in xy(p))
def line(pts,stroke,width=1,dash=''):
 out.append(f'<polyline points="{" ".join(coord(p)for p in pts)}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"'+(f' stroke-dasharray="{dash}"'if dash else '')+'/>')
def poly(pts,fill,stroke='#433c35',width=1,dash='',opacity=1.):out.append(f'<polygon points="{" ".join(coord(p)for p in pts)}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" opacity="{opacity}"'+(f' stroke-dasharray="{dash}"'if dash else '')+'/>')
def rect(x,y,w,h,ang=0.):
 t=math.radians(ang);c,s=math.cos(t),math.sin(t);return [(x+a*c-b*s,y+a*s+b*c)for a,b in((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
def text(p,label,size=10,color='#292a2a',anchor='middle',bold=False):x,y=xy(p);out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{"bold"if bold else "normal"}" dominant-baseline="middle">{html.escape(label)}</text>')
# Actual surveyed field only; beyond it no invented topography. Grid drawn 10m.
out.append('<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="740" viewBox="0 0 1320 740"><rect width="1320" height="740" fill="#f7f4ed"/><text x="30" y="32" font-family="Arial" font-size="22" font-weight="bold" fill="#302b26">Чернокорье — нижний посад: сохранённое и резервы, C1 pilot</text><text x="30" y="52" font-family="Arial" font-size="12" fill="#56534d">Координаты в метрах; схема не художественный генплан, не карта сторон света и не утверждение размещения.</text>')
poly(rect(2.5,-5,165,110),'#efefe5','#b4b1a3',1,'4 4')
for x in range(-80,85,10):line([(x,-60),(x,50)],'#d9d7cc',.7);text((x,-62),str(x),9)
for y in range(-60,51,10):line([(-80,y),(85,y)],'#d9d7cc',.7);text((-83,y),str(y),9)
# Proposed roads, not built: entire old contour dashed, only first stub proposed active.
line([q['p']for q in street['roads']['Hauliers']['rows']], '#aa8c70',7,'9 8');line([street['east_merge']['existing_cut'],street['east_merge']['center'],street['east_merge']['haul_cut']],'#aa8c70',7,'9 8')
for pts in [[(-17,-29),(-18,-40),(-18,-53)],[(7,-30),(5,-42),(4,-53)],[(-18,-53),(-6,-51),(4,-53)],[(-29,-40),(-24,-40),(-18,-40)]]:line(pts,'#8e78af',5,'6 4')
text((-10,-55),'жилые улицы — резерв',11,'#64517e');text((-10,-57.7),'10.5–13.3% продольный уклон, до новой съёмки',9,'#64517e')
# Garden access is a semantic lower-end arrival + terraces uphill; no unmeasured access line in the C1 map.
text((78,-44),'сады: ниже вход, затем выше',10,'#527447');text((78,-47),'точный проход по съёмке',10,'#527447')
# Current accepted pilot and East road/sidewalks, exact centerline from saved proof.
line([(-33,12.4),(33,12.4)],'#c4bbac',7.2*S);line([(-33,12.4),(33,12.4)],'#777675',4.8*S)
line([p[:2]for p in east_saved['proof']['road']['points']],'#c4bbac',7.2*S);line([p[:2]for p in east_saved['proof']['road']['points']],'#777675',4.8*S)
# Actual house footprints. H07 original exact x bounds from saved report, y front/depth based measured shell.
for h in pilot['homes']:
 if h['id']=='H07':p=[(-11.74,-6.58),(7.04,-6.58),(7.04,7.1),(-11.74,7.1)];poly(p,'#9b6b46','#4d3e2d',1.2);text((-2.35,.2),'H07',11,'white',bold=True);continue
 x,y,z=h['root'];L=10.5 if h['family']=='A'else 11.2;W=h['maxx']-h['minx'];poly(rect(x,y,W,L),'#b58360'if h['family']=='A'else '#ba9971','#664c36',1);text((x,y),h['id'],10,'#38291f',bold=True)
for q in east:
 x,y,z=q['root_local_xyz'];W,L=q['whole_dimensions_m'];poly(rect(x,y,W,L,q['yaw_world_deg']-74.61460876464841),'#b58360' if q['id'].endswith('_A')else '#ba9971','#664c36');text((x,y),q['id'].replace('K02E_',''),9,'#38291f',bold=True)
poly(rect(10,24.5,3.6,8.2),'#e7d6b7','#6c6152',1);text((10,26.8),'арка',9)
# Rear main-only V3 pending actual saved proof; show exact polygons, optional spurs deferred.
for q in rear['segments']:
 if 'row_fractions'in q:
  for i in (0,1):poly([q['A_poly'][i],q['B_poly'][i],q['B_poly'][i+1],q['A_poly'][i+1]],'#9ac4d5','#4a8ba6',.4,opacity=.85)
 else:poly([q['A'][0],q['B'][0],q['B'][1],q['A'][1]],'#9ac4d5','#4a8ba6',.4,opacity=.85)
text((19,36.8),'двор: V3 / проверка',10,'#3f7f99')
for q in rear['variants']:
 x,y,z=q['root_local_xyz'];poly(rect(x,y,q['shell_width_m'],q['shell_depth_m']),'#f1e7d8','#a36548',1.6,'4 3');text((x,y),q['id']+' резерв',10,'#8c533a')
for x,y,n in [(-21.26,44.16,'B134'),(-5.61,44.84,'B135')]:poly(rect(x,y,12,16),'none','#a36548',1.1,'4 3');text((x,y),n+' сохран.',9,'#8c533a')
# Proposed West T and native arms: yellow/orange, not saved.
line([(-53,12.4),(-33,12.4)],'#d7aa69',7.2*S);line([(-53,12.4),(-33,12.4)],'#b98447',4.8*S);line([(-43,12.4),(-43,-7.6)],'#d7aa69',7.2*S);line([(-43,12.4),(-43,-7.6)],'#b98447',4.8*S)
line([q['p']for q in street['roads']['Market']['rows']],'#d7aa69',7.2*S);line([q['p']for q in street['roads']['Market']['rows']],'#b98447',4.8*S);text((-43,17.1),'West T',10,'#795025');text((-60,16.7),'Market',10,'#795025');text((-43,-10),'stub 10 м',10,'#795025')
text((-73.52,.86),'B03 рынок*',10,'#795025');text((-73.5,-1.7),'живые границы проверить',8,'#795025')
# Civic square geometry and measured links; future institution reserve not placed.
poly(rect(-34,-39.3,10,6,135),'#a6c58e','#4d7b49',1.5,'3 2');forbidden=False
for prop in sq['props']:
 x,y=prop['pilot_xy'];X,Y=xy((x,y));out.append(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="2.8" fill="{"#35643c"if prop["kind"]=="tree"else "#7d6040"}"/>')
for l in sq['links']:line(l['points_pilot_m'],'#58845a',3,'3 3')
poly(rect(-33.2,-50.8,20,15),'none','#6c9459',1.2,'5 3');text((-34,-39.3),'B055',10,'#234e2b',bold=True);text((-33.2,-51),'гильдия резерв',10,'#517344')
line([(-65,-50),(-65,-58)],'#847568',2,'4 4');text((-65,-53),'южный выход',9,'#745b48');text((-65,-57.5),'к выгрузке → реке → карьеру*',9,'#745b48')
# Legend outside surveyed field.
out.append('<g font-family="Arial,sans-serif" font-size="13" fill="#302b26"><text x="870" y="90" font-size="16" font-weight="bold">Легенда / статус</text>')
for i,(color,label) in enumerate([('#b58360','14 домов: сохранены (пилот + East)'),('#777675','Существующая улица / East'),('#b98447','West T + Market + 10 м stub: проект'),('#aa8c70','Hauliers 131 м: резерв, уклоны до 16.5%'),('#9ac4d5','Двор V3: источник готов / живая проверка'),('#a6c58e','B055: сквер, не размещён'),('#f1e7d8','C4/D5: не размещённые резервы'),('#8e78af','2 жилых улицы/перемычка: резерв')]):
 y=118+i*31;out.append(f'<rect x="870" y="{y-10}" width="22" height="14" fill="{color}" stroke="#79746b"/><text x="904" y="{y+1}">{html.escape(label)}</text>')
out.append('<text x="870" y="391" font-size="12" fill="#655b4e">* Рынок, сады, река, карьер — не новые</text><text x="870" y="408" font-size="12" fill="#655b4e">координаты строительства; нужны актуальные</text><text x="870" y="425" font-size="12" fill="#655b4e">съёмка и отдельный железнодорожный план.</text><text x="870" y="453" font-size="12" fill="#655b4e">7 219 реально снятых точек, x−80…85,</text><text x="870" y="471" font-size="12" fill="#655b4e">y−60…50. За границей — не измерено.</text><text x="870" y="506" font-size="13" font-weight="bold" fill="#527447">Сады: семантика прохода (не координаты)</text><path d="M882 605 H940 V583 H1000 V561 H1060 V539 H1124" fill="none" stroke="#789764" stroke-width="5"/><circle cx="882" cy="605" r="6" fill="#38643d"/><text x="870" y="622" font-size="11" fill="#527447">нижний вход из города</text><text x="925" y="575" font-size="11" fill="#527447">террасы</text><text x="1000" y="553" font-size="11" fill="#527447">лестницы</text><text x="1128" y="540" font-size="11" fill="#527447">сады ↑</text><text x="870" y="646" font-size="11" fill="#655b4e">V3 aerial — принятая визуальная цель; реальные высоты</text><text x="870" y="662" font-size="11" fill="#655b4e">подъёма и вход уточнить по новой съёмке.</text></g>')
line([(-78,53),(-68,53)],'#302b26',2);text((-73,54.8),'10 м',9);out.append('</svg>')
p=R/'chernokorye-lower-posad-live-reserve-v4.svg';p.write_text('\n'.join(out),encoding='utf8');print(hashlib.sha256(p.read_bytes()).hexdigest().upper(),p)
