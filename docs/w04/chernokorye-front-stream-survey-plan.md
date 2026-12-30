# W04 front stream: real Province_West source and terrain reconnaissance (not build approval)

Owner requested small natural stream before lower entrance, flowing into the existing major river, with distinct road and narrow-gauge rail passages only if actual geometry confirms. This is a separate engineering task, not a fictional line on the approved V3 aerial. Preserve existing houses/wall, actual main river, existing rail pilot and reserved formation; no main map edits, no terrain carve in survey.

## Existing real water / source

`West_River_41`, actual saved actor package `/Game/__ExternalActors__/HOE/Maps/Province_West/B/MT/KG7Z24U27BE5YUSGXNA9DM`, static mesh `/Game/HOE/World/West/Watershed/SM_West_River_41`, material `M_WestFlow`, source `HOE/Saved/WestSurface/lines.json` river #41 and `West_River_41.mesh` 22,797 vertices/40,512 triangles, actual previously verified 92 river actors. Source centerline runs 16.013km, head to outlet fall 93.13m. Original authoring `tools/world/west_watershed.py` calculates saved terrain water bands, width from actual old survey and minimum halfwidth19m, 9 across rows, directional UV flow; placement script sets water NoCollision. Hence vertical trace alone cannot verify water; actual transient LOD0 visual triangles must be queried independently of actual Landscape bed. Existing real `W04_DuesBridge` near old local (1041,-1178) aligns with main centerline to3.3cm; protect it. The main river is ~1307.59m from current lower city pilot, ~1283.80m from planned depot, and ~865m from actual quarry-lip anchor: a 100m front creek cannot directly discharge into it without a longer verified tributary corridor. Do not copy proximity from aerial.

Actual old C1 gate frame origin UE cm (-2314473.044,-905127.998,11962.568), yaw102.35445404°. Audit uses that frame, not pilot frame. Exact archived source hashes, actual prior terrain and water triangle rows are in `chernokorye-front-stream-audit.json` SHA F87F72CB96CA3C05EB28A67267726F931AD96D5C0DABF776F81D661EBC35529F, offline `.py` source.

## Two independently measured crossing opportunities — no promised bridge yet

Historic actual regional road source #39 near local X627 and proposed rail control X657–682: physically separate crossing candidates before quarry. Existing 5m actual Province_West prior survey nearest ground:

| candidate | road center source XY m | rail control XY m | separation | rail datum vs nearest real soil |
|---|---|---|---:|---:|
| y≈−140 | (627.671,−140.870) | (657,−140) | 29.342m | +0.620m (2m nearest sample) |
| y≈−170 | (628.656,−171.353) | (660,−170) | 31.373m | **+1.201m** (exact sample) |
| y≈−225 | (631.549,−227.974) | (682,−225) | 50.539m | −.349m (below soil, reject unless route changes) |
| y≈−100 | (626.834,−100.781) | (670,−100) | 43.173m | +.244m (10m nearest sample, weak) |

Prefer probe y≈−170: exact actual terrain at rail (660,−170) −97.45051m vs proposed rail −96.25m, soil at road-nearest (630,−170) −96.67923m. This only proves relative previous ground at sample; bridge underside, design flood level, true bed, abutments, approaches, proposed rail alignment/radius/grade and freight clearance need actual micro-survey. Historic road source #39 is XY only; do not claim a present collision mesh until actual actor/terrain trace identifies it. Nearby historical B102/103, estate fittings/workings/stone geometry must be recorded and not auto removed. Use two separate bridge decks (road width actual carriage/shoulders, narrow rail width/glide), no shared fake slab; keep native road/rail source independently owned, proper abutments outside bank and no flow blocker, real actual physical approach/vehicle tests. For natural creek start aim visually small continuous water, about 2–4m if terrain and discharge support it, not rigid artificial ditch. Water/bed and flood design numbers require actual measurements; no guaranteed depth yet.

## Outlet and downstream issue

Two exact real main-water authored rows, away from DuesBridge:
- West alternative `(620.782969,-1187.525229,Z−102.752398)` old local, water strip width37.99998m, 420.325m from existing bridge.
- Central alternative `(848.706281,-1177.891817,Z−104.102354)`, width38.00004m, 192.294m from bridge.

Existing ring reserve outer envelope X741–1071/Y−519–15; at Y−310 rail proposed endpoint X760 and ring west edge X763: **3m pinch** before 6m rail/ring buffers. Do not route creek through it, carve under foundation or fabricate a third crossing. Coarse saved true Landscape 48m (8m near water) generally slopes east/south, but many bumps/closed pockets and former quarry area require real downstream corridor survey. Possible west-of-ring drainage corridor from X≈530–825/Y−210…−600, then broader X530–1020/Y−600…−1220, not final channel. If natural drainage fails or no two-crossing geometry exists, review alternative alignment / extra engineered passage with owner; keep accepted rail untouched.

## Read-only actual proof plan

`tools/ue-editor/survey_w04_front_stream_readonly.py` SHA BF074F5D60D50C802A1A8CB655F40611240A40C5C92CF51DAB9DA80D803C8817, staged, **not run**. Must explicitly open Province_West outside PIE and root owns editor. `HOE_CHERNOKORYE_REBUILD_AUTHORIZE=1`, `HOE_W04_STREAM_SURVEY_STAGE=front|downstream|confluence|all`. Source hashes verified each run. Default front: actual Landscape grid 5m over X480…720/Y−215…−65, each of 4 distinct road/rail options exact 1m longitudinal/transverse probe strips ±15m and ±8/4m, all first surface and nonland blockers. Downstream: 10m and 20m actual reconnaissance grids around west-of-ring bypass/confluence area. Confluence: two 2m windows centered exact source water rows, visible real DynamicMesh LOD0 triangle ray-equivalent level at source center compared within5cm, actual bed/edge depth every cross-section; NoCollision water never mistaken for terrain. Descriptor records bounded; temporarily load only needed landscape and named/compact obstacle actors, restore exact preexisting loaded names, no saves, no landscape/actor/material changes. Output D time-named JSON.

After exact survey: identify actual continuous **monotone water surface** from natural spring/source to chosen outlet with documented local grade, catchment valley and existing obstacles; must not climb inland, terminate artificially or connect to a lower bed trapped beneath higher confluence. Fine 1m channel stations with full width ±8m, multiple cross-section bed/bank samples, bridge candidate spot microgrid 0.5m, retain absolute station UV and sectional seams, visually irregular banks and natural bed, sediment/stone, localized obstacle wake and aquatic plants only where supported. Forgebox natural river features previously verified in separate QA can be reused opt-in on a copied city/terrain prototype, no automatic carving on main map. Any future cut/fill would be separate explicitly authorized reversible candidate change, not survey. Pass visible continuity/source/flow slope and bridge real collision, dry approaches and protected rail alignment before rollout.
