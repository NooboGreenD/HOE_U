#!/usr/bin/env python3
"""v2 AI inputs: province crop x4, everything outside the province = solid magenta (chroma key)."""
import json, os, sys
import numpy as np
from PIL import Image
W = 'tools/map-provinces/work/'
man = json.load(open(W + 'manifest.json')); S = man['scale']
lab = np.load(W + 'labels_final2.npy'); ref = Image.open(W + 'ref04.png').convert('RGB')
only = set(sys.argv[1:])
os.makedirs(W + 'prov_in_mag', exist_ok=True)
for i, p in enumerate(man['provinces'], 1):
    if only and p['id'] not in only:
        continue
    cx0, cy0, cx1, cy1 = p['crop']; w, h = (cx1 - cx0) * S, (cy1 - cy0) * S
    c = np.array(ref.crop((cx0, cy0, cx1, cy1)).resize((w, h), Image.LANCZOS))
    m = np.kron(lab[cy0:cy1, cx0:cx1] == i, np.ones((S, S), bool))
    c[~m] = [255, 0, 255]
    Image.fromarray(c).save(W + f"prov_in_mag/{p['id']}.png")
    print(p['id'])
