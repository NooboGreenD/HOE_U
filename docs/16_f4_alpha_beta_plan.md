# 16 — Инженерный план фазы F4 («Альфа → Бета»)

**Версия v0.6 (2026-12-06).** Владельцы: Technical Director + Lead Backend + Economy Designer.
Цель фазы по [07 §1](07_roadmap_milestones.md): **шард-тесты 1–3k CCU, эконом-калибровка, контент-фазы**.
Вход: Альфа-гейт **G3** (Спринт 24, `latest_g3_alpha_gate.json`). Выход: бета-гейт **G4** — «крэш-фри сессии > 99%» ([07 §8](07_roadmap_milestones.md)).

Протокол работы прежний ([docs/09 §10](09_ue_project_setup.md)): в Git — C++, конфиги, Python/PS1-инструменты и
доки, **без бинарных `.uasset/.umap`** (их коммитит пользователь через git-lfs). Каждый спринт сдаётся с QUICKSTART
и проверяется плейтестом. GUI не критичен — проверка систем допускается через логи, JSON-отчёты и консоль.

---

## 1. Декомпозиция фазы F4 по спринтам

| Спринт | Этап | Содержание | Основание | Статус |
|---|---|---|---|---|
| **25** | F4.0 | Постоянный уровень «Бор-Пассаж»: процедурный bootstrap + спека + editor-Python, автосборка `BorPassazh.umap`, мост «карта → репо» (экспорт раскладки, сверка 4 источников) | [07 §9.1](07_roadmap_milestones.md) | ✅ (`#67–#73`) |
| **26** | F4.1 | **Шард-стенд и телеметрия зоны:** серверная подсистема телеметрии (кадр сервера p50/p95/p99 и хитчи против бюджета тикрейта, подключения, каналы, трафик, память), метрика **крэш-фри сессий** (маркеры сессий → вход гейта G4), безголовый запуск N зон + M клиентов + серверный рой ботов, агрегатор с вердиктом | [05 §2, §4, §9](05_mmo_architecture.md), хвост F1 «dedicated-замер + тьюн тикрейта» ([07 §2.1](07_roadmap_milestones.md)) | ✅ (`#74`) |
| **27** | F4.2 | **Эконом-калибровка:** журнал `[ECON TX]` → машиночитаемый JSONL, идемпотентные ID транзакций, тест дюп-атак (повтор RPC / гонка), офлайн-симулятор кранов и стоков «колёс» на когорте, ручки баланса в конфиге (`UHoeCombatSettings`, вместо бинарного `UDataAsset` — протокол [09 §10](09_ue_project_setup.md)) | [05 §4, §10](05_mmo_architecture.md) «экономика инъекций дюпов», вопрос Q6 ([08](08_open_questions.md)) | ✅ (`#75`, подтверждён плейтестом) |
| **28** | F4.3 | **Контент-фазы:** сезон S1 «Пепел» как Game Feature-плагин (вкл/выкл без мажорной сборки), расписание контент-волн альфы/беты, флаги фич на сервере | [05 §1, §5](05_mmo_architecture.md), [09 §7](09_ue_project_setup.md) (`GF_`) | ✅ подтверждён прогоном 2026-12-07 ([§4](#4-спринт-28-f43--контент-фазы)) |
| **29** | F4.4 | **Серверная валидация и анти-чит контур 1:** проверка скорости/телепорта движения, частоты добычи и экономических RPC, аномалии в телеметрию | [05 §4, §8](05_mmo_architecture.md) | ✅ подтверждён прогоном 2026-12-07 ([§5](#5-спринт-29-f44--серверная-валидация-и-анти-чит-контур-1)) |
| **30** | F4.5 | **Топология шарда:** статическое зонирование 2+ процессов с handoff, метасервер-мок (Go, на базе `tools/weather-mock`) для кампании и экономики, пересмотр Iris при 20+ реальных клиентах | [05 §2–3](05_mmo_architecture.md), [QUICKSTART_IRIS](QUICKSTART_IRIS.md) | ✅ подтверждён прогоном 2026-12-07 ([§6](#6-спринт-30-f45--топология-шарда)) |
| 31 | F4.6 | **Стенд ЗБТ и гейт G4:** сводный `latest_g4_beta_gate.json` (крэш-фри, удержание, тик-бюджет, эконом-инфляция), протокол шард-теста 1–3k CCU | [07 §8](07_roadmap_milestones.md) | код готов, ждёт смоука и прогона ([§7](#7-спринт-31-f46--стенд-збт-и-гейт-g4)) |

Арт-задачи фазы (вне инженерного плана, ведёт пользователь/арт): настоящие террейн, свет и навмеш `BorPassazh.umap` вместо пола 1×1 км.

---

## 2. Спринт 26 (F4.1) — шард-стенд и телеметрия зоны

### 2.1. Зачем
Шард-тест 1–3k CCU и гейт G4 требуют цифр, которых сейчас нет в машиночитаемом виде: в спринте 9 FPS сервера
и каналы печатались в лог раз в 5 с (`UHoeZoneSubsystem`), а «крэш-фри сессии» не считались вовсе.

### 2.2. `UHoeServerTelemetrySubsystem` (`UTickableWorldSubsystem`, `Zone/`)
- Только игровые миры (Game/PIE). Каждый кадр — реальная длительность кадра (`FPlatformTime`); окно 5 с →
  сэмпл: кадр p50/p95/p99/max мс, хитчи (> 2× бюджета), подключения, открытые каналы, трафик драйвера In/Out КБ/с
  (и на клиента), память процесса, роль процесса (dedicated / listen / standalone / client), порт.
- Бюджет тикрейта: `-HoeTickHz=N` (или CVar `hoe.Telemetry.TargetTickHz`, по умолчанию 30) — 33.3 мс при 30 Гц.
- Отчёт `Saved/ShardTelemetry/<session>.json`: метаданные, сэмплы (кольцо до 2880 = 4 ч; до Спринта 31 — 720 = 1 ч), сводка. Пишется
  каждые 30 с и при закрытии мира; консоль `hoe.Shard.Report` — немедленно.
- Метка процесса: `-HoeTelemetryTag=zoneA` (имя файла и поле `tag`).

### 2.3. Крэш-фри сессии (вход G4)
- На старте игрового мира пишется маркер `Saved/ShardTelemetry/sessions/<session>.json` с `clean_exit=false`;
  при штатном закрытии мира — `clean_exit=true`. Маркер, оставшийся `false`, = сессия, завершившаяся крэшем/kill.
- Агрегатор считает `crash_free_pct = clean / (clean + crashed)` по маркерам со всех машин; цель G4 > 99%.

### 2.4. Безголовый запуск и рой ботов
- `-HoeBots=N` на сервере (или `hoe.Shard.SpawnBots N`) — серверный рой `AHoeBotSwarm` (через `SpawnActorDeferred`,
  как в стресс-тесте), без хоткея `B`.
- `tools/shard-test/launch_shard_test.ps1`: K dedicated-зон (порты 7777+), M безголовых клиентов
  (`-game -nullrhi -nosound`) на каждую, боты, тег и тикрейт.
- `tools/shard-test/aggregate_shard_telemetry.py`: сводная таблица по процессам + вердикт
  (кадр p95 ≤ бюджета, хитчи ≤ 1% кадров, крэш-фри ≥ 99%); `--self-test` на синтетике.

### 2.5. Критерии приёмки
1. Dedicated-сервер с `-HoeBots=300 -HoeTickHz=30` пишет `Saved/ShardTelemetry/*.json` с ненулевыми сэмплами.
2. Убитый через диспетчер задач процесс даёт маркер `clean_exit=false`, штатно закрытый — `true`.
3. `aggregate_shard_telemetry.py Saved/ShardTelemetry` печатает таблицу и вердикт.

Тест: [QUICKSTART_SHARD_TELEMETRY](QUICKSTART_SHARD_TELEMETRY.md).

---

## 3. Спринт 27 (F4.2) — эконом-калибровка ✅

**Статус:** закрыт (`#75`). Плейтест пользователя: `hoe.Econ.DupeTest` PASS 6/6, двойной `E` отклонён анти-повтором,
`hoe.Econ.Audit` — 0 расхождений, агрегатор `--integrity-only` → `integrity: PASS`. Открытые находки переходят в
бэклог: дефицит стоков (~96 колёс/игроко-час, дизайн-задача) и сгорание выручки оффлайн-продавца (почта до востребования).
Первый ответ на дефицит — жильё игрока ([19 §1.9](19_buildings_and_interiors.md)): по `economy_sim.py --housing` закрывает ~28 % (≈27 колёс/игроко-час).

### 3.1. Зачем
До спринта экономика оставляла только человекочитаемые строки `[ECON TX #N]` в логе и суммарные
`wheels_generated / wheels_sunk` в KPI-экспорте G3. Этого не хватает ни для поиска дюпов (нет идентичности
операций и сверки балансов), ни для калибровки (нет разметки «откуда пришли / куда ушли колёса» по источникам).
Цель docs/04 §9 — инфляция в пределах ±10% за сезон; риск №4 реестра ([07](07_roadmap_milestones.md)) — «эконом-инфляция/дюпы».

### 3.2. `UHoeEconomyLedgerSubsystem` (`UWorldSubsystem`, `Economy/`)
- Только авторитарные миры Game/PIE (клиентский мир PIE журнал не пишет). Файл создаётся лениво при первом
  событии: `Saved/EconomyLedger/<YYYYMMDD_HHMMSS>_<guid8>.jsonl`, строка JSON на событие, дозапись построчно
  (событие переживает крэш процесса). Отключение: `-HoeNoEconLedger` или `bEnableEconomyLedger=False`.
- Схема `hoe-econ-ledger/1`. Первая строка `session_start` (карта, регион, net mode, снимок ручек баланса),
  далее у каждой строки `kind`, `entry` (порядковый номер), `session`, `t` (с от старта):

| `kind` | Когда | Ключевые поля |
|---|---|---|
| `baseline` | старт кошелька (стартовый паёк), восстановление снапшота | `wallet`, `reason` (`start`/`restore`), `wheels`, `mail_wheels`, `delta` |
| `wallet` | каждое `AddWheels` / `TrySpendWheels` | `wallet`, `delta`, `reason`, `flow`, `source`, `balance`, `expected` |
| `tx` | каждая `[ECON TX #N]` менеджера региона | `tx_id`, `type`, `actor`, `counterparty`, `item`/`count`, `lot_id`, `mail_id`, `gross`, `faucet`, `sink`, `escrow`, `note` |
| `mail_enqueue` / `mail_claim` | письмо положено в ящик / выдано | `wallet`, `mail_id`, `wheels`, `item`, `count` |
| `dup_rejected`, `mail_replay_rejected`, `mail_claim_rejected`, `rate_limited` | сработала защита от повтора | `tx_id` / `mail_id` / `op`, `since_last_ms` |
| `mail_id_collision` | тот же `MailId` с другим содержимым (рассинхрон счётчика) | `mail_id` — **FAIL** агрегатора |
| `audit` | `hoe.Econ.Audit`, тест дюпов, конец сессии | `wallets`, `drift_count`, `drifts[]` |
| `detach` | игрок покинул мир | `wheels`, `mail_wheels`, `drift` |
| `report` | `hoe.Econ.Report`, конец сессии | итоги кранов/стоков по источникам, `sink_to_faucet_ratio`, счётчики защит |
| `dupe_test` | `hoe.Econ.DupeTest` | `pass`, `checks[]` |
| `session_end` | закрытие мира | `duration_sec`, `tx_count`, `last_audit_drift` |

### 3.3. Разметка потоков «колёс»
Каждая причина `AddWheels/TrySpendWheels` размечена в `ReasonRules` (`HoeEconomyLedgerSubsystem.cpp`);
статическая проверка `tools/economy/check_reason_rules.py` падает, если в коде появилась неразмеченная причина
(в журнале она станет `unclassified` = FAIL агрегатора).

| Поток | Смысл | Источники (`source`) |
|---|---|---|
| `faucet` (кран) | колёса рождаются | `contract_payout`, `manifestation_primary/assist`, `boss_node_guardian`, `echo_pilgrim_mercy`, `season_vein/brass_supply`, `season_finale_bonus`, `caravan_escort/sabotage`, `blood_bounty`; из `tx`: курьерский расчёт за скоропорт (`MAIL_PARCEL_RAIL`, `faucet`) |
| `sink` (сток) | колёса исчезают из оборота | `guild_found_fee`, `guild_platform_upgrade`, `guild_treasury` (казна цеха не тратится — сток), `postage`, `season_bond`, `synod_tithe`, `expedition_insurance`, `vws_style_unlock`; из `tx`: налог Синода и станционный лот целиком (`AUCTION_BUY`, `sink`) |
| `transfer` (перенос) | колёса меняют владельца | `auction_buy` (деньги покупателя → налог в сток + выручка в почту продавцу, `escrow`), `mail_claim`, `pvp_drop`, `pvp_satchel` |
| `refund` | возврат стока | `postage_refund` |
| `debug` | вне баланса | `debug_c` (клавиша C), `dupe_test` |
| `baseline` | база, не кран | стартовый паёк, восстановление снапшота |

Инвариант `AUCTION_BUY`: `gross == sink + escrow`. Если продавца нет в мире, выручка сгорает
(`note=payout_lost_seller_offline`, полностью в `sink`) — это **находка спринта**: оффлайн-продавец теряет деньги,
нужна почта до востребования (кандидат в Спринт 29/30).

### 3.4. Идемпотентность и анти-дюп
- **TxId:** повтор уже применённого `TxId` отклоняется (`dup_rejected`). `AHoeRegionEconomyManager::AllocateTxId()`
  выдаёт ID не ниже максимума, виденного журналом, — откат счётчика из старого снапшота не даёт повторных ID.
- **MailId:** `AllocateMailId()` не ниже максимума `MailId`, виденного журналом (включая восстановленные ящики игроков).
  Письмо с тем же `MailId` и тем же содержимым — повтор (в ящик не кладётся); с другим содержимым — коллизия
  (письмо принимается, чтобы не потерять деньги, но это FAIL агрегатора). Письмо выдаётся не более одного раза за сессию.
- **Повтор RPC / спам E:** экономическая операция игрока (8 `Try*` менеджера) не чаще `EconOpMinIntervalSeconds`
  (0.25 с) — иначе `rate_limited`. Вложенные шаги одной операции (`TryGuildWithdraw` → `TryJoinOrFoundGuild`)
  проходят через счётчик глубины (`FHoeEconOpGuard`).
- **Гонка:** игровой поток сервера однопоточен; дюп через гонку возможен только при выдаче награды до изъятия
  источника. Менеджер уже изымает лот/письмо/стопку склада до выдачи (docs/05 §10), журнал это проверяет аудитом.
- **Аудит дрейфа:** журнал ведёт ожидаемые кошелёк и почту каждого игрока (база + все движения через API) и
  сверяет с фактом (`hoe.Econ.Audit`, при выходе игрока, в конце сессии). Любое изменение `Wheels`/`Inbox` в обход
  `AddWheels/TrySpendWheels/EnqueueIncomingMail/ClaimReadyMail` = дрейф = FAIL.
- **`hoe.Econ.DupeTest`** (внутриигровой, +1 отладочное колесо): 6 проверок — повтор `TxId`, двойная доставка
  письма, точная выдача почты, повтор RPC в том же кадре, повторная доставка уже выданного письма, аудит без дрейфа.

### 3.5. Ручки баланса и офлайн-симулятор
- Новые ручки в `UHoeCombatSettings` (Project Settings → HOE Combat → Economy, `Config/DefaultGame.ini`):
  `GuildTreasuryContributionWheels` (10, было константой), `GuildPlatformUpgradeCostPerTier` (25, было константой),
  `EconOpMinIntervalSeconds` (0.25), `bEnableEconomyLedger` (true). Вместе с существующими `StartingWheels`,
  `AuctionTaxPct`, `GuildCreationCostWheels`, `TelegraphPostageWheels`.
- `tools/economy/economy_sim.py` — Монте-Карло когорты (по умолчанию 200 игроков × 8 недель × 10 ч): Пуассоновские
  события кранов и стоков на игроко-час, стоки платятся только при достатке в кошельке. Ручки по умолчанию
  совпадают с C++ (self-test парсит `HoeCombatSettings.h`); **частоты поведения — допущения**, их нужно
  перекалибровать по реальным журналам (агрегатор печатает краны/стоки на игроко-час). `--sweep`, `--suggest`,
  `--emit-ledger` (синтетический журнал для агрегатора, `--inject-dupe` / `--inject-drift`).
- **Находка базового прогона:** при текущих наградах сток/кран ≈ **0.14** (краны ~112 колёс/игроко-час, стоки ~16;
  средний кошелёк растёт ~950 колёс в неделю). Даже обнуление наград контрактов даёт лишь 0.33 — экономике
  **не хватает стоков ~96 колёс/игроко-час** (ремонт, лицензии, аренда складов из docs/04 §9). Решение о
  новых стоках — дизайн-задача после замера реальных частот на плейтесте; ручки и инструменты для неё готовы.

### 3.6. Агрегатор `tools/economy/aggregate_econ_ledger.py`
- **Целостность (FAIL):** повтор принятого `tx_id` в сессии (с `--global-tx-ids` — между сессиями), дрейф кошелька
  (`balance != expected`, аудит/выход с дрейфом), `mail_id_collision`, неразмеченная причина, `AUCTION_BUY` с
  `gross != sink + escrow`, проваленный `dupe_test`. Сработавшие защиты (`dup_rejected`, `rate_limited`, …)
  считаются отдельно и не являются провалом.
- **Баланс:** прокси инфляции `(кран − чистый сток) / кран` в ±10% (сток/кран 0.90–1.10) при объёме кранов ≥ 300
  (иначе `INSUFFICIENT_DATA`). `--integrity-only` — вердикт только по дюпам (для коротких плейтестов).
- Коды выхода 0 / 1 / 2 (PASS / FAIL / NO DATA), `--json` — сводка, `--self-test` — 14 синтетических кейсов.

### 3.7. Критерии приёмки
1. PIE/сервер пишет `Saved/EconomyLedger/*.jsonl`: `session_start`, `baseline` на каждого игрока, строки `wallet`
   и `tx` для аукциона, цеха, почты; `report` и `session_end` при закрытии.
2. `hoe.Econ.DupeTest` → `PASS 6/6`; быстрый двойной E на аукционе даёт `rate_limited`, а не две покупки.
3. `hoe.Econ.Audit` после обычной игры → 0 расхождений.
4. `aggregate_econ_ledger.py HOE/Saved/EconomyLedger --integrity-only` → `integrity: PASS`.
5. `check_reason_rules.py`, `economy_sim.py --self-test`, `aggregate_econ_ledger.py --self-test` → PASS.

Тест: [QUICKSTART_ECONOMY_LEDGER](QUICKSTART_ECONOMY_LEDGER.md).

---

## 4. Спринт 28 (F4.3) — контент-фазы

**Статус:** подтверждён автоматическим прогоном 2026-12-07 (PIE, dedicated + 2 клиента, и отдельные процессы): волна
`Alpha_S1_Ashes` включает сезон, выключение и включение сохраняют очки и Шрам, `-HoeSeason=off`, kill-switch и закрытое
окно волны отключают сезон, флаги `Season.DirectSupply` и `Season.FinaleRewards` работают. **Исправлено:** в ассете
`GF_Season1_Ashes` не было действия регистрации, поэтому плагин был активен, а сезон нет; автосборка теперь проверяет
содержимое ассета. **Не проверялось:** `E` у Стенда Летописца (проверен `Enter`) и выдача наград финала.

### 4.1. Зачем
Live-ops каденс ([07 §5, риск 10](07_roadmap_milestones.md)) держится на «дешёвом» сезонном контенте: сезон должен
включаться и выключаться **без мажорной сборки клиента и сервера** ([05 §1, §5](05_mmo_architecture.md)).
До Спринта 28 кампания S1 «Пепел» (Спринт 24) была вшита в ядро: 12 мест модуля `HOE` напрямую звали
`AHoeSeasonCampaignManager`. Теперь сезон — **Game Feature-плагин**, а ядро знает только нейтральный интерфейс.

### 4.2. Архитектура: ядро ↔ плагин
```
HOE (ядро)                                         GF_Season1_Ashes (Game Feature-плагин, модуль HoeSeasonAshes)
  LiveOps/HoeSeasonTypes.h      EHoeCampaignRoleTrack, FHoeContentWave, FHoeFeatureFlag
  LiveOps/HoeSeasonProvider.h   IHoeSeasonProvider  <───────── FHoeSeasonAshesProvider (адаптер)
  LiveOps/HoeSeasonSubsystem.h  реестр + фасад + волны + флаги  ▲   AHoeSeasonCampaignManager / AHoeWorldSeasonScar
  LiveOps/HoeLiveOpsSettings.h  [/Script/HOE.HoeLiveOpsSettings]│   UHoeSeasonCampaignCatalogAsset, EHoeCampaignStage
  Campaign/HoeCampaignChronicleBoard.h  стенд (всегда в мире)   └── UHoeGameFeatureAction_RegisterSeason
                                                                     (Actions в GameFeatureData: Register / Unregister)
```
- **Зависимость односторонняя:** плагин зависит от `HOE`, ядро — только от движкового `GameFeatures`.
- **Точки ядра → фасад `UHoeSeasonSubsystem`:**
  - 5 начислений вклада: Босс IV +120, крафт +15, контракт +25, платформа цеха +60, Явление +45;
  - `[Enter]` и стенд — `SubmitDirectSupply`;
  - HUD — `BuildHudSnippet`;
  - KPI G3 — `FillMetrics`;
  - сейв и загрузка региона — `Write/ReadRegionSnapshot`;
  - bootstrap и вагон-таверна — `EnsureSeasonDirectors`.
- **Без провайдера** всё перечисленное — no-op: HUD пишет «Сезон: межсезонье», стенд и `[Enter]` отвечают «контент-волна не активна».
- **Прогресс не теряется.** Блоки `season_*` из `Saved/Persistence/region_ashwood.json` кэширует подсистема мира:
  - при деактивации снимок сезона уходит в кэш, акторы сезона (менеджер, шрам и его 2 жилы) удаляются, регион сохраняется;
  - при повторной активации снимок восстанавливается.

  Ключ `season_s1_campaign` прежний: старые сейвы читаются без миграции.
- **Совместимость ассетов:**
  - Стенд `AHoeCampaignChronicleBoard` остался в `/Script/HOE`: экземпляры, уже стоящие в `BorPassazh.umap`, не ломаются.
  - Для переехавших типов в `DefaultEngine.ini [CoreRedirects]` добавлены редиректы `/Script/HOE.*` → `/Script/HoeSeasonAshes.*`:
    менеджер, шрам, каталог, `FHoeCampaignChapterDef`, `EHoeCampaignStage`.
- **Плагин** `HOE/Plugins/GameFeatures/GF_Season1_Ashes/`:
  - `.uplugin`: `ExplicitlyLoaded`, `BuiltInInitialFeatureState: Registered` — при старте плагин не активен, его включает расписание;
  - включён в `HOE.uproject` вместе с `GameFeatures` и `ModularGameplay`;
  - `GameFeatureData` (`/GF_Season1_Ashes/GF_Season1_Ashes`) и каталог глав
    (`/GF_Season1_Ashes/Data/DA_SeasonCampaign_S1_Ashes`) создаёт `tools/ue-editor/create_season_game_feature_data.py`.
    Его автоматически запускает `init_unreal.py`, если ассета нет. Коммит — пользователь через LFS.

### 4.3. Контент-волны (расписание)
`[/Script/HOE.HoeLiveOpsSettings]` в `DefaultGame.ini` (Project Settings → Game → HOE LiveOps):

| Волна | Плагин | Окно UTC | Назначение |
|---|---|---|---|
| `Alpha_S1_Ashes` | `GF_Season1_Ashes` | 2026-12-01 → 2027-03-01 | альфа: кампания S1 открыта |
| `Beta_S1_Ashes` | `GF_Season1_Ashes` | 2027-03-01 → ∞ | ЗБТ (G4): повтор S1 |

- Активна **первая открытая** волна списка; пустые `StartUtc`/`EndUtc` = окно без границы.
- Сервер пересчитывает расписание каждые `ScheduleCheckIntervalSeconds` (60 с), поэтому волна открывается и закрывается без перезапуска.
- `bSeasonsEnabled=False` — **kill-switch**: ни одна волна не активируется.
- Приоритет режимов: консоль / командная строка > kill-switch > расписание.
  - `-HoeSeason=off` или `hoe.Season.Deactivate` — принудительно выключить;
  - `-HoeSeason=GF_Season1_Ashes` или `hoe.Season.Activate [Plugin]` — принудительно включить;
  - `hoe.Season.Schedule` — вернуть управление расписанию.
- `hoe.Season.Status` — режим, решение (`wave:<id>` / `kill_switch` / `no_open_wave` / `forced_*`), состояние плагина и флаги.
- **Ограничение альфы:** активация Game Feature действует на процесс. Отдельный процесс клиента сам применяет
  то же расписание (тот же ini), поэтому классы сезона на нём есть. Консольное переключение на сервере
  удалённым клиентам не передаётся. Доставка состояния волн с метасервера — Спринт 30 (метасервер-мок).

### 4.4. Серверные флаги фич
`FeatureFlags` в том же разделе ini. Переопределение — `-HoeFlag=Season.DirectSupply:0,Season.FinaleRewards:1`
или `hoe.Flag.Set <Name> <0|1|reset>`; список — `hoe.Flag.List`.

| Флаг | Где проверяется | Выключен → |
|---|---|---|
| `Season.Contributions` | ядро, `AddContribution` | системные действия не дают очков сезона |
| `Season.DirectSupply` | ядро, `SubmitDirectSupply` | стенд и `[Enter]`: «поставки временно закрыты» |
| `Season.FinaleRewards` | плагин, финал | шрам и Резонанс +1 есть, трофей / +60 колёс / репутация не выдаются |

API `UHoeSeasonSubsystem::IsFeatureEnabled(Name, Default)` — общий для будущих фич (анти-чит Спринта 29 и т.д.).

### 4.5. KPI и телеметрия
`latest_g3_alpha_gate.json`:
- поля `season_s1_points`, `season_s1_stage`, `season_s1_world_scar_active` сохранены. Вне сезона: `0`, `"inactive"`, `false`;
- новые поля: `season_active_id` (`S1_Ashes` / `none`), `season_control_mode`, `season_wave_reason`.

### 4.6. Критерии приёмки
1. `Development_Editor` собирается вместе с модулем `HoeSeasonAshes`. В редакторе есть `/GF_Season1_Ashes/GF_Season1_Ashes`
   с действием «HOE: Register Season (S1 Ashes)». Ассет создан скриптом или автозапуском и закоммичен через LFS.
2. PIE без аргументов:
   - `hoe.Season.Status` → `активен: S1_Ashes`, решение `wave:Alpha_S1_Ashes`;
   - HUD показывает строку S1;
   - `[Enter]` и стенд принимают поставки, как в Спринте 24.
3. `hoe.Season.Deactivate`:
   - тост «Сезон 1 «Пепел» закрыт», HUD «межсезонье», `[Enter]` → «межсезонье»;
   - в `Saved/Persistence/region_ashwood.json` блок `season_s1_campaign` сохранил очки.
4. `hoe.Season.Schedule`, или `hoe.Season.Activate`: сезон вернулся с **теми же очками**; если финал был пройден, шрам на месте.
5. **Без пересборки:**
   - `bSeasonsEnabled=False` в `DefaultGame.ini` или `-HoeSeason=off` → после перезапуска PIE сезон не активен;
   - `StartUtc` первой волны в будущем → `no_open_wave`.
6. Флаги:
   - `hoe.Flag.Set Season.DirectSupply 0` → стенд «временно закрыты»;
   - `hoe.Flag.Set Season.FinaleRewards 0` + `hoe.Season.AddPoints combat 400` → финал со шрамом, без наград.
7. `latest_g3_alpha_gate.json` содержит `season_active_id` и `season_wave_reason`.
8. `python3 tools/ue-editor/hoe_editor_pipeline.py --audit-repo` → PASS. Аудит проверяет и Game Feature-плагины:
   префикс `GF_`, `ExplicitlyLoaded`, зависимость `GameFeatures`, запись в `.uproject`, заголовки `Hoe*`.

Тест: [QUICKSTART_GAME_FEATURE_S1](QUICKSTART_GAME_FEATURE_S1.md).

---

## 5. Спринт 29 (F4.4) — серверная валидация и анти-чит контур 1

**Статус:** подтверждён автоматическим прогоном 2026-12-07: два бота, 33.3 игроко-минуты (бег, бой, добыча, поезд, толчки,
киоски, смерти и респавны) → `hard` 0, `soft` 0, коррекций 0; `hoe.AC.Cheat all` → пойманы все 5 читов;
`AntiCheat.Enforce 0` и `AntiCheat.DebugRpcs 0` ведут себя по критериям. **Исправлено:** после коррекции скорости точка
возврата уезжала вперёд вместе со спидхаком (выигрыш ~970 см/с при пороге 810, теперь ~260 см/с).

### 5.1. Зачем
[05 §4](05_mmo_architecture.md): сервер — авторитет движения и добычи, клиент присылает только «мнение».
Контур 1 — серверный: он ловит то, что движок не проверяет сам (телепорт, флай, частота добычи и RPC, подмена
точки прицела), и пишет аномалии в телеметрию. Второй контур (BattlEye/EAC) и графовый детект RMT ([05 §8](05_mmo_architecture.md))
сюда не входят — это бета и метасервер.

### 5.2. `UHoeAntiCheatSubsystem` (`UWorldSubsystem`, `Security/`)
Создаётся в `Game`/`PIE`-мирах, **работает только на авторитете** (dedicated / listen / standalone), клиентам ничего не реплицирует.
Проверяются только пешки игроков (`IsPlayerControlled`); боты роя `AHoeZoneBot` и NPC — нет.

| Проверка | Где | Логика | Действие при `AntiCheat.Enforce` |
|---|---|---|---|
| **Скорость** | сэмплер каждые 0.25 с | средняя горизонтальная скорость в окне 2 с > `600 × 1.35` см/с (+ скорость опоры после схода с поезда, + скорость импульса) | после 3 подряд — возврат в последнюю валидную точку |
| **Телепорт** | сэмплер | скачок за сэмпл > `max(1500 см, порог × (dt + простой ≤ 1 с))`; падение вниз не считается | возврат в последнюю валидную точку |
| **Флай** | сэмплер | средний подъём в окне > 900 см/с вне импульса | как скорость |
| **Частота добычи** | `AHoeResourceNode::OnWeaponHit` | токен-бакет 3/с, пачка 6 на игрока | удар не засчитывается |
| **Дальность добычи** | там же | игрок → нода > 5200 см (штуцер 45 м + запас) | удар не засчитывается |
| **Частота RPC** | `AHoeCharacter::Server*` | бакеты: `Interact` 6/с (пачка 10), `Ui` 8/с (12), `Debug` 3/с (6) | RPC отклонён |
| **Дальность интеракта** | `ServerInteract` | игрок → цель > 500 см (клиентский поиск 300) | RPC отклонён |
| **Точка прицела** | `ServerLightAttack`, `ServerUseActiveTool` | клиентская точка дальше 650 см от глаз пешки | заменяется глазами пешки |
| **Повтор эконом-операции** | `UHoeEconomyLedgerSubsystem::AdmitEconOp` | уже был (Спринт 27, все 8 операций региона под `FHoeEconOpGuard`) | отказ дублируется как `econ_rate` |
| **Debug-RPC** | 12 debug-`Server*` (C, X, 1–9, U, J, O, L, `,`, `[`, `\`, Insert, 0) | флаг `AntiCheat.DebugRpcs`: по умолчанию разрешены в Development, запрещены в Shipping | при выключенном флаге — отказ (нарушение); иначе пометка `info` |

**Легальные телепорты и импульсы** (без ложных срабатываний):
- респавн → `NotifyLegalTeleport` (окно тишины 1 с);
- `AHoeCharacter::LaunchCharacter` переопределён: рывок, толчок, крюк «Тяга», отбойник поезда сообщают импульс,
  порог поднимается до скорости импульса × 1.35, пока персонаж в воздухе (не дольше 6 с);
- поезд: смещение опоры (`GetMovementBase()->GetOwner()`) вычитается; после схода её скорость ещё 2 с прибавляется к порогу.

**Спринт (`Shift`) теперь на сервере:** `ServerSetSprinting`. Раньше сервер не знал о спринте, держал CMC на 420 см/с
и в сети тянул спринтующего игрока назад (резинка). Теперь порог 600 совпадает с легальной скоростью.

**Движковый контур скорости:** в `DefaultGame.ini` включён `[/Script/Engine.GameNetworkManager] bMovementTimeDiscrepancyDetection/Resolution`.
Он ловит клиентов, у которых время ходов бежит быстрее серверного (классический спидхак).

### 5.3. Флаги и настройки (без сборки)
- Флаги фич (`hoe.Flag.Set` / `-HoeFlag=`): `AntiCheat.Movement`, `AntiCheat.Harvest`, `AntiCheat.RpcRate`, `AntiCheat.AimOrigin`,
  `AntiCheat.Enforce` (False = только детект и запись), `AntiCheat.DebugRpcs` (не задан в ini → умолчание сборки; для ЗБТ — `False`).
- Пороги: `[/Script/HOE.HoeAntiCheatSettings]` в `DefaultGame.ini` (Project Settings → Game → **HOE AntiCheat**), рубильник `bEnabled`.

### 5.4. Телеметрия
- `Saved/AntiCheat/<session>.jsonl`, формат `hoe-anticheat/1`:
  - `session` — заголовок с порогами;
  - `anomaly` — `player`, `kind`, `severity` (`hard` / `soft` / `info`), `action` (`logged` / `corrected` / `rejected` / `clamped` / `allowed`),
    `value`, `limit`, координаты, `count` (с учётом подавленных: не чаще строки в 1 с на игрока и тип), `synthetic`;
  - `summary` — кумулятивные счётчики: каждые 60 с, при закрытии мира, по `hoe.AC.Report`.
- `hard`: `speed`, `teleport`, `fly`, `harvest_range`, `interact_range`, `aim_origin`, отклонённый `debug_rpc`.
  `soft`: `harvest_rate`, `rpc_rate`, `econ_rate` (может набрать и живой игрок, долбящий `E`).
- Секция `anticheat` в отчёте `Saved/ShardTelemetry/<session>.json` (Спринт 26).
- Поля G3 (`latest_g3_alpha_gate.json`): `anticheat_active`, `anticheat_hard_violations`, `anticheat_soft_events`,
  `anticheat_debug_rpc_events`, `anticheat_corrections`, `anticheat_rejections`.
- Агрегатор: `python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat [--expect-synthetic] [--json out.json]`, `--self-test`.
  Вердикт: органические (не синтетические) `hard` ≤ 1 на игроко-час; с `--expect-synthetic` все 5 синтетических читов пойманы.
- Консоль: `hoe.AC.Status`, `hoe.AC.Report`, `hoe.AC.Cheat <speed|teleport|harvest|rpc|aim|all>` (синтетический чит на сервере, не Shipping).

### 5.5. Критерии приёмки
1. `Development_Editor` собирается. В логе PIE: `[HOE AC] Контур 1 активен: сессия …`.
2. **Чистая игра без ложных срабатываний** (PIE, `Play As Client`, 2 игрока, ≥ 15 мин на игрока):
   спринт, прыжки, рывки, толчки, крюк «Тяга», поездка на «Вечном Составе» и сход с него, смерть и респавн, добыча, киоски.
   `aggregate_anticheat.py` → `hard` = 0 (вердикт PASS), коррекций нет. Спринт клиента не дёргает назад.
3. **Синтетика:** `hoe.AC.Cheat all` (и держать `W` 3 с) → игрока возвращает назад после скачка 30 м, затем после разгона;
   в логе `[HOE AC] … teleport/hard: corrected`, `speed`, `harvest_rate`, `rpc_rate`, `aim_origin`.
   `aggregate_anticheat.py --expect-synthetic` → PASS; органических нарушений по-прежнему 0.
4. `hoe.Flag.Set AntiCheat.Enforce 0` + `hoe.AC.Cheat teleport` → аномалия `logged`, игрока **не** возвращает.
5. `hoe.Flag.Set AntiCheat.DebugRpcs 0` + клавиша `C` → ресурсы не выданы, аномалия `debug_rpc/hard: rejected`.
6. Отчёт `Saved/ShardTelemetry/<session>.json` содержит секцию `anticheat`; `latest_g3_alpha_gate.json` — поля `anticheat_*`.
7. `--audit-repo` → PASS, `check_reason_rules.py` → PASS, `aggregate_anticheat.py --self-test` → PASS.

Тест: [QUICKSTART_ANTICHEAT](QUICKSTART_ANTICHEAT.md).

---

## 6. Спринт 30 (F4.5) — топология шарда

**Статус:** подтверждён автоматическим прогоном 2026-12-07: переход West → East → West пешком с сохранением состояния,
откат при выключенной East и при выключенном метасервере, прогон 10 мин (2+2 клиента и один управляемый) → 65 из 65
переходов, p95 338 мс, replay 0, анти-чит 0. `/campaign` и `/economy` суммируют обе зоны, регион пишет только West.
**Исправлено:** PS1-скрипты не разбирались в Windows PowerShell 5.1 (UTF-8 без BOM); прямая поставка (`Enter`) не
попадала в `/campaign`; `-HoeExitAfterMin` у клиента отсчитывался заново после каждого перехода.

### 6.1. Зачем
До сих пор каждый dedicated-процесс был отдельным миром: шард-стенд Спринта 26 поднимал K зон, но игрок не мог
перейти из одной в другую, а кампания и экономика жили внутри процесса. [05 §2–3](05_mmo_architecture.md) требуют:
**регион = несколько зон-процессов**, переход между ними — handoff через бэкенд, общие кампания и экономика — в метасервере.
Спринт 30 — минимальная рабочая версия: **статическое** зонирование (границы заданы в конфиге, без динамической
балансировки) и метасервер-мок на Go.

### 6.2. Зонирование и handoff (`UHoeShardSubsystem`, `Zone/`)
- **Полосы по оси X**, `[/Script/HOE.HoeShardSettings] +Zones=(Name, MinX, MaxX, Host, Port, SpawnPoint)`.
  «Бор-Пассаж»: **West** `X < 1500` (станция, верстак, норы, враги — порт 7777), **East** `X ≥ 1500`
  (разлом «Шва» `(2800, 900)` R 1100 и дальняя петля рельс — порт 7778). Владелец региона — West.
- Режим включается **только** аргументом процесса `-HoeShardZone=<Name>` на сервере. PIE и одиночный сервер не меняются.
- **Стабильный ID игрока:** `?HoePlayerId=<id>` в URL подключения. Слот persistence — `Player_<id>`
  (`UHoeSocialEconomyComponent::SetPersistentSlotOverride`); позывной «Резонатор #N» остаётся локальным для процесса.
  Без ID — прежний слот `Resonator_N`.
- **Поток handoff:**
  1. игрок вышел за край полосы дальше гистерезиса (400 см) и не стоит на вагоне;
  2. сервер-источник собирает снапшот `hoe_character_v1` (`BuildCharacterSnapshotObject`), пишет страховочную копию на диск
     (`HandoffOut`), замораживает пешку;
  3. `POST /handoff/begin` → одноразовый токен + адрес соседа из реестра;
  4. `ClientTravel("host:port?HoeHandoff=<token>?HoePlayerId=<id>")`; EndPlay-сейв пешки-источника подавлен;
  5. сосед: `AHoeGameMode::InitNewPlayer` читает опции, `RestartPlayer` → `POST /handoff/claim` → `ApplyCharacterSnapshotObject`
     → телепорт на точку прибытия (`NotifyLegalTeleport` — анти-чит не срабатывает).
- **Отказы:**
  - сосед не шлёт heartbeat или метасервер молчит → «граница закрыта»: игрока откатывает внутрь своей полосы, повтор через 5 с;
  - токен просрочен (60 с), повторный или чужой → сосед берёт профиль `Player_<id>.json` с диска (копия `HandoffOut`);
  - клиент не ушёл по `ClientTravel` за 20 с → кик. Снапшот уже отдан токеном — двойного присутствия нет.
- **Анти-дюп:** токен одноразовый, привязан к зоне-получателю и ID игрока. Новый `begin` вытесняет старый незакрытый токен.
  Снапшот отдаётся метасервером ровно один раз.
- **Регион:** `region_ashwood.json` пишет только зона-владелец (`IsRegionAuthority`), иначе два процесса затирали бы его друг другу.

### 6.3. Метасервер-мок `tools/metaserver` (Go 1.22+, `go run .`)
Надмножество `tools/weather-mock`: все прежние эндпоинты (`/weather`, `/set`, `/persistence/*`, `/health`) совместимы.
`weather-mock` оставлен как есть.

| Эндпоинт | Назначение |
|---|---|
| `POST /shard/register` | регистрация зоны + heartbeat каждые 5 с (жива 15 с), счётчик рестартов по `instance` |
| `GET /shard/zones` | реестр: адрес, полоса X, игроки, владелец региона, `alive` |
| `POST /handoff/begin` / `claim` | токены handoff (TTL 60 с): `target_offline` 409, `already_claimed` 409, mismatch 403, `expired` / `superseded` 410 |
| `POST /shard/report` | батч зоны раз в 5 с: вклад кампании по трекам + потоки колёс; идемпотентно по `(instance, seq)` |
| `GET /campaign` | общий прогресс кампании шарда по трекам и зонам. Зоны опрашивают его раз в 10 с, тост 262 |
| `GET /economy` | потоки колёс региона (faucet / sink / transfer / refund / debug) по зонам, нетто |
| `GET /shard/stats` | `hoe-shard-stats/1`: счётчики handoff, латентность p50/p95/max, игроки сейчас/пик, `iris_review_due` |

Покрытие: `go test ./...` — 12 тестов (happy path, replay, просрочка, вытеснение, зона недоступна, валидация, дедуп
отчётов, реестр и рестарты, перезагрузка с диска, Iris-гейт).

### 6.4. Честные границы контура F4.5
- Каждый процесс грузит **всю карту**. Враги, ноды и поезд в чужой полосе симулируются, но игроку не видны и не синхронизированы.
  Соседей через границу не видно — «призраков» (proxy-реплик) нет.
- **«Вечный Состав»** симулируется каждым процессом независимо. Пассажира не передают, пока он стоит на вагоне: handoff
  произойдёт, когда он сойдёт уже в чужой полосе.
- Операции региона (аукцион, цеха, казна) в зоне-не-владельце работают локально и **не сохраняются**. Маршрутизация
  региональных операций в зону-владельца — бэкенд-контур беты.
- Кампания шарда — сумма вкладов в метасервере (сводка и тост). Локальный прогресс сезона каждого процесса считается как раньше.
- Handoff = переподключение клиента (загрузка карты, 1–4 с). Бесшовный переход — отдельная задача после G4.

### 6.5. Пересмотр Iris при 20+ реальных клиентах
Решение F1 ([QUICKSTART_IRIS](QUICKSTART_IRIS.md)): «простая репликация достаточна, revisit при 20+ реальных игроках».
Теперь триггер автоматический:
- зона пишет в лог `[SHARD] IRIS REVIEW`, когда у неё ≥ `IrisReviewClientThreshold` (20) соединений;
- метасервер поднимает `players.iris_review_due` по пику суммы клиентов живых зон;
- `check_shard_topology.py` печатает Iris-гейт.

При срабатывании повторяется замер QUICKSTART_IRIS Шаги 1–3 на шард-стенде, и вердикт фиксируется здесь.
Ботов в счёт не берут: они не создают клиентских соединений.

### 6.6. Критерии приёмки
1. `Development_Editor` собирается. PIE без `-HoeShardZone` ведёт себя как раньше: профиль грузится в BeginPlay, тоста `[ШАРД]` нет.
2. `go test ./...` в `tools/metaserver` проходит. `go run .` отвечает на `/health` и `/weather`, как раньше.
3. `launch_shard_topology.ps1 -ClientsPerZone 0`, затем вручную: клиент `open 127.0.0.1:7777?HoePlayerId=me`, идти на восток
   за `X = 1500` → лог West `[SHARD] Handoff OUT me -> East`, лог East `[SHARD] Handoff IN -> East: Player_me, снапшот применён`.
   Колёса, инвентарь и Тлен совпадают. Анти-чит не даёт `teleport`. Обратно на запад — то же самое.
4. Закрыть окно East и идти на восток → тост «Граница закрыта», игрока откатывает в West. Через 5 с — повтор.
5. Soak: `launch_shard_topology.ps1` (2+2 клиента, пинг-понг 45 с, 10 мин) → `check_shard_topology.py --min-handoffs 20` → PASS
   (≥ 99 % завершённых, replay 0, p95 ≤ 5 с).
6. Вклад в кампанию в обеих зонах (верстак в West, Явление в East) → `GET /campaign` суммирует по зонам,
   тост 262 «Кампания шарда» в обеих зонах. `GET /economy` показывает потоки обеих зон.
7. `region_ashwood.json` пишет только West. При закрытии East в его логе: `[PERSISTENCE] Регион не сохранён (…): эта зона шарда не владелец региона`.
8. `--audit-repo` → PASS, `check_shard_topology.py --self-test` → PASS.

Тест: [QUICKSTART_SHARD_TOPOLOGY](QUICKSTART_SHARD_TOPOLOGY.md).

---

## 7. Спринт 31 (F4.6) — стенд ЗБТ и гейт G4

### 7.1. Зачем
[07 §8](07_roadmap_milestones.md): **G4 — бета-стабильность, крэш-фри сессии > 99% → релиз**. Спринты 26–30 дали
по отдельному инструменту на каждую часть картины: телеметрия и маркеры сессий (26), журнал экономики (27),
анти-чит (29), handoff и метасервер (30). Каждый печатает свой вердикт для одной машины. Для ЗБТ нужен **один
машиночитаемый ответ** по данным со всех серверов и клиентов, плюс воспроизводимый **протокол нагрузки 1–3k CCU**.
Гейт G3 писала игра (`latest_g3_alpha_gate.json`, один процесс). G4 сводит десятки процессов, поэтому его
собирает внешний агрегатор, а не `UHoeMetricsLogger`.

### 7.2. Сводный гейт `tools/beta-gate/build_g4_beta_gate.py`
Читает папки `Saved/*` (с одной машины или собранные со всех) и пишет `Saved/BetaGate/latest_g4_beta_gate.json`
(`hoe-g4-beta-gate/1`) и копию в `Saved/BetaGate/history/`. Вердикты инструментов прошлых спринтов не
переписываются: агрегатор импортирует их функции (`aggregate_shard_telemetry`, `aggregate_econ_ledger`,
`aggregate_anticheat`, `check_shard_topology`, новый `analyze_load_test`).

| Критерий | Обяз. | Источник | Порог по умолчанию |
|---|---|---|---|
| `crash_free` | да | маркеры `Saved/ShardTelemetry/sessions` (серверы **и** клиенты) | > 99%, не меньше 100 сессий |
| `tick_budget` | да | отчёты зон `Saved/ShardTelemetry/*.json` | каждый сервер, проживший ≥ 5 мин: тик ≥ 95% цели, кадр p95 ≤ 115% бюджета, хитчи ≤ 1% |
| `load_ccu` | да | те же отчёты, общая шкала UTC (§7.4) | ступень **1000 CCU** держится 30 мин в тик-бюджете; 3000 — растяжка |
| `retention` | да | `Saved/PlaytestMetrics/tester_cohort*.json` | D1 ≥ 35% (цель G2, [07](07_roadmap_milestones.md)), **D7 ≥ 15% (допущение)**, когорта ≥ 20 |
| `economy_inflation` | да | `Saved/EconomyLedger` | сток/кран 0.90–1.10 (инфляция ±10% за сезон, [04 §9](04_gameplay_systems.md)) |
| `economy_integrity` | да | там же | 0 дюпов, дрейфов, коллизий |
| `anticheat` | нет | `Saved/AntiCheat` | органических `hard` ≤ 1 на игроко-час |
| `handoff` | нет | `/shard/stats` метасервера | ≥ 99% завершённых, replay 0, p95 ≤ 5 с |

- Статусы критерия: `PASS`, `FAIL`, `NO_DATA`, `INSUFFICIENT_DATA` (мало сессий или молодая когорта), `NOT_REACHED`
  (CCU не набран).
- Итог: `FAIL`, если провален хоть один обязательный критерий. `INCOMPLETE`, если провалов нет, но части данных не хватает.
  `PASS` (`g4_passed: true`) — только когда все обязательные критерии `PASS`. Коды выхода: 0 / 1 / 2.
- Крэш-фри — строгое `> 99%`, как в Спринте 26. Провал засчитывается и на малой выборке. PASS требует ≥ 100 сессий:
  иначе один крэш решает вердикт.
- Пороги и границы меняются флагами (`--d1`, `--d7`, `--ccu-target`, `--min-sessions`…), значения пишутся в отчёт (`thresholds`).
- Tx-ID разных зон шарда независимы, поэтому экономика сводится без `--global-tx-ids`.

### 7.3. Удержание D1/D7 (C++: `UHoeMetricsLogger`)
До Спринта 31 профиль тестера хранил только `first_seen_utc`, `last_seen_utc` и флаг `d1_retained` («вернулся в любой
другой день»). Этого мало для классического D7. Теперь профиль пишет `active_days_utc`: дни UTC без повторов.
- **Классический DN** = тестер играл ровно в день `first_seen + N`. В знаменатель идут только тестеры, у которых этот
  день уже наступил (`--as-of`). Поэтому D7 появляется не раньше 8-го дня ЗБТ.
- Профили одного тестера с разных машин сливаются по `tester_uuid`. Старые профили без массива считаются по-старому
  (D1 по флагу, D7 по `last_seen ≥ first + 7`, «скользящий») и помечаются `legacy_profiles`.

### 7.4. Протокол шард-теста 1–3k CCU
**CCU** — одновременные клиентские подключения ко всем серверным процессам шарда в одну и ту же минуту UTC.
Боты роя (`-HoeBots`) создают серверную нагрузку, но соединений не дают, поэтому в CCU **не входят**: в отчёте они
отдельной строкой. Это то же правило, что у Iris-гейта (§6.5).

- **Топология нагрузки.** Зоны — независимые экземпляры региона («каналы») на серверных машинах, по `MaxPlayers`
  мест (по умолчанию 300). Это первый шаг к горизонтальному масштабу без динамической балансировки. Handoff (§6)
  проверяется отдельным soak'ом, на CCU он не влияет.
- **Лестница:** 250 → 500 → 1000 → 2000 → 3000 CCU, каждая ступень держится ≥ 30 мин (`-StepMinutes 35` с запасом на разгон).
- **Ступень пройдена**, если CCU держался 30 мин подряд и в этом окне ≥ 95% сэмплов всех зон здоровы (тик ≥ 95%,
  p95 ≤ 115% бюджета), а хитчи ≤ 1% кадров. Итог анализатора — наивысшая пройденная ступень. Для G4 нужна 1000.
- **`analyze_load_test.py`** сводит сэмплы зон (окно 5 с) в минутные корзины по абсолютному времени
  (`started_utc + t_sec`). Поэтому зоны, запущенные в разное время на разных машинах, суммируются правильно.
- **Клиенты нагрузки** — `launch_load_test.ps1 -Role LoadGen`: безголовые `-nullrhi` клиенты с автопилотом
  `-HoeLoadClient` (`UHoeLoadClientSubsystem`). Без автопилота клиент стоит, сервер не получает `ServerMove`, и нагрузка
  занижается. Автопилот блуждает в радиусе 25 м от точки появления, иногда прыгает и стоит ~20% времени. Движение
  легальное, анти-чит его не трогает. У каждого клиента стабильный `HoePlayerId` и свой тег телеметрии, а выходят
  клиенты штатно, к концу прогона. Поэтому клиентские маркеры тоже идут в `crash_free`.
- **`MaxPlayers`.** `AGameSession` в UE по умолчанию пускает 16 игроков. Лаунчер передаёт `?MaxPlayers=N` в URL карты
  зоны. Стенды Спринтов 26 и 30 (≤ 8 клиентов на зону) этого не замечали.
- **Кольцо сэмплов телеметрии** увеличено с 1 до 4 ч (2880 × 5 с), чтобы лестница целиком попадала в один отчёт.
- **Честная граница.** Клиент на `UnrealEditor -game -nullrhi` занимает порядка 0.6–1.2 ГБ ОЗУ (оценка, замерить на
  смоуке). На 1000 CCU нужен парк генераторов или упакованный клиент (`-ClientExe`). Если реальных подключений не
  хватает, `load_ccu` остаётся `NOT_REACHED`, и гейт честно показывает `INCOMPLETE`. Ботами CCU не добирается.

### 7.5. Критерии приёмки
1. `Development_Editor` собирается (новые `Zone/HoeLoadClientSubsystem.*`, правки `HoeMetricsLogger.cpp`,
   `HoeServerTelemetrySubsystem.cpp`).
2. `build_g4_beta_gate.py --self-test`, `analyze_load_test.py --self-test` → OK. Self-test'ы прошлых агрегаторов не сломаны.
3. После PIE-сессии в `Saved/PlaytestMetrics/tester_cohort.json` у тестера есть `active_days_utc`.
4. **Смоук на одной машине** (≈ 10 ГБ ОЗУ на клиентов): `launch_load_test.ps1 -Role Server -Zones 1 -MaxPlayers 8 -DurationMin 23`,
   затем `-Role LoadGen -Zones 1 -Clients 10 -DurationMin 20`.
   - В логах клиентов: `[HOE LOAD] Клиент нагрузки: автопилот включён`, пешки ходят.
   - В зоне ровно 8 подключений: лимит `?MaxPlayers` работает (двоих отклонили).
   - `analyze_load_test.py HOE/Saved/ShardTelemetry --stages 4,8 --target 8 --sustain-min 10` → PASS.
   - `aggregate_anticheat.py` → органических `hard` нет.
5. `build_g4_beta_gate.py` по данным смоука пишет `HOE/Saved/BetaGate/latest_g4_beta_gate.json`. Вердикт `INCOMPLETE`
   ожидаем (мало сессий и когорта ЗБТ), но `tick_budget` и `economy_integrity` — `PASS`.
6. Прогон лестницы до 1000 CCU и сам G4 — на ЗБТ, когда будет парк генераторов. Это не условие закрытия спринта.

Тест и протокол: [QUICKSTART_G4_BETA_GATE](QUICKSTART_G4_BETA_GATE.md).
