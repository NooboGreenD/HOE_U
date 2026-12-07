#!/usr/bin/env python3
"""Label backgrounds (cartouches) for region / province / district names, in the province-tile style.

Input : tools/map-labels/work/raw/<name>.png  (AI renders on solid magenta #FF00FF)
Output: docs/assets/ui/labels/
  label-<name>.png                 RGBA, magenta keyed out (soft alpha + de-spill), trimmed
  province/label-province-<ID>.png province plate tinted to the province colour from provinces.json
                                   (E* = imperial plate, W* = torn-parchment plate)
  labels.json                      sizes + safe text box (fraction of width/height) per label
  preview_labels.jpg               all label types with sample names
  preview_map_labels.jpg           labels placed on the stitched province map

Run from repo root:  python3 tools/map-labels/make_labels.py
If work/raw/ is absent (it is not stored in Git), the keyed labels, province plates and labels.json
already in docs/assets/ui/labels/ are kept as is and only the two previews are rebuilt.
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RAW = 'tools/map-labels/work/raw/'
OUT = 'docs/assets/ui/labels/'
PROV = 'docs/assets/maps/provinces/'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
INK = (52, 38, 28)
MAXW = 768

# name -> (safe text box as fractions x0,y0,x1,y1 of the trimmed image, ink colour)
SPEC = {
    'region-east':           ((0.20, 0.40, 0.80, 0.80), INK),
    'region-west':           ((0.17, 0.24, 0.83, 0.80), INK),
    'province-plate':        ((0.14, 0.22, 0.86, 0.78), INK),
    'province-plate-west':   ((0.14, 0.20, 0.86, 0.78), INK),
    'district-ribbon':       ((0.27, 0.24, 0.73, 0.54), INK),
    'district-station-sign': ((0.22, 0.24, 0.78, 0.76), INK),
    'zone-banner-east':      ((0.15, 0.22, 0.85, 0.80), INK),
    'zone-banner-west':      ((0.15, 0.22, 0.85, 0.82), INK),
    'risk-seam':             ((0.18, 0.22, 0.86, 0.78), (226, 214, 196)),
}


def key_magenta(path):
    a = np.array(Image.open(path).convert('RGB')).astype(np.float32)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    m = (R + B) / 2 - G                      # magenta-ness: ~255 on key, <=0 on paper/ink/cyan
    alpha = 1 - np.clip((m - 4) / (130 - 4), 0, 1)
    alpha[(np.minimum(R, B) < 90)] = 1       # dark ink / veins never keyed
    # keep only the largest opaque blob (+ things touching it) — removes stray specks
    from scipy import ndimage as ndi
    solid = alpha > 0.5
    lab, n = ndi.label(ndi.binary_closing(solid, iterations=2))
    if n > 1:
        sizes = ndi.sum(np.ones_like(lab), lab, range(n + 1)); sizes[0] = 0
        keep = sizes >= sizes.max() * 0.02
        alpha *= keep[lab]
    alpha = ndi.gaussian_filter(alpha, 0.6)
    # de-spill: C = a*F + (1-a)*M  ->  F
    M = np.array([255, 0, 255], np.float32)
    aa = np.clip(alpha, 1e-3, 1)[..., None]
    F = np.clip((a - (1 - aa) * M) / aa, 0, 255)
    F = np.where(alpha[..., None] > 0.98, a, F)
    # residual pink spill (soft watercolour fades into the key): pull R/B down toward G
    ex = np.clip(np.minimum(F[..., 0], F[..., 2]) - F[..., 1] - 4, 0, None)
    F[..., 0] -= ex * 0.6; F[..., 2] -= ex * 0.6
    rgba = np.dstack([F, alpha * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    im = im.crop((max(0, bb[0] - 6), max(0, bb[1] - 6), min(im.width, bb[2] + 6), min(im.height, bb[3] + 6)))
    if im.width > MAXW:
        im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
    return im


def tint(im, color, strength=0.85):
    a = np.array(im).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3]
    lum = rgb.mean(2)
    sel = (al > 200) & (lum > np.percentile(lum[al > 200], 55))
    delta = np.array(color, np.float32) - np.median(rgb[sel], 0)
    w = np.clip((lum - 110) / 120, 0, 1)[..., None]
    rgb = np.clip(rgb + w * delta * strength, 0, 255)
    return Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), 'RGBA')


def fit_text(draw, text, box, max_size):
    x0, y0, x1, y1 = box
    size = max_size
    while size > 8:
        f = ImageFont.truetype(FONT, size)
        l, t, r, b = draw.textbbox((0, 0), text, font=f)
        if r - l <= x1 - x0 and b - t <= y1 - y0:
            return f, (x0 + (x1 - x0 - (r - l)) / 2 - l, y0 + (y1 - y0 - (b - t)) / 2 - t)
        size -= 2
    return ImageFont.truetype(FONT, 8), (x0, y0)


def render(name, text, width, color=None, im_cache={}):
    im = im_cache.get(name) or Image.open(OUT + f'label-{name}.png')
    im_cache[name] = im
    if color is not None:
        im = tint(im, color)
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    box, ink = SPEC[name]
    bx = (box[0] * im.width, box[1] * im.height, box[2] * im.width, box[3] * im.height)
    d = ImageDraw.Draw(im)
    f, pos = fit_text(d, text, bx, int((bx[3] - bx[1]) * 0.5))
    d.text(pos, text, font=f, fill=ink)
    return im


def main():
    man = json.load(open(PROV + 'provinces.json'))
    if os.path.isdir(RAW):
        build_labels(man)
    else:
        print('no', RAW, '- keeping existing labels, rebuilding previews only')
    previews(man)


def build_labels(man):
    os.makedirs(OUT + 'province', exist_ok=True)
    meta = {}
    for name in SPEC:
        im = key_magenta(RAW + name + '.png')
        im.save(OUT + f'label-{name}.png', optimize=True)
        meta[name] = dict(file=f'label-{name}.png', size_px=list(im.size), text_box=SPEC[name][0], ink=SPEC[name][1])
        print(name, im.size)

    plates = {'E': Image.open(OUT + 'label-province-plate.png'), 'W': Image.open(OUT + 'label-province-plate-west.png')}
    meta['province'] = {}
    for p in man['provinces']:
        base = plates[p['id'][0]]
        im = tint(base, p['color'])
        im = im.resize((384, round(im.height * 384 / im.width)), Image.LANCZOS)
        fn = f"province/label-province-{p['id']}.png"
        im.save(OUT + fn, optimize=True)
        meta['province'][p['id']] = dict(file=fn, color=p['color'],
                                         base='province-plate' if p['id'][0] == 'E' else 'province-plate-west')
    json.dump(meta, open(OUT + 'labels.json', 'w'), ensure_ascii=False, indent=1)


def previews(man):
    # --- preview 1: every label type with a sample name
    samples = [('region-east', 'Держава Колёс', None), ('region-west', 'Дикобережье', None),
               ('province-plate', 'Мглистая Пристань', [183, 225, 216]),
               ('province-plate-west', 'Пепельный бор', [232, 215, 198]),
               ('district-ribbon', 'Подмостки', None), ('district-station-sign', 'Бор-Пассаж', None),
               ('zone-banner-east', 'Валт · Железные Врата', None), ('zone-banner-west', 'Капище Углей', None),
               ('risk-seam', 'Шов', None)]
    tiles = [render(n, t, 700 if 'banner' not in n else 1440, c) for n, t, c in samples]
    W = 1480; pad = 20
    rows = [[0, 1], [2, 3], [4, 5], [6], [7], [8]]
    H = sum(max(tiles[i].height for i in r) + pad for r in rows) + pad
    sheet = Image.new('RGB', (W, H), (226, 220, 204))
    paper = np.array(sheet).astype(np.float32)
    paper += np.random.default_rng(1).normal(0, 4, paper.shape)
    sheet = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8))
    y = pad
    for r in rows:
        x = (W - sum(tiles[i].width for i in r) - pad * (len(r) - 1)) // 2
        for i in r:
            sheet.paste(tiles[i], (x, y), tiles[i]); x += tiles[i].width + pad
        y += max(tiles[i].height for i in r) + pad
    sheet.save(OUT + 'preview_labels.jpg', quality=88)

    # --- preview 2: on the stitched map (preview_stitched is the 6172x3116 canvas scaled to 2057 wide)
    base = Image.open(PROV + 'preview_stitched.jpg').convert('RGB')
    sc = base.width / man['canvas_px'][0]
    ids = {p['id']: p for p in man['provinces']}
    def center(pid):
        p = ids[pid]; S = man['scale']          # cx/cy = mask centroid in ref-04 px
        return p['cx'] * S * sc, p['cy'] * S * sc
    def put(im, cx, cy):
        base.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)
    # province plates: code on every province (no canon names except the ones below)
    canon = {'W01': 'Веерная Тайга', 'W02': 'Мостовые Горы', 'W03': 'Угольный Край', 'W04': 'Засевье', 'W05': 'Пепельный бор', 'W06': 'Лиловая Прибрежь',
             'E09': 'Мглистая Пристань', 'E06': 'Око', 'E10': 'Валт'}
    # W06 is tiny on the map: its plate sits in the sea to the south-west, not over the province
    WIDTH = {'W06': 140}
    SHIFT = {'W06': (-62, 50)}
    for pid, p in ids.items():
        name = 'province-plate' if pid[0] == 'E' else 'province-plate-west'
        txt = canon.get(pid, pid)
        im = render(name, txt, WIDTH.get(pid, 112 if pid in canon else 84), p['color'])
        cx, cy = center(pid)
        dx, dy = SHIFT.get(pid, (0, 0))
        put(im, cx + dx, cy + dy)
    put(render('region-west', 'Дикобережье', 330), 420, 150)
    put(render('region-east', 'Держава Колёс', 360), 1470, 80)
    put(render('district-station-sign', 'Бор-Пассаж', 130), center('W05')[0] - 40, center('W05')[1] + 55)
    # W06 harbour town (semicircular mole, SE corner of the W06 tile — see ref-40, 06 §3.10)
    w6 = ids['W06']; S = man['scale']
    hx = (w6['offset_px'][0] + 0.80 * w6['size_px'][0]) * sc
    hy = (w6['offset_px'][1] + 0.86 * w6['size_px'][1]) * sc
    put(render('district-station-sign', 'Полукружье', 92), hx + 58, hy + 14)
    put(render('district-ribbon', 'Подмостки', 150), center('E10')[0] + 10, center('E10')[1] + 60)
    put(render('risk-seam', 'Шов', 120), 1060, 860)
    base.save(OUT + 'preview_map_labels.jpg', quality=88)


if __name__ == '__main__':
    main()
