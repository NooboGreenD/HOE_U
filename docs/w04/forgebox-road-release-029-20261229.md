# HOE Forgebox 0.29.0 — verified independent road profiles and World Partition sections
2026-12-29

## Editor workflow
The new section **Roads - independent profile generator (0.29)** is separate from unchanged city/legacy RuralRoad/IndustrialRoad/Footpath controls. Choose Cobbled intercity road (6 m carriageway), Rural gravel road (4.5 m), Dirt cart road (3.2 m), Narrow footpath (1.2 m). Generated assets have correct surface and shoulder materials, 2 m UV tiling, collision and preassigned optional fence modules. Default authored crown datum; fences off. Edit PathSpline points and Profile values in Details; use per-point Y scale for variable width. Set TerrainFit only when desired: LandscapeCenter or LandscapeCenterAndShoulderEdges; no Landscape sculpting. Read-only survey reports actual Landscape hits and cut/fill with prop traces ignored. Reject invalid width, grade, curvature, overlaps/folds and missing terrain while retaining last valid mesh.

To section a valid source in a large World Partition map: select only the original road actor; choose length (default 200 m, 10–1000 allowed; 100–250 recommended), then explicitly press Build sections (hide source meshes / disable source collision). Validate selected road sections. Edit original spline/profile and rebuild sections when needed; Restore removes only its outputs and reinstates source geometry and collision. Sectioned actor must be edited with all associated descriptors loaded; otherwise refuses. No main map changes. Road section source may remain editor-only and editable while generated road actors independently stream. Source cap 2001 stations; for longer plans use independently authored consecutive sources and cumulative UV datum. 

## Actual evidence before activation
- Standalone 4×108 m road fixture: 1344 Landscape hits, zero missing samples, real crown collision error <=0.000011 cm, lane-edge clearance >2 cm, 54 posts/53 rails on cobbled sample, fence endpoint mismatch near floating-point zero, road widths/materials and all 32,131 terrain samples unchanged. Reload and actual SIE passed; original persisted profile JSON unchanged.
- 3 km road WP fixture: 16 independent actors, 15 seams exact world-position/UV zero, all row attributes/index topology matched, 1504 unique posts/1503 gap-free rails, exact HISM transforms. Idempotent identity, stale source reject, resize Undo/Redo, explicit restore, saved reload. Actual SIE streaming [0,1,2] -> [13,14,15] -> [6,7,8] -> [0,1,2] with distant unload and return, crown traces zero cm error. Source absent from runtime. 
- Native suite 24/24 passed on staged 0.28.0 before panel activation. 
- Final version 0.29.0 compiled cleanly 6/6. Final native suite 24/24, EXIT 0.
- Real panel backend invoked using editor Python (same UFUNCTION as Slate buttons), all four presets at supplied location, correct widths, exact material and fence modules, default fences off, 195 actual Landscape survey hits, explicit refusal when source suppression not opted into, actual split/validate/restore. Original four actors and exact 32,131 heights unchanged. Actual SIE guard rejected create. Session EXIT 0, 33 protected hashes unchanged, 0 play preference changes. 
- Actual UI button callbacks wired to verified backend; no claim of manual mouse click or human usability testing.

## Files
Maps: /Game/HOE/Maps/Forgebox_RoadProfilesTest, /Game/HOE/Maps/Forgebox_RoadWPSectionsTest.
RoadProfiles art: /Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles.
Sources: HOERoadProfileActor, HOERoadProfileMath, HOERoadSectionActor, HOEForgeboxRoadSectionAuthoring; independent of old family code. 
Reports: forgebox-road-profiles-design-20261229.md, forgebox-road-profiles-verified-20261229.md, forgebox-road-sections-verified-20261229.md.
Log files: Forgebox_29_RoadRelease_JointNative_20261229.log, Forgebox_29_RoadPanelBackend_20261229.log, previous 0.28 fixture logs.
Screenshots: HOE/Saved/Screenshots/WindowsEditor/Forgebox_28_RoadProfiles_{Overview,CobbleFence,Gravel,DirtPath}_20261229.png. 
Remaining art is an independent functional and modular first pass, not final cinematic roadside scenery. Landscape carving, ditch/drainage simulation, and continuous network intersections remain future explicit tasks.

## Final 0.29 regressions and closure
- R479 narrow driver actual: board, 45 km/h, reverse, obstruction, blocked exit, safe exit and reboard passed; safe previous profile unchanged. Exit 0.
- Standard turnout saved safe manual smoke passed. Exit 0; original four Play preference values restored exactly. 33 protected hashes unchanged across these two sessions.
- Previous river WP actual saved reload: 16 actors, 15 exact seams, runtime stream phases start/far/mid/start, source absent. Exit 0.
- Fortress saved showcase reload: 23 actors, detailed towers/gate/compat landing and 4 scuppers, correct weathered cores/LOD parapet, physical deck support. Exit 0. River and fortress combined 73 protected hashes unchanged, 0 preference differences.
- Only dedicated test maps/road assets created; no accepted main map, legacy profiles, Eternal Train, cache deletion, Git commit/push or user profile changes.
- Backup: D:/HOEForgeboxBuilds/Forgebox_029_VerifiedRoads_20261229 (complete plugin source, descriptor, Win64 plugin editor binaries/symbols, new road maps + external packages, authored art, test scripts, reports, screenshots and logs; SHA256 manifest).
