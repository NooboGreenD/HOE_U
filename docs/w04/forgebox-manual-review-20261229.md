# Forgebox 0.29.0 — ручная обкатка и очередь следующей итерации (29.12.2026)

Owner inspected six isolated maps (fortress, narrow rail, standard steam, standard turnout, river, road) in live Unreal. All safe PIE sessions stopped cleanly, 4 persistence records unchanged; no main map edits. The manual results below supersede any overly broad interpretation of earlier automated tests. No fix is claimed until actually built and validated.

## Accepted / keep
- Fortress tower entry, outer shape, smoothly bent showcase wall, brick texture and pass-through looked good. Tight-course residual 5.64 m instead of 6.10 m is a separate QA case; no visual fold confirmed on showcase.
- Narrow driving, traction, correct rotation of wheels, switch movement and stop on conflicting switch direction verified manually. Standard steering/motion and turnout movement/proceed verified. Standard wheel rotation visibly backwards both locomotive and wagons.
- River fast flow is visually distinct from calm; preserve that character. Four road profiles broadly acceptable, but art primitive.

## Fortress
- Stair surfaces and transition bridges/platforms look untextured in towers; gate brick-like stairs visually indistinguishable from masonry. Unified large cut stone blocks on all stairs, straight tower stair and lands/deck; wooden/metal accents permitted, existing rail/metal unchanged.
- Shimmer at roof stair exit (both sides) and gate-to-wall parapet exit; confirm coplanar overlap before cutting only offending visible faces. Entry into tower accepted; don't alter it. No full repaint.
- New variation map with tower + gate, several gentle left/right control points and small up/down changes, inspect internal traversal, texture, seam. Existing showcase preserved. Earlier exact tight-case note: `forgebox-fortress-gate-stair-qa-20261229.md`.
- Wall work in separate candidate BP and modules, no changes to accepted maps. Staged: `tools/art/forgebox/fortress_tower_gate_detail/04_StairStonePrep/`.

## Rail common
- Full-consist collision, query body collision remains when parked/attached. Standard loco currently blocks, narrow body currently does not; preserve real openings, physical roof/deck/floor. Separate rail transport envelope from walkable body, no false own-consist blocker. Transactional proposed movement checks every wagon and lead; stop whole chain if blocked, no shove or clipping, reverse and forward curves. Manual reattach currently possible only after backing away from wagon. Creep and visible ready when real gap correct; no auto attach. Test detach→drive away→reverse approach→walk outside→E reattach, no teleport, don't displace parked car before allowed link.
- Separate actual visible link between pin/ring nodes, synchronized with actual coupling, remove when disconnected. Standard buffer heads travel 5–8 cm visually for shunt readiness, distinct locked link, no change to physical spacing. Narrow and standard own hardware/scale.
- Narrow rotating wooden disk approximately R3.20m, Z10cm below railhead, walkable throughout (fixed/rim support), avoid collision with rails/rod rig, don't rotate until character clear. Test approaching normal cab entry, walking around and board after turn; no teleport or invisible distant interaction.
- Narrow 2-seat passenger wagon: actual floor/stairs/openings, E open two entry bars, close, independently sit, ride; automatic safe gate closing before motion, refuse movement if obstructed, no opening/standing at speed; attached and detached, local/dedicated with two passengers.
- Full-size passengers day+compartment real accessible doorways, walls/floor/roof and seats. Mail and boxcar functional hinged/sliding doors and walkable interiors. Separate station/loading platform for current high entry. Hook uses simple Pawn/Visibility real mesh collision (not UShapeComponent), add roof traversal/hook proof, no fictitious roof on open wagons; avoid gangway hazard until validated.
- Standard wheels only: signed spin correction all axle pairs and rods each direction; narrow correct. Test contact direction, not magnitude-only. Added standard locomotive saddle, supports/steam chest/frame, isolated additive mesh preserve original dimensions/pivots, verified actual Blender render pending UE.
- Turnout: narrow crossing art fixed frog/flangeway planned, preserve already working switch graph. Both widths signals red blocked, dark teal-blue allowed (not green), separate pointer actual branch, occupied status HUD (not log only), release guards entire tail; visible boundary markers per 22m narrow and 35m standard zones; large standard signs. Distinguish occupancy locks from passage. Standard optional keeper hut at safe distance; automatic headlamp based on existing world clock, L manual test override, narrow unchanged.
- Future ordinary automated timetable: after manual systems complete, brake on approach to turnout, NPC keeper switches by route, separate residence/shift hut; changes on lore-defined no-transport days. Keep future autonomy outside this iteration; ET20/Eternal Train unchanged.

## Water
- Natural material and depth appearance, eliminate synthetic dark/blue edges and hard bank transition/gap, irregular asymmetric width/levels and natural bed hills, scour/pools/riffles. Continuous steep→flat route with local flow/foam. Stones partially embed, actual footprint support and natural clusters, no floating.
- Local wakes/foam for real water-intersecting rock/tree, not CFD. Submerged plants root anchored, flow-driven sway, foam only sufficiently emergent obstacles. Legacy trapezoid optional for artificial channel. No main landscape sculpt.
- Full detailed plan `forgebox-river-natural-lookdev-transition-plan.md`.

## Roads
- Natural contact and soft edges, no hovering; validate dirt profile/camber/ruts and variation, 30°/60° smooth turns, texture and grade. No edits to existing Landscape/old roads.
- Cobble fence BOTH sides optional, ~100m runs with spaces, not blocking junctions, support post by terrain. Cobble decorative metal lamp (stone base), gravel simpler utility, dirt lower rustic wood, footpaths unlit; configurable interval.
- Same/different material T/X/Y junctions and width transitions, trim arms and own patch; no overlapping meshes, collision continuity, WP section owner. Separate QA route.
- Full detailed plan `forgebox-road-natural-qa-junction-plan.md`.

## Sequencing/safety
Rail gameplay owns exclusive UE/UBT first; wall and standard art produce isolated assets and river/road source isolated classes, no shared builds or simultaneous Blender. Before editing save baseline; rail backup `D:\HOEForgeboxBuilds\Forgebox_029_BeforeRailManualQA` (390 SHA files). As of 16:58 UTC, C 1193 MiB freed safely/reversibly by moving 530.1 MiB old Temp to `D:\HOEForgeboxBuilds\OS_Temp_Recovery_20261229` with manifest (26 locked/skipped); D 32.0GiB, E 20.82GiB. No more cleanup unless requested. Override TEMP/TMP per process to D/E, keep DDC on D, avoid C<1 GiB. Main/release assets, profile, driver, UE5.9, old C cache, Git unchanged. All new fixes require actual engine validation and separate snapshots.

After this iteration the next major project milestone is assembling Чернокорье to accepted reference to prove the complete Forgebox tooling in a real city, then further gameplay/world filling. No speculative city alterations until next stage.