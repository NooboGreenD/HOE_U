# HOE_U — «Звёздный Тлен» (рабочее название)

> MMORPG: средневековое фэнтези × нейропанк × стимпанк, уклон в реализм.
> Кодовое имя репозитория `HOE_U` сохранено как внутренний код проекта.

**Статус:** пре-продакшн (v0.7; UE-проект HOE подключается к Git/LFS)
**Целевой движок:** Unreal Engine 5.8 (актуальная стабильная версия на 2026 г.)
**Целевая платформа:** PC (Steam / EGS), далее — консоли текущего поколения.

## Документация

| Документ | Содержание | Статус |
|---|---|---|
| [00 — Оглавление](docs/00_INDEX.md) | Навигация по пакету документации | v0.2 |
| [01 — Видение](docs/01_vision.md) | Питч, 6 столпов, УТП, целевая аудитория, core loop | v0.2 |
| [02 — Библия мира](docs/02_world_bible.md) | История, космология «Наследия», фракции, география | v0.1 |
| [03 — Арт-библия](docs/03_art_bible.md) | Визуальный язык, палитры, материалы, референсы | v0.2 |
| [04 — Игровые системы](docs/04_gameplay_systems.md) | Non-target бой, интерактивность окружения, прогрессия, крафт, Тлен, экономика, PvP | v0.2 |
| [05 — MMO-архитектура](docs/05_mmo_architecture.md) | UE 5.8, серверная архитектура, сетевая физика, live-ops | v0.2 |
| [06 — Биомы и зоны](docs/06_biomes_and_zones.md) | 9 зон открытого мира, поведение Резонанса | v0.2 |
| [07 — Дорожная карта](docs/07_roadmap_milestones.md) | Вехи, вёртикал-слайс, команда, риски | v0.1 |
| [08 — Открытые вопросы](docs/08_open_questions.md) | Решения под продюсера + лог принятых решений | v0.2 |
| [09 — UE-проект](docs/09_ue_project_setup.md) | Чек-лист шаблона UE 5.8 (**HOE**), Git+LFS, плагины, World Partition, нейминг, протокол совместной разработки | v0.7 |
| [10 — Боевой прототип](docs/10_combat_prototype_spec.md) | Белые боксы F1: стамина, TTK, парирование, AI, метрики | v0.3 |
| [11 — Нарративный дизайн](docs/11_narrative_design.md) | Арка Садовника по битам, квест-контейнеры, NPC-ансамбль поезда | v0.4 |
| [12 — Бестиарий Оковья](docs/12_bestiary.md) | 9 зон, 227 видов в 21 провинции, 20 полевых контрактов; отдельный морской район Пролив Пепла. [Атлас с поиском](docs/assets/bestiary/index.html) · [Пролив Пепла](docs/assets/bestiary/index.html#strait) · [Карта маршрута](docs/assets/bestiary/okovye-ash-strait-map.jpg) · [Ночная вахта](docs/assets/bestiary/index.html#watch) · [Двойные приметы](docs/assets/bestiary/index.html#practice) · [Карта I–V](docs/assets/bestiary/okovye-observations.jpg) · PDF: [I](docs/assets/bestiary/okovye-field-atlas.pdf), [II](docs/assets/bestiary/okovye-field-atlas-2.pdf), [III](docs/assets/bestiary/okovye-field-atlas-3.pdf), [IV](docs/assets/bestiary/okovye-field-atlas-4.pdf), [V](docs/assets/bestiary/okovye-field-atlas-5.pdf), [Морская тетрадь 91–100](docs/assets/bestiary/okovye-ash-strait.pdf) · [Галерея](docs/assets/bestiary/README.md) | v0.15 |
| [12а — Звери Жил](docs/12a_provincial_fauna.md) | По 5 новых видов в каждой из 21 провинции. 46 случаев сращения с живыми Жилами. [Выпуск VI (PDF)](docs/assets/bestiary/okovye-field-atlas-6.pdf) · [Карта VI](docs/assets/bestiary/okovye-observations-6.jpg) · [21 тетрадь и листы 51–60](docs/assets/bestiary/README.md#указатель-по-провинциям) | Приложение к 12 |
| [12б — Второй след](docs/12b_second_trail.md) | **10 местных видов на провинцию** и 17 общих на всё Оковье. 66 новых встреч по следам знакомых обитателей. [Выпуск VII (PDF)](docs/assets/bestiary/okovye-field-atlas-7.pdf) · [Карта VII](docs/assets/bestiary/okovye-observations-7.jpg) · [Листы 61–70](docs/assets/bestiary/README.md#выпуск-vii) | Приложение к 12 |
| [12в — Знакомые в чужом краю](docs/12c_field_journal.md) | **[Полевой журнал](docs/assets/bestiary/index.html#VIII)** · 17 общих видов, 37 сцен в 18 провинциях. [Выпуск VIII с развилками (PDF)](docs/assets/bestiary/okovye-field-atlas-8.pdf) · [Карта](docs/assets/bestiary/okovye-observations-8.jpg) · [Бланк](docs/assets/bestiary/okovye-signs-8.jpg) · [Вклейки](docs/assets/bestiary/README.md#выпуск-viii) | Приложение к 12 |
| [12г — Обратной почтой](docs/12d_return_post.md) | **[Почта Дара Межевого](docs/assets/bestiary/index.html#IX)** · 21 письмо, по две версии в каждом крае. [Выпуск IX с переходами (PDF)](docs/assets/bestiary/okovye-field-atlas-9.pdf) · [Карта](docs/assets/bestiary/okovye-observations-9.jpg) · [Ведомость](docs/assets/bestiary/okovye-signs-9.jpg) · [Листы 71–80](docs/assets/bestiary/README.md#выпуск-ix) | Приложение к 12 |
| [12д — Ветер-библиотека](docs/12e_wind_library.md) | **[Вернуть подписи к рисункам](docs/assets/bestiary/index.html#X-W05-1)** · 42 игры с записками о 210 местных видах. [Выпуск X с карточками (PDF)](docs/assets/bestiary/okovye-field-atlas-10.pdf) · [Карта](docs/assets/bestiary/okovye-observations-10.jpg) · [Первая игра для печати](docs/assets/bestiary/okovye-signs-10.jpg) · [Листы 81–90](docs/assets/bestiary/README.md#выпуск-x) | Приложение к 12 |
| [12е — Пролив Пепла](docs/12f_ash_strait.md) | Отдельный морской район и десять новых концептов. [Интерактивная тетрадь](docs/assets/bestiary/index.html#strait) · [Карта маршрута](docs/assets/bestiary/okovye-ash-strait-map.jpg) · [PDF · листы 91–100](docs/assets/bestiary/okovye-ash-strait.pdf) | Приложение к 12 |
| [13 — Визуальные конструкции](docs/13_biome_visual_construction.md) | Кит-составы биомов на базе референсов, стандарт станций, тримы, концепт-арт | v0.6 |
| [14 — Вертикал-слайс F2](docs/14_vertical_slice_plan.md) | Отчёт по слайсу «Пепельный бор» (спринты 10–18, закрыт ✅) | v1.0 |
| [15 — План производства F3](docs/15_f3_production_plan.md) | Полный системный контур, 9 зон релиза, купе `VWS`, Сезон 1 «Пепел» и Альфа-гейт G3 (спринты 19–24) | v1.0 |
| [46 — Интеграция Колыбели](docs/46_cradle_implementation.md) | Техническое состояние, безопасная проверка данных и критерии непрерывной реализации E01–E15 | рабочая записка |
| [Референсы](docs/assets/references/README.md) | Маппинг визуальных референсов | v0.1 |

## Быстрая навигация по репозиторию

```
docs/                  — весь концепт-пакет документации (Markdown)
docs/assets/references — каталог визуальных референсов мира
docs/assets/bestiary   — полевой атлас (открыть index.html локально), выпуски PDF, листы bt-* и рисунки ref-*
docs/assets/concepts   — концепт-арт биомов (8 образов)
HOE/                   — UE-проект HOE (Source C++ + Config; Content — в Git LFS)
docs/QUICKSTART_UE_GIT.md — подключение UE-проекта к Git
docs/QUICKSTART_INPUT_ASSETS.md — перевод ввода в ассеты IMC/IA
docs/QUICKSTART_NETWORK.md — сетевой прототип: 2 клиента + dedicated server
docs/QUICKSTART_WEATHER.md — резонанс-погода: Покой/Тревога/Явь + метасервер-мок
docs/QUICKSTART_ZONES.md — зонный handoff: 2 зоны, 100 ботов, бюджет зоны
docs/QUICKSTART_CRAFT.md — крафт «латунь+жила»: 12 предметов, Тлен-шкала
docs/QUICKSTART_IRIS.md — Iris-сравнение и масштаб 60 игроков (спринт 9)
docs/14_vertical_slice_plan.md — план вертикал-слайса «Пепельный бор» (F2)
docs/QUICKSTART_SLICE.md — фракции и контракты (спринт 10)
docs/QUICKSTART_TRAIN.md — станция «Бор-Пассаж» и сегмент «Вечного Состава» 3 вагона (спринт 11)
docs/QUICKSTART_ECONOMY.md — региональный аукцион, цеха и почта-телеграф (спринт 13)
docs/QUICKSTART_CONTRACTS_MANIFESTATIONS.md — 30 контрактов и 6 публичных «Явлений» (спринт 14)
docs/QUICKSTART_G2_PLAYTEST.md — сквозной прогон слайса «Пепельный бор» и KPI гейта G2 (спринт 15)
docs/QUICKSTART_PERSISTENCE_VISUALS.md — Persistence, 3-слойная палитра/ландмарки и Editor-пайплайн (спринт 16)
docs/QUICKSTART_BESTIARY.md — экология и бестиарий «Пепельного бора»: 5 видов и обряд пощады (спринт 17)
docs/QUICKSTART_AUDIO_PLAYTEST.md — аудио-контур/MetaSounds, баррикады и Standalone-запуск G2 (спринт 18)
docs/15_f3_production_plan.md — инженерный план фазы F3 (спринты 19–24)
docs/QUICKSTART_ARSENAL_TOOLS.md — 5 классов оружия, слабые точки/финты и 4 Резонанс-инструмента (спринт 19)
docs/QUICKSTART_MASTERY_PVP_SEAM.md — 12 промыслов Мастерства, Тлен 0..100 / Путь Эхо, Риск-зона «Шов» и караваны (спринты 20–21)
docs/QUICKSTART_WORLD_BIOMES_GUARDIAN.md — 9 релизных биомов, 9 кож станций, дипломатия 7 фракций и рейд Класса IV «Узел-Хранитель» (спринты 22–23)
docs/QUICKSTART_F3_SEASON1_G3.md — купе VWS 4-го вагона, цеховые платформы, Сезон 1 «Пепел» и Альфа-гейт G3 (спринт 24)
tools/playtest-kpi/aggregate_g2_kpis.py — агрегатор отчётов когорты закрытого теста (100 игроков)
tools/playtest-kpi/launch_dedicated_server.ps1 — запуск Dedicated-сервера слайса UE 5.8
tools/playtest-kpi/launch_closed_playtest.ps1 — запуск Standalone-клиентов закрытого теста (-game)
tools/ue-editor/hoe_editor_pipeline.py — генератор DA/MI и валидатор нейминга/сетки UE 5.8
```

> Примечание: UE-проект **HOE** подключается в корень этого репозитория (Git + LFS) — см. [QUICKSTART](docs/QUICKSTART_UE_GIT.md) и [09 — MMO-архитектура, §2](docs/09_ue_project_setup.md).

## Claude Code ↔ редактор UE (MCP)

В проекте включён встроенный MCP-сервер UE 5.8 (плагин **Unreal MCP** / `ModelContextProtocol` + тулсеты). Сервер стартует вместе с редактором (Editor Preferences → Agentic Workflows → Model Context Protocol → *Auto Start Server*, включено по умолчанию) на `http://127.0.0.1:8000/mcp`.

1. Откройте `HOE.uproject` в редакторе.
2. Запустите Claude Code (CLI `claude` или десктоп-приложение) в корне репозитория **или** в папке `HOE/` — в обеих лежит `.mcp.json` с сервером `unreal-mcp`.
3. Если Claude не видит сервер — в консоли редактора: `ModelContextProtocol.StartServer`; при смене порта: `ModelContextProtocol.GenerateClientConfig ClaudeCode` и поправьте URL в обоих `.mcp.json`.
