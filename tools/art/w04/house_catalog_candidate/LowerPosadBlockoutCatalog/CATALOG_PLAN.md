# Lower posad — rapid blockout, not final house catalog

Purpose: user-approved rapid visual urban mass, parcel placement and future replacement by detailed inhabited houses. Separate from accepted A/B/C4/D5 and H07. No mass placement, level writes or UAsset imports here.

| ID | New parcel footprint (m), front × depth | Structural floors | Roof / facade rhythm | Role |
|---|---:|---|---|---|
| E6 NarrowGabledResidence | 7.2×10.4 | 2 | street-facing steep gable, paired upper panes | narrow lived-in infill |
| F7 TallArtisanHome | 8.6×12.8 | 3 | street-facing taller red/slate gable, varied 3/2 window rhythm | taller active craftsman |
| G8 LongCoachHouse | 10.8×13.2 | 2 | asymmetrical catslide, broad 2.70m working bay | larger service/home parcel |
| H9 LowCornerResidence | 11.6×11.6 | 2 | low hipped roof, real exposed +X end windows | end/corner only, expose +X |
| J10 CarriagePassageHouse | 7.6×14.0 | 2 | ridge parallel to street, actual 2.40×2.60m full-depth open ground lane, independent side dwelling | service/courtyard link |
| K11 LowGardenHome | 9.8×11.0 | 1 | low asymmetrical catslide, unoccupied attic | height relief or garden-side parcel |

Common authoritative source datum: horizontal center XY0, ground Z0, front +Y, units meters. UE same proven W04 axis reflection Y=-1, 100 cm/m. Structural footprint exact, no X party overhang, Y eaves +20cm; nominal front/rear pedestrian aperture 1.10×2.24m, finished floor/door threshold +.20m. Ground+each actual floor level separated 3.10m; reserve contiguous 1.28m×~4.98m stair shaft each upper level, 1.10m actual low-detail treads, 17.22cm rise and 26cm tread. Upper floor holes preserved. Attics unoccupied; no fake loft access. J10 actual ground lane has no floor slab under its passage, reaches other courtyard, no false glass/door; confirm real slope after ground survey. 
- Blockout means genuine structural outer wall, visible apertures separate from glazing, basic floor plates and stairs; no completed room partitions, interior furnishings, gameplay proof, final texture/render, roof detail, or final collision. Do not market these as finished houses. Registry stable code/parcel should remain across detail replacement.
- When replacing later, keep actor root, front yaw, exact parcel, floor heights, door pivot/threshold, stair shaft, party-side contract, and source scale 1. If interior requires changed footprint or level, explicitly re-fit parcel and preserve saved access, not invisibly rescale.
- Use matching new stable material variants from StreetLookdev; no new heavy maps. Dark slate or clay roofs represented only by low-poly closed sloped faces. Real building appearance details later after layout acceptance.
- Source scripts build with already existing W04 PBR maps read only; actual FBX source readback/verification and hash freeze only after coordinator CPU slot. None exported/imported at staging. 
- UE later: new independently named folder only, standard signed axis and exact local bounds, separate Shell/FloorsStairs/Glass (collision) and Trim/Roof (NoCollision), movable door leaves with own hinges. Collision/query proof and actual capsule routes after placement. Lower streets can use measured footprint/roofline proxies first; no through passage or stair gameplay claim before actual tested source and engine.
