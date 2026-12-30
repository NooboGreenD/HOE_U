# Forgebox river section output — verified editor/native/World Partition PASS

## Implementation (additive)

- Runtime `HOERiverSectionActor.h/.cpp`, native `HOERiverSectionTests.cpp`; editor `HOEForgeboxRiverSectionAuthoring.h/.cpp`. Editor module explicitly links `ProceduralMeshComponent` (backup of prior Build.cs retained). Existing river actor/accepted 0.27 assets not changed by section feature.
- Slicing uses exact full-source sampled rows, not independent child spline interpolation. Max section length 10–1000m (200m default). Reduplicates only one matching station row at every boundary; triangles cover original intervals exactly. Copies UV0/UV1, vertex colors, normals/tangents, and translates to independent midpoint local actor origin while retaining absolute datum. Generated source GUID/index identity, 3 water + 5 bank/bed PMC sections, spatially loaded, no source actor hard reference. Source mesh/collision suppression is explicit opt-in; source spline/profile untouched. Restore removes only generated actors for that source and restores captured source flags. Transactional update/reuse/Undo/Redo; if any generated WP descriptors unloaded, editor refuses edit instead of silently creating duplicates.
- `HOE.Forgebox.River.IndependentSections` passed within 21/21 full joint native suite, both flow directions with nonzero UV phase, curved varied-width 540m route, 100/200m slice limits, exact vertex/UV/normal/tangent/color source equality and triangle accounting. Bad length rejected without replacing prior plan.

## Real Unreal Editor fixture

Separate `/Game/HOE/Maps/Forgebox_RiverWPSectionsTest`, ~3km gently curved variable-width route, 200m max bound, 16 independent actors. Actual engine check confirmed 15 seams, **0.00000000cm** maximum world-position discrepancy, **0.00000000** UV0/UV1 discrepancy, identical normals/tangents/colors and valid output mesh section counts. No resampling.

- Explicit false opt-in rejected without generating output. Source shape/profile snapshot before and after each operation exact.
- Two repeated 200m builds retain the same 16 actor names/paths (no duplicate). Rebuild 250m bound produces 13 actors, retaining first 13 identity; actual Undo restores 16 and exact seams, Redo restores 13 and exact seams.
- Restore action removes all matching generated output and restores source original collision/mesh visibility; original spline locations, tangents, scales, profile values, length and UV offset equal before snapshot.
- Final 200m output saved to 19 isolated map/external packages only. Editor EXIT0, 13 protected original map/material/config/profile hashes unchanged.
- The first two harness runs stopped at unavailable reflected `WorldPartition.enable_streaming` property and bool+out FString return representation (success returns `str`, not tuple), respectively. The second had already produced the valid 16/15 native seam-check success string. Both EXIT0; no generated packages saved, protected hashes unchanged. Corrected harness uses guarded blank fixture, no native workaround or weakened assertion.

## Separate process reload and actual SIE streaming

Saved WP test map reopened; 17 relevant descriptors (one source plus 16 output actors) loaded for editor inspection. All **16 saved/reloaded internal actor names and indices exactly equal**, installed seams still exact. No rebuild or save invoked in reload/SIE session.

Actual standalone SIE runtime streaming source moved around the 3km route. These are actual loaded runtime actors, not intended cell boundaries:

| Camera location | Loaded section indexes | Bed collision depth below free surface |
|---|---|---:|
| 5m from start | 0,1,2 | 238.574cm |
| 2995m near far end | 13,14,15 | 237.283cm |
| 1500m midpoint | 6,7,8 | 240.687cm |
| 5m again | 0,1,2 | 238.574cm |

Every phase verified real channel collision belongs to generated section actor, water has 3/bed bank 5 mesh sections, distant outputs unload and return on revisit. Source absent from runtime (0 authoring actors), so duplicate source collision/geometry eliminated. SIE exited cleanly, all **34** protected original and fixture package/profile/config hashes unchanged (4 profile JSON explicitly rechecked within SIE), **0 changed play preferences**, no saves. External actor identity equality checked in wrapper from log values.

Logs: `HOE/Saved/Logs/Forgebox_27_RiverWPSections_ReturnAPI_20261229.log`, `Forgebox_27_RiverWPLive_20261229.log`. Scripts `tools/ue-editor/prepare_forgebox_river_wp_sections.py`, `run_forgebox_river_wp_live.py`. Editor panel integration (length, explicit generate/hide source, validate, restore) is staged by shared module owner; enable on next coordinated successful build following this proof. No claims of packaged cooking/runtime replicating editable geometry; current proof actual SIE WP load/unload. Source capacity still 2,001 stations / 2,000 intervals; longer routes need successive source actors or a new longer source authoring system. Section output does not sculpt terrain, implement fluid physics, swim volumes, HLOD/Nanite baking or terrain seam blending.

Separate real Landscape and original-material lookdev proof: `forgebox-river-landscape-lookdev-20261229.md`; prior stable river prototype: `forgebox-river-spline-20261229.md`.
