# Independent Forgebox road profiles — staged source and acceptance plan (29 Dec 2026)

**Status:** isolated C++/test source and fixture prepared; no new road build/editor execution or PASS claim at this checkpoint. Existing city streets, RuralRoad/IndustrialRoad/Footpath presets and accepted main maps remain untouched. Joint build/testing coordinated by standard-rail owner after 0.28 checkpoint.

## Existing audit

The existing `AHOEWorldSplineActor`, `EHOEWorldSplineFamily::{RuralRoad,IndustrialRoad,Footpath}` and editor presets share a repeated/deformed RoadSurface mesh at 400cm spacing with Y scale 1.5/2/.5. Existing `FHOESplineLayer` supports independently scaled layer offsets and optional Landscape-only placement; old `SurveyTerrain` is a bounded centerline surface check. It has no separate physical cobble/gravel/cart/path profile, independent road crown/shoulders, explicit longitudinal UV phase or side-fence data. **Do not change those established families or defaults** (city streets remain another existing workflow).

## New independent authoring contract

`AHOERoadProfileActor`, `FHOERoadProfileMath` and `FHOERoadProfile` are separate from legacy family enum/actor so generic existing tools will not capture or change this new authoring output. Reuse stable `FHOESplineLayer::CountIntervals`, `FHOESplineTerrainMath::Grade`, and the Landscape-only trace blocker-skip convention. Exact road ribbon procedural mesh, independent 3 logical material slots (carriageway, left shoulder, right shoulder; an optional absent shoulder is empty), same shared row normals/UV at material boundaries. No new terrain mutation.

| Preset | Carriageway | Left/right shoulders (each) | Crown slope | Min horizontal bend radius | Max grade |
|---|---:|---:|---:|---:|---:|
| Cobbled intercity | 6.0m | 0.75m | 2.5% | 10m | 12% |
| Rural gravel | 4.5m | 0.50m | 3.0% | 7.5m | 15% |
| Dirt cart road | 3.2m | 0.35m | 3.5% | 5m | 18% |
| Footpath | 1.2m | 0.20m | 2.0% | 2m | 30% |

All are editable independent widths, shoulders each 0–500cm, crown and shoulder slopes, sample/UV tile length, profile bend/grade and optional fence left/right. Spline point scale Y varies width and shoulders; actor/component scale unit, actor upright, open nonclosed source spline. Authored spline Z is crown apex. In fitted mode, the center ray reads only actual Landscape and sets crown apex = landscape center + clearance + physical crown rise, so level-ground lane edges retain requested clearance. Optional shoulder-edge fit targets real Landscape at each enabled outer shoulder with a bounded shoulder slope; reject missing/oversteep rather than snapping onto props or deforming road lane. `SurveyRoad(true)` reads the original authored datum; `false` reads fitted geometry. Three samples per station (crown and outer shoulders), explicit missing mask and signed clearance; no automatic cut/fill/sculpt. Placement validates all samples before replacing last valid geometry, with finite limits, grade/radius checks, folded quad and self-overlap rejection. Default road collision uses native complex-as-simple static ribbon. Road camber remains physical; no auto terrain flattening. On sideways steep Landscape, survey/fit may require user editing the authored route; no hidden terrain alteration.

UV0 U=(cumulative datum + authored spline distance)/longitudinal tile, V=physical transverse centimeters/tile. UV1.x normalized lateral coordinate ±1 at lane edges, UV1.y shoulder fraction; vertex masks also expose edge/shoulder for future material details. This supports width variation without stretching aggregate by total road width.

Optional side fences: separate globally phased vertical post and X-axis panel instances. Cumulative datum sets global lattice; panel from consecutive post bases (pitch follows actual grade, X scale to native panel span). Fence at shoulder outer edge plus configurable 0–150cm outset; ground datum at outer edge, no extra terrain sculpt. Optional fence collision defaults off, depends on actual mesh collision art. Missing required fence meshes reject enabled-fence build, preserve old output. Source and fence counts bounded (2,001 sampled rows, 6,000 fence pieces).

## Exact section data

Native pure `FHOERoadProfileMath::Slice` partitions already validated full-plan station rows into adjustable maximum length (10–1000m; intended editor choices 100–250m, default 200m). Uses the same whole-source shared row once at each adjacent end; copies all positions/normals/tangents/UV/color, local midpoint datum; no resampling. Triangles cover each source interval exactly once. Fence ownership half-open by cumulative lattice distance (posts) or panel midpoint; final part includes terminal boundary. This proves output data continuity; **separate persistent runtime section actor/editor transactional split UI and actual WP load/unload still need implementation/verification** if requested after checkpoint. For longer source than sample cap, author successive connected sources with cumulative UV/fence origin; no automatic source stitching yet.

## Art contract (independent of mechanics)

Assets proposed `/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles/`. Tileable BaseColor sRGB, NormalDX, ORM linear (R AO, G Roughness, B Metallic), seamless two axes, 1024–2048px. Cobble ~2m tile, natural uneven 12–25cm individual stones; gravel ~1.5–2m tile, 2–6cm aggregate; dirt ~2m tile, no fixed-width ruts baked in (use lateral normalized mask separately); worn footpath earth/grass edge texture ~1.5m. Separate shoulder gravel/silt/worn edge material, no curb/fence baked into surface. Artist can provide different material variants. Avoid changing existing assets.

Optional short fence post about 75cm height, 12cm-wide, bottom XY centered origin. Panel separate X native span 200cm, start origin first post *ground datum* x=0, end x=200, Y centered, modeled top/bottom rails at documented heights relative ground, no integrated posts. This allows global repeat span and independent rotation/grade, neutral visual material. Set actual imported native length and proper pivots. Mechanical fixture can verify exact HISM transforms with temporary cube proxies removed before saving; do not confuse that with final fence art.

## Files and planned acceptance

New runtime files only `Public/HOERoadProfileActor.h`, `Private/HOERoadProfileActor.cpp`, `Private/HOERoadProfileMath.cpp`, `Private/HOERoadProfileTests.cpp`. No shared enum/module edits. Native tests `HOE.Forgebox.Road.CrossSectionAndTerrain` and `HOE.Forgebox.Road.SectionContinuity` (4 profiles, asymmetric/absent shoulders, physical crown/UV, strict missing/oversteep fit rejection, grade/radius/fold logic, 540m section slice with exact source attributes and triangle/fence coverage, seam post ownership exactly once).

Isolated fixture script `tools/ue-editor/prepare_forgebox_road_profiles_test.py` (syntax checked only at stage): new synthetic `/Game/HOE/Maps/Forgebox_RoadProfilesTest`, 2-component 253×127 sample Landscape, four 108m curved routes with variable point width and independent shoulders; verified engine PMC collision vs actual Landscape, positive terrain-only surveys, lane edge clearance/crown, repeated rebuild, raised blocking prop ignored, missing ground rejects while last valid local mesh remains, temporary optional fence HISM count/transform and remove proxies, actual width Undo/Redo, hash all 32,131 saved Landscape height samples unchanged. Add optional art if available but no effect on mechanical acceptance. Only new map/layer packages saved, actual overview shot. No PIE/profile usage in this editor fixture. After authoring, separate read-only reload if slot permits.

Do not infer source compile, native run, actual road fit, UI or WP proof from this design/staged source. First coordinated native/build checkpoint then actual isolated test; retain 0.28 rail/river/fortress protections. Remaining longer-road section actors/editor actions and actual WP test are separate, not claimed.
