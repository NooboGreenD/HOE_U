# Прототип уровня «Бор-Пассаж» (Спринт 25 / Фаза F4)

Справочная раскладка уровня «Бор-Пассаж» для сборки настоящего `BorPassazh.umap` в редакторе
UE 5.8. Координаты **идентичны** процедурному `UHoeLevelBootstrapSubsystem`
(`tools/ue-editor/build_borpassazh_level.py` их же использует), чтобы ручная карта и рантайм-спавн
совпадали до сантиметра.

> Текущий статус: карта `HOE/Content/HOE/Maps/BorPassazh.umap` лежит в репозитории. Игровые акторы стоят по §2,
> окружение (рельеф, лес, посёлок, точки врагов) собирает `tools/ue-editor/dress_borpassazh_level.py`,
> модели станции, поезда и предметов собирает `tools/ue-editor/build_kit_meshes.py`.

## 1. Каноническая система координат

- Якорь уровня `Origin = (0, 0, 0)`, «вход» смотрит на **+X**, «вправо» = **+Y** (совпадает с `FTransform::Identity`).
- Станция ставится со смещением и поворотом `-90°` по Yaw, чтобы перрон и поезд были панорамно
  перед «входом», а петля рельс уходила вперёд (+X).
- Любые акторы снапятся к земле через line-trace сверху (как в `SpawnGroundedAt`).

## 2. Раскладка акторов (мировые координаты)

| Актор | Класс (C++) | Локация (X, Y, Z=земля) | Yaw | Высота, см | Масштаб |
|---|---|---|---|---|---|
| Станция + «Вечный Состав» (паровоз, тендер, 12 вагонов) + перрон 88 м + 3 вехи кольца | `AHoeStationHub` | `(800, -700, 0)` | `-90°` | 0 | 1 |
| Ремесленный верстак | `AHoeCraftingBench` | `(120, -380, 0)` | смотрит на «вход» | 0 | 1 |
| Рудная нора | `AHoeResourceNode` | `(40, -560, 0)` | смотрит на «вход» | 30 | 1 |
| Рудная нора | `AHoeResourceNode` | `(210, -560, 0)` | смотрит на «вход» | 30 | 1 |
| Нора Жилы | `AHoeResourceNodeVein` | `(40, -720, 0)` | смотрит на «вход» | 30 | 1 |
| Нора Жилы | `AHoeResourceNodeVein` | `(210, -720, 0)` | смотрит на «вход» | 30 | 1 |
| Паровая бочка | `AHoeSteamBarrel` | `(180, 560, 0)` | смотрит на «вход» | 45 | 1 |
| Паровой вентиль | `AHoeSteamVent` | `(80, 740, 0)` | смотрит на «вход» | 0 | 0.6 × 0.6 × 0.4 |
| Враг-ходок | `AHoeWalkerEnemy` | `(340, 660, 0)` | смотрит на «вход» | 92 | 1 |
| Враг-щитоносец | `AHoeShieldbearerEnemy` | `(280, 840, 0)` | смотрит на «вход» | 92 | 1 |
| Молельня Синода | `AHoeSynodShrine` | `(-220, -380, 0)` | смотрит на «вход» | 0 | 1 |
| Стенд Летописца (сезон S1 «Пепел») | `AHoeCampaignChronicleBoard` | `(220, -220, 0)` | смотрит на «вход» | 65 | 1 |
| Паровой караван | `AHoeSupplyCaravan` | `(260, 1500, 0)` | `90°` | 0 | 1 |
| Разлом «Шва» (Full-Loot) | `AHoeSeamRiftZone` | `(2800, 900, 0)` | — | 0 | 1 |

> Раскладка синхронизирована с ручной картой `BorPassazh.umap` по экспорту `docs/borpassazh_layout.json` (2026-12-06): станция сдвинута на X = 800, паровой вентиль уменьшен до 0.6 × 0.6 × 0.4. Сверка: `python3 tools/ue-editor/check_borpassazh_layout.py`.

Директора мира (не размещаются вручную; на карте `BorPassazh` их поднимает `UHoeLevelBootstrapSubsystem` на `BeginPlay`): `AHoeRegionEconomyManager`,
`AHoeBiomeManager`, `AHoeWeatherDirector`. `AHoeSeasonCampaignManager` со Спринта 28 живёт в Game Feature-плагине
`GF_Season1_Ashes` и появляется только при активной контент-волне ([docs/16 §4](16_f4_alpha_beta_plan.md#4-спринт-28-f43--контент-фазы)).
Стенд Летописца остаётся классом ядра и стоит на карте всегда: вне сезона он отвечает «межсезонье».

## 3. Геометрия станции (внутри `AHoeStationHub`)

- «Вечный Состав»: паровоз, тендер и **12 вагонов** в 2 и 3 этажа, около 240 м. Вагоны 0–3 служебные
  (двери, лестница на второй этаж), **вагон 3 = VWS** (купе `UHoeVwsCompartmentComponent`), вагоны 4–11 жилые
  (сквозной коридор). Третьи этажи и комнаты жилых вагонов пока только снаружи.
- Перрон: локально `X` от `-8200` до `600`, верх на высоте `110 см`, ступени вдоль края.
- Кольцо: 900 м, 32 точки сплайна, стоянка у точки 2, наименьший радиус 66 м. Это **тестовый путь**:
  в игре будет сеть со стрелками и разными станциями. Вагоны берут место на пути только через
  `AHoeTrainSegment::GetTrackLocation`, а круг, стоянка и подзоны пока считаются по длине кольца.
- На перроне: `AHoeAuctionKiosk`, `AHoeGuildChest`, `AHoeTelegraphPost` (экономика Спринта 13).

## 4. Рекомендации по ручной карте `BorPassazh.umap`

- **Террейн:** плоский грунт (`Landscape` или `Floor` 200×200 м) под локации из §2; снап Z по line-trace.
- **Свет/атмосфера:** `DirectionalLight` (закат «Пепельного бора»), `SkyLight`, `ExponentialHeightFog`,
  `PostProcessVolume` с 3-слойной палитрой `FHoePaletteHelper` (Покой/Тревога/Явь).
- **Навигация:** `NavMeshBoundsVolume` вокруг станции, верстака и боевой поляны.
- **Погода как DataLayers:** 3 слоя (`Weather_Calm` / `Weather_Alarm` / `Weather_Weft`) с ISM-ландмарками
  подзон (см. `AHoeAshwoodAtmosphere`), переключаются `AHoeWeatherDirector`.
- **GameMode:** `AHoeGameMode`; опционально включить `hoe.AutoBuildBorPassazh 1` в `DefaultEngine.ini`
  (`[/Script/Engine.GameEngine]` / консоль) для авто-развёртывания при старте.
- **World Partition:** для прототипа не нужен — одиночный `.umap` с sublevel-слоями погоды.

## 5. Как собрать

**Один клик (рекомендуется):** `tools/ue-editor/build_borpassazh_level.py` сам создаёт
`/Game/HOE/Maps/BorPassazh` (`.umap`), заселяет все актёры по таблице §2 и сохраняет карту.
Перед запуском в редакторе включите плагины **Python Editor Script Plugin** и
**Editor Scripting Utilities**, затем в Python-консоли:
```python
import sys; sys.path.append(r"<путь к HOE_U/tools/ue-editor>")
import build_borpassazh_level as b
b.build()
```
Координаты скрипта идентичны этой спецификации и C++ `UHoeLevelBootstrapSubsystem`.

**Навмеш.** После `dress_borpassazh_level.py` рассчитайте навигацию при закрытом редакторе, иначе врагам негде
прокладывать путь:
```powershell
& "<UE_5.8>\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "<путь к HOE.uproject>" -run=ResavePackages -BuildNavigationData -Map=BorPassazh -MapsOnly -ProjectOnly -AllowCommandletRendering -nullrhi -unattended "-ini:Engine:[/Script/NavigationSystem.NavigationSystemV1]:bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=False"
```

**Процедурный путь (без редактора / для плейтеста):** в PIE ввести
`hoe.BuildBorPassazhLevel` или `hoe.AutoBuildBorPassazh 1` перед загрузкой карты
(см. `docs/QUICKSTART_LEVEL_BORPASSAZH.md`).

**В Git:** `.umap` — бинарник под git-lfs (`docs/09 §10`); коммитите карту сами
(`git lfs lock` → `git add` → `git commit`), агент бинарники не коммитит.
