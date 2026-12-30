# River section output — stage design / verification checklist

This is the optional streamed-output pass on the previously validated Forgebox river source. It does not replace the authored spline or any accepted map/asset. Current source stage (not a test-result claim): standalone section actor, editor authoring helper, native test and isolated WP fixture scripts prepared.

## Data contract

- Source remains `AHOERiverSplineActor` with its exact spline, authored elevations, interpolation tangents, width/depth point scales, profile and cumulative UV datum. Runtime geometry uses the validated source mesh plan, not independently resampled child splines.
- `FHOERiverSectionMath::Slice` partitions original rows by a configurable **maximum** interval length (10–1000m, normal choice 100–250m, default 200m in editor API). Adjacent actors duplicate only the boundary vertex row; triangles are sliced without overlap. Every row retains the original UV0/UV1, vertex color, tangent and normal, so reverse flow and grade-derived rapids remain continuous across joins. No coordinates are re-fit. Each object's local origin is a source midpoint station; actor transform restores authored absolute datum.
- `AHOERiverSectionActor` persists native 3 water + 5 bank/bed procedural mesh sections. Only bank/bed optional complex-as-simple collision; no water collider or source actor reference. The GUID and section integer are metadata values, not hard references. Spatially loaded flags are enabled and HLOD is intentionally disabled for unsupported procedural mesh baking. No new runtime tick.
- For safe editing, caller explicitly opts into source output disable. The intact source actor becomes editor-only, its two mesh components become invisible and actor collision is off. This prevents doubled geometry/collision. The original source visibility, editor-only and collision flags are stored on section zero. The editor-only restore action removes only the source's generated output and restores those flags. The authored spline/profile never change. The regular Undo path is transactional.
- Rebuild reuses sections by stable source GUID/index, allocates missing before changing existing actors, removes stale tail sections only after installation. Invalid plan/size, duplicate identity, incomplete index set or unavailable materials abort before changing existing output. In WP, editing refuses if **any** river section descriptor is currently unloaded. This intentionally conservative rule prevents creating duplicate actors whose old outputs are elsewhere in the unloaded partition. User loads relevant output in editor first; game streaming remains independent. No landscape mutation.

## Editor API (not yet UI wiring)

`UHOEForgeboxRiverSectionAuthoring::BuildRiverSections(Source, MaxSectionLengthCm, bDisableSourceOutput, Status)`

`UHOEForgeboxRiverSectionAuthoring::ValidateRiverSections(Source, Status)` inspects installed procedural meshes, compares exact UVs and shading data, checks source suppression and section spatial flags.

`UHOEForgeboxRiverSectionAuthoring::RestoreRiverSource(Source, Status)` restores authoring mode and removes only matching generated outputs.

## Acceptance checks still to run in coordinated editor/build slot

1. Native `HOE.Forgebox.River.IndependentSections`: curved 540m variable width/depth, nonzero UV origin, forward & reverse; 200m splits into three, 100m six, exact vertex/UV/normal/tangent/color source equality and no dropped/duplicated triangles. Invalid request leaves previous plan unchanged.
2. New isolated `/Game/HOE/Maps/Forgebox_RiverWPSectionsTest`, 3km route sampled every <=3.5m, 16 200m-bounded section actors. Explicit false opt-in rejects without output. Validate actual installed seams. Rebuild twice preserves identities; resize to 250m keeps first 13 identities and removes stale actors, Undo/Redo restores counts and valid seams. Restore source returns original visibility/collision and exact point/scale/profile state. Final generated output saved to test map only.
3. Reload persisted map, load 17 relevant descriptors (source + 16 sections) for read-only inspection; compare saved actor name/index identities and actual section seams. Actual SIE streaming start→far end→middle→start: far section absent near start, first absent near end, endpoint sections absent in middle, first returns. On each phase loaded section must contain 3/5 PMC sections and real bed collision belongs to generated actor; no authoring source collider. Profile JSON hashes unchanged; restore runtime flags after SIE. Save no unrelated package.

Known current source cap: 2,000 intervals / 2,001 sampled rows and O(n²) fold validation; this sectioner splits an already valid source under that cap. Longer-than-cap authoring needs successive source actors with joined profiles/tangents and cumulative UV origin. There is no automatic broad-world source segmentation, landscape carving, hydrodynamics, HLOD/Nanite baking or replication of dynamic geometry. WP package/cook/live verification remains explicit, not inferred from actor flags alone.
