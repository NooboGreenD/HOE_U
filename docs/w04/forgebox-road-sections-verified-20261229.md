# Forgebox independent road sections — verified 2026-12-29

## Delivered
Road profile source retains the authored spline/profile/settings. New editor-only split operation is explicit: source geometry and source collision become disabled, only this source's generated independent actors are presented; Restore deletes only those actors and restores original flags. No existing city/legacy roads or main maps are changed. Default section length 200 m, adjustable 10–1000 m; typical 100–250 m. Split rows preserve global world-space elevation, per-row widths and crown, UV phase, colors, normals and tangents. Posts/panels assigned once by half-open station ownership, independent actor identity reused on regeneration. Actual stored rows, indices, material and HISM transforms are compared to recomputed full source plan; stale source edits are rejected. Transactional resize/rebuild/restore. WP requires all output descriptors loaded before mutation; otherwise refuse to ensure no duplicate/forgotten outputs.

## Actual verification
- Source map /Game/HOE/Maps/Forgebox_RoadWPSectionsTest, separate 3 km synthetic road authored datum.
- 16 actors at 200 m cap, 15 seams, world-position and UV discrepancies exactly zero; normals, tangents, colors, indices and full source data equal. 1504 unique posts, 1503 unique panels, HISM transforms exact.
- Repeating same build returned same actor identities twice. Stale source width edit rejected; resizing to 250 m creates 13 sections, Undo/Redo 16/13. Explicit restore reinstates source spline/profile/fence counts and original visibility/collision.
- Saved 19 isolated packages. Reload restored 16 actor names/indices, exact data and seams.
- Actual SIE streaming phases [0,1,2] -> [13,14,15] -> [6,7,8] -> [0,1,2]; previous distant section sets became unloaded; returned start sections again loaded. Real trace hits crown with 0 cm error, fence meshes present and no fence collision. Source editor-only actor absent from runtime.
- 56/56 protected hashes during creation; 77/77 during reload/SIE; four persistence JSON unchanged, 0 play preference changes. Both editor processes normal EXIT 0.
- Staged build with 0.28 version, 24/24 joint Forgebox native tests passed. 0.29 activation only after actual proof.

## Evidence
Scripts tools/ue-editor/prepare_forgebox_road_wp_sections.py and run_forgebox_road_wp_live.py.
Logs HOE/Saved/Logs/Forgebox_28_RoadWPSections_20261229.log, Forgebox_28_RoadWPLive_20261229.log, Forgebox_28_RoadSections_JointNative_20261229.log.
Previous 0.28.0 verified rail and standalone road artifacts retained in D:/HOEForgeboxBuilds/Forgebox_028_VerifiedRail_BeforeRoadActivation_20261229 and Forgebox_028_RoadProfiles_Verified_BeforeWP_20261229.

## Constraints / future
No automatic Landscape sculpting, grading or ditch system; read-only landscape center/shoulder trace ignores props by design. Source plans capped at 2001 stations for bounded editing cost; author independent sources for longer routes and align cumulative UV Origin. New terrain fitting only where real Landscape hits valid limits; generation failure retains last valid mesh. Road art is first quality modular pass, not a fully dressed cinematic landscape. Current dedicated fixtures and validated source roads are not new main-world content.
