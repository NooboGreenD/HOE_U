# Forgebox river bank — optional visual lookdev on a separate duplicate (verified 29 Dec 2026)

**Final map:** `/Game/HOE/Maps/Forgebox_RiverLandscapeBankArtTest` (new template copy of the previously verified `/Game/HOE/Maps/Forgebox_RiverLandscapeLookdevTest`). Existing Landscape map, prior river prototype and WP stream fixture remain unchanged. No main map scatter, terrain sculpt, water geometry or hydrology changes.

## Artist source and UE asset import

Artist original pack in `tools/art/forgebox/river_bank_art/`: `RiverBank.blend`, manifest, `creek.png`/`rapids.png`/`river.png` concepts, kit render, six modules Shelf, Boulder, Shard, Cobble, Shingle gravel group and Snag driftwood. Twelve original 512×512 PBR maps (Slate, Granite, Silt, Drift: BaseColor sRGB, normal DX, ORM linear). Separate Unreal assets `/Game/HOE/Art/Environment/Forgebox/RiverBankArt/`:

- 6 actual imported static meshes, 4 material families, 12 texture assets. All 6 imports preserve triangle count and declared material slots; bottom-pivot Z error 0, maximum imported dimension deviation 0.000011cm against artist meter-scale manifest (XY axis exchange allowed for freely rotated natural props).
- Four optional new blended ground materials (`LandscapeBlend`, `BankBlend`, `WetBankBlend`, `BedBlend`), artist silt/slate PBR with two spatial-noise scales and subdued moss/damp contrast. Original calm/torrent water materials remain assigned. No shared material edits.
- Original technical fixture cloned using LevelEditorSubsystem NewLevelFromTemplate. The initial art pass places 193 artist rocks/gravel/driftwood and 194 existing Ashwood vegetation clumps with actual downward terrain/river-bank collision support, slight embed, conservative clear central current, no collision. The 387 decorations are actual placed actors in this small isolated art test (not a production instanced foliage/scatter generator). 417 map actors total including original fixture.
- Initial authoring and capture EXIT0, 45 protected original fixture/material/config/profile hashes unchanged. Separate saved-map read-only reload EXIT0 proved exact 193+194 persisted, all no collision, old water/new material slots, same height sample hash and survey. Map SHA unchanged `A28893BE603B0B9AE947ADBF0C540E8A97F947EC29BBC2B488A1F89C579FC33C`.

## Final focused visual correction

Initial actual images revealed the existing `SM_Ashwood_Shrub` was an orange low-poly placeholder, visually overwhelming neutral rock art. With approval, backed up the prior art-copy package and replaced **exactly 45** shrubs on that art copy, retaining actual actor identities/XY, capped footprint, physical support and disabled collision. Replacements: 11 Shingle, 8 Reeds, 10 Grass, 4 Cobble, 6 Shard, 4 Shelf, 2 Boulder. Final **220 artist rock/gravel/driftwood actors +167 existing neutral vegetation clumps = same 387 decorations; zero orange Shrub placeholders.** No new terrain/clearance geometry or water/material modifications during this targeted correction.

- Across both art passes all **32,131** actual saved Landscape height samples read back identically to original technical fixture SHA256 `d28551baa86ed9543665aa2819468bfc1e05267ff86b0fa622c5364799090126`.
- Same native read-only survey: calm **471** hit / 0 missing / max fill 16.523cm, torrent **507** hit / 0 missing / max fill 20.529cm. No cut or terrain sculpt. Deliberate survey support-clearance remains visible as dark edge separation in art views.
- Final saved art copy package SHA `90ABA2CA0C62712D3D0B8EDF3525B310D5D4F5EF03D343F49C5DA70D4130C0D9`; final editor session EXIT0, **71/71** protected existing map/material/config/profile hashes unchanged, 4 final actual screenshots saved. Separate reload proof was on initial saved art copy; final scoped 45-item pass checked and saved in editor, not falsely claimed separately reloaded.

## Actual final screenshots

- `HOE/Saved/Screenshots/WindowsEditor/Forgebox_27_RiverBankArt_Final_CalmBank_20261229.png`
- `HOE/Saved/Screenshots/WindowsEditor/Forgebox_27_RiverBankArt_Final_TorrentBank_20261229.png`
- `HOE/Saved/Screenshots/WindowsEditor/Forgebox_27_RiverBankArt_Final_BankDetail_20261229.png`
- `HOE/Saved/Screenshots/WindowsEditor/Forgebox_27_RiverBankArt_Final_Overview_20261229.png`

These are actual Unreal renders, not references. Mottled bank/land materials are less repetitive than old cobblestone checker, green-blue calm water remains subdued, torrent shows irregular foam, stones/gravel and driftwood clearly visible. Orange placeholder distraction removed and close camera views avoid finite test-terrain horizon. **Not final cinematic natural terrain**: bands at the uniform authored water cross-section and deliberately unfilled terrain-clearance line remain visible, existing grass/reed props are still simple, and real eroded irregular bank/terrain blending, lush landscape vegetation, production water reflection/refraction, automatic scatter instancing and genuine hydrology remain later art/engineering work. No automated fill/cut, swimming volume or physical fluid simulation was added.

## Reproduction / evidence

`tools/ue-editor/import_forgebox_river_bank_art.py`, `build_forgebox_river_bank_surface_materials.py`, `prepare_forgebox_river_bank_art.py`, `validate_forgebox_river_bank_art_reload.py` (initial saved-map counts), `refine_forgebox_river_bank_art.py` (single guarded final replacement). Logs `HOE/Saved/Logs/Forgebox_27_RiverBankArt_20261229.log`, `Forgebox_27_RiverBankArtReload_20261229.log`, `Forgebox_27_RiverBankArtFinal_20261229.log`. All sessions used isolated maps, no main map edits, no gameplay profile use. The prior editor-only river source and optional WP river section UI/runtime validation are independent: see `forgebox-river-sections-verified-20261229.md` and `forgebox-river-landscape-lookdev-20261229.md`.
