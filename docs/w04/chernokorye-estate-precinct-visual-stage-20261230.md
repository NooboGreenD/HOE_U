# Upper estate precinct: reversible visual stage

Candidate-only. Existing four manor actors, three 18m wall runs, protected StreetSpline_Test2 and all prior lower city actors remain unchanged. No finished interiors, lift or gate claim. No terrain alteration.

Five independently selectable features in C1 local metres:
- Forecourt (X−53.90..14, Y±12): restrained pale pavers, two contrasting ribbons define open axis, small stone plinths at distant corners, temporary three riser visual porch tie ends beyond manor geometry. Keep central clear, no road closure.
- ServiceYard (X−47.4..6,Y25..56): cobbled apron and side-wing tie, two modest hipped shelters (16×8 and13×8m), small service boxes in rear. Left wing true asset ends X−47.86, 0.46m nominal gap kept. Real service connection later.
- Guardhouse (X9.4..23.6,Y23..33.6): separate modest ashlar pavilion (roof8m), no square keep; porch and central ground aperture, not finished interior.
- TrainingCourt (X−8..14,Y−31..−15): open native-ground rectangle, paver perimeter, 3 visual timber training dummies. Stops before old road at X17–18.
- PrivateGarden (X−42..−18,Y−61..−34): cross walk, four low stone planter borders, four exact existing SM_W05_Sapling meshes reusing verified asset and rooting on actual ground. No orange placeholder shrubs or new shared material.

Source: tools/ue-editor/assemble_chernokorye_estate_precinct_visual.py SHA 26BEEA7EC3DED3E2CFA64F9CCBAA7B38671B714877C0759E5C769C2B53BF211F. AST PASS. Static isolated geometry envelope check all five exact with positive component box sizes. Forecourt z−.075..+.92m, service−.1..+5.9m, guardhouse−.1..+8m, training−.075..+2.05m, garden−.075..+.33m. Actual material/geometry not yet imported.

Fresh detailed current cliff+estate survey must pass and be exact current map SHA. Assembly repeats every footprint actual Landscape-only top/terrain probe (nominal ≤1m pitch) and checks exact saved manor true asset bounds despite NoCollision. Any occupied/unsupported zone fails closed before mutation; optional feature subset only explicitly selected. PREVIEW temporary actor create/remove, SAVE requires actual exact previous preview proof and explicit authorization, full old/new actor+component diff, only MAP + exact new mesh packages, READBACK exact saved full core/extra and geometry/collision. All new actors are distinctly TEMP VISUAL ONLY NoCollision. Existing shared tree meshes/materials are reused read-only. Independent root-compatible core/extra output for subsequent lower city stages.

## Later richer manor façade variant

Do not replace the current visible four volumes yet. The accepted aerial silhouette is asymmetrical: high long rear hall, lower forecourt pavilion, unequal left service and right garden wings. Use separate art modules with each true current asset envelope/pivot unchanged at this stage, and true interior aperture requirements later.

Prefer:
1. A monumental worn ashlar plinth and 2–3 large window bay rhythms, sculpted arch surrounds and carved capitals; avoid dense uniform grid windows of temporary blockout.
2. A deeper central portico with physically distinct entry staircase/landings, decorated pediment or carved heraldic panel (original heraldry), metal balcony rails. Maintain exact front axial courtyard.
3. Distinct multi-pitch slate volumes: tall GreatHall roof with dormers and elegant lantern, lower Pavilion roof with cross-gable, left wing service roofs/chimneys vs right garden wing gallery and larger lit windows. No fortress crenellations on residence roofs; walls handle defense.
4. Actual material PBR and restrained bronze/iron decorative details, separate trims and stone courses. True door/arcade volumes and interiors planned by authored data rather than false opaque box.

Produce V2 separate source meshes/materials and a verified independent art test map first. Keep exact current candidate blockout intact until user approves full art swap; no simultaneous overlap or mutation of accepted gameplay scene.
