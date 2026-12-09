#!/usr/bin/env python3
"""Атлас мира: схема 21 провинции в километрах. Отсюда генераторы карт берут, что где лежит.

Источник: docs/assets/maps/provinces/provinces.json и tools/map-provinces/labels_1x.npz (геометрия ref-04).
  python tools/world/world_atlas.py            пересобрать docs/world_atlas.json
Из скрипта:
  atlas = Atlas(); atlas.province_at(1173.7, 1437.5) -> "W05"
  atlas.to_world("Province_Ashwood", x_cm, y_cm) -> километры мира

Оси: X на восток, Y на юг, начало в северо-западном углу карты. Так же направлены X и Y на картах UE.
Нужна только стандартная библиотека.
"""
import ast
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "world_atlas.json")

# Длинная сторона карты равна 4000 км (решение D6). Масштаб одинаков по обеим осям, чтобы не искажать очертания.
WORLD_LENGTH_KM = 4000.0

# Биом провинции. canon: совпадают и текст docs/02, docs/06, и знаки на карте; draft: предположение, решает владелец.
BIOMES = {
    "W05": ("Пепельный бор", "canon", "хвойный лес, печи-курни, смоляные ямы, узел путей"),
    "W03": ("Капище Углей", "canon", "город со шпилем над озером"),
    "E09": ("Туманные марши и Мглистая Пристань", "canon", "порт на западном берегу, болота, путь на восток"),
    "E10": ("Валт", "canon", "столица, к которой сходятся дороги"),
    "E06": ("Око", "canon", "центральное озеро континента"),
    "E12": ("Степь Колесниц", "canon", "мельницы, курганы, кратеры"),
    "E13": ("Шов", "canon", "разлом на юго-восток"),
    "W01": ("Кайма ржавых дюн", "draft", "север Дикобережья, гряды у берега"),
    "W04": ("Грибные низины", "draft", "юго-запад, три Осколка с корнями, топи"),
    "E15": ("Сады (юг Шва)", "draft", "крайний юг, гряды и вышки"),
}

# Где карты UE стоят в мире: точка карты ref-04 (в её пикселях), которой соответствует начало координат карты UE.
# W05: узел путей у посёлка, точка (503, 430) тайла W05.png.
ANCHORS = {"Province_Ashwood": ("W05", ((1308 + 503) / 4.0, (1788 + 430) / 4.0))}


def load_labels(path):
    """Массив uint8 из .npz без numpy: (байты, ширина, высота)."""
    raw = zipfile.ZipFile(path).read("labels.npy")
    if raw[:6] != b"\x93NUMPY":
        raise ValueError("не .npy: " + path)
    wide = raw[6] >= 2
    start = 12 if wide else 10
    size = int.from_bytes(raw[8:start], "little")
    head = ast.literal_eval(raw[start:start + size].decode("latin1"))
    if head["descr"] != "|u1" or head["fortran_order"]:
        raise ValueError("ожидался uint8 построчно: %s" % head)
    h, w = head["shape"]
    return raw[start + size:], w, h


class Atlas:
    def __init__(self, root=ROOT):
        with open(os.path.join(root, "docs", "assets", "maps", "provinces", "provinces.json"), encoding="utf-8") as f:
            self.source = json.load(f)
        self.labels, self.w, self.h = load_labels(os.path.join(root, "tools", "map-provinces", "labels_1x.npz"))
        if [self.w, self.h] != list(self.source["source_size"]):
            raise ValueError("размеры карты и provinces.json не совпадают")
        self.ids = [p["id"] for p in self.source["provinces"]]
        self.km = WORLD_LENGTH_KM / self.w

    def label(self, px, py):
        return self.labels[py * self.w + px] if 0 <= px < self.w and 0 <= py < self.h else 0

    def province_at(self, x_km, y_km):
        """Код провинции или None, если это море."""
        i = self.label(int(x_km // self.km), int(y_km // self.km))
        return self.ids[i - 1] if i else None

    def to_world(self, level, x_cm, y_cm):
        _, (px, py) = ANCHORS[level]
        return px * self.km + x_cm / 1e5, py * self.km + y_cm / 1e5

    def build(self):
        n = len(self.ids)
        area, box = [0] * (n + 1), [[self.w, self.h, -1, -1] for _ in range(n + 1)]
        near = [dict() for _ in range(n + 1)]
        coast = [0] * (n + 1)
        for y in range(self.h):
            for x in range(self.w):
                a = self.label(x, y)
                if a:
                    b = box[a]
                    area[a] += 1
                    b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)
                for c in (self.label(x + 1, y), self.label(x, y + 1)):
                    if a == c:
                        continue
                    for p, q in ((a, c), (c, a)):
                        if p and q:
                            near[p][q] = near[p].get(q, 0) + 1
                        elif p:
                            coast[p] += 1
        k = self.km
        provinces = []
        for i, src in enumerate(self.source["provinces"], 1):
            name, status, signs = BIOMES.get(src["id"], (None, "open", None))
            b = box[i]
            provinces.append({
                "id": src["id"], "continent": "Дикобережье" if src["id"][0] == "W" else "Колыбель",
                "biome": name, "biome_status": status, "map_signs": signs,
                "area_km2": round(area[i] * k * k), "center_km": [round(src["cx"] * k, 1), round(src["cy"] * k, 1)],
                "bounds_km": [round(v * k, 1) for v in (b[0], b[1], b[2] + 1, b[3] + 1)],
                "coastal": coast[i] > 0,
                # Касание в пару пикселей общей границей не считается.
                "neighbours": [self.ids[j - 1] for j, c in sorted(near[i].items()) if c >= 4],
            })
        levels = {}
        for level, (pid, _) in ANCHORS.items():
            x, y = self.to_world(level, 0, 0)
            if self.province_at(x, y) != pid:
                raise ValueError("%s стоит не в %s" % (level, pid))
            levels[level] = {"province": pid, "origin_km": [round(x, 2), round(y, 2)]}
        return {"axes": "X на восток, Y на юг, километры от северо-западного угла ref-04",
                "size_km": [round(self.w * k, 1), round(self.h * k, 1)], "km_per_map_pixel": round(k, 4),
                "land_km2": round(sum(area) * k * k), "levels": levels, "provinces": provinces}


if __name__ == "__main__":
    data = Atlas(os.environ.get("HOE_ATLAS_ROOT", ROOT)).build()
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("%s: %d провинций, суша %d км2" % (OUT, len(data["provinces"]), data["land_km2"]))
