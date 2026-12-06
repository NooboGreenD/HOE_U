# 16 — Инженерный план фазы F4 («Альфа → Бета»)

**Версия v0.2 (2026-12-06).** Владельцы: Technical Director + Lead Backend + Economy Designer.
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
| 28 | F4.3 | **Контент-фазы:** сезон S1 «Пепел» как Game Feature-плагин (вкл/выкл без мажорной сборки), расписание контент-волн альфы/беты, флаги фич на сервере | [05 §1, §5](05_mmo_architecture.md) | план |
| 29 | F4.4 | **Серверная валидация и анти-чит контур 1:** проверка скорости/телепорта движения, частоты добычи и экономических RPC, аномалии в телеметрию | [05 §4, §8](05_mmo_architecture.md) | план |
| 30 | F4.5 | **Топология шарда:** статическое зонирование 2+ процессов с handoff, метасервер-мок (Go, на базе `tools/weather-mock`) для кампании и экономики, пересмотр Iris при 20+ реальных клиентах | [05 §2–3](05_mmo_architecture.md), [QUICKSTART_IRIS](QUICKSTART_IRIS.md) | план |
| 31 | F4.6 | **Стенд ЗБТ и гейт G4:** сводный `latest_g4_beta_gate.json` (крэш-фри, удержание, тик-бюджет, эконом-инфляция), протокол шард-теста 1–3k CCU | [07 §8](07_roadmap_milestones.md) | план |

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
- Отчёт `Saved/ShardTelemetry/<session>.json`: метаданные, сэмплы (кольцо до 720 = 1 ч), сводка. Пишется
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
