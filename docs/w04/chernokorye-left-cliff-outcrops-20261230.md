# Left cliff: localized visual stone formations

Source-only design based on the original 735-actor actual survey; candidate terrain unchanged. Six carefully grouped reserves on left (positive C1 Y) crest/rock side, outside measured lift station/approach, old road, future gate, estate, shaft and current midcity spine. Actual map SHA1852CAA5...; fresh survey D/LeftCliffRockCatalog-20261230_051755.json SHA CD2545A574A50CA6B09F0C470796BE7DF11228C5FD877DF230498E445C7AC601. All 1158 probes Landscape-only, no missing/occupied points. Exact current scene surveyed again before placement.

| Reserve | C1 XY m | radius m | actual terrain Z range m |
|---|---:|---:|---:|
| CrestMajor | 43,83 | 7 | -23.49..-5.23 |
| CrestJoint | 52,94 | 5.5 | -35.13..-26.42 |
| CrestScree | 59,104 | 4.5 | -38.20..-36.32 |
| LeftCombMajor | 72,105 | 7 | -40.46..-38.32 |
| LeftCombJoint | 85,114 | 5.5 | -40.22..-37.48 |
| LeftCombScree | 100,124 | 5 | -38.49..-35.88 |

Actual legacy asset audit proves no usable direct broad-cliff insert: RimCliff400×584×120m; CrownCrags1120×647×162m; OreFaultstone279×469×198m; old composite arbitrary pivot. Ashwood rock A/B64/42 triangles, tiny low-poly. Artist RiverBankArt Boulder1.114×.954×.968m, Shelf1.482×.904×.434m, neutral granite/slate 1280 triangles each; use as subsidiary scree only, limited uniform2.2–2.7×.

Two authored fractured slope-following groups, six ribs total, three each, source 13 angular fracture faces ×8 tiers, 624 triangles/group. Ground is sampled at every actual ring XY, base ring embedded .65m exactly, upper rings protrude only 3.8–6.6m, lean into measured local uphill slope, deterministic broad geological strata. Existing neutral artist granite/slate and W04 damp stone reused; no new shared material, terrain edit, or random landscape scattering. Four small existing scree actors near ends, each actual mesh bounds/scale footprints and terrain embed checked. All TEMP VISUAL ONLY NoCollision actors, outside current gameplay; no giant fake lift/cave.

First actual 744 preflight correctly stopped before creating geometry because fourth reused low Slate Shelf would be buried on its uphill edge: local terrain range −37.571..−36.588m, computed top−36.737m. Owner-authorized narrow retry substitutes taller neutral Boulder at same center, modest uniform2.2×, identical support/embedding criteria.

Source scripts:
- tools/ue-editor/survey_chernokorye_left_cliff_rock_catalog.py SHA D3DAB0BF53FB7A1B663114914CEDDBD18F7473660501AABECA9105EF1FC7FC22
- tools/ue-editor/assemble_chernokorye_left_cliff_outcrops_visual.py SHA 34D6331F2E74A93AF5394D9387BF663F9F6F420257F54E7AE77E707423110F49
- D/run_c1_left_cliff_rock_stage.ps1 SHA169FCE362D8B9F64EA33E91DFF3BB79601A637353F91A8BDEAF50F436B22826A; delayed Python SHAE20A1CA4045605A6CBED11AB901130A163EC34F5329D865A1F35CB98AB163DFF.

AST/static coarse reserve checks PASS. Strict existing actor core/extra and protective hashes; separate explicit SAVE and actual exact independent reload. New assets only /Game/.../RebuildPilot/LeftCliffVisualV1/SM_W04_LeftCliff_{CrestSpur,LeftComb}; six new labels C1_LeftCliff_TEMP_{CrestSpur,LeftComb,Scree1,Scree2,Scree3,Scree4}. No accepted map outside named candidate changes. Later higher visual art may use authored surface blend near rock feet after actual screenshot review; don't disguise geometric uncertainty with arbitrary huge meshes.
