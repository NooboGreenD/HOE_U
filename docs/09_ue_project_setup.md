# 09 — Проект в UE 5.8: шаблон, структура, конвенции

**Версия v0.7.** Владельцы: Technical Director.
Назначение: чек-лист создания проекта и правила, которые нельзя нарушать после первого коммита. Согласовано с [05 — MMO-архитектура](05_mmo_architecture.md) и бюджетами [06 §6](06_biomes_and_zones.md).
**Канон v0.7 (решение D4, [08](08_open_questions.md)):** имя проекта — **HOE**; контроль версий — **Git + LFS этого репозитория** (monorepo: `docs/` + UE-проект); Perforce отложен до гейта G2.

---

## 1. Создание проекта (чек-лист первого дня)

| Шаг | Действие | Примечание |
|---|---|---|
| 1 | **Движок:** Epic Launcher → UE **5.8.x** (последний хотфикс) | бинарная сборка лаунчера; исходники `EpicGames/UnrealEngine` (GitHub, доступ по EULA) — только если понадобится правка движка |
| 2 | **Шаблон:** Games → **Blank**, Starter Content: **off**, Raycasting: **Default** | пустой шаблон = без мусорных ассетов; всё нужное включаем плагинами |
| 3 | **Проект:** имя **HOE** (латиница, без пробелов) | имя проекта = имя runtime-модуля C++; префикс классов `Hoe`; репозиторий остаётся `HOE_U` |
| 4 | **Язык шаблона:** C++ (Game Code), Blueprint поверх | BP — для контента/прототипов; логика сетевой боёвки — C++ |
| 5 | **Целевая платформа:** Windows (Dev Editor), Linux (Server) в таргетах | dedicated server нужен с первого дня ([05 §3](05_mmo_architecture.md)) |
| 6 | **Уровень:** новый уровень → **Open World** (World Partition включена) | см. §3; дефолтный «Minimal_Default» удалить из билда |
| 7 | **Source Control:** Git (+LFS) — подключить плагин Git в редакторе | см. §2; **сначала `git lfs install` на машине ДО первого коммита** |
| 8 | **Плагины:** включить набор из §4 и перезапустить | до первых коммитов контента |
| 9 | **Настройки проекта:** пройтись по §5 | один раз, потом всё в DefaultEngine.ini под контролем версий |
| 10 | **Смоук-тест:** чек-лист §8 | Definition of Done шаблона |

## 2. Контроль версий: Git + LFS (строго)

**Решение D4:** UE-проект живёт в Git этого репозитория. Рекомендуемый layout — **monorepo: корень проекта = корень репозитория** (`HOE.uproject` рядом с `docs/`); допустима альтернатива — подкаталог `game/` (правила `.gitignore`/`.gitattributes` в корне не-якорные, работают на любой глубине).
**Пошаговое подключение** — [`QUICKSTART_UE_GIT.md`](QUICKSTART_UE_GIT.md).

- **Первый шаг на машине — `git lfs install`** (установленный git-lfs). `.gitattributes` уже настроен: `.uasset/.umap` → LFS + **lockable**, текстуры/аудио/модели/шрифты → LFS, текстовые исходники — обычные.
- **Не коммитить** (уже в `.gitignore`): `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/`, `.vs/`, `*.sln`. **Коммитить обязательно:** `Config/`, `Source/`, `Content/`, `Build/` (иконки), `*.uproject`, `*.uplugin`.
- **Бинарные ассеты не сливаются.** Перед редактированием `.uasset/.umap` — `git lfs lock <путь>` (File Locking), после — unlock. Правило «один владелец на ассет»; UE-плагин Git умеет управлять локами из редактора (Editor Preferences → Source Control → Git, включить Locking).
- **Коммиты:** маленькие и логичные; не смешивать чужие ассеты в один коммит; сообщение в стиле «feat: стамина-компонент (спринт 0)».
- **CI:** GitHub Actions + self-hosted runner (машина с UE 5.8) — workflow подготовит агент; ночные сборки + Gauntlet smoke ([05 §7](05_mmo_architecture.md)).
- **Perforce — не отмена, а пауза:** возвращаемся к вопросу на гейте G2, когда контент-команда вырастет до 20+ (lock-модель Git станет узким местом) ([07 §8](07_roadmap_milestones.md)).

## 3. World Partition (настройки мира)

| Параметр | Значение | Почему |
|---|---|---|
| Cell size | **512 м** | канон зонирования ([06 §7](06_biomes_and_zones.md)); баланс стриминга и OFPA-конфликтов |
| Loading range | 2 cells (1024 м) | поезд-хаб едет — мир должен грузиться по курсу |
| Data Layers | `Resonance_Calm` / `Resonance_Alarm` / `Resonance_Reveal` + `Seasonal` | Резонанс-погода переключает слои ([04 §8](04_gameplay_systems.md)) |
| HLOD | Layer 0, строить nightly | дальние силуэты Валта/шпилей ([03 §10](03_art_bible.md)) |
| One File Per Actor | **включено** | обязательный режим для командной работы |
| Runtime Hash | GRPC/Plaintext (dev: file) | серверные зоны читают тот же мир |

**Запреты:** один гигантский уровень-«плоскость» без WP; ручное слияние OFPA-конфликтов «на глаз» (только через TD).

## 4. Плагины (стартовый набор)

| Плагин | Статус | Для чего |
|---|---|---|
| **Enhanced Input** | вкл. | весь ввод с первого дня ([04 §1](04_gameplay_systems.md)) |
| **PCG Framework** | вкл. | процедурная сборка провинций, пятен прорастания |
| **Chaos Destruction** | вкл. | предфрактурированная разрушаемость ([04 §3](04_gameplay_systems.md)) |
| **Chaos Vehicles** | вкл. | паровозы/вагоны (рельс-констрейнты) |
| **Water** | вкл. | океан, Око, каналы Пристани |
| **Volumetric Clouds / Sky Atmosphere** | вкл. (ядро) | атмосфера «вечера Синода» |
| **MetaSounds** | вкл. | «звон тумана», реактивная музыка состояний |
| **Niagara** | ядро | Резонанс-эффекты |
| **Common UI** | вкл. | UI-фреймворк (диегетические панели, геймпад-навигация) |
| **Game Features / Modular Gameplay** | вкл. | фракции/сезоны как подключаемые фичи |
| **Gameplay Abilities (GAS)** | выкл. до гейта F1→F2 | прототип боёвки — на чистом UE; GAS оцениваем после снятия риск-прототипов (см. [10 §8](10_combat_prototype_spec.md)) |
| **Online Services (EOS)** | вкл. к M2 | аккаунты/Presence; Steam/EGS later |
| **Iris** | экспериментальный — не вешать контент | готовность проверяем в прототипе M1 ([05 §10](05_mmo_architecture.md)); fallback — Replication Graph |

**Запрещено включать «на всякий случай»:** маркетплейсные ассет-паки в main (только в ветках и через ревью TA).

## 5. Настройки проекта (ключевые)

- **RHI:** DX12 (SM6) по умолчанию; fallback — DX11/Software Ray Tracing для мин-тира ([05 §6](05_mmo_architecture.md)).
- **Lumen:** Hardware Ray Tracing — на Recommended+; **Software** — дефолт сборки (мин-тир RTX 2060 1080p 40–60 fps).
- **Nanite:** включён; фолиация/органика Жил — Nanite + WPO, следить за бюджетом кадра ([06 §6](06_biomes_and_zones.md)).
- **Virtual Shadow Maps:** вкл.; для Super-LoD дальних планов — HLOD-материалы.
- **Tick:** `bCanEverTick=false` по умолчанию во всех C++-акторах; таймеры/фреймы апдейта — через `FTimerManager`/Timeline.
- **Net:** `NetUpdateFrequency` акторов по классам (игрок 30, мир 2–5 — [05 §4](05_mmo_architecture.md)); `NetDormancy=DORM_Never` только у interactables-реестра.
- **Глобальные грейд-зависимости:** `r.DamageMap`-подобных консолей не плодить — все tuned-параметры через **Developer Settings** (UDeveloperSettings) — данные правятся без билда. Урок сборки: класс настроек требует модуль **DeveloperSettings** в `Build.cs` (`PrivateDependencyModuleNames`), иначе — LNK2019 по всем символам базового класса.
- **Локализация:** RU/EN с первого дня (`L10N` gather от текстов); никаких строк-конкатенаций для UI.

## 6. Структура каталогов

```
Content/
  HOE/                    ← корень контента проекта (никаких ассетов вне HOE/)
    Core/                 ← GM, PC, PS, камера, ввод (C++-зеркало)
    Gameplay/
      Combat/             ← оружие, стамины, хитбоксы
      Interaction/        ← interactables, механизмы, реестр
      Resonance/          ← состояния зон, капища, явления
      Economy/            ← крафт, предметы, торговля
    Art/
      Characters/  Environment/  Props/  Vehicles/  FX/
    Maps/
      Graybox/            ← серо-боксы прототипов (F1)
      Zones/              ← провинции (по биомам [06])
      VWS/                ← вертикал-слайс «Пепельный бор»
    Audio/  UI/  Localization/
Source/
  HOE/                    ← Game module (runtime) — проект HOE
    Public/               ← .h-файлы (include-пути; без Public/Private UBT не экспортирует пути → C1083)
      Character/  Components/  Settings/
    Private/              ← .cpp (зеркальная структура)
  HOEEditor/              ← Editor module (тулзы, валидаторы)
  HOECore/                ← общие подсистемы (без геймплейных зависимостей)
  HOEServer/              ← серверные подсистемы (метасервер-клиент)
```

**Правила:**
- 1 модуль = 1 ответственность; зависимости только «слева направо» (Core ← Gameplay ← Game; Server ни от чего кроме Core).
- Ассеты вне `Content/HOE/` запрещены; свалка `Misc/` — признак ревью-провала.
- Maps: 1 карта = 1 папка со своими подслоями и коллекциями.

## 7. Нейминг-конвенции (обязательные)

| Тип | Префикс | Пример |
|---|---|---|
| **C++ классы (модуль HOE)** | `Hoe` | `AHoeCharacter`, `UHoeStaminaComponent`, `FHoeNetTypes` |
| Static Mesh | `SM_` | `SM_Wall_Timber_02` |
| Nanite Mesh | `SM_` + тег `_N` | `SM_Spire_Gothic_N` |
| Skeleton Mesh | `SK_` | `SK_Player_Base` |
| Material | `M_` | `M_Brass_Worn` |
| Material Instance | `MI_` | `MI_Brass_Worn_Green` |
| Material Function | `MF_` | `MF_TarnishBlend` |
| Texture (albedo/normal/orm) | `T_`…`_D/_N/_ORM` | `T_Forge_Wall_D` |
| Particle System | `NS_` (Niagara) | `NS_ResonancePulse` |
| MetaSound Source | `MS_` | `MS_Fog_Ring` |
| Blueprint Class | `BP_` | `BP_SluiceGate` |
| Widget | `W_` | `W_StationBoard` |
| Animation Sequence | `A_` | `A_Sword_Light_01` |
| Anim Montage | `AM_` | `AM_Sword_Combo_A` |
| Anim BP | `ABP_` | `ABP_Player` |
| Input Action / Mapping | `IA_` / `IMC_` | `IA_Parry`, `IMC_Combat` |
| Data Asset | `DA_` | `DA_Weapon_Sword_A` |
| Curve | `CV_` | `CV_Stamina_Regen` |
| Level / Level Instance | `L_` / `LI_` | `L_Zone_Ashwood` |
| Data Layer | `DL_` | `DL_Resonance_Alarm` |
| Game Feature plugin | `GF_` | `GF_Season2_ThinVeins` |

**Имена:** PascalCase, без пробелов и кириллицы; версии через `_01`, не через `final_final`.

## 8. Definition of Done шаблона (смоук-тест первого дня)

- [ ] Проект открывается, собирается Dev Editor и Linux Server без ошибок.
- [ ] Open World-уровень 4×4 км: World Partition работает (стриминг клеток при движении).
- [ ] 3 Data Layers Резонанса созданы и переключаются из BP.
- [ ] Enhanced Input: IMC_Game + IA_Move/Look/Jump — камера 3PP (SpringArm 2.2 м, овер-плечо — [04 §1](04_gameplay_systems.md)).
- [ ] Nanite-меш + Lumen: сцена «камень/латунь/дерево» даёт корректный GI на Software RT.
- [ ] Chaos: куб предфрактурирован и разваливается от удара.
- [ ] P4 подключён, первый чек-ин сборки + конфигов прошёл; p4ignore отсекает Intermediate.
- [ ] Developer Settings-класс для тьюнов создан, параметры правятся без перекомпиляции.
- [ ] CI (nightly): Gauntlet smoke — карта грузится на dedicated server 5 минут без ошибок в логе.

## 9. Что НЕ делать в шаблоне

- Не тащить маркетплейс-стартеры «чтобы было».
- Не строить «настоящий» мир до гейта F1 — только Graybox-карты ([07 §2](07_roadmap_milestones.md)).
- Не включать Iris/GAS в контент-зависимости до решения гейта.
- Не лезть в `Engine/` (исходники) — правки движка через отдельный стрим и ревью TD.

## 10. Протокол совместной разработки (агент + разработчик)

**Агент делает (в этом репозитории, через ветки/PR):**
- C++ целиком: модули, компоненты (`UHoeStaminaComponent`, `UHoeCombatComponent`), подсистемы, конфиги `Config/*.ini`, `.uproject/.uplugin`, Editor-Python-скрипты валидации, шейдеры `.usf/.ush`, CI-workflow;
- ревью твоих диффов, синхронную правку документации, пошаговые инструкции для Blueprint-склейки (какой узел, куда, какой параметр);
- скрипты-валидаторы структуры и нейминга (§6–7) до коммита.

**Агент НЕ может (ограничения среды):**
- запускать UE-редактор и UnrealBuildTool (движок не установлен в среде) — компиляция, запуск и playtest на твоей машине;
- создавать бинарные ассеты (`.uasset/.umap`) — Blueprint-слой минимальный и описывается текстом;
- визуальный QA — только по твоим скриншотам и логам.

**Цикл итерации:**
1. Агент коммитит код/конфиг в ветку → push.
2. Ты: `git pull` → генерация файлов проекта → сборка в Rider/VS → playtest.
3. Ты: логи/скриншоты/замечания (текстом или коммитом правок).
4. Агент итерирует. Правило: логика в C++, BP — тонкий слой (ввод, UI, размещение на уровне).

**Разделение ассетов:** агент не трогает твои `.uasset`; ты не правишь руками `Source/` без согласования — иначе конфликт, который не смержится.
