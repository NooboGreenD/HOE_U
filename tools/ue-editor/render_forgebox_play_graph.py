'''Render a schematic of exact sampled PLAY test topology; not an artist mockup.'''
import json,html
from pathlib import Path
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved');data=json.loads((root/'Logs/Forgebox_26_PlayGraph_20261229.json').read_text(encoding='utf-8'))
points=[p for s in data['segments'] for p in s['points']];minx=min(p[0] for p in points);maxx=max(p[0] for p in points);miny=min(p[1] for p in points);maxy=max(p[1] for p in points)
W,H=1600,900;s=min(1380/(maxx-minx),530/(maxy-miny));cx=(minx+maxx)/2;cy=(miny+maxy)/2
def xy(p):return (800+(p[0]-cx)*s,442-(p[1]-cy)*s)
def fmt(p):return f'{p[0]:.1f},{p[1]:.1f}'
def path(pts):return ' '.join(fmt(xy(p)) for p in pts)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<rect width="1600" height="900" fill="#121e23"/>','<rect x="42" y="138" width="1516" height="600" rx="16" fill="#1d2b2e" stroke="#435b59"/>','<g font-family="Arial,sans-serif">','<text x="70" y="65" fill="#f1d5a5" font-size="36" font-weight="bold">HOE · Узкоколейный испытательный полигон</text>','<text x="70" y="108" fill="#afc5c2" font-size="22">21 сегмент · 3 стрелки · поворотный круг · две петли · тупик с 6 вагонами</text>']
# Actual graph points, color groups; common rails and template components stay neutral.
for sgm in data['segments']:
    sid=sgm['id'];c='#e9a95c' if 'LoopMain' in sid else '#6ed0c3' if 'LoopBranch' in sid else '#7ca9ec' if 'SouthConnector' in sid else '#c596e0' if 'StationSiding' in sid else '#d3d9d3'
    svg.append(f'<polyline points="{path(sgm["points"])}" stroke="#102024" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" fill="none"/>');svg.append(f'<polyline points="{path(sgm["points"])}" stroke="{c}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
svg.append(f'<polyline points="{path(data["road"])}" stroke="#9f9590" stroke-width="5" stroke-dasharray="12,7" fill="none"/>')
labels={'Forgebox_Integrated_Turnout':('Стрелка №1',10,-23),'Forgebox_Play_WestTurnout':('Стрелка №2',-15,-22),'Forgebox_Play_SidingTurnout':('Стрелка тупика',10,35),'Forgebox_Integrated_Table':('Поворотный круг',18,-25),'Forgebox_Integrated_Lead':('Старт R479',10,32)}
for ob in data['objects']:
    x,y=xy(ob['position']);label=ob['label']
    if label.startswith('Forgebox_Play_Parked_'):
        svg.append(f'<rect x="{x-5:.1f}" y="{y-4:.1f}" width="10" height="8" rx="2" fill="#d5b3ec" stroke="#1c1128"/>');continue
    if label=='Forgebox_Integrated_Table':svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="18" fill="#1a292b" stroke="#e9bb75" stroke-width="4"/>')
    elif label=='Forgebox_Integrated_Lead':svg.append(f'<rect x="{x-8:.1f}" y="{y-6:.1f}" width="16" height="12" rx="2" fill="#e9bb75" stroke="#181c1d"/>')
    else:svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#f2d4a0" stroke="#192326" stroke-width="2"/>')
    text,dx,dy=labels[label];svg.append(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" font-size="18" fill="#f2e7d0" paint-order="stroke" stroke="#1d2b2e" stroke-width="5">{html.escape(text)}</text>')
for name,world,color in [('Северная петля',(-56,51,0),'#6ed0c3'),('Южная петля',(15,-60,0),'#e9a95c'),('Соединитель южного порта',(10,-37,0),'#7ca9ec'),('Тупик: шесть независимых вагонов',(-135,-42,0),'#c596e0'),('Мощёная дорога',(0,31,0),'#b2a49b')]:
    x,y=xy(world);svg.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="19" font-weight="bold" fill="{color}" paint-order="stroke" stroke="#1d2b2e" stroke-width="5">{name}</text>')
# Accurate scale and legend (50 metres).
bar=50*s;svg.append(f'<path d="M 76 775 h {bar:.1f} m {-bar:.1f} -6 v 12 m {bar:.1f} -12 v 12" stroke="#e4e6d9" stroke-width="2" fill="none"/><text x="76" y="808" fill="#d7e2db" font-size="18">50 м · масштаб реальных координат</text>')
legend=[('#e9a95c','южная'),('#6ed0c3','северная'),('#7ca9ec','соединитель'),('#c596e0','тупик'),('#d3d9d3','общие рельсы')]
x=445
for (c,name) in legend:svg.append(f'<line x1="{x}" y1="775" x2="{x+26}" y2="775" stroke="{c}" stroke-width="5"/><text x="{x+36}" y="782" fill="#d7e2db" font-size="18">{name}</text>');x+=205
svg.append('<text x="70" y="856" fill="#82999a" font-size="16">Граф выгружен непосредственно из сохранённого Forgebox_NarrowRailPlayTest. Схема не является рендером уровня.</text></g></svg>')
out=root/'Screenshots/WindowsEditor/Forgebox_26_PlayMap_Schematic.svg';out.write_text(''.join(svg),encoding='utf-8');print(out)
