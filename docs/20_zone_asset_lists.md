# 20 — Ассет-листы зон: модули поселений и бюджет 180

**Версия v0.1.** Владельцы: Environment Lead + Tech Art. Опирается на [06 §6](06_biomes_and_zones.md) (бюджет ≤ 180 уникальных ассетов на зону), [13 §3–§15](13_biome_visual_construction.md) (словарь конструкций, кит станции, сетка 400 см), [17](17_settlements_and_cities.md) (поселения), [19](19_buildings_and_interiors.md) (строения и планы) и [09 §7](09_ue_project_setup.md) (нейминг).

Задача документа — до моделирования знать, **какие SM-модули нужны каждой зоне** и влезает ли она в бюджет. Смету считает скрипт, а не человек: когда в `buildings.json` появляется новый план или в `kits.json` — новое семейство, цифры пересчитываются.

## 1. Как считается

- **Единица бюджета** — уникальный Static Mesh (`SM_`) в зоне; то же считает `hoe_editor_pipeline.py` на открытом уровне (`MAX_UNIQUE_ZONE_ASSETS = 180`). MI, текстуры, Niagara и акторы-точки (`HoeRestPoint`, NPC) в эти 180 не входят и перечислены отдельно.
- **Семейство** — набор деталей одной сборки (например, `wall-brick`: 400, 200, дверь, окно, угол, фронтон). Скин региона — MI тримов (13 §3.4), а не новая геометрия: гранит Стуженя, песчаник дюн и морской валун Переправы — одна `wall-fieldstone`.
- **Строение** берёт семейства зоны (её стены, кровли, улицы) плюс свои семейства и свои модули из `kits.json`. Интерьерные модули добавляются **автоматически** из меток и типов комнат плана (§2.3).
- **Зона** — объединение всех её строений и семейств. Варианты A/B/C одного поселения считаются вместе (консервативно): если зона влезает со всеми вариантами, влезет с любым.
- **Запас 10 %** держим под правки: зона, у которой занято больше 162 SM, помечается ⚠️.
- Шов заморожен ([13 §14](13_biome_visual_construction.md)) — листа нет.

Проверка и пересборка:
```
python tools/building-plans/make_kits.py --check     # CI: бюджет, имена, покрытие планов
python tools/building-plans/make_kits.py             # пересобрать раздел 2
python tools/building-plans/make_kits.py --csv zones.csv   # манифест zone,asset,family для импорта в UE
```

## 2. Смета (генерируется)

<!-- KITS:BEGIN -->

*Блок ниже генерирует `tools/building-plans/make_kits.py` из `kits.json` и `buildings.json`. Руками не править.*

### 2.1 Сводка по зонам

Всего уникальных SM во всех зонах: **452**. Бюджет зоны — **180** SM ([06 §6](06_biomes_and_zones.md)).

| Зона (док 17) | Ранг | SM / бюджет | Запас | Общих с другими зонами | Только здесь | Строений | MI-скинов |
|---|---|---|---|---|---|---|---|
| Стужень · §2.1 | 4 | ✅ 151 / 180 | 29 | 123 (81 %) | 28 | 13 | 8 |
| Капище Углей · §2.2 | 3 | ⚠️ 163 / 180 | 17 | 148 (91 %) | 15 | 10 | 6 |
| Пепельный бор (W05) · §2.3 | 2 | ✅ 162 / 180 | 18 | 139 (86 %) | 23 | 13 | 9 |
| Кайма ржавых дюн · §2.4 | 3 | ✅ 148 / 180 | 32 | 123 (83 %) | 25 | 12 | 5 |
| Грибные низины · §2.5 | 3 | ✅ 151 / 180 | 29 | 131 (87 %) | 20 | 11 | 5 |
| Вольные Баронства · §2.6 | 3 | ✅ 130 / 180 | 50 | 118 (91 %) | 12 | 10 | 6 |
| Валт (E10), 4 района · §3.1 | 5 | ⚠️ 165 / 180 | 15 | 141 (85 %) | 24 | 17 | 9 |
| Мглистая Пристань (E09) · §3.2 | 4 | ⚠️ 173 / 180 | 7 | 153 (88 %) | 20 | 15 | 8 |
| Степь Колесниц · §3.3 | 3 | ✅ 158 / 180 | 22 | 138 (87 %) | 20 | 13 | 7 |
| Туманные марши (E09) · §3.4 | 2 | ✅ 159 / 180 | 21 | 142 (89 %) | 17 | 12 | 7 |
| Око (E06) · §3.5 | 4 | ✅ 149 / 180 | 31 | 138 (93 %) | 11 | 10 | 6 |
| Переправа (вост. голова в E09) · §3.6 | 4 | ⚠️ 164 / 180 | 16 | 155 (95 %) | 9 | 12 | 7 |
| Губернский город · §3.7 | 4 | ⚠️ 165 / 180 | 15 | 153 (93 %) | 12 | 13 | 7 |

«Общих» — модули, которые стоят ещё хотя бы в одной зоне (словарь 13 §3 переиспользуется); «только здесь» — ландмарки и региональные модули.

### 2.2 Семейства модулей

Имя модуля = префикс + деталь. Размер — по сетке 400 см; материал — MI тримов (13 §3.4), не новая геометрия.

| Семейство | Что | Деталей | Зон | Детали |
|---|---|---|---|---|
| `struct` | Каркас: полы, лестницы, проёмы (400×400) — проём Opening принимает дверь 110×220 или раму окна; дымоход — MI камень/кирпич; этаж 300–350 см, боевые залы — колонны и пролёты под 400 см | 16 | 13 | `SM_` + Floor_400, Floor_200, Floor_Plank_400, Ceiling_Beam_400, Foundation_400, Stair_Straight, Stair_Spiral, Stair_Ladder, Column_Timber, Column_Cast, Railing_400, Door_110x220, Window_Frame, Window_Shutter, Gate_400, Chimney |
| `wall-timber` | Стены: фахверк-брус (400×350) — 13 §3.1; ref-05/07 | 5 | 4 | `SM_Wall_Timber_` + 400, 200, Opening, Corner, Gable |
| `wall-log` | Стены: сруб (400×300) — бор, Капище, Баронства; наличники — MI | 5 | 3 | `SM_Wall_Log_` + 400, 200, Opening, Corner, Gable |
| `wall-fieldstone` | Стены: валун-кладка (400×350) — 13 §3.1; гранит Стуженя, песчаник дюн, морской валун — MI-скины | 5 | 7 | `SM_Wall_Fieldstone_` + 400, 200, Opening, Corner, Gable |
| `wall-brick` | Стены: кирпич-жжёнка (400×350) — 13 §3.1; ref-08/10 | 5 | 6 | `SM_Wall_Brick_` + 400, 200, Opening, Corner, Gable |
| `wall-brass` | Стены: латунь-патина по дереву (400×350) — 13 §3.1; дюны, низины, техника | 5 | 2 | `SM_Wall_BrassClad_` + 400, 200, Opening, Corner, Gable |
| `wall-ashlar` | Стены: тёсаный белый камень (400×400) — Синод, казённые здания, порталы; руст цоколя — MI | 5 | 4 | `SM_Wall_Ashlar_` + 400, 200, Opening, Corner, Gable |
| `wall-plank` | Стены: латаные доски (400×300) — Подмостки, Сваи, марши, пиратские дома | 4 | 5 | `SM_Wall_Plank_` + 400, 200, Opening, Corner |
| `wall-turf` | Стены: дёрн и полуземлянка (400×250) — Стужень, торфяные печи | 3 | 2 | `SM_Wall_Turf_` + 400, Corner, Door |
| `palisade` | Частокол (400×450) — запад: хутора, острог, посады | 5 | 3 | `SM_Palisade_` + 400, Corner, Gate, Tower, Walkway_400 |
| `roof-pitched` | Кровля скатная (тёс, дранка, черепица, лист) (400) — уклон 45–55°; материал — MI | 6 | 11 | `SM_Roof_Pitched_` + Slope_400, Ridge_400, Gable_400, Eave_Corner, Hip, Dormer |
| `roof-thatch` | Кровля камыш и копна — степь, марши | 4 | 2 | `SM_Roof_Thatch_` + Slope_400, Ridge_400, Corner, Cone |
| `roof-turf` | Кровля дерновая — Стужень | 3 | 1 | `SM_Roof_Turf_` + Slope_400, Ridge_400, Edge_400 |
| `roof-flat` | Плоская терраса с парусом — дюны | 3 | 1 | `SM_Roof_Flat_` + Terrace_400, Parapet_400, Sail_Awning |
| `roof-cap` | Шляпка гриба — низины, грибной войлок | 3 | 1 | `SM_Roof_Cap_` + Small, Large, VeinGrown |
| `roof-dome` | Купола и барабаны — Синод; латунь — MI | 3 | 13 | `SM_Roof_Dome_` + Small, Drum, Cupola_Lantern |
| `roof-sawtooth` | Пилообразная кровля цеха — заводы | 2 | 1 | `SM_Roof_Sawtooth_` + 400, End |
| `street-cobble` | Мостовая — рельс-врезка ref-03 | 5 | 6 | `SM_Street_` + Cobble_400, Cobble_Rail_400, Curb_400, Gutter_400, Drain_Grate |
| `street-dirt` | Грунт и изгороди | 4 | 6 | `SM_Ground_` + Ash_Path_400, Plank_Path_400, Wattle_Fence_400, Pole_Fence_400 |
| `boardwalk` | Мостки на сваях — 13 §7 | 6 | 6 | `SM_Boardwalk_` + 400, 200, Stair, Pile, RopeBridge_800, Rail_400 |
| `pier` | Причал | 4 | 8 | `SM_Pier_` + 400, Bollard, Ladder, Boat_Rowing |
| `props` | Уличный реквизит — янтарный «маяк» входа (19 §1.6) | 8 | 13 | `SM_Prop_` + Lamp_Post, Sign_Bracket, Barrel, Crate, Sack_Pile, Cart, Landmark_Lantern, Laundry_Line |
| `int` | Интерьер: общий кит — 19 §1.7; сундук сети складов и трофейная полка — в каждом доме игрока | 17 | 13 | `SM_Int_Common_` + Table, Bench, Chair, Bed, Bunk, Shelf, Cabinet, Counter, Rack, Hearth, Stove, Lamp_Oil, Workbench, Well, Hatch, Chest_Storage, TrophyShelf |
| `tech` | Пар и механика | 8 | 13 | `SM_Tech_` + Pipe_400, Pipe_Elbow, Valve, Gauge, Boiler, Gearwheel, Hoist, Steam_Vent |
| `vein` | Жилы — T_Vein_Flesh; Damp_Ring — латунное кольцо-глушитель Синода | 7 | 13 | `SM_Vein_` + Root_Small, Root_Large, Root_Wall, Floor_Crack, Pustule_Cluster, Shard_Small, Damp_Ring |
| `synod` | Синод и Печать Ковчега — 18 §1.5 | 6 | 13 | `SM_Synod_` + Seal_Medallion, Seal_Finial, Damper_Altar, Resonator_Bell, Pew, Candle_Stand |
| `defense` | Оборона | 6 | 10 | `SM_Def_` + Cannon, Loophole_400, Weapon_Rack, Capture_Flag, Rampart_400, Bastion_Corner |
| `tinker` | Жестянщики: лазарет и импланты | 4 | 13 | `SM_Int_Tinker_` + Surgery_Table, Implant_Rack, Lathe, Red_Lantern |
| `rich` | Богатый интерьер — Валт, особняки, палаты | 4 | 2 | `SM_Int_Rich_` + Chandelier, Long_Table, Bookcase, Fireplace_Marble |
| `station` | Станция стандарта (13 §5) — один кит на 9 биомов, скины — MI (13 §5); скамьи, ограда, тачки, лестницы и вывески берутся из общих семейств — вместе ~40 SM, как в 13 §5 | 32 | 11 | `SM_Station_` + Platform_400, Platform_End, Platform_Ramp, Canopy_400, Canopy_End, Canopy_Column, Hall_Wall_400, Hall_Wall_Window, Hall_Wall_Door, Hall_Corner, Hall_Roof_400, Hall_Roof_Gable, Mezzanine, Ticket_Window, Departure_Board, Clock, Water_Column, Semaphore_Bell, Switch_Lever, Switch_Rail, Rail_400, Rail_Curve, Rail_Buffer, Coal_Shed_400, Coal_Shed_Door, Watchtower_Base, Watchtower_Top, Water_Tower, Signal_Lamp, Milepost, Telegraph_Pole, Contract_Board |
| `nature-bor` | Природа: бор — оранжевая хвоя не опадает с деревьев | 9 | 1 | `SM_Nat_Bor_` + Larch_A, Larch_B, Larch_C, Larch_Fallen, Stump, Rock_A, Rock_B, Fern, Needle_Drift |
| `nature-coast` | Природа: скалы и побережье | 7 | 3 | `SM_Nat_Coast_` + Cliff_A, Cliff_B, Rock_A, Rock_B, Pine_Wind, Kelp_Drift, Shingle |
| `nature-fjord` | Природа: фьорд и ледник | 6 | 1 | `SM_Nat_Fjord_` + Cliff_A, Cliff_B, Scree, Birch_Dwarf, Waterfall_Rock, Ice_Floe |
| `nature-dunes` | Природа: дюны | 5 | 1 | `SM_Nat_Dune_` + Rock_Rust_A, Rock_Rust_B, Ash_Ridge, Dead_Shrub, Glass_Shard |
| `nature-lowlands` | Природа: грибные низины | 6 | 1 | `SM_Nat_Low_` + Mushroom_Tall, Mushroom_Cluster, Spore_Shrub, Root_Arch, Moss_Rock, Lamp_Fungus |
| `nature-steppe` | Природа: степь | 5 | 1 | `SM_Nat_Steppe_` + Grass_Clump, Boulder_A, Boulder_B, Lone_Tree, Crater_Rim |
| `nature-marsh` | Природа: марши | 6 | 1 | `SM_Nat_Marsh_` + Reed_Clump, Willow_A, Willow_B, Haystack_Colony, Snag, Peat_Mound |
| `nature-city` | Природа: город | 4 | 3 | `SM_Nat_City_` + Tree_Linden, Hedge_400, Cypress, Ivy_Wall |
| `nature-lake` | Природа: озеро Ока | 4 | 1 | `SM_Nat_Lake_` + Cypress, Rock_Shore, Reed_Clump, Willow |
| `reg-bor` | Бор: промыслы — 13 §6; срубы, баня, сарай и пилорама собираются из `wall-log`/`wall-timber`, отдельных мешей нет | 12 | 1 | `SM_` + Kiln_Smoke, Kiln_Pit, Sawyard_LogStack, Sawyard_Saw, NarrowRail_400, NarrowRail_Curve, NarrowRail_Cart, Tar_Barrel_Stack, Rope_Descent_Winch, Log_Boom, Raft, Beehive |
| `reg-kapishche` | Капище: паломничество и фронт — 13 §13 | 10 | 1 | `SM_` + Flame_Pylon, Pilgrim_Tent, Censer_Cart, Candle_Stall, Trench_400, Stake_Row, Shard_Large, Warm_Road_Pylon, Warm_Road_Cabin, Camp_Banner |
| `reg-stuzhen` | Стужень: склоны и вода | 9 | 1 | `SM_Stuzhen_` + Funicular_Car, Funicular_Track_400, Cableway_Pylon, Cableway_Cabin, Stair_Zigzag, Water_Flume_400, Drying_Rack, Shard_Fence_Ring, Shipyard_Slip |
| `reg-stuzhen-ice` | Стужень C: ледник — нужен трим T_Ice_Cut (только вариант C) | 4 | 1 | `SM_Stuzhen_Ice_` + Wall_400, Vault_Gallery, Trench_400, Frozen_Block |
| `reg-dunes` | Дюны: шахта и приливы — 13 §11 | 10 | 1 | `SM_` + Dune_Gallery_400, Dune_Gallery_Pile, Sand_Sail, Siren_Tower, Glass_Bloom, Ore_Cart, Ore_Hopper, Sand_Flume_400, Wind_Wall_400, Cistern |
| `reg-lowlands` | Низины: шляпки и выпарки — 13 §12; Root_Palace — дворец 50 м (HLOD) | 10 | 1 | `SM_` + Cap_House_A, Cap_House_B, Spore_Hall, Brass_Mesh_400, Brass_Mesh_Dome, Boil_Kettle, Echo_Gate, Spore_Pit, Root_Palace, Barrel_Rack |
| `reg-barony` | Баронства: посад и бухта | 8 | 1 | `SM_` + Gallows, Ship_Hull_House, Beached_Ship, Slip_Ramp, Cave_Store_Door, Signal_Beacon, Hoarding_400, Plot_Fence_Marker |
| `reg-walt` | Валт: стены и районы — 13 §10; лестницы-змеи Подмостков — `boardwalk`, Большой Дым — Niagara | 18 | 2 | `SM_Walt_` + Bastion_Wall_400, Bastion_Corner, Bastion_Tower, Crenel_Wheel, Gate_Tunnel, Spire_White_Base, Spire_White_Mid, Spire_White_Top, Slum_Overhang_400, Slum_Overhang_Corner, Slum_Stair_Snake, Arcade_400, Arcade_Corner, Guild_Banner, Fountain_Court, Gate_Rail, Old_Vault_Arch, Quiet_Plaza_Ring |
| `reg-pristan` | Пристань: каналы и порт — 13 §8 | 12 | 1 | `SM_` + Canal_Wall_400, Canal_Stair, Bridge_Arch_400, Bridge_Arch_Span, Crane_Gallery, Crane_Portal, Tug_Steam, Barge, Rat_Tunnel_Mouth, Net_Dryer, Fish_Stall, Smoke_Beacon |
| `reg-steppe` | Степь: вал и копны — 13 §9 | 9 | 1 | `SM_` + Kopna_House_A, Kopna_House_B, Signal_Mast, Crater_Drop, Earth_Rampart_400, Moat_400, Wind_Fence, Sheepfold, Ice_Well |
| `reg-marsh` | Марши: сваи и торф — 13 §7 | 8 | 1 | `SM_Marsh_` + PileHouse_A, PileHouse_B, Crane_Well, Gat_400, Watch_Pole, Sluice, Peat_Stack, Steam_Boat |
| `reg-oko` | Око: монастыри берега | 6 | 1 | `SM_Oko_` + Cloister_Arcade_400, Cloister_Corner, Ritual_Pier, Garden_Bed, Seal_Buoy, Ring_Road_Shrine |
| `reg-crossing` | Переправа: паромы и дюкер | 7 | 1 | `SM_Crossing_` + Ferry_Steam, Ferry_Slip, Lighthouse, Dyuker_Pier, Star_Bastion_400, Inspection_Pit, Cable_Winch |
| `reg-gov` | Губерния: плац и завод | 8 | 1 | `SM_Gov_` + Parade_Tile_400, Earth_Bastion, Depot_Shed, Gasholder, Factory_Chimney, Cooling_Pond_Edge, Quarry_Ramp, Wheel_Emblem |

### 2.3 Метки плана → модули интерьера

Метки и типы комнат с планов (19 §1.8) превращаются в модули автоматически, поэтому новый план сразу попадает в смету зоны.

| Метка / комната | Модули |
|---|---|
| метка `chest` | `SM_Int_Common_Chest_Storage` |
| метка `bed` | `SM_Int_Common_Bed`, `SM_Int_Common_Bunk` |
| метка `table` | `SM_Int_Common_Table`, `SM_Int_Common_Workbench` |
| метка `fire` | `SM_Int_Common_Hearth`, `SM_Int_Common_Stove` |
| метка `stair` | `SM_Stair_Straight`, `SM_Stair_Ladder` |
| метка `water` | `SM_Int_Common_Well` |
| метка `hatch` | `SM_Int_Common_Hatch` |
| метка `lift` | `SM_Tech_Hoist` |
| метка `wheel` | `SM_Tech_Gearwheel`, `SM_Tech_Boiler` |
| метка `gun` | `SM_Def_Cannon`, `SM_Def_Loophole_400` |
| метка `flag` | `SM_Def_Capture_Flag` |
| метка `bell` | `SM_Synod_Resonator_Bell` |
| метка `altar` | `SM_Synod_Damper_Altar` |
| метка `seal` | `SM_Synod_Seal_Medallion` |
| метка `trophy` | `SM_Int_Common_TrophyShelf` |
| метка `lamp` | `SM_Prop_Landmark_Lantern` |
| метка `vein` | `SM_Vein_Root_Small`, `SM_Vein_Root_Wall` |
| метка `npc` | — (актор, не меш) |
| метка `spawn` | — (актор, не меш) |
| комната `hub` | `SM_Int_Common_Counter`, `SM_Int_Common_Bench` |
| комната `live` | `SM_Int_Common_Chair`, `SM_Int_Common_Shelf` |
| комната `store` | `SM_Int_Common_Rack`, `SM_Prop_Crate`, `SM_Prop_Barrel` |
| комната `work` | `SM_Int_Common_Workbench` |
| комната `service` | `SM_Int_Common_Cabinet` |
| комната `sacred` | `SM_Synod_Pew`, `SM_Synod_Candle_Stand` |
| комната `defense` | `SM_Def_Weapon_Rack` |
| комната `outdoor` | — |
| комната `water` | `SM_Pier_400` |
| комната `vein` | `SM_Vein_Floor_Crack`, `SM_Vein_Pustule_Cluster` |
| комната `hidden` | — |

### 2.4 Зоны

#### Стужень — 151 / 180 SM

Станции нет: канатная дорога к магистрали. Ледник — только вариант C (`T_Ice_Cut`).

- **Строения (13):** Таверна — постоялый двор (`arch-tavern`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Почта-телеграф (`arch-post`), Дозорная-казарма (`arch-guard`), Тайник Резчиков (врезка в подвал) (`arch-cutter-den`), Лазаретный зал Цеховой горы (`w-stuzhen-infirmary`), Дерновый дом (`w-stuzhen-turf-house`), Водобойная кузня (`w-stuzhen-water-forge`), Башня цепи-бона (`w-stuzhen-chain-tower`), Дом-мастерская Жестянщика (`home-stuzhen-workshop`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-fieldstone`, `wall-brick`, `wall-plank`, `roof-pitched`, `roof-turf`, `street-cobble`, `boardwalk`, `pier`, `nature-fjord`, `reg-stuzhen`, `reg-stuzhen-ice`.
- **MI-скины:** `MI_Stone_Granite`, `MI_Slate_Roof`, `MI_Turf_Grass`, `MI_Brick_Dark`, `MI_Timber_Tarred`, `MI_Brass_Worn`, `MI_Vein_Flesh`, `MI_Ice_Cut`.
- **Только в этой зоне (28):** `SM_Bld_Stuzhen_Chain_Boom`, `SM_Bld_Stuzhen_Chain_Capstan`, `SM_Bld_Stuzhen_NorthLight_Window`, `SM_Bld_Stuzhen_WaterWheel_12m`, `SM_Int_Forge_TripHammer`, `SM_Int_Tinker_Lathe`, `SM_Nat_Fjord_Birch_Dwarf`, `SM_Nat_Fjord_Cliff_A`, `SM_Nat_Fjord_Cliff_B`, `SM_Nat_Fjord_Ice_Floe`, `SM_Nat_Fjord_Scree`, `SM_Nat_Fjord_Waterfall_Rock`, `SM_Roof_Turf_Edge_400`, `SM_Roof_Turf_Ridge_400`, `SM_Roof_Turf_Slope_400`, `SM_Stuzhen_Cableway_Cabin`, `SM_Stuzhen_Cableway_Pylon`, `SM_Stuzhen_Drying_Rack`, `SM_Stuzhen_Funicular_Car`, `SM_Stuzhen_Funicular_Track_400`, `SM_Stuzhen_Ice_Frozen_Block`, `SM_Stuzhen_Ice_Trench_400`, `SM_Stuzhen_Ice_Vault_Gallery`, `SM_Stuzhen_Ice_Wall_400`, `SM_Stuzhen_Shard_Fence_Ring`, `SM_Stuzhen_Shipyard_Slip`, `SM_Stuzhen_Stair_Zigzag`, `SM_Stuzhen_Water_Flume_400`.

#### Капище Углей — 163 / 180 SM

Станция на короткой ветке (вариант A). Вариант B «Три лагеря» — Data Layer того же уровня.

- **Строения (10):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Дозорная-казарма (`arch-guard`), Шпиль-реликварий (`w-kapishche-spire`), Фронтовой острог (`w-kapishche-ostrog`), Дом паломников (`w-kapishche-hostel`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `street-dirt`, `wall-log`, `wall-fieldstone`, `palisade`, `roof-pitched`, `boardwalk`, `nature-coast`, `reg-kapishche`.
- **MI-скины:** `MI_Timber_Tarred`, `MI_Stone_Fieldstone`, `MI_Shrine_BlackMetal`, `MI_Brass_Worn`, `MI_Vein_Flesh`, `MI_Canvas_Tent`.
- **Только в этой зоне (15):** `SM_Bld_Ostrog_GateTower`, `SM_Camp_Banner`, `SM_Candle_Stall`, `SM_Censer_Cart`, `SM_Flame_Pylon`, `SM_Pilgrim_Inn`, `SM_Pilgrim_Tent`, `SM_Shard_Large`, `SM_Spire_Shrine_Base`, `SM_Spire_Shrine_Crown`, `SM_Spire_Shrine_Grown`, `SM_Stake_Row`, `SM_Trench_400`, `SM_Warm_Road_Cabin`, `SM_Warm_Road_Pylon`.

#### Пепельный бор (W05) — 162 / 180 SM

MI — те же 9, что создаёт `hoe_editor_pipeline.py` для Бор-Пассажа. Источник истины станции — `BorPassazh.umap`.

- **Строения (13):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Дозорная-казарма (`arch-guard`), Изба-пятистенок (`w-bor-izba`), Смолокурня (`w-bor-tar`), Сплавная контора с причалом (`w-bor-raft-office`), Хутор-усадьба (`home-bor-homestead`), Будка путевого обходчика у версты (`home-lineman-hut`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `street-dirt`, `wall-log`, `wall-timber`, `roof-pitched`, `nature-bor`, `reg-bor`.
- **MI-скины:** `MI_Timber_Tarred`, `MI_Stone_Fieldstone`, `MI_Brick_Kiln`, `MI_Brass_Worn`, `MI_Brass_Patina`, `MI_Rail_Steel`, `MI_Vein_Flesh`, `MI_Shrine_BlackMetal`, `MI_Ashwood_LarchFoliage`.
- **Только в этой зоне (23):** `SM_Beehive`, `SM_Bld_Izba_Platband`, `SM_Home_Garden_Bed`, `SM_Kiln_Pit`, `SM_Kiln_Smoke`, `SM_Log_Boom`, `SM_NarrowRail_400`, `SM_NarrowRail_Cart`, `SM_NarrowRail_Curve`, `SM_Nat_Bor_Fern`, `SM_Nat_Bor_Larch_A`, `SM_Nat_Bor_Larch_B`, `SM_Nat_Bor_Larch_C`, `SM_Nat_Bor_Larch_Fallen`, `SM_Nat_Bor_Needle_Drift`, `SM_Nat_Bor_Rock_A`, `SM_Nat_Bor_Rock_B`, `SM_Nat_Bor_Stump`, `SM_Raft`, `SM_Rope_Descent_Winch`, `SM_Sawyard_LogStack`, `SM_Sawyard_Saw`, `SM_Tar_Barrel_Stack`.

#### Кайма ржавых дюн — 148 / 180 SM

Металл не патинирует — `MI_Brass_Memory` (память-блеск).

- **Строения (12):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Дозорная-казарма (`arch-guard`), Дом-терраса с парусом (`w-dunes-terrace-house`), Караван-сарай (`w-dunes-caravanserai`), Надшахтное здание «Краб» (`w-dunes-headframe`), Подземный дом в дюнах (`home-dunes-cellar`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `street-dirt`, `wall-fieldstone`, `wall-brass`, `roof-flat`, `nature-dunes`, `reg-dunes`.
- **MI-скины:** `MI_Stone_Sandstone`, `MI_Brass_Memory`, `MI_Canvas_Sail`, `MI_Ash_Rust`, `MI_Vein_Flesh`.
- **Только в этой зоне (25):** `SM_Bld_Caravan_ArchPortal`, `SM_Bld_Caravan_CornerTower`, `SM_Cistern`, `SM_Dune_Gallery_400`, `SM_Dune_Gallery_Pile`, `SM_Glass_Bloom`, `SM_Home_Dune_LightWell`, `SM_Home_Dune_Windcatcher`, `SM_Mine_Crab_Body`, `SM_Mine_Crab_Claw`, `SM_Mine_Crab_Leg`, `SM_Nat_Dune_Ash_Ridge`, `SM_Nat_Dune_Dead_Shrub`, `SM_Nat_Dune_Glass_Shard`, `SM_Nat_Dune_Rock_Rust_A`, `SM_Nat_Dune_Rock_Rust_B`, `SM_Ore_Cart`, `SM_Ore_Hopper`, `SM_Roof_Flat_Parapet_400`, `SM_Roof_Flat_Sail_Awning`, `SM_Roof_Flat_Terrace_400`, `SM_Sand_Flume_400`, `SM_Sand_Sail`, `SM_Siren_Tower`, `SM_Wind_Wall_400`.

#### Грибные низины — 151 / 180 SM

Молельня Синода — только в варианте B; Жилы до 30 % кадра.

- **Строения (11):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Тайник Резчиков (врезка в подвал) (`arch-cutter-den`), Эхо-дом (грибной) (`w-lowlands-echo-house`), Выпарной цех (`w-lowlands-boiling`), Дом на Жиле (`home-vein-den`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `street-dirt`, `wall-timber`, `wall-brass`, `roof-cap`, `boardwalk`, `nature-lowlands`, `reg-lowlands`.
- **MI-скины:** `MI_Fungal_Felt`, `MI_Brass_Patina`, `MI_Copper_Coil`, `MI_Clay_Wattle`, `MI_Vein_Flesh`.
- **Только в этой зоне (20):** `SM_Barrel_Rack`, `SM_Boil_Kettle`, `SM_Brass_Mesh_400`, `SM_Brass_Mesh_Dome`, `SM_Cap_House_A`, `SM_Cap_House_B`, `SM_Echo_Gate`, `SM_Home_Vein_GrownHouse`, `SM_Nat_Low_Lamp_Fungus`, `SM_Nat_Low_Moss_Rock`, `SM_Nat_Low_Mushroom_Cluster`, `SM_Nat_Low_Mushroom_Tall`, `SM_Nat_Low_Root_Arch`, `SM_Nat_Low_Spore_Shrub`, `SM_Roof_Cap_Large`, `SM_Roof_Cap_Small`, `SM_Roof_Cap_VeinGrown`, `SM_Root_Palace`, `SM_Spore_Hall`, `SM_Spore_Pit`.

#### Вольные Баронства — 130 / 180 SM

Рельса нет. Подворья игроков — пустые участки с межевыми знаками.

- **Строения (10):** Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Дозорная-казарма (`arch-guard`), Тайник Резчиков (врезка в подвал) (`arch-cutter-den`), Донжон барона (`w-barony-keep`), Трактир-склад Вольной бухты (`w-barony-pirate-tavern`), Башня-усадьба фронтира (`home-barony-tower`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `street-dirt`, `wall-log`, `wall-fieldstone`, `wall-plank`, `palisade`, `roof-pitched`, `pier`, `nature-coast`, `reg-barony`.
- **MI-скины:** `MI_Timber_Tarred`, `MI_Stone_Fieldstone`, `MI_Ship_Plank`, `MI_Banner_Cloth`, `MI_Brass_Worn`, `MI_Vein_Flesh`.
- **Только в этой зоне (12):** `SM_Beached_Ship`, `SM_Bld_Keep_Donjon`, `SM_Bld_Keep_Hoarding`, `SM_Bld_Pirate_Figurehead`, `SM_Cave_Store_Door`, `SM_Gallows`, `SM_Hoarding_400`, `SM_Home_Barony_Tower`, `SM_Plot_Fence_Marker`, `SM_Ship_Hull_House`, `SM_Signal_Beacon`, `SM_Slip_Ramp`.

#### Валт (E10), 4 района — 165 / 180 SM

Четыре района — скины одного кита (18 §3.1); HLOD-фон за стенами в бюджет не входит. Вокзал — дебаркадер Железных Врат: из кита станции берутся только пути, перрон и касса, навес и зал заменяет стеклянная ферма.

- **Строения (17):** Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Почта-телеграф (`arch-post`), Дозорная-казарма (`arch-guard`), Тайник Резчиков (врезка в подвал) (`arch-cutter-den`), Собор Латунного Престола (`e-walt-cathedral`), Часовня «тихого кольца» (`e-walt-quiet-chapel`), Биржевой зал и Великие весы (`e-walt-exchange`), Цеховое подворье (каре) (`e-walt-guild-court`), Дом-скворечник Подмостков (`e-walt-podmostki-birdhouse`), Дебаркадер Железных Врат (`e-walt-iron-gate-shed`), Особняк Подворья (`home-walt-mansion`), Угол в Подмостках (`home-podmostki-nook`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-brick`, `wall-ashlar`, `wall-plank`, `roof-pitched`, `roof-dome`, `street-cobble`, `boardwalk`, `nature-city`, `reg-walt`.
- **MI-скины:** `MI_Brick_Kiln`, `MI_Brick_Red`, `MI_Stone_Ashlar_White`, `MI_Roof_Tile_Red`, `MI_Brass_Worn`, `MI_Brass_Gilt`, `MI_Timber_Patched`, `MI_Rail_Steel`, `MI_Vein_Flesh`.
- **Только в этой зоне (24):** `SM_Bld_Exchange_Clocktower`, `SM_Bld_Exchange_GreatScales`, `SM_Bld_IronGate_GlassRoof_400`, `SM_Bld_IronGate_Truss_400`, `SM_Bld_Rotunda_Column`, `SM_Home_Mansion_BayWindow`, `SM_Home_Mansion_IronBalcony`, `SM_Int_Exchange_Board`, `SM_Int_Poor_Hammock`, `SM_Walt_Arcade_400`, `SM_Walt_Arcade_Corner`, `SM_Walt_Bastion_Corner`, `SM_Walt_Bastion_Tower`, `SM_Walt_Bastion_Wall_400`, `SM_Walt_Crenel_Wheel`, `SM_Walt_Fountain_Court`, `SM_Walt_Gate_Rail`, `SM_Walt_Gate_Tunnel`, `SM_Walt_Guild_Banner`, `SM_Walt_Old_Vault_Arch`, `SM_Walt_Quiet_Plaza_Ring`, `SM_Walt_Slum_Overhang_400`, `SM_Walt_Slum_Overhang_Corner`, `SM_Walt_Slum_Stair_Snake`.

#### Мглистая Пристань (E09) — 173 / 180 SM

Провинция — E09 «Мглистое Поморье» ([06 §3.16](06_biomes_and_zones.md)). Канон-план — A с верхними мостками и тремя кранами-лифтами (`SM_Crane_Portal` повторно, новых SM нет) ([06 §3.16.1](06_biomes_and_zones.md)). Паромная гавань линии на Полукружье собирается из имеющихся семейств `pier` и `props` (пирс, сарай, весы) и новых SM не требует [предложение]: запас бюджета — всего 7.

`MI_Brass_Bloom` — зелёная патина-«цветение» у воды (13 §4). Лоскутный фасад (камень-низ, кирпич, фахверк-верх) — четыре фасадных модуля `SM_Canal_House_A–D` (13 §8) поверх `wall-brick`, поэтому отдельных `wall-fieldstone` и `wall-timber` в городе нет.

- **Строения (15):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Почта-телеграф (`arch-post`), Дозорная-казарма (`arch-guard`), Тайник Резчиков (врезка в подвал) (`arch-cutter-den`), Канальный дом с балкой-краном (`e-pristan-canal-house`), Пожарный редут (`e-pristan-fire-redoubt`), Таможня-редут (`e-pristan-customs`), Кабак на плоту (`e-pristan-raft-tavern`), Квартира над лодочным сараем (`home-pristan-boat-flat`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-brick`, `wall-plank`, `roof-pitched`, `street-cobble`, `boardwalk`, `pier`, `nature-city`, `reg-pristan`.
- **MI-скины:** `MI_Brick_Kiln`, `MI_Brick_Red`, `MI_Stone_Fieldstone`, `MI_Timber_Plaster`, `MI_Roof_Tile_Red`, `MI_Brass_Bloom`, `MI_Rail_Steel`, `MI_Vein_Flesh`.
- **Только в этой зоне (20):** `SM_Barge`, `SM_Bld_Canal_CraneBeam`, `SM_Bld_Customs_WaterGate`, `SM_Bld_Raft_BarrelFloat`, `SM_Bridge_Arch_400`, `SM_Bridge_Arch_Span`, `SM_Canal_House_A`, `SM_Canal_House_B`, `SM_Canal_House_C`, `SM_Canal_House_D`, `SM_Canal_Stair`, `SM_Canal_Wall_400`, `SM_Crane_Gallery`, `SM_Crane_Portal`, `SM_Fire_Redoubt_WaterTank`, `SM_Fish_Stall`, `SM_Net_Dryer`, `SM_Rat_Tunnel_Mouth`, `SM_Smoke_Beacon`, `SM_Tug_Steam`.

#### Степь Колесниц — 158 / 180 SM

Станция-крепость — валунный скин кита станции (13 §5).

- **Строения (13):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Дозорная-казарма (`arch-guard`), Дом-копна (`e-steppe-kopna`), Мельница-башня 60 м с жилым кольцом (`e-steppe-mill`), Станция-крепость (валунный скин) (`e-steppe-fort-station`), Зимовник с загоном (`home-steppe-wintering`), Будка путевого обходчика у версты (`home-lineman-hut`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `street-dirt`, `wall-fieldstone`, `wall-timber`, `roof-thatch`, `roof-pitched`, `nature-steppe`, `reg-steppe`.
- **MI-скины:** `MI_Stone_Boulder`, `MI_Reed_Thatch`, `MI_Felt`, `MI_Timber_Bleached`, `MI_Brass_Worn`, `MI_Rail_Steel`, `MI_Vein_Flesh`.
- **Только в этой зоне (20):** `SM_Crater_Drop`, `SM_Earth_Rampart_400`, `SM_Fort_Station_Bastion_Round`, `SM_Fort_Station_Wall_400`, `SM_Home_Steppe_FeltTambour`, `SM_Ice_Well`, `SM_Kopna_House_A`, `SM_Kopna_House_B`, `SM_Moat_400`, `SM_Nat_Steppe_Boulder_A`, `SM_Nat_Steppe_Boulder_B`, `SM_Nat_Steppe_Crater_Rim`, `SM_Nat_Steppe_Grass_Clump`, `SM_Nat_Steppe_Lone_Tree`, `SM_Sheepfold`, `SM_Signal_Mast`, `SM_Steppe_Mill_LivingRing`, `SM_Steppe_Mill_Sails`, `SM_Steppe_Mill_Tower`, `SM_Wind_Fence`.

#### Туманные марши (E09) — 159 / 180 SM

Ещё в зоне узловая «Поморская Стрелка» (кит станции и стрелочный пост) и посад Валки у озера Оттиск (кит монастырского городка) [предложение]. Отдельных SM не нужно, кроме стрелочного поста: `SM_Signal_Box` +1 → 160 / 180.

Станция — в посёлке B (насосная Державы).

- **Строения (12):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Тайник Резчиков (врезка в подвал) (`arch-cutter-den`), Свайный дом маршей (`e-marsh-stilt-house`), Насосная станция (`e-marsh-pump`), Торфяная печь-амбар (`e-marsh-peat-oven`), Свайная хижина с садком (`home-marsh-stilt`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-plank`, `wall-brick`, `roof-thatch`, `roof-pitched`, `boardwalk`, `pier`, `nature-marsh`, `reg-marsh`.
- **MI-скины:** `MI_Timber_Wet`, `MI_Reed_Thatch`, `MI_Shingle_Grey`, `MI_Brick_Kiln`, `MI_Peat`, `MI_Brass_Worn`, `MI_Vein_Flesh`.
- **Только в этой зоне (17):** `SM_Home_Marsh_FishCage`, `SM_Marsh_Crane_Well`, `SM_Marsh_Gat_400`, `SM_Marsh_Peat_Kiln`, `SM_Marsh_Peat_Stack`, `SM_Marsh_PileHouse_A`, `SM_Marsh_PileHouse_B`, `SM_Marsh_Pump_Tower`, `SM_Marsh_Sluice`, `SM_Marsh_Steam_Boat`, `SM_Marsh_Watch_Pole`, `SM_Nat_Marsh_Haystack_Colony`, `SM_Nat_Marsh_Peat_Mound`, `SM_Nat_Marsh_Reed_Clump`, `SM_Nat_Marsh_Snag`, `SM_Nat_Marsh_Willow_A`, `SM_Nat_Marsh_Willow_B`.

#### Око (E06) — 149 / 180 SM

Собор острова (вариант B) — `e-walt-cathedral` в скине Ока; молельни — сами монастыри.

- **Строения (10):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Почта-телеграф (`arch-post`), Молельня-монастырь берега Ока (`e-oko-monastery`), Собор Латунного Престола (`e-walt-cathedral`), Келья паломника (`home-oko-cell`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-ashlar`, `wall-fieldstone`, `roof-dome`, `roof-pitched`, `street-cobble`, `pier`, `nature-lake`, `reg-oko`.
- **MI-скины:** `MI_Stone_Ashlar_White`, `MI_Brass_Roof`, `MI_Brass_Gilt`, `MI_Roof_Tile_Red`, `MI_Rail_Steel`, `MI_Vein_Flesh`.
- **Только в этой зоне (11):** `SM_Int_Synod_CellCot`, `SM_Nat_Lake_Cypress`, `SM_Nat_Lake_Reed_Clump`, `SM_Nat_Lake_Rock_Shore`, `SM_Nat_Lake_Willow`, `SM_Oko_Cloister_Arcade_400`, `SM_Oko_Cloister_Corner`, `SM_Oko_Garden_Bed`, `SM_Oko_Ring_Road_Shrine`, `SM_Oko_Ritual_Pier`, `SM_Oko_Seal_Buoy`.

#### Переправа (восточная голова в E09) — 164 / 180 SM

Островной форт — морской валун: мох, соль, ржавые кнехты.

- **Строения (12):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Почта-телеграф (`arch-post`), Дозорная-казарма (`arch-guard`), Портал дюкера с таможней (`e-crossing-portal`), Островная станция-форт (`e-crossing-island-fort`), Будка путевого обходчика у версты (`home-lineman-hut`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-ashlar`, `wall-brick`, `wall-fieldstone`, `roof-pitched`, `street-cobble`, `pier`, `nature-coast`, `reg-crossing`.
- **MI-скины:** `MI_Stone_SeaBoulder`, `MI_Concrete_Old`, `MI_Brick_Kiln`, `MI_Roof_Tile_Red`, `MI_Rail_Steel`, `MI_Brass_Worn`, `MI_Vein_Flesh`.
- **Только в этой зоне (9):** `SM_Crossing_Cable_Winch`, `SM_Crossing_Dyuker_Pier`, `SM_Crossing_Ferry_Slip`, `SM_Crossing_Ferry_Steam`, `SM_Crossing_Inspection_Pit`, `SM_Crossing_Lighthouse`, `SM_Crossing_Portal_Arch`, `SM_Crossing_Portal_Bull`, `SM_Crossing_Star_Bastion_400`.

#### Губернский город — 165 / 180 SM

Шаблон для всех губернских городов: A «Плац-город», B «Заводской город».

- **Строения (13):** Станция стандарта Вечного Состава (`arch-station`), Таверна — постоялый двор (`arch-tavern`), Лазарет Жестянщиков (малый) (`arch-infirmary`), Молельня Синода — точка стабилизации (`arch-chapel`), Дом-лавка (два этажа) (`arch-shop`), Кузня-мастерская (верстак игрока) (`arch-forge`), Склад-пакгауз с конторой контрактов (`arch-warehouse`), Почта-телеграф (`arch-post`), Дозорная-казарма (`arch-guard`), Казённые палаты (`e-gov-chambers`), Рабочий барак (`e-gov-workers-barracks`), Доменный цех заводского города (`e-gov-foundry`), Будка путевого обходчика у версты (`home-lineman-hut`).
- **Семейства зоны:** `struct`, `props`, `int`, `vein`, `wall-brick`, `wall-timber`, `wall-ashlar`, `roof-pitched`, `roof-sawtooth`, `street-cobble`, `nature-city`, `reg-gov`.
- **MI-скины:** `MI_Brick_Sooty`, `MI_Plaster_Ochre`, `MI_Roof_Tile_Red`, `MI_Stone_Ashlar_White`, `MI_Steel_Riveted`, `MI_Rail_Steel`, `MI_Vein_Flesh`.
- **Только в этой зоне (12):** `SM_Bld_Chambers_Portico`, `SM_Gov_Blast_Furnace`, `SM_Gov_Cooling_Pond_Edge`, `SM_Gov_Depot_Shed`, `SM_Gov_Earth_Bastion`, `SM_Gov_Factory_Chimney`, `SM_Gov_Gasholder`, `SM_Gov_Parade_Tile_400`, `SM_Gov_Quarry_Ramp`, `SM_Gov_Wheel_Emblem`, `SM_Roof_Sawtooth_400`, `SM_Roof_Sawtooth_End`.

### 2.5 Строения → модули

Сколько SM нужно строению целиком и какие модули у него свои (не из общих семейств).

| Строение | SM всего | Свои модули |
|---|---|---|
| Станция стандарта Вечного Состава (`arch-station`) | 51 | — |
| Таверна — постоялый двор (`arch-tavern`) | 22 | `SM_Bld_Tavern_Porch`, `SM_Int_Tavern_BarCounter` |
| Лазарет Жестянщиков (малый) (`arch-infirmary`) | 21 | `SM_Int_Tinker_Surgery_Table`, `SM_Int_Tinker_Implant_Rack`, `SM_Int_Tinker_Red_Lantern` |
| Молельня Синода — точка стабилизации (`arch-chapel`) | 13 | `SM_Synod_Seal_Finial`, `SM_Bld_Chapel_Bell_Frame` |
| Дом-лавка (два этажа) (`arch-shop`) | 19 | `SM_Bld_Shop_Awning`, `SM_Bld_Shop_Vitrine` |
| Кузня-мастерская (верстак игрока) (`arch-forge`) | 17 | `SM_Int_Forge_Anvil`, `SM_Int_Forge_Bellows`, `SM_Bld_Forge_Chimney_Tall` |
| Склад-пакгауз с конторой контрактов (`arch-warehouse`) | 13 | `SM_Bld_Warehouse_Gate`, `SM_Bld_Warehouse_JibCrane` |
| Почта-телеграф (`arch-post`) | 20 | `SM_Bld_Post_Clock`, `SM_Bld_Post_TelegraphMast`, `SM_Int_Post_SortingRack`, `SM_Int_Post_TelegraphKey` |
| Дозорная-казарма (`arch-guard`) | 15 | `SM_Bld_Guard_Watchtower`, `SM_Bld_Guard_Barrier`, `SM_Def_Loophole_400`, `SM_Def_Weapon_Rack` |
| Тайник Резчиков (врезка в подвал) (`arch-cutter-den`) | 16 | `SM_Int_Cutter_Workbench`, `SM_Int_Cutter_JarShelf` |
| Будка путевого обходчика у версты (`home-lineman-hut`) | 50 | `SM_Home_Lineman_Handcar` |
| Хутор-усадьба (`home-bor-homestead`) | 37 | `SM_Home_Garden_Bed` |
| Дом-мастерская Жестянщика (`home-stuzhen-workshop`) | 24 | `SM_Int_Tinker_Lathe` |
| Квартира над лодочным сараем (`home-pristan-boat-flat`) | 33 | — |
| Особняк Подворья (`home-walt-mansion`) | 28 | `SM_Home_Mansion_BayWindow`, `SM_Home_Mansion_IronBalcony` |
| Угол в Подмостках (`home-podmostki-nook`) | 39 | `SM_Int_Poor_Hammock` |
| Зимовник с загоном (`home-steppe-wintering`) | 26 | `SM_Home_Steppe_FeltTambour` |
| Свайная хижина с садком (`home-marsh-stilt`) | 29 | `SM_Home_Marsh_FishCage` |
| Подземный дом в дюнах (`home-dunes-cellar`) | 22 | `SM_Home_Dune_Windcatcher`, `SM_Home_Dune_LightWell` |
| Дом на Жиле (`home-vein-den`) | 18 | `SM_Home_Vein_GrownHouse` |
| Башня-усадьба фронтира (`home-barony-tower`) | 30 | `SM_Home_Barony_Tower`, `SM_Def_Loophole_400` |
| Келья паломника (`home-oko-cell`) | 10 | `SM_Synod_Seal_Medallion`, `SM_Int_Synod_CellCot` |
| Лазаретный зал Цеховой горы (`w-stuzhen-infirmary`) | 33 | `SM_Int_Tinker_Surgery_Table`, `SM_Int_Tinker_Implant_Rack`, `SM_Int_Tinker_Red_Lantern`, `SM_Bld_Stuzhen_NorthLight_Window` |
| Дерновый дом (`w-stuzhen-turf-house`) | 18 | — |
| Водобойная кузня (`w-stuzhen-water-forge`) | 17 | `SM_Bld_Stuzhen_WaterWheel_12m`, `SM_Int_Forge_TripHammer` |
| Башня цепи-бона (`w-stuzhen-chain-tower`) | 18 | `SM_Bld_Stuzhen_Chain_Boom`, `SM_Bld_Stuzhen_Chain_Capstan` |
| Шпиль-реликварий (`w-kapishche-spire`) | 17 | `SM_Synod_Seal_Finial`, `SM_Spire_Shrine_Base`, `SM_Spire_Shrine_Grown`, `SM_Spire_Shrine_Crown` |
| Фронтовой острог (`w-kapishche-ostrog`) | 24 | `SM_Bld_Ostrog_GateTower` |
| Дом паломников (`w-kapishche-hostel`) | 16 | `SM_Synod_Seal_Medallion`, `SM_Pilgrim_Inn` |
| Изба-пятистенок (`w-bor-izba`) | 26 | `SM_Bld_Izba_Platband` |
| Смолокурня (`w-bor-tar`) | 22 | — |
| Сплавная контора с причалом (`w-bor-raft-office`) | 28 | — |
| Дом-терраса с парусом (`w-dunes-terrace-house`) | 21 | — |
| Караван-сарай (`w-dunes-caravanserai`) | 22 | `SM_Bld_Caravan_ArchPortal`, `SM_Bld_Caravan_CornerTower` |
| Надшахтное здание «Краб» (`w-dunes-headframe`) | 17 | `SM_Tech_Boiler`, `SM_Mine_Crab_Body`, `SM_Mine_Crab_Leg`, `SM_Mine_Crab_Claw` |
| Эхо-дом (грибной) (`w-lowlands-echo-house`) | 14 | — |
| Выпарной цех (`w-lowlands-boiling`) | 25 | `SM_Tech_Pipe_400`, `SM_Tech_Pipe_Elbow`, `SM_Tech_Valve`, `SM_Tech_Steam_Vent` |
| Донжон барона (`w-barony-keep`) | 25 | `SM_Bld_Keep_Hoarding`, `SM_Bld_Keep_Donjon` |
| Трактир-склад Вольной бухты (`w-barony-pirate-tavern`) | 25 | `SM_Bld_Pirate_Figurehead` |
| Собор Латунного Престола (`e-walt-cathedral`) | 26 | `SM_Synod_Seal_Finial`, `SM_Walt_Spire_White_Base`, `SM_Walt_Spire_White_Mid`, `SM_Walt_Spire_White_Top`, `SM_Bld_Cathedral_Rose`, `SM_Int_Cathedral_Choir` |
| Часовня «тихого кольца» (`e-walt-quiet-chapel`) | 10 | `SM_Synod_Seal_Finial`, `SM_Bld_Rotunda_Column` |
| Биржевой зал и Великие весы (`e-walt-exchange`) | 36 | `SM_Bld_Exchange_Clocktower`, `SM_Bld_Exchange_GreatScales`, `SM_Int_Exchange_Board` |
| Цеховое подворье (каре) (`e-walt-guild-court`) | 35 | `SM_Bld_Exchange_Clocktower` |
| Дом-скворечник Подмостков (`e-walt-podmostki-birdhouse`) | 42 | — |
| Дебаркадер Железных Врат (`e-walt-iron-gate-shed`) | 44 | `SM_Bld_IronGate_Truss_400`, `SM_Bld_IronGate_GlassRoof_400`, `SM_Bld_Guard_Barrier`, `SM_Station_Platform_400`, `SM_Station_Platform_End`, `SM_Station_Rail_400`, `SM_Station_Rail_Curve`, `SM_Station_Rail_Buffer`, `SM_Station_Switch_Lever`, `SM_Station_Switch_Rail`, `SM_Station_Semaphore_Bell`, `SM_Station_Departure_Board`, `SM_Station_Ticket_Window`, `SM_Station_Clock`, `SM_Station_Water_Column`, `SM_Station_Signal_Lamp`, `SM_Station_Contract_Board` |
| Канальный дом с балкой-краном (`e-pristan-canal-house`) | 38 | `SM_Canal_House_A`, `SM_Canal_House_B`, `SM_Canal_House_C`, `SM_Canal_House_D`, `SM_Bld_Canal_CraneBeam` |
| Пожарный редут (`e-pristan-fire-redoubt`) | 21 | `SM_Fire_Redoubt_WaterTank` |
| Таможня-редут (`e-pristan-customs`) | 21 | `SM_Bld_Customs_WaterGate` |
| Кабак на плоту (`e-pristan-raft-tavern`) | 19 | `SM_Bld_Raft_BarrelFloat` |
| Дом-копна (`e-steppe-kopna`) | 22 | — |
| Мельница-башня 60 м с жилым кольцом (`e-steppe-mill`) | 19 | `SM_Steppe_Mill_Tower`, `SM_Steppe_Mill_Sails`, `SM_Steppe_Mill_LivingRing` |
| Станция-крепость (валунный скин) (`e-steppe-fort-station`) | 53 | `SM_Fort_Station_Bastion_Round`, `SM_Fort_Station_Wall_400` |
| Свайный дом маршей (`e-marsh-stilt-house`) | 28 | — |
| Насосная станция (`e-marsh-pump`) | 24 | `SM_Tech_Pipe_400`, `SM_Tech_Pipe_Elbow`, `SM_Tech_Valve`, `SM_Tech_Gauge`, `SM_Marsh_Pump_Tower` |
| Торфяная печь-амбар (`e-marsh-peat-oven`) | 13 | `SM_Marsh_Peat_Kiln` |
| Молельня-монастырь берега Ока (`e-oko-monastery`) | 31 | `SM_Synod_Seal_Finial` |
| Портал дюкера с таможней (`e-crossing-portal`) | 58 | `SM_Crossing_Portal_Arch`, `SM_Crossing_Portal_Bull` |
| Островная станция-форт (`e-crossing-island-fort`) | 56 | — |
| Казённые палаты (`e-gov-chambers`) | 25 | `SM_Bld_Chambers_Portico` |
| Рабочий барак (`e-gov-workers-barracks`) | 9 | — |
| Доменный цех заводского города (`e-gov-foundry`) | 32 | `SM_Gov_Blast_Furnace` |

<!-- KITS:END -->

## 3. Правила для моделлера

1. Модуль из листа делается **один раз на мир** и кладётся в `/Game/HOE/Art/Kit/<Семейство>/`; зона получает его скином MI.
2. Новый модуль сначала добавляется в `kits.json` (семейство или `own` строения), потом моделируется. `make_kits.py --check` покажет, не вылезла ли зона из бюджета.
3. Ландмарки (шпили, мельница, «Краб», дворец-плодовое тело) — HLOD-акторы ([13 §15](13_biome_visual_construction.md)); в бюджет входит сам меш, HLOD-прокси — нет.
4. Интерьеры **И** (инстансы жилья, подземелья) грузятся отдельным уровнем, но их модули всё равно в листе зоны: игрок видит их в той же сессии.

## 4. Решения, принятые при сведении сметы

- **Стена — 5 деталей, а не 6:** 400, 200, проём, угол, фронтон. Проём один: в него ставится дверь 110×220 или рама окна из `struct`. Так экономится по SM на каждую сборку стен в зоне.
- **Начинка — по меткам плана, а не целыми семействами.** Молельня берёт алтарь, колокол и печать по своим меткам, а не весь набор Синода; дозорная берёт бойницу и стойку, а не всю оборону. Целые семейства `defense`, `tech` получают только крепости и цеха.
- **Валт:** вокзал Железных Врат — из кита станции только пути, перрон, касса и сигнализация (14 деталей), навес и зал заменяет стеклянная ферма дебаркадера. Шпили собора — общие `SM_Walt_Spire_White_*`; цеховое подворье берёт часовую башню Биржи.
- **Пристань:** лоскутный фасад — четыре модуля `SM_Canal_House_A–D` (13 §8) поверх кирпича; отдельные стены из валуна и фахверка городу не нужны.
- **Бор:** срубы, баня, сарай и пилорама собираются из `wall-log`/`wall-timber` (отдельных мешей `SM_Forest_Cabin_*` нет — в 13 §6 они были оценкой).
- **Природа считается в бюджет** (деревья, камни — тоже SM). Если природу вынесут в отдельный бюджет PCG, у всех зон освободится 4–9 SM.
- **Стужень C** (ледник) — четыре модуля `SM_Stuzhen_Ice_*` и MI `MI_Ice_Cut`; нужен новый трим `T_Ice_Cut` (открытый вопрос 19 §8). Без варианта C зона — 147 SM.
- **На пределе (⚠️, запас < 10 %):** Пристань 173, Валт 165, губернский город 165, Переправа 164, Капище 163. Новые уникальные модули в эти зоны — только с заменой старых.
