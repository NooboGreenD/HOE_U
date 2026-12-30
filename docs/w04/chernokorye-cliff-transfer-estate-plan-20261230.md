# C1 Чернокорье: final hillside transfer and upper estate reserve

Source-only design, not placement authorization. Coordinates are upper C1 local metres, +X downhill, +Y left industrial, −Y garden. Current saved four-volume manor map SHA 40014C950ACE2486A626FC5D8653E4CD76131E67601B7A2E66299E616A167E15 (458 actors). Preserve accepted lower streets, houses, wall sections, manor, and exact old StreetSpline_Test2. No finished gameplay claim.

## Actual grade constraint

Actual current survey D/ActualCorridor-20261230_042927.json SHA 0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC (454 actors, unchanged terrain after manor placement), broad5m grid 6283/6283 valid. Foothill arrival (140,90) is ground−41.546m; crest goal X40..60/Y−25..30, ground ≥−2m. Eight-neighbour centre routing on only actual Landscape top points cannot reach crest at12/18/22/25% raw grade limits. First 30% solution has 45 grid points/253.1m, max28.6%, around right hillside Y−65..−25. This is **screening only**: grids do not establish widths, turn radii, crossfall, retaining edges, stair support or actual accessibility. The direct 151.16m cliff reconnaissance has actual 123.28% maximum raw grade; not a road.

## Recommended compact incline lift, with public pedestrian approaches

A left industrial-influenced incline cable carriage, not a normal railway/cart lane. Prefer rail-like visual supports integrated into rock, relatively low sectional piers instead of a giant unsupported tower. Mechanical equipment later, separate from ordinary and narrow-gauge rail networks. It can provide access for citizens and supply handcarts, without implying an actual working lift yet.

* Lower station centre (105,75), coarse actual terrain−42.17m, planned nominal deck ground+1m ≈−41.17m.
* Upper station centre (50,55), coarse actual terrain−2.33m, planned nominal deck ≈−1.33m.
* Plan58.52m, vertical rise39.84m, diagonal70.79m, 68.1% incline. Screened straight line at equal +1m endpoints over bilinear current coarse grid has center clearance +0.57..8.3m. **Not dense actual clearance, no verified footings or source geometry.**
* Lower station reserve X100..110/Y70..80; six candidate support grids at incline stations8/16/24/32/40/48m, offsets ±1.2m along and ±1.4m across. New actual dense terrain and collision first. Reject any below-grade deck or obstruction rather than scale/offset whole structure blindly.
* Lower foot route: (140,90)→(140,85)→(140,80)→(140,75)→(140,70)→(135,70)→(130,70)→(125,70)→(120,65)→(120,60)→(115,65)→(110,70)→(105,75). Coarse length68.3m; actual 5m-grid center cap12%; dense crossfall and landing engineering unknown. Provide local stepped terraces where required, 2m–3m guarded corridor, no cart certification.
* Upper station reserve X46..54/Y51..59 north of unplaced civic hall envelope (X42.885..67.115/Y16.845..39.96, service bridge and steps to Y48). Candidate crest ties via north / west / service-side surveyed separately; none presently certified or authorized. Keep 3m clearance from hall's planned future geometry, do not place a fake connection through the future gate tower. Direct public access from existing StreetSpline_Test2 must be resolved at actual old road control points. Future front gate still blocked and not saved.
* Right hillside 253m stair/switchback remains scenic backup; ~40m climb implies about240 risers at0.167m purely arithmetic, plus landings/support; prohibit a single long flight. For a walking grade≤8%, 40m rise needs ≥500m horizontal travel, and many hillside steps cannot be made universally accessible without lift. No automatic route generation from coarse path.

## Upper estate districts (separate reserves, no mass fill)

Already saved four manor visual-only parts, central pavilion ridge22.36m, Great Hall ridge40m, asymmetric wings ridge31.2/27.1. Existing former survey before new rear walls/temporary manor found old road in PrivateForecourt and ExerciseCourt east edges. New exact dense proof should include actual NoCollision manor assets' bounds, not only collision traces.

| Place | Local reserve X/Y m | Intended organization |
|---|---|---|
| Ceremonial forecourt | X−52..14 / Y−12..12 | Broad open axial stone court, maintain clear pavilion door tie X−55..−47/Y±4, no old road hits expected beyond x20. Separate service and public access. |
| Service yard | X−42..10 / Y25..56 | Left wing service link X−48..−42/Y25..49, small outbuildings/stables eventually, mostly unobstructed apron. |
| Guardhouse | X8..25 / Y22..35 | Modest independent 17×13m reserve near future arrival; not a square keep. |
| Exercise/training court | X−8..14 / Y−31..−15 | 22×16m open court; reject road-clipping, old occupied hits x17–18 excluded. |
| Private garden | X−42..−18 / Y−61..−34 | Asymmetric small garden, link from right wing X−51..−42/Y−42..−30; preserve accepted southern wall and view. |
| Public civic approach | X36..60 / Y−5..17 | Future public approach only; exact front gate and road relationships unresolved. |

Do not place anything within old road or future gate/tower footprint without current verified route. Existing 18m wall runs 01/02/03 are separate; no widening or straight closure across old road. Upper civic hall exact assets and aligned foundation are independent future stage; avoid conflict with its measured southern public approach, northern service bridge/stair and upper lift station.

## Next actual stage read-only runner

tools/ue-editor/survey_chernokorye_cliff_transfer_estate.py SHA ABA5DA4E5DB09591C8884F6AC12303C50AC2ADE0F7A57DBC6DB11643A13C910A; AST PASS. Env HOE_C1_CLIFF_SURVEY=1, HOE_C1_CLIFF_MAP candidate, HOE_C1_CLIFF_REPORT unused D checkpoint path, HOE_C1_CLIFF_EXPECTED_SHA256 current exact, HOE_C1_CLIFF_EXPECTED_ACTORS current exact. Run only on exclusive editor slot, delayed 8s after actual world load. Survey19 boxes, incline0.5m×7 cross offsets, six exact footing grids, lower route0.75m, alternate stair1.5m, three upper connections0.5m. Checks actual old road spline controls and real saved manor actor transforms/asset/AABBs. Existing map hash and actor labels must remain exact. No geometry spawn, map save, Blueprint change or Play. All final placement decisions require actual probe report and independent preflight; user wants coherent hillside structure without moving accepted anchors.
