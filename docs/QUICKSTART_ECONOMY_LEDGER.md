# QUICKSTART — Журнал экономики, тест дюпов и симулятор кранов/стоков (Спринт 27 / F4.2)

План: [16_f4_alpha_beta_plan.md §3](16_f4_alpha_beta_plan.md). GUI не нужен: проверка идёт через консоль, лог и JSONL.
Управление стойками экономики прежнее ([QUICKSTART_ECONOMY](QUICKSTART_ECONOMY.md)): `J`/`U` — стойки, `H` — режим, `P` — витрина, `E` — операция, `C` — +50 колёс.

## Что появилось
- **`UHoeEconomyLedgerSubsystem`** сам работает в серверном/PIE-мире. Каждое движение «колёс», каждая `[ECON TX #N]`
  и каждое письмо почты пишутся строкой JSON в `HOE/Saved/EconomyLedger/<сессия>.jsonl`.
  В логе: `[ECON LEDGER] Журнал экономики сессии ...: <путь>`.
- **Анти-дюп:**
  - повтор `TxId` отклоняется;
  - повтор письма с тем же `MailId` отклоняется, и письмо выдаётся только один раз;
  - экономическая операция одного игрока проходит не чаще 0.25 с, иначе в логе `[ECON DUP] ... отклонена`.
- **Аудит дрейфа:** журнал знает, сколько колёс *должно* быть в кошельке и почте каждого игрока, и сверяет это с фактом.
- **Консоль:** `hoe.Econ.Report` (сводка кранов/стоков), `hoe.Econ.Audit` (сверка), `hoe.Econ.DupeTest` (6 атак на кошелёк).
- **Ручки баланса** (Project Settings → Game → HOE Combat → Economy): `GuildTreasuryContributionWheels`,
  `GuildPlatformUpgradeCostPerTier`, `EconOpMinIntervalSeconds`, `bEnableEconomyLedger` + прежние
  `StartingWheels`, `AuctionTaxPct`, `GuildCreationCostWheels`, `TelegraphPostageWheels`.
- **Инструменты** `tools/economy/`: `aggregate_econ_ledger.py` (вердикт), `economy_sim.py` (симулятор), `check_reason_rules.py`.

## Шаг 1 — тест дюпов в PIE (2 минуты)
1. `git pull` → пересобрать `Development_Editor` → **Play** (1 игрок или 2 через `Play As Client`).
2. Консоль (`~`): `hoe.Econ.DupeTest`. Ожидается зелёная строка на экране и в логе:
   `[ECON LEDGER] hoe.Econ.DupeTest: PASS — 6/6 проверок пройдено (кошелёк ..., журнал <сессия>.jsonl)`.
   Проверки:
   - повтор `TxId`;
   - двойная доставка письма;
   - точная выдача почты;
   - повтор RPC в том же кадре;
   - повторная доставка уже выданного письма;
   - аудит без дрейфа.

   Кошелёк получит +1 отладочное колесо.
3. `hoe.Econ.Audit` → `расхождений 0 (PASS)`.

## Шаг 2 — обычная игра + повтор RPC (5 минут)
1. `U` (станция) или `J` (полевой ряд), `C` пару раз.
2. Сделай по 1–2 операции на каждой стойке:
   - аукцион: купить лот (`E`), `H` → выставить предмет;
   - цех: учредить цех, `H` → вклад;
   - почта: `H` → отправить посылку, затем `H` → забрать.
3. **Двойной E:** у аукциона в режиме покупки нажми `E` дважды максимально быстро. Должна пройти одна покупка,
   а в логе — `[ECON DUP] ...: операция AUCTION_BUY через N мс после предыдущей — отклонена`.
   При обычном темпе нажатий (реже 4 раз в секунду) защита не мешает.
4. `hoe.Econ.Report` → в логе одна сводная строка:
   `[ECON LEDGER] Отчёт (console): краны ..., стоки ..., сток/кран ..., TX ..., дюпов отклонено ..., дрейф 0`.
5. Останови PIE. В конце файла журнала будут строки `audit`, `report` и `session_end`.

## Шаг 3 — сводка и вердикт
```
python tools\economy\aggregate_econ_ledger.py HOE\Saved\EconomyLedger --since-minutes 120 --integrity-only
```
- `integrity: PASS` — нет дюпов и дрейфа: TxId не повторяются, кошельки сходятся, почта не задвоена, все причины размечены.
- `protections fired: rate_limited=1, mail_replay_rejected=2, ...` — защиты, которые **сработали** (это хорошо).
- Без `--integrity-only` добавляется вердикт баланса: сток/кран 0.90–1.10 (прокси инфляции ±10%).
  Для короткого плейтеста с `C` (debug) и малым объёмом кранов будет `INSUFFICIENT_DATA` или `FAIL` — это ожидаемо;
  важна строка `per player-hour: faucet ..., net sink ...` — реальные частоты для симулятора.
- Коды выхода: 0 PASS, 1 FAIL, 2 нет данных. `--json econ_summary.json` сохраняет сводку.

## Шаг 4 — симулятор (без движка)
```
python tools\economy\economy_sim.py                     # 200 игроков x 8 недель, вердикт
python tools\economy\economy_sim.py --sweep             # сток/кран: награды контрактов x налог аукциона
python tools\economy\economy_sim.py --suggest           # что нужно, чтобы выйти на сток/кран 1.0
python tools\economy\economy_sim.py --set auction_tax_pct=20 --set rate.contract_payout=0.8
python tools\economy\economy_sim.py --housing           # жильё игрока (docs/19 §1.9): какую долю дефицита закрывает
```
Базовый прогон сейчас даёт **сток/кран ≈ 0.14**: краны ~112, стоки ~16 колёс на игроко-час. Значит, экономике
не хватает стоков, и это находка спринта (docs/16 §3.5). Частоты поведения в симуляторе — допущения;
после шага 3 их можно подставить через `--set rate.<источник>=<в час>`.
Жильё игрока (docs/19 §1.9) в базовом прогоне выключено (`housing_enabled=0`). Отчёт `--housing` показывает: черновые цены
жилья закрывают ~28 % дефицита (сток/кран 0.14 → 0.39).

## Проверки без движка (уже прогнаны в репо)
```
python tools\economy\check_reason_rules.py              # все 25 причин AddWheels/TrySpendWheels размечены
python tools\economy\aggregate_econ_ledger.py --self-test
python tools\economy\economy_sim.py --self-test
```

## Критерии приёмки спринта
1. PIE пишет `HOE/Saved/EconomyLedger/*.jsonl`: `session_start`, `baseline`, строки `wallet`/`tx` по аукциону, цеху и почте, `report`/`session_end`.
2. `hoe.Econ.DupeTest` → `PASS 6/6`; двойной `E` на аукционе даёт `rate_limited`, а не две покупки.
3. `hoe.Econ.Audit` после обычной игры → 0 расхождений.
4. Агрегатор с `--integrity-only` → `integrity: PASS`.

## Что прислать после теста
`Saved/` в `.gitignore`, коммитить журналы не нужно. Достаточно скопировать в чат вывод шага 3 (и строку `DupeTest`).
Если что-то упало, пришли строки `[ECON DUP]` / `[ECON DRIFT]` из `Output Log`.
