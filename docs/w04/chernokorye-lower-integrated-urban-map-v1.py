import json,pathlib,math,html,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');plan=json.load(open(R/'chernokorye-lower-integrated-urban-reserve-v1.json'));pilot=json.load(open(D/'manual_posad_pilot_result.json'));east=json.load(open(R/'chernokorye-lower-posad-stage2-porch-options.json'));east_saved=json.load(open(D/'manual_posad_stage2a_saved.json'));west=json.load(open(R/'chernokorye-west-massing-v3.json'));next_e=json.load(open(R/'chernokorye-lower-massing-next-reserves-v1.json'));next_saved=json.load(open(D/'next_east_two_v3_saved.json'));assert next_saved['total_actor_count']==315;rear=json.load(open(R/'chernokorye-rear-court-plan-v4.json'));infill=json.load(open(R/'chernokorye-rear-court-infill-v5.json'));net=json.load(open(R/'chernokorye-lower-street-network-v3.json'));S=5.1;X0=465;Y0=345;out=[]
def xy(p):return X0+S*p[0],Y0-S*p[1]
def coord(p):return ','.join(f'{v:.2f}'for v in xy(p))
def poly(p,f,s='#5b5147',w=1,dash=''):out.append(f'<polygon points="{" ".join(coord(v)for v in p)}" fill="{f}" stroke="{s}" stroke-width="{w}"'+(f' stroke-dasharray="{dash}"'if dash else '')+'/>')
def line(p,s,w,dash=''):out.append(f'<polyline points="{" ".join(coord(v)for v in p)}" fill="none" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"'+(f' stroke-dasharray="{dash}"'if dash else '')+'/>')
def text(p,t,size=10,color='#3a3530'):x,y=xy(p);out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial" font-size="{size}" text-anchor="middle" dominant-baseline="middle" fill="{color}">{html.escape(t)}</text>')
def rect(x,y,W,L,ang=0):t=math.radians(ang);c,s=math.cos(t),math.sin(t);return [(x+u*c-v*s,y+u*s+v*c)for u,v in((-W/2,-L/2),(W/2,-L/2),(W/2,L/2),(-W/2,L/2))]
out.append('<svg xmlns="http://www.w3.org/2000/svg" width="1450" height="900" viewBox="0 0 1450 900"><rect width="1450" height="900" fill="#f7f4ed"/><text x="30" y="32" font-family="Arial" font-size="25" font-weight="bold" fill="#302b26">Чернокорье · нижний посад — структура и резервы</text><text x="30" y="54" font-family="Arial" font-size="13" fill="#56534d">21 сохранённый дом и двор; 18 новых резервов. Генплан, не карта подтверждённого строительства.</text>')
poly(rect(2.5,-5,165,110),'#eeeee1','#adaca3',1,'4 4');poly(rect(7.5,-73,95,26),'#e9e9ef','#a5a2ad',1,'5 4')
for x in range(-80,85,10):line([(x,-60),(x,50)],'#d6d4c8',.6);text((x,-62),str(x),8)
for y in range(-60,51,10):line([(-80,y),(85,y)],'#d6d4c8',.6);text((-83,y),str(y),8)
line([q['p']for q in net['roads']['Hauliers']['rows']],'#af9272',8,'9 8')
for q in plan['roads']:line(q['control'],'#6c70a9'if q['kind']=='street'else'#688b61',7 if q['kind']=='street'else 3,'7 5');text(q['control'][len(q['control'])//2],q['id'].replace('_',' '),9,'#514c77')
for p in [[(-33,12.4),(33,12.4)],[q[:2]for q in east_saved['proof']['road']['points']],[(-43,12.4),(-33,12.4)],[(-43,12.4),(-43,-7.6)],[q['p']for q in net['roads']['Market']['rows']]]:line(p,'#c8bcaa',7.56*S);line(p,'#777675',4.8*S)
for h in pilot['homes']:
 if h['id']=='H07':p=[(-11.74,-6.58),(7.04,-6.58),(7.04,7.1),(-11.74,7.1)];x,y=-2.35,.2
 else:x,y,_=h['root'];p=rect(x,y,h['maxx']-h['minx'],10.5 if h['family']=='A' else 11.2)
 poly(p,'#b58360');text((x,y),h['id'],9)
for q in east:
 x,y,_=q['root_local_xyz'];poly(rect(x,y,*q['whole_dimensions_m'],q['yaw_world_deg']-74.61460876464841),'#b58360');text((x,y),q['id'].replace('K02E_',''),9)
for q in west['lots']+[v for v in next_e['lots']if v['id']in next_saved['proof']['ids']]:poly(q['shell_polygon'],'#b58360');text(q['root_local_xyz'][:2],q['catalog'],9)
for q in rear['segments']+infill['cells']:poly([q['A'][0],q['B'][0],q['B'][1],q['A'][1]],'#9ac4d5','#4a8ba6',.3)
poly(rect(-34,-39.3,10,6,135),'#a6c58e','#4d7b49',1.5,'3 2');text((-34,-39.3),'B055',10)
for q in plan['lots']:
 color='#d5bc8e'if q['condition']=='MEASURED_CONDITIONAL_PLATFORM_FIT'else('#c8b7d4'if q['condition']=='FRESH_SURVEY_REQUIRED'else'#dac3a5');poly(q['polygon'],color,'#816c59',1,'4 2');text(q['center_xy'],q['id']+' '+q['catalog'],8)
text((46,-76),'Сады дальше вправо; нижний вход',11,'#527447');text((46,-79),'потом террасы и лестницы вверх',10,'#527447')
out.append('<g font-family="Arial" font-size="14" fill="#302b26"><text x="930" y="105" font-size="20" font-weight="bold">Очередь развития</text>')
for i,(color,label) in enumerate([('#b58360','21 сохранённый дом / без перестановки'),('#777675','Фактические улочки и West T'),('#9ac4d5','Сохранённый задний двор / проход'),('#a6c58e','B055 — будущий сквер (резерв)'),('#af9272','Hauliers — условный инженерный маршрут'),('#6c70a9','Две жилые улицы и нижний перекрёсток (резерв)'),('#d5bc8e','Измеренный стандартный условный участок'),('#dac3a5','Террасирование / подвал / перестановка'),('#c8b7d4','Свежая геодезия обязательна')]):
 y=137+i*34;out.append(f'<rect x="930" y="{y-12}" width="22" height="16" fill="{color}" stroke="#79746b"/><text x="965" y="{y}">{html.escape(label)}</text>')
for i,t in enumerate(['A. Hauliers и первые узлы, B055 feeder','B. Две настоящие улицы, нижняя связка','C. Сады: нижний вход, террасы вверх','Не строить участки на крутом рельефе без опор.','Схема использует C1 local, +X вправо; география','сада и тренировочной площадки требует съёмки.','До съёмки не картографируется карьер/река.']):out.append(f'<text x="930" y="{480+i*24}" font-size="13">{html.escape(t)}</text>')
out.append('</g></svg>');p=R/'chernokorye-lower-integrated-urban-map-v1.svg';assert not p.exists();p.write_text('\n'.join(out),encoding='utf8');print(hashlib.sha256(p.read_bytes()).hexdigest().upper())

