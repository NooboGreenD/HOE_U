# HOE-Forgebox 0.30 — operator workflow and safety

Open Window → HOE-Forgebox, outside Play. The original city roads, family splines, narrow rail, standard rail and old fortress choices remain unchanged. New options are explicit; no existing level is converted automatically.

## Natural roads

1. Spawn one of the four independent Road profiles, then edit its PathSpline in Details.
2. Select exactly the original road actor. `Selected road: natural surface + material (keep existing roadside)` applies that road kind's exact natural material and cross-section without adding fences or lamps. `Selected road: natural surface + preset fences / lamps` explicitly opts into roadside style (cobble fences and measured lamps; gravel/dirt measured lamps; footpath unlit). Per side, interval, gaps, exclusion ranges, optional lights and Landscape fit remain in Details/Profile. No sculpting occurs; choose Terrain Fit as appropriate and Rebuild Road.
3. If this source already has generated sections or a junction, restore originals first. Survey is read-only. Section length is adjustable; Build Sections explicitly hides source mesh and disables collision, Validate/Restore buttons operate only on the chosen original.

## Road junctions

Manually end each arm at a common node. An interior crossing of two continuous splines is **not** a junction; split/prepare endpoints first. Ctrl-select 2–4 valid original road actors, set junction material and trim length (default 10m), and Preview selected endpoint cluster. A single fitted-crown endpoint cluster within 100cm is required. Preview gives the coordinates and Start/End of each selected arm; ambiguity/missing cluster rejects. Build shows an explicit confirmation before suppressing the originals. The Landscape support guard is on, and no terrain sculpt happens. On the generated junction node, Validate or Restore original sources (remove its own outputs only). In World Partition, load relevant road/junction output cells first.

## Natural rivers and aquatic plants

Spawn Stream/Mountain/Wide river normally. Select original active river, use `Selected river: natural bed + verified materials` to explicitly apply dense natural bed and unified water/shallow, verified bed/wet bank/bank materials. Tune width, relief, seed, flow and optional bank crest fit in Details. No terrain sculpt. Remove existing aquatic output before changing bed. Build plants before splitting a river into its render/collision sections. Choose seed, density, and river section length; Build aquatic plants uses the three verified frozen species, validates actual bed contact, and produces only this source's independent sections. Remove plants removes only this river's outputs. Once source is sectioned, restore it before rebuilding plants. Physical rocks/obstacle foam are separate manual lookdev, not automatic detection in this button.

## Fortress

Existing original/detailed options unchanged. Two separate spawn choices are available: stone stair candidate and gate seam candidate. Gate seam class includes verified persistent generated roof-prune construction hook; independent original/detailed and stone-stair-only BP remain preserved. The candidate is not an automatic migration of existing fortress actors. Existing tower/gate apply/restore retains exact dedicated detailed BP guard.

## Rail

Use the guarded test-map launchers documented in `forgebox-rail-manual-qa-20261229.md`, not default Play after stopping guarded session. Real passenger, collision, turnout/turntable, physical links, signals, headlamp and DayCoach hook proof are recorded there. Narrow and standard systems remain separate; ET20/Vechniy Sostav unchanged.

## Verification boundaries

Development Editor Build 6/6 PASS, native Forgebox test suite 29/29 PASS. New shared helper cases are actual editor backend calls (same C++ methods used by panel; not physical mouse clicks); no saved map mutations. See final logs and release checksum manifest. Existing accepted maps and profile files protected throughout. This is a verified Development Editor beta, not a packaged shipping build or exhaustive large-world performance test.
