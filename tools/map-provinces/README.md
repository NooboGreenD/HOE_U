# Pipeline: province map tiles from ref-04

Output: `docs/assets/maps/provinces/` (RGBA tiles + `provinces.json` + `province_ids.png` + `stitch_provinces.py`).

Order (run from repo root; scratch dir `tools/map-provinces/work/` is git-ignored):

1. Put the original `ref-04-world-map-two-continents.png` to `work/ref04.png`.
2. `seg2.py 3` → initial colour-region labels (`work/labels.npy`).
3. `seg3.py` → splits merged greens, fills lakes (`work/labels2.npy`).
4. `prep.py` → final IDs W01…/E01… (`work/labels_final.npy`, `work/manifest.json`, AI inputs `work/prov_in/*.png`, ×4).
5. `fixlabels.py` → closes thin non-land gaps between provinces (`work/labels_final2.npy`).
6. `make_inputs_magenta.py` → `work/prov_in_mag/<ID>.png` (outside = solid magenta #FF00FF). Generate stylised tile per province from it (v1 used `work/prov_in/`, worse outline fidelity) → `work/prov_out/<ID>.png` (image model, prompt: keep outline, antique atlas style, outside flat).
7. `assemble.py` → masks at ×4 (smooth, exact partition), registers AI output, fills edge mismatches, writes tiles + manifest + preview.

`labels_1x.npz` — committed copy of `work/labels_final2.npy` (uint8, 0 = sea, 1…21 = order in provinces.json):
`np.save('tools/map-provinces/work/labels_final2.npy', np.load('tools/map-provinces/labels_1x.npz')['labels'])`.
