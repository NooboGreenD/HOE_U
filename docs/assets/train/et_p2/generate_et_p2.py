from pathlib import Path
from html import escape
import math
import subprocess

ROOT = Path(__file__).resolve().parent
W, H = 1600, 1000
BG = "#11191d"
PANEL = "#172329"
INK = "#d8d5c9"
MUTED = "#92a0a0"
BRASS = "#b99658"
STEEL = "#3c4a4e"
RUST = "#87533c"
CYAN = "#5aabb2"
RED = "#d54c3f"
WARM = "#f0bd68"
GREEN = "#718c72"

VARIANTS = {
    "01_industrial": {
        "code": "A", "name": "Промышленный город-лайнер", "short": "Механический хребет",
        "tagline": "Тяга и производство задают ритм; общественные залы вырастают из машинного основания.",
        "heights": [280, 310, 330, 300, 360, 390, 330, 290],
        "colors": ["#586063", "#6e5544", "#735c43", "#626153", "#4d716c", "#5f7480", "#725947", "#625d52"],
        "roofs": ["saw", "saw", "flat", "glass", "glass", "gable", "terrace", "flat"],
    },
    "02_vertical": {
        "code": "B", "name": "Многоуровневый передвижной город", "short": "Вертикальные кварталы",
        "tagline": "Атриумы, купола и террасы образуют город в разрезе; машинная палуба объединяет башни.",
        "heights": [350, 410, 380, 430, 500, 550, 470, 390],
        "colors": ["#4c5d61", "#695746", "#655d4d", "#6a6650", "#47716b", "#4e7080", "#765b4e", "#666052"],
        "roofs": ["terrace", "gable", "dome", "terrace", "dome", "dome", "terrace", "gable"],
    },
    "03_hybrid": {
        "code": "C", "name": "Гибридный город на промышленном хребте", "short": "Машина, улица, город",
        "tagline": "Мощная низкая голова переходит в ступенчатые районы с разными фасадами и общественными ядрами.",
        "heights": [300, 350, 325, 365, 405, 475, 400, 340],
        "colors": ["#526063", "#71523e", "#6b5b42", "#777054", "#4d766c", "#507b89", "#795b46", "#686051"],
        "roofs": ["saw", "gable", "flat", "glass", "dome", "dome", "terrace", "flat"],
    },
}

class Canvas:
    def __init__(self, width=W, height=H):
        self.w, self.h = width, height
        self.items = []
        self.items.append(f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d2a30"/><stop offset="1" stop-color="#0e1519"/></linearGradient>
<linearGradient id="steel" x1="0" y1="0" x2="0.8" y2="1"><stop offset="0" stop-color="#667174"/><stop offset="0.45" stop-color="#354348"/><stop offset="1" stop-color="#1c292e"/></linearGradient>
<linearGradient id="brass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#d0ad6b"/><stop offset="0.5" stop-color="#8c6d3d"/><stop offset="1" stop-color="#4d3d29"/></linearGradient>
<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#769ca0" stop-opacity=".68"/><stop offset="1" stop-color="#294b52" stop-opacity=".35"/></linearGradient>
<radialGradient id="lamp"><stop offset="0" stop-color="#fff0b0"/><stop offset=".35" stop-color="#efb457"/><stop offset="1" stop-color="#9b542d"/></radialGradient>
<radialGradient id="red"><stop offset="0" stop-color="#ffd0a0"/><stop offset=".25" stop-color="#ed6650"/><stop offset="1" stop-color="#801f20"/></radialGradient>
<filter id="glow"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<marker id="arrowGold" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#f0bd68"/></marker>
<marker id="arrowRust" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#c47b55"/></marker>
<marker id="arrowBlue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#69b5c0"/></marker>
<marker id="arrowGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#9aba7a"/></marker>
</defs>''')
    def add(self, s): self.items.append(s)
    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1, rx=0, opacity=1):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"/>')
    def line(self, x1, y1, x2, y2, stroke=INK, sw=1, dash="", marker=""):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        if marker: extra += f' marker-end="url(#{marker})"'
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')
    def circle(self, x, y, r, fill="none", stroke="none", sw=1):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def ellipse(self, x, y, rx, ry, fill="none", stroke="none", sw=1):
        self.add(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def poly(self, points, fill="none", stroke="none", sw=1):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.add(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def path(self, d, fill="none", stroke="none", sw=1, extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')
    def text(self, x, y, s, size=22, fill=INK, weight=400, anchor="start", spacing=0):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{spacing}" font-family="Segoe UI,Arial,sans-serif">{escape(s)}</text>')
    def image(self, href, x, y, w, h):
        self.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{escape(href)}" preserveAspectRatio="xMidYMid meet"/>')
    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(self.items) + "\n</svg>\n", encoding="utf-8")

def panel(c, code, title, subtitle):
    c.rect(0, 0, c.w, c.h, "url(#bg)")
    c.rect(18, 18, c.w-36, c.h-36, "none", "#4b5b5e", 1)
    c.line(44, 108, c.w-44, 108, BRASS, 2)
    c.text(44, 58, f"HOE / ET-P2 / {code}", 18, BRASS, 700, spacing=2)
    c.text(44, 91, title, 31, INK, 700)
    c.text(c.w-44, 58, subtitle, 17, MUTED, 400, "end")
    c.text(44, c.h-34, "ХУДОЖЕСТВЕННАЯ КОНЦЕПЦИЯ • НЕ РАБОЧИЙ ЧЕРТЁЖ • РАЗМЕРЫ НЕ УТВЕРЖДЕНЫ", 14, MUTED, 400, spacing=1)

def bell(c, x, y, s=1):
    c.ellipse(x, y, 25*s, 18*s, "#182125", BRASS, 3*s)
    c.path(f'M{x-8*s},{y+7*s} Q{x-12*s},{y-8*s} {x},{y-10*s} Q{x+12*s},{y-8*s} {x+8*s},{y+7*s} Z', BRASS, BRASS, s)
    c.line(x-12*s, y+8*s, x+12*s, y+8*s, BRASS, 2*s)
    c.circle(x, y+11*s, 2.5*s, BRASS)

def human(c, x, y, s=1, color=INK):
    c.circle(x, y-28*s, 4*s, color)
    c.line(x, y-23*s, x, y-10*s, color, 3*s)
    c.line(x, y-19*s, x-7*s, y-13*s, color, 2*s)
    c.line(x, y-19*s, x+7*s, y-13*s, color, 2*s)
    c.line(x, y-10*s, x-5*s, y, color, 2*s)
    c.line(x, y-10*s, x+5*s, y, color, 2*s)

def window(c, x, y, w=18, h=28, lit=True):
    c.rect(x, y, w, h, WARM if lit else "#253a40", "#bd9c61", 1, 2)
    c.line(x+w/2, y, x+w/2, y+h, "#6c6148", .7)

def stack(c, x, y, h=110, w=24):
    c.rect(x-w/2, y-h, w, h, "url(#steel)", "#8b7655", 2)
    c.rect(x-w*.75, y-h-8, w*1.5, 12, "#202c30", BRASS, 2, 3)
    for j in range(3):
        c.ellipse(x+10+j*12, y-h-24-j*16, 18+j*5, 10+j*3, "#839092", "none", opacity if False else 1)

def side_locomotive(c, x, base, variant, scale=1):
    c.add(f'<g transform="translate({x},{base}) scale({scale})">')
    c.poly([(0,0),(35,-50),(290,-50),(330,-15),(330,12),(10,12)], "#202c30", "#8b7655", 3)
    for wx, r in [(65,42),(140,48),(220,48),(292,35)]:
        c.circle(wx, 2, r, "#1a2428", "#9c865e", 5)
        c.circle(wx, 2, r*.62, "#26353a", "#6d7c7d", 3)
        for a in range(0,360,45):
            c.line(wx,2,wx+math.cos(math.radians(a))*r*.85,2+math.sin(math.radians(a))*r*.85,"#7f735a",2)
    c.line(60, 4, 225, 4, "#b39155", 9)
    c.circle(140, 4, 9, "#d0ad6b")
    c.rect(65, -170, 190, 118, "url(#brass)", "#b69a65", 3, 40)
    c.ellipse(65, -111, 35, 59, "#243237", "#a78b59", 4)
    c.circle(65, -111, 34, "#243237", "#796442", 3)
    c.circle(65, -111, 10, "#182328", "#ae8f58", 3)
    for bx in [105, 155, 205]:
        c.rect(bx, -167, 8, 110, "#b99b63", "none", rx=3)
    c.rect(220, -232, 104, 180, "url(#steel)", "#9b8258", 3, 6)
    c.poly([(207,-232),(333,-232),(320,-250),(220,-250)], "#202d31", BRASS, 3)
    window(c, 235, -213, 30, 42)
    window(c, 278, -213, 30, 42)
    bell(c, 273, -128, .75)
    for sx, sh in [(105,100),(170,140),(205,105)]:
        c.rect(sx, -170-sh, 24, sh+20, "url(#steel)", "#9a8157", 3)
        c.rect(sx-7, -177-sh, 38, 12, "#1d292d", BRASS, 2, 3)
    c.circle(137, -183, 24, "url(#brass)", "#c4a56d", 2)
    c.rect(26, -63, 45, 24, "#242f32", BRASS, 2)
    c.circle(25, -36, 11, "url(#lamp)", "#d0ad6b", 2)
    for ly in [-25, 0]:
        c.circle(37, ly, 9, "url(#red)", "#e58d68", 2)
    c.poly([(0,-15),(-58,22),(18,22),(36,-8)], "#574d3a", "#b69862", 3)
    for i in range(6): c.line(-49+i*12, 17, 1+i*5, -9, "#a4895b", 2)
    c.path('M85,-70 C115,-25 190,-90 242,-48 S295,-45 315,-80', "none", "#11191b", 15)
    c.path('M85,-70 C115,-25 190,-90 242,-48 S295,-45 315,-80', "none", CYAN, 2)
    for px, py in [(105,-58),(174,-60),(240,-48),(293,-58)]:
        c.rect(px-8, py-10, 16, 20, "#26383b", "#7b8b84", 2, 3)
    c.add('</g>')

def draw_side(key, cfg):
    c = Canvas(); panel(c, cfg["code"]+" / 01", "Вид сбоку — весь состав", cfg["name"])
    c.line(70, 824, 1530, 824, "#6f6b59", 3)
    c.line(70, 840, 1530, 840, "#3d4848", 3)
    for x in range(80,1530,32): c.line(x, 818, x+10, 847, "#4b4a40", 3)
    start, segw, gap = 520, 117, 12
    for i in reversed(range(8)):
        x = start+i*(segw+gap); h = cfg["heights"][i]; top = 750-h
        c.rect(x+5, 704, segw-10, 58, "#263438", "#697473", 2)
        c.rect(x, top, segw, h-52, cfg["colors"][i], "#9c865e", 2, 5)
        for yy in range(int(top+65), 680, 92):
            c.line(x, yy, x+segw, yy, "#29383b", 3)
            for wx in [x+15,x+48,x+81]: window(c,wx,yy+14,18,29,((i+int(yy))%3 != 0))
        roof = cfg["roofs"][i]
        if roof == "saw":
            for k in range(3):
                xx=x+k*segw/3
                c.poly([(xx,top),(xx+segw/6,top-45),(xx+segw/3,top)], "#34484b", BRASS, 2)
        elif roof == "glass":
            c.path(f'M{x},{top} Q{x+segw/2},{top-95} {x+segw},{top} Z', "url(#glass)", BRASS, 3)
            for k in range(1,5): c.line(x+segw*k/5,top-2,x+segw/2,top-78,"#7b9995",1)
        elif roof == "dome":
            c.path(f'M{x+8},{top} Q{x+segw/2},{top-125} {x+segw-8},{top} Z', "url(#glass)", BRASS, 3)
            c.circle(x+segw/2, top-113, 6, BRASS)
        elif roof == "gable":
            c.poly([(x,top),(x+segw/2,top-65),(x+segw,top)], "#39484a", BRASS, 2)
        elif roof == "terrace":
            c.rect(x+12,top-55,segw-24,55,"#45565a",BRASS,2)
            c.line(x+7,top-55,x+segw-7,top-55,BRASS,3)
        for wx in [x+27,x+90]:
            c.circle(wx, 768, 27, "#1a2428", "#7c7259", 4)
            c.circle(wx, 768, 10, "#3f4b4c", "#8c805f", 2)
        c.text(x+segw/2, 796, f"D{i+1}", 14, INK, 700, "middle")
        if key == "01_industrial":
            for px in [x+15,x+95]: c.rect(px,top-55,12,55,"#303e42",BRASS,1)
        elif key == "02_vertical":
            c.rect(x+12,top+32,segw-24,12,"#b0935f")
            c.line(x+5,top+20,x+segw-5,top+20,"#89a5a1",2)
        else:
            c.path(f'M{x+5},690 Q{x+segw/2},650 {x+segw-5},690',"none",CYAN,2)
    side_locomotive(c, 130, 750, key, 1.05)
    c.text(145, 797, "H / УНИКАЛЬНАЯ ТЯГОВАЯ ГОЛОВА", 14, BRASS, 700)
    human(c, 86, 815, 1.35, WARM); human(c, 1515, 815, 1.35, WARM)
    c.text(85, 882, "Человек 1,75 м", 15, MUTED)
    c.text(800, 908, cfg["tagline"], 19, INK, 400, "middle")
    return c

def draw_front(key, cfg):
    c=Canvas(); panel(c,cfg["code"]+" / 02","Вид спереди — тяговая голова",cfg["short"])
    c.line(270,856,1330,856,"#766e58",4); c.line(270,875,1330,875,"#3d4b4d",4)
    c.rect(420,730,760,95,"#253338","#8b7955",4,12)
    for x in [505,610,990,1095]:
        c.circle(x,792,68,"#172226","#8c7a56",6); c.circle(x,792,27,"#36454a",BRASS,3)
    c.rect(515,475,570,275,"url(#steel)","#a68c5c",4,28)
    c.circle(800,610,168,"url(#brass)","#c1a369",6)
    c.circle(800,610,135,"#243338","#8f774f",5)
    c.circle(800,610,88,"#1d2b30","#5d6e6d",3)
    for a in range(0,360,45):
        x=800+math.cos(math.radians(a))*116; y=610+math.sin(math.radians(a))*116
        c.circle(x,y,6,"#b89a64")
    c.circle(800,610,28,"#121d21",BRASS,4)
    c.path('M800,550 L780,620 L810,605 L790,665',"none","#7d8e8a",5)
    for x,h in [(565,250),(670,330),(910,330),(1015,250)]:
        c.rect(x-24,475-h,48,h,"url(#steel)","#9d8357",4)
        c.rect(x-38,465-h,76,18,"#1d2a2e",BRASS,3,4)
    c.poly([(570,480),(620,300),(980,300),(1030,480)],"url(#steel)",BRASS,4)
    c.rect(635,330,330,115,"#263a3f","#a68a59",3,8)
    for x in [655,730,805,880]: window(c,x,347,60,70,False)
    c.rect(610,280,380,28,"#1b292d",BRASS,4,8)
    bell(c,800,460,1.2)
    c.circle(800,510,25,"url(#lamp)","#d0ad6b",4)
    for x in [520,1080]:
        c.circle(x,738,27,"url(#red)","#e19571",4)
        c.text(x,700,"КРАСНЫЙ ОГОНЬ",12,"#df8b76",700,"middle")
    c.poly([(420,738),(300,842),(1300,842),(1180,738)],"#504b3d","#a98d5c",4)
    for x in range(355,1260,65): c.line(800,752,x,835,"#a68b5b",3)
    c.path('M510,690 C600,790 675,700 730,750 M1090,690 C1000,790 925,700 870,750',"none","#101719",22)
    c.path('M510,690 C600,790 675,700 730,750 M1090,690 C1000,790 925,700 870,750',"none",CYAN,3)
    for x,y in [(560,725),(645,742),(1040,725),(955,742)]: c.rect(x-13,y-17,26,34,"#2a3d40","#718b85",3,5)
    c.text(800,917,"Низкая механическая масса • широкая кабина • защищённые каналы ЖИЛ",19,INK,400,"middle")
    return c

def draw_top(key,cfg):
    c=Canvas(); panel(c,cfg["code"]+" / 03","Вид сверху — архитектурное деление",cfg["short"])
    c.line(85,795,1515,795,"#736c57",3); c.line(85,828,1515,828,"#736c57",3)
    side_locomotive(c,100,520,key,.62)
    c.rect(90,355,310,210,"#34454a",BRASS,3,20)
    for x in [135,210,285]: c.rect(x,390,45,125,"url(#brass)","#b79b66",2,20)
    c.rect(280,370,100,175,"#2a3a3e",BRASS,2,5)
    start=440; segw=130; gap=10
    names=["ТЕХ","ЦЕХ","ГРУЗ","РЫНОК","МЕД","ПЛОЩАДЬ","ЖИЛЬЁ","ПЕРС"]
    for i in range(8):
        x=start+i*(segw+gap); y=330; w=segw; h=300
        c.rect(x,y,w,h,cfg["colors"][i],"#b09562",2,6)
        c.rect(x+12,y+12,w-24,h-24,"#1c2b30","#71827f",1,3)
        roof=cfg["roofs"][i]
        if roof in ("glass","dome"):
            c.path(f'M{x+15},{y+h/2} Q{x+w/2},{y+15} {x+w-15},{y+h/2} Q{x+w/2},{y+h-15} {x+15},{y+h/2}Z',"url(#glass)",BRASS,2)
            for k in range(1,5): c.line(x+15+k*20,y+70,x+15+k*20,y+h-70,"#6b8d8d",1)
        elif roof=="saw":
            for k in range(5): c.poly([(x+12,y+25+k*48),(x+w/2,y+5+k*48),(x+w-12,y+25+k*48)],"#3b4d50",BRASS,1)
        elif roof=="terrace":
            for k in range(4):
                c.rect(x+17+k*5,y+18+k*48,w-34-k*10,35,"#42565a",BRASS,1,3)
        else:
            c.poly([(x+12,y+h/2),(x+w/2,y+15),(x+w-12,y+h/2),(x+w/2,y+h-15)],"#3c4c4e",BRASS,2)
        c.text(x+w/2,665,names[i],13,INK,700,"middle")
        c.text(x+w/2,690,f"D{i+1}",12,MUTED,400,"middle")
        c.line(x+segw+2,455,x+segw+8,455,CYAN,4)
    c.path('M385,590 C620,730 1130,710 1490,590',"none","#11191b",13)
    c.path('M385,590 C620,730 1130,710 1490,590',"none",CYAN,2)
    c.text(110,745,"НОС",14,BRASS,700); c.text(1490,745,"ХВОСТ",14,BRASS,700,"end")
    notes={
        "01_industrial":"Продольные машинные оси • sawtooth-цеха • узкие световые галереи",
        "02_vertical":"Сеть внутренних дворов • купольные атриумы • террасы над галереями",
        "03_hybrid":"Единый служебный хребет • разные дворы районов • общественный купольный центр"
    }
    c.text(800,905,notes[key],19,INK,400,"middle")
    return c

def draw_perspective(key,cfg):
    c=Canvas(); panel(c,cfg["code"]+" / 04","Перспектива — общий образ",cfg["name"])
    c.path('M0,750 Q450,620 900,680 T1600,610 L1600,1000 L0,1000Z',"#1c292b")
    c.path('M0,785 Q450,690 1600,645',"none","#7b7158",5)
    c.path('M0,815 Q450,720 1600,675',"none","#4a5654",4)
    for i in reversed(range(8)):
        x=520+i*113; base=690-i*30; h=cfg["heights"][i]*.63; w=145; d=75
        col=cfg["colors"][i]
        c.poly([(x,base-h),(x+w,base-h-25),(x+w+d,base-h-d),(x+25,base-h-d+15)],"#4b6265",BRASS,2)
        c.poly([(x+w,base-h-25),(x+w+d,base-h-d),(x+w+d,base-d),(x+w,base)],"#26393d",BRASS,2)
        c.poly([(x,base-h),(x+w,base-h-25),(x+w,base),(x,base+25)],col,"#9c875e",2)
        for yy in range(int(base-h+50),int(base-25),58):
            for xx in [x+18,x+52,x+86,x+118]:
                c.poly([(xx,yy),(xx+14,yy-3),(xx+14,yy+22),(xx,yy+25)],WARM,"#776443",1)
        roof=cfg["roofs"][i]
        if roof=="dome":
            c.path(f'M{x+20},{base-h} Q{x+70},{base-h-115} {x+w-5},{base-h-25} L{x+w+45},{base-h-75} Q{x+100},{base-h-150} {x+50},{base-h-50}Z',"url(#glass)",BRASS,2)
        elif roof=="saw":
            for k in range(3):
                xx=x+k*45
                c.poly([(xx,base-h),(xx+25,base-h-55),(xx+48,base-h-8),(xx+75,base-h-65)],"#34474b",BRASS,2)
        elif roof=="terrace":
            c.poly([(x+20,base-h-15),(x+w-15,base-h-35),(x+w+25,base-h-75),(x+50,base-h-50)],"#3d5256",BRASS,2)
        for wx in [x+25,x+105]:
            c.ellipse(wx,base+15,23,27,"#162125","#7c7257",3)
        if i in [0,3,5]:
            c.text(x+w/2,base-h-130,f"D{i+1}",15,BRASS,700,"middle")
    side_locomotive(c,145,700,key,1.35)
    c.path('M250,650 C460,580 790,510 1380,245',"none",CYAN,2, 'stroke-dasharray="8 8" opacity=".55"')
    human(c,95,820,1.8,WARM); human(c,1500,705,1.2,WARM)
    labels={
        "01_industrial":"ОТКРЫТАЯ МЕХАНИКА  /  ЦЕХОВЫЕ КРЫШИ  /  НИЗКИЙ ЦЕНТР ТЯЖЕСТИ ОБРАЗА",
        "02_vertical":"КУПОЛА  /  ТЕРРАСЫ  /  МНОГОУРОВНЕВЫЕ АТРИУМЫ",
        "03_hybrid":"МОЩНАЯ ГОЛОВА  /  СТУПЕНЧАТЫЙ ГОРОД  /  ОБЩЕСТВЕННЫЕ ДОМИНАНТЫ"
    }
    c.text(800,920,labels[key],18,BRASS,700,"middle",1)
    return c

def interior_shell(c, variant):
    c.rect(70,140,1460,755,"#1a282d","#6f6650",2)
    c.poly([(70,140),(1530,140),(1080,515),(520,515)],"#2b3b40")
    c.poly([(70,895),(1530,895),(1080,515),(520,515)],"#4a4539")
    c.poly([(70,140),(520,515),(520,895),(70,895)],"#2c3a3c")
    c.poly([(1530,140),(1080,515),(1080,895),(1530,895)],"#24353a")
    for x in [190,370,1230,1410]:
        c.line(x,220,x,820,"#9b8154",12)
        c.circle(x,225,18,"url(#brass)")
    for y in [340,480]:
        c.line(90,y,1510,y,"#927a50",6)
        c.line(90,y+16,1510,y+16,"#4f5f5e",4)
        for x in range(100,1500,70): c.line(x,y,x,y+20,"#8f7a51",2)
    for x in [260,1340]:
        c.path(f'M{x-120},350 Q{x},80 {x+120},350',"none",BRASS,6)
        c.path(f'M{x-100},350 Q{x},125 {x+100},350',"none","#607d7d",3)
    c.circle(800,190,95,"url(#glass)",BRASS,7)
    for a in range(0,360,30):
        c.line(800,190,800+math.cos(math.radians(a))*90,190+math.sin(math.radians(a))*90,"#718e8d",2)
    for x in range(180,1450,170): c.circle(x,380,9,"url(#lamp)","#a58450",2)

def draw_interior(key,cfg):
    c=Canvas(); titles={"01_industrial":"Интерьер — машинная улица и производственная галерея","02_vertical":"Интерьер — большой общественный атриум","03_hybrid":"Интерьер — торговый атриум у технического ядра"}
    panel(c,cfg["code"]+" / 05",titles[key],cfg["short"])
    interior_shell(c,key)
    if key=="01_industrial":
        c.circle(420,635,145,"#1b272b",BRASS,10); c.circle(420,635,105,"#2b3d40","#7d8b82",5); c.circle(420,635,24,BRASS)
        for a in range(0,360,30): c.line(420,635,420+math.cos(math.radians(a))*130,635+math.sin(math.radians(a))*130,"#a68d5c",5)
        c.rect(960,500,250,270,"url(#brass)","#b79b65",4,20)
        for x in [1000,1060,1120,1180]: c.circle(x,560,18,"#18272b",BRASS,3)
        c.line(220,265,1350,265,"#a68a57",12); c.rect(700,265,80,45,"#3e4c4c",BRASS,3); c.line(740,310,740,490,"#9b8358",5)
        c.path('M740,490 q-20,35 15,40',"none",BRASS,6)
        c.rect(585,690,440,70,"#2b3d40",BRASS,3)
        c.text(800,730,"БЕЗОПАСНАЯ ПЕШЕХОДНАЯ ГАЛЕРЕЯ",18,INK,700,"middle")
        human(c,680,686,1.5); human(c,890,686,1.5)
    elif key=="02_vertical":
        c.path('M300,820 Q500,600 800,560 Q1100,600 1300,820',"none",BRASS,16)
        c.path('M300,820 Q500,600 800,560 Q1100,600 1300,820',"none","#566966",9)
        for k in range(16):
            y=820-k*15; c.line(310+k*14,y,1290-k*14,y,"#a3926d",3)
        c.path('M430,710 Q590,500 800,470 Q1010,500 1170,710',"none",BRASS,8)
        c.ellipse(800,610,135,55,"#31464a",BRASS,5)
        c.circle(800,570,40,"url(#brass)",BRASS,4)
        c.text(800,625,"ПЛОЩАДЬ",18,INK,700,"middle")
        for x,y in [(590,735),(990,735),(800,565),(530,800)]: human(c,x,y,1.5)
        c.rect(170,510,180,210,"#5e4c3b",BRASS,3); window(c,195,540,50,70); window(c,270,540,50,70)
        c.rect(1250,510,180,210,"#5e4c3b",BRASS,3); window(c,1275,540,50,70); window(c,1350,540,50,70)
    else:
        c.rect(580,565,440,180,"#3c514e",BRASS,4,15)
        c.path('M580,565 Q800,340 1020,565',"url(#glass)",BRASS,5)
        for x in range(630,1000,75): c.line(x,540,x,710,"#718b83",3)
        c.text(800,650,"ГОРОДСКАЯ ПЛОЩАДЬ",20,INK,700,"middle")
        for x,col in [(150,"#6f513c"),(350,"#4d6d63"),(1120,"#6e6342"),(1320,"#6f513c")]:
            c.rect(x,540,160,235,col,BRASS,3)
            c.poly([(x-10,540),(x+80,490),(x+170,540)],"#35494b",BRASS,3)
            c.rect(x+20,600,120,65,WARM,"#806d49",2)
            c.text(x+80,805,"ЛАВКА",14,INK,700,"middle")
        c.circle(310,675,75,"#1a282c",BRASS,6)
        c.circle(310,675,20,BRASS)
        for x,y in [(540,820),(800,820),(1040,820),(700,770)]: human(c,x,y,1.6)
    c.path('M120,855 C300,750 360,600 490,515',"none",CYAN,3)
    c.text(800,935,"Двери, мебель и люди сохраняют человеческий масштаб; величие создают перекрытия и галереи",17,MUTED,400,"middle")
    return c

def section_shell(c,key):
    c.poly([(245,780),(245,400),(315,270),(480,190),(1120,190),(1285,270),(1355,400),(1355,780)],"#26383c",BRASS,5)
    c.path('M315,270 Q800,-30 1285,270',"url(#glass)",BRASS,5)
    for y in [690,540,390]: c.line(260,y,1340,y,"#a58b5a",7)
    c.line(260,770,1340,770,"#a58b5a",8)
    c.rect(300,785,1000,55,"#1c292d","#6d7b77",3)
    for x in [390,530,1070,1210]: c.circle(x,835,38,"#172226","#8c7c59",5)
    c.path('M275,400 C230,530 310,640 270,745 M1325,400 C1370,530 1290,640 1330,745',"none","#0e171a",18)
    c.path('M275,400 C230,530 310,640 270,745 M1325,400 C1370,530 1290,640 1330,745',"none",CYAN,3)
    for y,t in [(745,"L0 / ГРУЗ И СЛУЖБЫ"),(595,"L1 / ГОРОДСКАЯ УЛИЦА"),(445,"L2 / ГАЛЕРЕИ"),(295,"L3 / ВЕРХНИЕ КОМНАТЫ")]:
        c.text(90,y,t,16,MUTED,700)
    human(c,735,684,1.4); human(c,1020,534,1.3)

def draw_section(key,cfg):
    c=Canvas(); panel(c,cfg["code"]+" / 06","Поперечный разрез — типовая городская секция",cfg["short"])
    section_shell(c,key)
    if key=="01_industrial":
        for x in [310,1110]:
            c.rect(x,570,170,105,"#5f4c3c",BRASS,2)
            c.circle(x+85,625,38,"#243438",BRASS,4)
        c.rect(530,560,540,115,"#374a4c",BRASS,2)
        c.text(800,625,"СКВОЗНАЯ УЛИЦА",21,INK,700,"middle")
        for x in [330,1140]: c.rect(x,405,140,115,"#43575a",BRASS,2)
        c.path('M480,390 L480,270 L1120,270 L1120,390',"none",BRASS,5)
        c.text(800,230,"СВЕТОВОЙ ФОНАРЬ НАД ПРОИЗВОДСТВЕННОЙ УЛИЦЕЙ",16,INK,700,"middle")
    elif key=="02_vertical":
        c.path('M480,690 L480,390 Q800,130 1120,390 L1120,690',"#1a2c31",BRASS,4)
        for y in [540,390]:
            c.line(480,y,680,y,BRASS,7); c.line(920,y,1120,y,BRASS,7)
            for x in range(490,680,30): c.line(x,y,x,y+35,"#8e7a52",2)
            for x in range(930,1120,30): c.line(x,y,x,y+35,"#8e7a52",2)
        c.path('M650,690 Q710,540 800,500 Q890,540 950,690',"none",BRASS,10)
        c.text(800,355,"ДВУСВЕТНЫЙ АТРИУМ",20,INK,700,"middle")
        for x in [310,1140]:
            for y in [420,565]: c.rect(x,y,145,105,"#526365",BRASS,2)
    else:
        c.rect(480,560,640,115,"#354b4d",BRASS,2)
        c.text(800,625,"ТОРГОВАЯ УЛИЦА / АТРИУМ",20,INK,700,"middle")
        for x,col in [(300,"#66503e"),(1130,"#4f6c61")]:
            c.rect(x,570,150,100,col,BRASS,2)
            c.rect(x,405,150,115,col,BRASS,2)
        c.line(480,390,680,390,BRASS,7); c.line(920,390,1120,390,BRASS,7)
        c.path('M680,390 L680,265 L920,265 L920,390',"none",BRASS,5)
        c.text(800,235,"ГАЛЕРЕЯ + ЖИЛЫЕ / ТИХИЕ КОМНАТЫ",16,INK,700,"middle")
    c.text(800,918,"L0 — груз и коммуникации • L1 — основной город • L2/L3 — галереи и комнаты • два независимых выхода",17,MUTED,400,"middle")
    return c

def make_sheet(key,cfg,paths):
    c=Canvas(1600,1730)
    c.rect(0,0,1600,1730,"url(#bg)")
    c.text(42,55,f"HOE / ET-P2 / ВАРИАНТ {cfg['code']}",18,BRASS,700,spacing=2)
    c.text(42,102,cfg["name"],34,INK,700)
    c.text(42,135,cfg["tagline"],17,MUTED)
    positions=[(25,165),(810,165),(25,675),(810,675),(25,1185),(810,1185)]
    for p,(x,y) in zip(paths,positions):
        c.image(Path(p).name,x,y,765,478)
    c.save(ROOT/key/"00_concept_sheet.svg")

def make_routes():
    c=Canvas(1800,1370)
    c.rect(0,0,1800,1370,"url(#bg)")
    c.text(45,58,"HOE / ET-P2 / МАРШРУТЫ",18,BRASS,700,spacing=2)
    c.text(45,105,"Четыре потока внутри трёх архитектурных концепций",34,INK,700)
    legends=[("ПАССАЖИРСКИЙ",WARM,"arrowGold"),("ГРУЗОВОЙ","#c47b55","arrowRust"),("СЛУЖЕБНЫЙ","#69b5c0","arrowBlue"),("ЭВАКУАЦИОННЫЙ","#9aba7a","arrowGreen")]
    for i,(name,col,mark) in enumerate(legends):
        x=70+i*425; c.line(x,148,x+65,148,col,5,marker=mark); c.text(x+82,155,name,16,col,700)
    for idx,(key,cfg) in enumerate(VARIANTS.items()):
        ox=45+idx*590; oy=215
        c.text(ox,195,f"{cfg['code']} / {cfg['short']}",23,BRASS,700)
        c.rect(ox,oy,535,865,"#152228","#506064",2,8)
        c.add(f'<g transform="translate({ox+45},{oy+35})">')
        c.poly([(45,510),(45,210),(100,120),(170,80),(360,80),(425,120),(455,210),(455,510)],"#26383c",BRASS,4)
        for y in [450,330,210]: c.line(55,y,445,y,"#917e58",5)
        c.text(5,465,"L0",15,MUTED,700); c.text(5,345,"L1",15,MUTED,700); c.text(5,225,"L2",15,MUTED,700); c.text(5,100,"L3",15,MUTED,700)
        if key=="01_industrial":
            c.line(105,390,400,390,WARM,6,marker="arrowGold")
            c.line(100,485,400,485,"#c47b55",6,marker="arrowRust")
            c.line(85,445,85,150,"#69b5c0",5,marker="arrowBlue")
            c.line(420,445,420,150,"#9aba7a",5,marker="arrowGreen")
            c.line(130,275,370,275,WARM,5,marker="arrowGold")
            notes=["Главная улица отделена от машин","Груз идёт по нижнему хребту","Персонал: левый технический ствол","Эвакуация: правый ствол + L0"]
        elif key=="02_vertical":
            c.line(250,475,250,390,WARM,6,marker="arrowGold")
            c.path('M250,390 Q140,330 250,270 Q360,210 250,145',"none",WARM,6,'marker-end="url(#arrowGold)"')
            c.line(95,485,390,485,"#c47b55",6,marker="arrowRust")
            c.line(80,450,80,140,"#69b5c0",5,marker="arrowBlue")
            c.line(420,450,420,140,"#9aba7a",5,marker="arrowGreen")
            notes=["Атриум — главный пассажирский ориентир","Груз не пересекает парадную лестницу","Служебные ядра по краям секции","Два внешних эвакуационных марша"]
        else:
            c.line(115,390,395,390,WARM,6,marker="arrowGold")
            c.line(105,485,400,485,"#c47b55",6,marker="arrowRust")
            c.line(100,450,100,145,"#69b5c0",5,marker="arrowBlue")
            c.line(405,450,405,145,"#9aba7a",5,marker="arrowGreen")
            c.path('M150,390 L150,275 L350,275 L350,390',"none",WARM,5,'marker-end="url(#arrowGold)"')
            notes=["Пассажиры: улица + верхняя галерея","Груз: отдельный L0 и подъёмники","Службы: левый ствол и технический пояс","Эвакуация: два независимых ствола"]
        for x in [100,420]:
            for y in [165,275,390]:
                c.line(x,y,x,y+30,"#a3a38c",2)
                c.line(x-12,y+30,x+12,y+30,"#a3a38c",2)
        human(c,260,445,1.2)
        c.add('</g>')
        for j,note in enumerate(notes):
            c.circle(ox+28,oy+630+j*48,4,legends[j][1]); c.text(ox+45,oy+636+j*48,note,16,INK)
        c.text(ox+20,oy+840,"Схема потоков, не планировочный допуск",13,MUTED)
    c.save(ROOT/"et_p2_routes.svg")

def make_comparison():
    c=Canvas(1800,1430)
    c.rect(0,0,1800,1430,"url(#bg)")
    c.text(45,55,"HOE / ET-P2 / СРАВНЕНИЕ",18,BRASS,700,spacing=2)
    c.text(45,103,"Три архитектурных направления Вечного Состава",35,INK,700)
    desc={
        "01_industrial":("Сильная механика и производственная правдоподобность","Риск монотонности; меньше больших атриумов","СРЕДНЯЯ / ВЫСОКАЯ"),
        "02_vertical":("Максимальный городской масштаб и навигация по атриумам","Сложный силуэт, свет, стриминг и динамический габарит","ОЧЕНЬ ВЫСОКАЯ"),
        "03_hybrid":("Читаемая голова, разнообразные районы, сбалансированный город","Требует строгой модульной дисциплины","ВЫСОКАЯ")
    }
    for idx,(key,cfg) in enumerate(VARIANTS.items()):
        x=35+idx*590
        c.image(f"{key}/04_perspective.svg",x,145,560,350)
        c.text(x+12,535,f"{cfg['code']} / {cfg['name']}",22,BRASS,700)
        c.text(x+12,575,desc[key][0],16,INK)
        c.text(x+12,608,desc[key][1],16,MUTED)
        c.text(x+12,645,"UNREAL: "+desc[key][2],16,CYAN,700)
    c.line(45,700,1755,700,BRASS,2)
    rows=[
        ("Архитектурная доминанта","Машинный хребет","Вертикальные атриумы","Переход машины в город"),
        ("Силуэт","Низкий, ритм труб","Высокий, купола и террасы","Ступенчатый, несколько центров"),
        ("Типовая улица","Производственная","Атриумная","Торгово-общественная"),
        ("Фасады","Цеха и технические пояса","Галереи, башни, балконы","Районные семейства"),
        ("Главный риск","Однообразие длины","Перегрузка и стоимость сцены","Баланс уникальности и повторов"),
        ("Рекомендация","Сохранить тягу и цеха","Сохранить атриумы выборочно","ОСНОВА ДЛЯ ДАЛЬНЕЙШЕГО АРТА")
    ]
    xs=[60,510,940,1370]
    for x,t in zip(xs,["КРИТЕРИЙ","A / ЛАЙНЕР","B / ГОРОД","C / ГИБРИД"]): c.text(x,745,t,16,BRASS,700)
    for r,row in enumerate(rows):
        y=795+r*82
        c.rect(45,y-30,1710,68,"#1c2a2f" if r%2==0 else "#142127","none",rx=4)
        for x,t in zip(xs,row): c.text(x,y+5,t,16,INK if r<5 else (WARM if x==1370 else INK),700 if r==5 else 400)
    c.text(60,1330,"Рекомендован C: он сохраняет уникальную паровую голову и даёт городу разные архитектурные районы.",21,WARM,700)
    c.text(60,1370,"Все габариты, число палуб и сложность UE подлежат отдельной технической проверке.",16,MUTED)
    c.save(ROOT/"et_p2_comparison.svg")

def main():
    all_svg=[]
    for key,cfg in VARIANTS.items():
        funcs=[draw_side,draw_front,draw_top,draw_perspective,draw_interior,draw_section]
        names=["01_side","02_front","03_top","04_perspective","05_interior","06_section"]
        paths=[]
        for fn,name in zip(funcs,names):
            p=ROOT/key/(name+".svg"); fn(key,cfg).save(p); paths.append(p); all_svg.append(p)
        sheet=ROOT/key/"00_concept_sheet.svg"; make_sheet(key,cfg,paths); all_svg.append(sheet)
    routes=ROOT/"et_p2_routes.svg"; make_routes(); all_svg.append(routes)
    comparison=ROOT/"et_p2_comparison.svg"; make_comparison(); all_svg.append(comparison)
    print(f"SVG generated: {len(all_svg)}")

if __name__ == "__main__":
    main()
