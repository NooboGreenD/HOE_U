#!/usr/bin/env python3
"""Render the ET-P0 design schematic sheets (documentation only, no Unreal I/O)."""
import argparse
import html
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / "docs/assets/train/redesign"
P = json.loads((BASE / "plan_et_p0.json").read_text(encoding="utf-8"))
E, DS, DECKS = P["envelope"], P["districts"], P["decks"]
Z = {d["id"]: d["z"] for d in DECKS}
AT = {a["id"]: a for a in P["anchors"]}
PALETTE = ["#ab7154", "#93674a", "#937453", "#4c818a", "#8a7746", "#86678e", "#507f6d", "#4f829c", "#88654d", "#776e60"]
LITE, DIM, HILITE = "#edf0ee", "#c0c7c5", "#ffe0a0"


def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


class Sheet:
    def __init__(self, title, subtitle, height):
        self.out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="{height}" viewBox="0 0 1440 {height}" role="img">',
                    f'<title>{html.escape(title)}</title>',
                    '<style>text{font-family:"Segoe UI",Arial,sans-serif} rect,line,path,circle{vector-effect:non-scaling-stroke}</style>',
                    '<defs><marker id="arrow" markerUnits="userSpaceOnUse" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="12" markerHeight="12" orient="auto"><path fill="#ffe0a0" d="M0 0L12 6L0 12z"/></marker></defs>']
        self.box(0, 0, 1440, height, "#111820")
        self.text(42, 36, "HOE   /   ET-P0   /   ПРОЕКТ НА СОГЛАСОВАНИИ", 17, HILITE, bold=True)
        self.text(42, 82, title, 37, bold=True)
        self.text(42, 114, subtitle, 19, DIM)

    def box(self, x, y, w, h, fill, edge="none", r=0):
        self.out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" stroke="{edge}"/>')

    def line(self, x, y, xx, yy, color=DIM, width=1, arrow=False, dash=False):
        a = ' marker-end="url(#arrow)"' if arrow else ''
        d = ' stroke-dasharray="6 4"' if dash else ''
        self.out.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{xx:.2f}" y2="{yy:.2f}" stroke="{color}" stroke-width="{width}"{a}{d}/>')

    def circle(self, x, y, r, fill, edge="none"):
        self.out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{edge}"/>')

    def text(self, x, y, value, size=17, color=LITE, at="start", bold=False):
        self.out.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{at}">{html.escape(str(value))}</text>')

    def block(self, x, y, lines, pitch=25, size=17, color=DIM):
        for i, line in enumerate(lines):
            self.text(x, y + i * pitch, line, size, color)

    def svg(self):
        return "\n".join([*self.out, '</svg>', ''])


def city():
    s = Sheet("Передвижной город: районы и палубы", "Габарит 1 056 × 22 м · крыша +20 м · верх труб +24 м · ось s от носа к хвосту", 730)
    x0, span, y0, height = 196, 1188, 198, 250
    x = lambda dist: x0 + dist * span / E["length"]
    for i, d in enumerate(DS):
        a, b = x(d["from"]), x(d["to"])
        s.box(a, y0, b-a-2, height, PALETTE[i])
        for j in range(1, d["frames"]):
            p = a+(b-a)*j/d["frames"]
            s.line(p, y0+56, p, y0+height, "#26323b", 1, dash=True)
        s.text((a+b)/2, y0+31, d["id"]+" · "+d["short"], 14, at="middle", bold=True)
        s.text((a+b)/2, y0+52, f'{d["to"]-d["from"]} м', 13, at="middle")
        s.text(a, y0+height+29, d["from"], 12)
    s.text(x(E["length"]), y0+height+29, E["length"], 12, at="end")
    for i, deck in enumerate(reversed(DECKS)):
        y = 276+i*46
        flag = deck["id"] == "L1"
        s.text(43, y+5, deck["id"]+"   +"+fmt(deck["z"])+" м", 19, HILITE if flag else LITE, bold=True)
        s.line(x0, y, x(E["length"])-4, y, HILITE if flag else "#d4cfc1", 3 if flag else 1, flag)
    s.text(42, 499, "Деления внутри района — 40 независимых опорных секций. Это конструкция, не сорок отдельных игровых вагонов.", 18)
    s.block(42, 546, ["L0  Складская: служебная ось; пассажирские шлюзы отделены от грузового тракта.",
                         "L1  Улица: общий сквозной ход 6 м. На стыках — шарнирные крытые переходы.",
                         "L2  Галереи: медицина, торговля, архивы и жилые службы; проёмы над общественными залами.",
                         "L3  Верх: жильё, техэтаж, контролируемый выход на крышу; внешний обзор после раскрытия."])
    s.line(x(636), 484, x(856), 484, HILITE, 3)
    s.text(790, 685, "Стартовый блок: D6 + D7 · палата → площадь → обзорный шлюз", 17, HILITE)
    return s.svg()


def start():
    s = Sheet("Стартовый блок: больница и площадь", "D6/D7 · продольный план · переход к станции раскрывается изнутри, а не из вступительного ролика", 790)
    x = lambda dist: 138 + (dist-636)*5.55
    left, joint, right = x(636), x(744), x(856)
    s.block(44, 152, ["L1  +6,6 м   /   центральная улица — 6 м; по бокам — до 7 м чистого пространства при оболочке 22 м"], size=18)
    for y,h in ((177,216),(461,152)):
        s.box(left,y,joint-left-2,h,"#243f39","#75aa92",5)
        s.box(joint,y,right-joint,h,"#213e50","#76aac0",5)
        s.line(joint,y,joint,y+h,HILITE,1,dash=True)
    for q,(a,b,title) in enumerate(((639,674,"Приём и склады"),(675,714,"Агра · палата"),(715,744,"Лестница / лифт"),(744,800,"Дар · расчётное окно"),(801,855,"Выход к обзору (L2)"))):
        s.box(x(a),191,x(b)-x(a)-5,52,"#39545c" if q>2 else "#3c5650",r=3)
        s.text((x(a)+x(b))/2,222,title,16,at="middle",bold=True)
    s.box(left+10,259,right-left-20,51,"#586559",r=4)
    s.text(left+22,282,"крытая улица",16)
    s.line(x(684),296,x(816),296,HILITE,3,arrow=True)
    for aid in ("Agra","Dar","Reveal"):
        a=AT[aid]; xx=x(a["s"])
        s.line(xx,243,xx,290,HILITE,2,dash=True)
        s.circle(xx,295,5,HILITE)
    s.text(left+14,355,"D6   палатный блок / молельня через лестницу",17)
    s.text(joint+15,355,"D7   площадь / станционный тамбур / стенд Летописца",17)
    s.text(44, 435, "L0  +2,6 м   /   складская ось отделена от двух пассажирских шлюзов; G1 находится дальше, в D3",18, DIM)
    s.line(left+15,488,right-14,488,"#86b5ac",3,dash=True)
    for aid in ("P1","P2"):
        xx=x(AT[aid]["s"])
        s.box(xx-59,510,118,54,"#765a40",HILITE,r=5)
        s.text(xx,543,aid+" · шлюз",17,at="middle",bold=True)
        s.line(xx,568,xx,604,HILITE,2,arrow=True)
    s.text(right-8,590,"доступ к мостку только после стыковки",14,at="end")
    s.block(44, 664, ["Сначала: тёплая палата и внутренний квартал, без панорамных окон и слов «поезд» в обязательном UI.",
                         "После Дара: тень движущегося пролёта, приглушённый удар сцепки, затем настоящий вид пути или перрона.",
                         "Разрез условный. Точные места дверей и лист доступа проверяются в 3PP и с двумя направлениями эвакуации."])
    return s.svg()


def engine():
    s = Sheet("Уникальный тяговой блок", "H · головная машина 48 м + тягово-тендерная часть 48 м · отдельная геометрия и тележки", 735)
    x = lambda m: 58+m*8.85
    y = lambda z: 489-z*12.25
    s.line(x(0),y(0),x(96),y(0),DIM,2)
    for m,h,fill in ((0,5,"#876a50"),(48,5,"#876a50")):
        s.box(x(m),y(h),x(48)-x(0)-3,h*12.25,fill,"#be9c69",3)
    s.box(x(6),y(16),x(32)-x(6),11*12.25,"#936148","#e4ac74",30)
    s.box(x(32),y(20),x(48)-x(32)-3,15*12.25,"#5d534b","#d4ad71",4)
    s.box(x(49),y(17),x(95)-x(49),12*12.25,"#4c6667","#b7b998",6)
    for m,h in ((9,24),(17,22),(26,21),(56,20),(65,19),(88,20)):
        s.box(x(m),y(h),15,7*12.25,"#715547","#a6846b",3)
    for m,rad in ((6,13),(10,13),(21,24),(27,24),(33,24),(40,13),(44,13),(55,13),(60,13),(75,13),(80,13),(89,13),(93,13)):
        s.circle(x(m),y(2),rad,"#222e35","#c19c68")
    s.circle(x(2),y(5.5),6,"#f17053")
    s.circle(x(38),y(13),8,"#71bfc0","#edd195")
    s.text(x(19),y(10),"паровой зал",17,at="middle")
    s.text(x(40),y(8),"кабина",15,at="middle")
    s.text(x(71),y(10),"вода · топливо · ремонт",19,at="middle")
    for m in (0,24,48,72,96):
        s.line(x(m),y(0)+10,x(m),y(0)+24,HILITE)
        s.text(x(m),y(0)+48,f"{m} м",14,at="middle")
    s.box(962,150,433,389,"#1e2b30","#536973",8)
    s.text(984,186,"Своё, не Mesh Swap",22,HILITE,bold=True)
    s.block(984,228,["• Собственные корпуса, колёсные пары,", "  кинематика дышел и VFX.", "• Новый игровой контур: диагностика", "  и допуск персонала, без руля игрока.", "• Кабина шире котельного ядра:", "  эскиз 22 м против 16 м.", "• Знак артели, два красных огня.", "• Гнездо живой Жилы внутри кабины.", "  Снаружи — обычные трубы и пар."],pitch=31,size=17)
    s.block(45,596,["2–3–2 — сохраняемая визуальная грамматика головы. Число несущих осей и их работа требуют отдельного решения.",
                         "Деления 24 м показывают опорные секции, а не жёсткую 96-метровую балку. Условный разрез, не чертёж производства."])
    return s.svg()


def docking():
    s = Sheet("Габарит: почему старый путь не подходит", "Схема проверки, не трассировка · междупутье от оси до оси, не ширина колеи", 685)
    rail = P["rail_study"]
    meters = rail["observed_west_parallel_axis"]
    demo = E["beam"]/2 + rail["legacy_width"]/2 + rail["clearance_demo_margin"]
    x = lambda d: 525+d*37
    s.box(x(-E["beam"]/2),217,E["beam"]*37,80,"#567e81",r=5)
    s.box(x(meters-rail["legacy_width"]/2),244,rail["legacy_width"]*37,29,"#9e6a4d",HILITE,r=3)
    for a,v in ((0,"ось города"),(meters,"ось соседнего пути")):
        s.line(x(a),181,x(a),340,HILITE,2,dash=True)
        s.text(x(a),173,v,17,at="middle")
    s.text(48,362,f'Прямая: {fmt(E["beam"]/2)} м + {fmt(rail["legacy_width"]/2)} м + 1 м запаса = {fmt(demo)} м, против {meters} м на сохранённых западных перронах.',18)
    s.text(48,393,"Длина перехода и боковой вынос на кривой в эти 14,6 м не входят. Это нижняя оценка, не допуск к движению.",17,DIM)
    lo,hi=110,1320
    l=E["length"]; buf=rail["berth_buffer_each"]
    xx=lambda dist: lo + (dist+buf)*(hi-lo)/(l+2*buf)
    s.line(lo,482,hi,482,DIM,2)
    s.box(xx(0),455,xx(l)-xx(0),47,"#395464","#8ba0a5",4)
    s.text((lo+hi)/2,484,f"город {l} м",19,at="middle",bold=True)
    for a in ("P1","P2"):
        q=xx(AT[a]["s"]); s.line(q,448,q,502,HILITE,4); s.text(q,435,a,16,HILITE,at="middle")
    s.text(xx(0),535,"60 м*",16,at="end"); s.text(xx(l),535,"60 м*",16)
    s.text(48,580,"* Проектный резерв: 1 176 м между предельными столбиками. Не подразумевает километровый пассажирский перрон.",18)
    s.text(48,616,"Не сдвигать старые пути или платформы: сначала обсчитать огибающую и найти отдельное место для стыковок.",17,DIM)
    return s.svg()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify committed diagrams without writing")
    args = parser.parse_args()
    assert DS[0]["from"] == 0 and DS[-1]["to"] == E["length"] and len({d["id"] for d in DS}) == len(DS)
    assert all(a["to"] == b["from"] for a,b in zip(DS,DS[1:]))
    assert all(24 <= (d["to"]-d["from"])/d["frames"] <= 32 for d in DS)
    assert list(Z.values()) == sorted(Z.values()) and max(Z.values()) < E["roof"] < E["max_stack"]
    for a in AT.values():
        d = next(d for d in DS if d["id"] == a["district"])
        assert d["from"] <= a["s"] < d["to"] and a["deck"] in Z
    for name,fn in (("01_city_stack",city),("02_start_block",start),("03_locomotive",engine),("04_docking_clearance",docking)):
        p = BASE/(name+".svg")
        data = fn().encode("utf-8")
        if args.check:
            if not p.is_file() or p.read_bytes() != data:
                raise SystemExit("Stale design diagram: "+str(p))
        else:
            p.write_bytes(data)
    print(f"ET-P0: {len(DS)} districts including power block, {sum(d['frames'] for d in DS)} frames, {E['length']} m, 4 SVG")


if __name__ == "__main__":
    main()
