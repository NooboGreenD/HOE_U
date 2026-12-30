# Independent Forgebox road profiles — actual 0.28 native/editor/reload/SIE proof

**Map:** `/Game/HOE/Maps/Forgebox_RoadProfilesTest`. Separate source actor and new synthetic Landscape; no changes to legacy road families, accepted city streets, main maps, river/fortress/rail baselines or player data. See staged design `forgebox-road-profiles-design-20261229.md` for exact profile/UV/terrain contract. Road UI not yet exposed at this point; prospective persistent WP sections separate proof.

## Native and actual editor tests

Joint exact 0.28 build compiled new actor and native math; full Forgebox automation **24/24 PASS**, including `HOE.Forgebox.Road.CrossSectionAndTerrain` and `SectionContinuity`. Four 108m actual authored/terrain-fitted routes on a newly created 2-component 253×127 sample Landscape:

| Profile | Variable carriageway width | Stations | Positive Landscape hits | Mesh slots | Max grade |
|---|---:|---:|---:|---:|---:|
| Cobbled intercity | 5.49–6.51m | 97 | 291 | 3 | 2.11% |
| Rural gravel | 4.12–4.88m | 97 | 291 | 2 (right shoulder absent) | 2.11% |
| Dirt cart road | 2.93–3.47m | 97 | 291 | 3 | 2.11% |
| Footpath | 1.10–1.30m | 157 | 471 | 1 (both shoulders absent) | 2.35% |

- **1344** actual positive Landscape-only survey hits, zero missing. Actual carriageway collision center matches fitted crown datum ≤0.000011cm, lane edges near ±92% halfwidth >2cm above real synthetic ground. Crown apex includes physical camber so it does not sink lane edges into flat ground. Authoring datum and fitted survey remain separate; no terrain fitting by prop collision or automatic terrain sculpt.
- Rebuild twice stable; temporary raised blocking cube ignored in native terrain fit; extending spline into no Landscape explicitly rejected, prior generated mesh/collision retained at original position; source restored. Actual road width transaction Undo/Redo passed.
- Exact artist physical fence import and HISM placement: **54 posts +53 panels** on left side only, correct globally phased lattice and actual panel transform endpoint error `1.1368683772161603e-13cm`. Visual fence collision off. Artist socket art intended straight joints; real gently curved test demonstrates center endpoints, not a proof of physically precise sockets on all tight bends. No right fence or city street changes.
- Ground audit 2 components, no missing/shared edge mismatches. **All 32,131 saved Landscape height samples** SHA256 `ecfcb4dee048e53c026f5c4962e89f69466c6d795e15392b8f491949cd8a32af`, unchanged after all operations. Actual editor save + captures EXIT0, **74/74** protected prior test maps/river materials/config/profile hashes unchanged.
- Separate read-only saved map reload then isolated standalone SIE (GameModeBase): all four road mesh slot counts/material assignments, fence HISM meshes/counts/endpoints persisted; 1344 hits zero missing in both editor and SIE, actual crown collision ≤0.000009cm. Same Landscape hash after reload, all **56/56** protected existing+fixture/art/config/profile hashes unchanged, 4 profile JSON unchanged in SIE, 0 changed play prefs, clean EXIT0.

## Artist road kit

Source `tools/art/forgebox/road_profiles_art/` (original artist Blender/source and references). Five original 1024² PBR families Paving, Gravel, Ruts, Path, Shoulder (15 maps, physical 2m repeat, no fixed-width ruts). New content `/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles/`: five materials Cobble/Gravel/Dirt/Footpath/Shoulder, 15 textures, three fence meshes PostA/B and Rail. Fence imported +X native span 0..200cm, post dimensions 12×12×75cm, min/max bounds and pivots exact to ≤0.000018cm; triangle counts PostA/B 540, rail108. Artist fence wood preview procedural only; assigned existing original neutral `M_RiverBankArt_Drift` material read-only. First importer run deliberately rejected measured +Y rail orientation at yaw90 before saving assets; corrected yaw0 with same strict bounds, no earlier asset packages persisted, protected74/74 unchanged. Actual import succeeded.

Fixture uses physical 200cm UV repeat for all five road art tiles; defaults remain adjustable in profile source; width changes do not stretch texture tile. Existing old terrain material read-only. Actual UE captures:

`HOE/Saved/Screenshots/WindowsEditor/Forgebox_28_RoadProfiles_Overview_20261229.png`, `_CobbleFence_20261229.png`, `_Gravel_20261229.png`, `_DirtPath_20261229.png`.

Visual QA: distinct cobble, light coarse gravel, warm dirt, narrow path, separate shoulders and wooden fence; no glaring placeholders. White centerline is editor spline guide, thin edge shadow is intentional 5cm terrain clearance. Technical authoring fixture rather than final production terrain composition; material edge/weather/wear blend and detailed cart ruts later.

Source and scripts: files listed in `forgebox-road-profiles-design-20261229.md`; `tools/ue-editor/import_forgebox_road_profiles_art.py`, `prepare_forgebox_road_profiles_test.py`, `run_forgebox_road_profiles_reload_live.py`. Logs `HOE/Saved/Logs/Forgebox_28_RoadProfiles_ArtAxisRetry_20261229.log`, `Forgebox_28_RoadProfiles_ReloadSIE_20261229.log`.

Native `FHOERoadProfileMath::Slice` exact row/UV/normal/fence ownership test already passes. Persistent independent road section actors, editor transactional split/restore and actual WP streaming planned separately for 0.29; this normal road fixture remains verified even if future WP/optional UI changes are deferred.
