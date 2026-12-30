# C1 Upper Civic Hall, precise first candidate and support survey (29 Dec)

**Scope:** source-only; no UE or Blender launch, geometry/map/terrain unchanged. Design candidate outside the baron's private forecourt; not permission to place or import. Use post-sandbox-removal actual read-only survey from isolated city map. User wants substantial civic architecture and actual traversal, not a rescaled shell.

## Evidence and location choice

- Actual `upper_manor_after_sandbox_removal.json`: all 19 parcels terrain exact versus prior survey; old copied sandbox wall's 75 top hits gone; actual source of candidate map no new broad terrain edits. U1Left rectangle X45..60/Y12..43 has all32 terrain/top clear, ground -4.928..-0.032m. Its 15m X depth cannot fit even the rotated 22m shell. U1Right 17m depth, U2 and U3 right/left 8–20m depth also fail one dimension. The flat large manor/forecourt/service/garden parcels are available physically but already reserved for the private baron estate; do not substitute unrelated civic hall or block ceremonial axis.
- Asset source manifest and verified frozen nine FBX: shell 23.6 ×22.0m, full component envelope approximately 24.23×22.955m (Trim and FloorsStairs exceed shell), roof top18.06m. Separate Shell/FloorsStairs/Glass/Roof/Trim/StairGuards and three door meshes with hinge pivots. Source opening, gallery depth and stairs verification exists; actual UE import/collision is separate. No scale reduction.
- For extension X42..68, historical archive `HOE/Saved/Zasevye/castle_grid.json` 5m top sampling gives Landscape entries over the selected bounds. At actual overlapping U1 grid coordinates archival values are consistent with actual ground; beyond the current 15m live parcel this is planning evidence ONLY. Downhill X65/Y40 ~-8.47m, X70/Y40 ~-14.08m. Do not treat archive interpolation as live terrain/collision.

## Proposed exact rigid hall location (pending dense actual survey)

C1 origin X55/Y28.5/Z+0.30m; world UE cm (-2318433.81900513,-900365.145946297,11992.5675211719). Use yaw102.35445404052739°, scale1,1,1. Source-to-UE orientation established by shared importer is x+, y-, z+, cm100. Consequently SOURCE +Y public gallery faces C1 -Y toward civic spine; no extra 180° yaw. Place all common-pivot parts at actor origin, door hinge locations transformed separately from manifest (do not duplicate pivot offsets). Source floor heights +0.20,+4.65,+8.60 → C1 +0.50,+4.95,+8.90. Highest roof C1 +18.36m, subordinate to future upper fortress tower +36.56m and manor ridge proposed +40–41m.

Complete envelope C1 X42.885..67.115 / Y16.845..39.960; nominal shell X43.2..66.8 / Y17.5..39.5. Trim projects beyond main shell along X and public Y. Exact source-part transformed envelopes including 3 hinge pivots are in staged survey output, not inferred from shell-only size.

Public gallery center X55/Y17.5, door threshold X55/Y20.71, floor Z+0.50. Public apron reserve X51..59/Y14..17.5, dedicated route to spine Y0..14. At sampled X55/Y12 ground -0.59m; floor +0.50 requires rise ~1.09m from that measured point. Main public spine at X55 was proposed floor ~-1m; actual approach level yet to measure. A straight 1:12 run for 1.5m rise would need 18m + landings, not available in 17.5m direct corridor, so provide separate stepped path (max ~0.18m risers, ≥0.31m treads), and switchback/ramp only if live grid and route clear. Do not auto-spawn blocking stair or claim level access without capsule tests. Public opening source width2.5/height2.85, gallery 3.40m depth to public aperture; verify actual source-correct door hinge and walkable threshold.

Service door center X63.15/Y39.5, pivot shifted source hinge X+7.57 / Y-10.84 / Z0.2 into C1 X62.57/Y39.34/Z0.50. Reserve landing X61.5..65.5/Y39.5..42.5 and elevated 3m wide uphill access approximately X44.3..63.15/Y39.5..42.5 at public floor elevation. A direct unguarded back step would drop several metres, so keep service egress gated until coherent independently supported gallery/return/stairs. Distinct from industrial ore route (lower Y+ side); game capsule clearance ≥70×180cm plus landing guard and door swing test.

## Support design without terrain change, provisional quantities

A -2.5m hall datum would bury the uphill facade/shell in ground near 0m, requiring terrain cuts not authorized. Instead keep hall origin Z+0.30, public ground floor+0.50, shell base Z+0.30. Preserve terrain, create separately supported sectional stone plinth/arcaded undercroft. Source floor bottom reaches Z+0.2443; a foundation slab top must not intrude into walk surface, and may deliberately contact structural bearing underside but must not introduce coplanar visible floor. No solid slab filling cliffs. High end shallow bearing plinth, intermediate terraced arcade/retaining piers, low end taller open arches with buttressed footing and accessible service landing/walk; do not invent structural engineering signoff. All supports must be individually grounded on measured Landscape with conservative footing overlap, no collision-swept path through service or public access, no floating blocks.

Planning point grid 5 columns X44.2,50,56,62,65.8; 5 rows Y18.5,23.5,28.5,33.5,37.8; survey each centre + 4 pad corners (1.5m square), not automatic final structural grid. Approximate archival bilinear height in metres from ground to origin +0.30:

|Y/X|44.2|50|56|62|65.8|
|---|---:|---:|---:|---:|---:|
|18.5|0.33|0.50|1.38|3.72|6.10|
|23.5|0.34|0.51|1.51|3.96|6.59|
|28.5|0.37|0.56|1.73|4.42|7.28|
|33.5|0.39|0.71|2.03|5.02|8.23|
|37.8|0.43|0.84|2.42|5.79|9.18|

Full envelope corner terrain estimates: X42.885/Y16.845 -0.02; X42.885/Y39.96 -0.12; X67.115/Y16.845 -7.09; X67.115/Y39.96 -10.83m. Raised design is credible only with measured sectional supports/undercroft, potentially up to 11m high. If live foundation bottom/arch openings/clearance fail, use new smaller civic building type on current ledges instead of shrinking this source or filling the cliff. No fake unsupported building in candidate.

## Non-overlap and future wall reservation

Manor ceremonial court X-47..24/Y±12 and gate frontage X36/Y0 are independent. Future ordinary fortress wall face at X36+3.84=39.84 based on 0.30 core width, hall closest Trim edge X42.885 → **3.045m nominal corridor**. Proposed actual structural shell edge X43.2 →3.36m from ordinary face. This is not a gate projection clearance test: fixed gate transition along Y to ±18.7 and mandatory tower +52.1m. Hall public edge Y16.845 overlaps transition longitudinally, although offset X; positive tower nearest hall back edge 12.14m along Y. Need actual 18m gate and ordinary tower generated geometry bounds/sweeps before final assembly; if projection violates 3m usable route or structural envelope, revise hall X/Y/shape before placing, not gate/tower spacing or art scaling. Wall reserved X31.5..42.85/Y0..55.5 gets actual terrain/top survey; never accept center distance alone. Gate x36 remains unblocked; no change to sealed segment01 (-99,-63)→(-36,-78) on opposite side. All future foundation and stairs exclusive candidate scope with existing actors unchanged.

## Read-only survey ready

`tools/ue-editor/survey_chernokorye_upper_civic_hall_parcel.py` AST pass, SHA256 9462F1B91F189CD63D694630789379E99FEA6C7EAD9EB333083C8A8AB659F939.
Requires `HOE_CHERNOKORYE_CIVIC_SURVEY_AUTHORIZED=1`, `HOE_CHERNOKORYE_CIVIC_SURVEY_MAP=/Game/HOE/Maps/Chernokorye_RebuildCandidate`, `HOE_CHERNOKORYE_CIVIC_SURVEY_REPORT` new absolute D output. Root owns editor launch. Tests exact loaded candidate, old sandbox wall absent, verified first 18m segment present, all nine frozen FBX source hashes; read-only Landscape/top and real actor labels:
- Expanded Hall edge X42.4..67.6/Y16.3..40.5, <=1m grid;
- Public approach X51..59/Y0..17.5 <=1m grid;
- Service return X43..65.6/Y39.4..43 <=1m grid;
- Future wall/gate reservation X31.5..42.85/Y0..55.5 <=2m grid;
- 25 support positions, 125 pad rays, nine keypoint traces, all transformed source part and pivot bounds. No map save/change/place.

Acceptance after survey: every terrain probe present, no current actor conflict in actual envelope, no burial/floating platform, all pads individually designed based on measured support elevations, public and service threshold routes planned against existing street/terrain, actual gate geometry reservation still explicit. Subsequent isolated candidate assembly must demonstrate 70×180 capsule access public/service doors, floors and stairs, roof/guard clearance, no preexisting asset/map changes. First proof could be isolated flat fixture with actual imported civic shell before real terrain placement, because the current U1 parcel does not fit until engineered extension is measured.
