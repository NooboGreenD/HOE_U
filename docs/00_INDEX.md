# 00 — Оглавление пакета документации

**Проект:** «Звёздный Тлен» (рабочее название; код `HOE_U`)
**Жанр:** MMORPG · открытый мир · средневековое фэнтези с нейропанком и стимпанком, уклон в реализм
**Движок:** Unreal Engine 5.8
**Версия пакета:** v0.7 (пре-продакшн, 2026-12; +UE-проект HOE в Git/LFS)

---

## Как читать пакет

Пакет построен по принципу воронки: от «зачем» к «как».

1. **[01_vision.md](01_vision.md) — Видение.** Один документ, который отвечает на вопрос «что это за игра и почему в неё будут играть». Высшая инстанция при конфликтах решений.
2. **[02_world_bible.md](02_world_bible.md) — Библия мира.** Лор, история, фракции, география двух континентов. Всё, что канон.
3. **[03_art_bible.md](03_art_bible.md) — Арт-библия.** Визуальный язык, палитры, материалы, правила интеграции инопланетных технологий в картинку. Привязана к 10 референсам в `assets/references/`.
4. **[04_gameplay_systems.md](04_gameplay_systems.md) — Игровые системы.** Non-target бой, интерактивность окружения, прогрессия, крафт, импланты, Тлен, экономика, PvP/PvE.
5. **[05_mmo_architecture.md](05_mmo_architecture.md) — MMO-архитектура.** Техстек UE 5.8, серверная топология, данные, live-ops.
6. **[06_biomes_and_zones.md](06_biomes_and_zones.md) — Биомы и зоны.** Состав открытого мира, поведение Резонанса по биомам, тировая структура.
7. **[07_roadmap_milestones.md](07_roadmap_milestones.md) — Дорожная карта.** Вехи от концепта до EA, вёртикал-слайс, команда, реестр рисков.
8. **[08_open_questions.md](08_open_questions.md) — Открытые вопросы.** Реестр решений, которые нельзя принять без продюсера/стейкхолдеров.
9. **[09_ue_project_setup.md](09_ue_project_setup.md) — UE-проект.** Чек-лист создания шаблона UE 5.8, плагины, World Partition, структура каталогов, нейминг, DoD шаблона.
10. **[10_combat_prototype_spec.md](10_combat_prototype_spec.md) — Боевой прототип.** Спецификация белых боксов F1: стамина, каденция, оружие, AI-архетипы, интерактивы арены, метрики плейтеста.
11. **[11_narrative_design.md](11_narrative_design.md) — Нарративный дизайн.** Принципы, биты сезонной арки S1–S5, квест-контейнеры (контракты, слухи, кампании), ансамбль NPC Вечного Состава, тон и подача лора.
12. **[12_bestiary.md](12_bestiary.md) — Бестиарий.** Правила существ, классы угрозы, релизный сет по 9 зонам, правила encounters, открытые вопросы.
13. **[13_biome_visual_construction.md](13_biome_visual_construction.md) — Визуальные конструкции биомов.** Кит-составы на базе референсов: общий словарь, плотность техники, стандарт станций с биомными скинами, кит-карты 9 зон, производственные правила UE.
14. **[14_vertical_slice_plan.md](14_vertical_slice_plan.md) — План вертикал-слайса «Пепельный бор» (F2 + F2.2, закрыт ✅).** Декомпозиция и отчёт по спринтам 10–18.
15. **[15_f3_production_plan.md](15_f3_production_plan.md) — План производства (F3, спринты 19–24 ✅ -> Гейт G3 пройден).** Полный системный контур (арсенал, Резонанс-инструменты, 4 мастерские ветки, «Шов»/PvP, купе Состава `VWS`, Сезон 1 «Пепел») и расширение до 9 биомов релиза.
16. **[16_f4_alpha_beta_plan.md](16_f4_alpha_beta_plan.md) — План фазы F4 «Альфа → Бета» (спринты 25–31 -> Гейт G4).** Постоянный уровень «Бор-Пассаж» (25 ✅), шард-стенд и телеметрия зоны (26 ✅), эконом-калибровка (27 ✅: журнал JSONL, анти-дюп, симулятор кранов/стоков), контент-фазы (28, код готов: сезон S1 как Game Feature-плагин, расписание волн, флаги фич), серверная валидация, топология шарда, стенд ЗБТ.

17. **[17_settlements_and_cities.md](17_settlements_and_cities.md) — Города и поселения.** Правила роста поселений по лору, иерархия рангов, планировки по регионам в нескольких вариантах, районы Валта, Пристани, Стуженя; планы — `assets/settlements/`.
18. **[18_building_style_guide.md](18_building_style_guide.md) — Стиль строений.** Три слоя в постройке, фракционные метки, врастание Жил, стиль и оформление по регионам и районам, чек-лист приёмки.
19. **[19_buildings_and_interiors.md](19_buildings_and_interiors.md) — Строения и интерьеры.** 61 строение: 10 сквозных архетипов хаб-набора, 12 типов жилья игрока (§1.9, §2.1) и уникальные здания каждого поселения и района; экстерьер, поэтажные планы интерьеров (SVG из `tools/building-plans/`), игровые функции, Жилы; концепты — `assets/buildings/`.
20. **[20_zone_asset_lists.md](20_zone_asset_lists.md) — Ассет-листы зон.** Какие SM-модули нужны каждой из 13 зон поселений и влезает ли зона в бюджет ≤ 180: семейства кита, модули из меток планов, MI-скины, ландмарки «только здесь». Смету считает `tools/building-plans/make_kits.py` (проверка — и в `hoe_editor_pipeline.py --audit-repo`).

**Шпаргалки:** [QUICKSTART_UE_GIT](QUICKSTART_UE_GIT.md) (подключение проекта к Git) · [QUICKSTART_INPUT_ASSETS](QUICKSTART_INPUT_ASSETS.md) (ввод в ассеты IMC/IA) · [QUICKSTART_NETWORK](QUICKSTART_NETWORK.md) (сетевой прототип) · [QUICKSTART_WEATHER](QUICKSTART_WEATHER.md) (резонанс-погода) · [QUICKSTART_ZONES](QUICKSTART_ZONES.md) (зонный handoff) · [QUICKSTART_CRAFT](QUICKSTART_CRAFT.md) (крафт 60 / импланты 20 / DA) · [QUICKSTART_IRIS](QUICKSTART_IRIS.md) (Iris) · [QUICKSTART_SLICE](QUICKSTART_SLICE.md) (фракции/контракты) · [QUICKSTART_TRAIN](QUICKSTART_TRAIN.md) (станция/поезд 3 вагона) · [QUICKSTART_ECONOMY](QUICKSTART_ECONOMY.md) (аукцион/цеха/почта-телеграф) · [QUICKSTART_CONTRACTS_MANIFESTATIONS](QUICKSTART_CONTRACTS_MANIFESTATIONS.md) (30 контрактов / 6 «Явлений») · [QUICKSTART_G2_PLAYTEST](QUICKSTART_G2_PLAYTEST.md) (стенд слайса и KPI G2) · [QUICKSTART_PERSISTENCE_VISUALS](QUICKSTART_PERSISTENCE_VISUALS.md) (Persistence + 3-слойная палитра/ландмарки + Editor-пайплайн) · [QUICKSTART_BESTIARY](QUICKSTART_BESTIARY.md) (экология и 5 видов бестиария бора) · [QUICKSTART_AUDIO_PLAYTEST](QUICKSTART_AUDIO_PLAYTEST.md) (аудио/MetaSounds, баррикады и Standalone-лаунчеры G2) · [QUICKSTART_ARSENAL_TOOLS](QUICKSTART_ARSENAL_TOOLS.md) (5 классов оружия, слабые точки/финты и 4 Резонанс-инструмента) · [QUICKSTART_MASTERY_PVP_SEAM](QUICKSTART_MASTERY_PVP_SEAM.md) (12 промыслов Мастерства, Путь Эхо, Риск-зона «Шов», страховка и караваны) · [QUICKSTART_WORLD_BIOMES_GUARDIAN](QUICKSTART_WORLD_BIOMES_GUARDIAN.md) (9 релизных биомов, 9 кож станций, 44 контракта 7 фракций и рейд Класса IV «Узел-Хранитель») · [QUICKSTART_F3_SEASON1_G3](QUICKSTART_F3_SEASON1_G3.md) (купе `VWS` 4-го вагона, цеховые платформы, Сезон 1 «Пепел» и Альфа-гейт G3) · [QUICKSTART_LEVEL_BORPASSAZH](QUICKSTART_LEVEL_BORPASSAZH.md) (прототип уровня «Бор-Пассаж»: `hoe.BuildBorPassazhLevel` / `hoe.AutoBuildBorPassazh`) · [QUICKSTART_SHARD_TELEMETRY](QUICKSTART_SHARD_TELEMETRY.md) (шард-стенд: телеметрия зоны, крэш-фри сессии, безголовые клиенты и боты) · [QUICKSTART_ECONOMY_LEDGER](QUICKSTART_ECONOMY_LEDGER.md) (журнал экономики JSONL, тест дюпов, симулятор кранов/стоков и агрегатор) · [QUICKSTART_GAME_FEATURE_S1](QUICKSTART_GAME_FEATURE_S1.md) (сезон S1 «Пепел» как Game Feature-плагин: `hoe.Season.*`, волны, флаги) · [QUICKSTART_ANTICHEAT](QUICKSTART_ANTICHEAT.md) (серверная валидация и анти-чит контур 1: скорость/телепорт, частота добычи и RPC, `hoe.AC.*`, JSONL-аномалии) · [QUICKSTART_SHARD_TOPOLOGY](QUICKSTART_SHARD_TOPOLOGY.md) (топология шарда: 2 зоны-процесса West/East, межпроцессный handoff через метасервер `tools/metaserver`, `hoe.Shard.*`, Iris-гейт 20+ клиентов) · [QUICKSTART_G4_BETA_GATE](QUICKSTART_G4_BETA_GATE.md) (стенд ЗБТ: сводный бета-гейт `latest_g4_beta_gate.json`, протокол шард-теста 1–3k CCU, клиент нагрузки `-HoeLoadClient`).

## Планируемые документы (следующие итерации)

- **Каталог имплантов** — полный сет DA-конфигов по 8 слотам тела (см. [04 §6](04_gameplay_systems.md)).
- **Экономика: стартовые таблицы** — профили дропа, генерация контрактов, инфляционная модель.
- **Бестиарий Шва и Садовников** — после концепт-пака Q4.
- **Язык Оковья** — ономастика, диалекты провинций (лингвист-ревью Q12).

## Акты канона (краткая шпаргалка)

- **Падение** — ~700 лет до игровых событий: с орбиты падает колониальный корабль-семя пришельцев — **Ковчег**. Не взрывается, а *прорастает*.
- **Наследие** — то, что осталось от Ковчега: Осколки, Жилы, аномальный **Шов**, поле **Резонанса**.
- **Люди технологию не понимают — они её приручили:** пар и латунь обвивают чужие нервные узлы. Церковь канонизировала технику, жестянщики ставят импланты, резчики взламывают мир.
- **Инопланетяне («Садовники») не присутствуют на сцене напрямую** — их присутствие архитектурно и сезонно (см. §5.5 Библии мира и §7 Дорожной карты).
- Хаб игроков — **Вечный Состав**: подвижный железнодорожный город, идущий сквозь все биомы.
