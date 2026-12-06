# QUICKSTART — Серверная валидация и анти-чит, контур 1 (Спринт 29 / F4.4)

План: [16_f4_alpha_beta_plan.md §5](16_f4_alpha_beta_plan.md#5-спринт-29-f44--серверная-валидация-и-анти-чит-контур-1).
GUI не нужен: проверка идёт через консоль (`~`), Output Log и JSONL.

## Что появилось
- **`UHoeAntiCheatSubsystem`** (`HOE/Source/HOE/{Public,Private}/Security/`). Работает только на сервере (или в одиночной игре):
  - движение: скорость (окно 2 с), телепорт, флай; поезд, респавн, рывок/толчок/крюк/отбойник не считаются читом;
  - добыча: не чаще 3 ударов в секунду (пачка 6) и не дальше 52 м от ноды;
  - серверные RPC: частота `E`-интеракта, UI-клавиш и debug-клавиш, дистанция интеракта 5 м, точка прицела ≤ 6.5 м от пешки;
  - повторы эконом-операций (Спринт 27) попадают сюда же как `econ_rate`.
- **Спринт `Shift` теперь знает и сервер** — в сетевой игре спринтующего игрока больше не тянет назад.
- **Отчёты:** `HOE/Saved/AntiCheat/<session>.jsonl`, секция `anticheat` в `Saved/ShardTelemetry/<session>.json`,
  поля `anticheat_*` в `latest_g3_alpha_gate.json`.
- **Консоль:**
  - `hoe.AC.Status` — флаги, счётчики по типам, игроки;
  - `hoe.AC.Report` — записать сводку в JSONL сейчас;
  - `hoe.AC.Cheat <speed|teleport|harvest|rpc|aim|all>` — синтетический чит на сервере для проверки детекторов.
- **Флаги** (`hoe.Flag.Set <Name> <0|1|reset>`): `AntiCheat.Movement`, `AntiCheat.Harvest`, `AntiCheat.RpcRate`,
  `AntiCheat.AimOrigin`, `AntiCheat.Enforce` (0 = только запись), `AntiCheat.DebugRpcs` (0 = debug-клавиши отключены).
- **Пороги:** `[/Script/HOE.HoeAntiCheatSettings]` в `HOE/Config/DefaultGame.ini` (Project Settings → Game → **HOE AntiCheat**).

## Шаг 0 — сборка (один раз)
1. `git pull` → правый клик по `HOE/HOE.uproject` → **Generate Visual Studio project files** (появились новые файлы `Security/`).
2. Собрать `Development_Editor`. Если упадёт — пришли первые ошибки, исправлю отдельным PR.
3. Открыть редактор, **Play**. В Output Log (фильтр `HOE AC`): `[HOE AC] Контур 1 активен: сессия …`.

## Шаг 1 — чистая игра (главная проверка, ~15 минут)
1. **Net Mode = Play As Client**, 2 игрока (как в [QUICKSTART_NETWORK](QUICKSTART_NETWORK.md)). `,` — развернуть полигон.
2. В обоих окнах поиграть как обычно:
   - бег и **спринт** (`Shift`), прыжки (`Space`), рывок (`Ctrl`), толчок другого игрока (`G`);
   - крюк «Тяга» (`=` выбрать, `СКМ`/`-` применить);
   - поездка на «Вечном Составе» и сход с него на ходу ([QUICKSTART_TRAIN](QUICKSTART_TRAIN.md));
   - смерть и респавн, добыча нод (`N`/`M` — заспавнить, бить оружием и `E`), киоски экономики (`J`, `E`).
3. Проверь: спринт клиента **не дёргает назад**.
4. Консоль: `hoe.AC.Status` → в первой строке `нарушений 0`. Мягкие события (`harvest_rate`, `rpc_rate`) возможны, если долбить `E`, — это нормально.
5. Закрыть PIE и выполнить в терминале из корня репозитория:
   ```
   python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat --since-minutes 60
   ```
   Ожидается `VERDICT: PASS` и `hard=0` у сессии.
   Если есть `hard` (например, `speed` или `teleport`), пришли строки `anomaly` из JSONL: это ложное срабатывание, порог подстрою.

## Шаг 2 — синтетические читы (~3 минуты)
1. Снова **Play** (можно одиночный PIE). В консоли: `hoe.AC.Cheat all`, затем сразу **держать `W` 3–4 секунды**.
2. Ожидается:
   - игрока бросает на 30 м вперёд, и через ≤ 0.25 с **возвращает назад** (`teleport … corrected`);
   - на разгоне (2400 см/с) через 2–3 с снова возврат (`speed … corrected`);
   - в Output Log: `harvest_rate`, `rpc_rate`, `aim_origin`; на экране — сводка синтетики.
3. Закрыть PIE и выполнить:
   ```
   python3 tools/anticheat/aggregate_anticheat.py HOE/Saved/AntiCheat --since-minutes 10 --expect-synthetic
   ```
   Ожидается `synthetic detected: aim_origin, harvest_rate, rpc_rate, speed, teleport` и `VERDICT: PASS`
   (синтетика не считается органическими нарушениями).

## Шаг 3 — флаги без сборки (~2 минуты)
1. `hoe.Flag.Set AntiCheat.Enforce 0` → `hoe.AC.Cheat teleport` → игрока бросает вперёд и **не возвращает**; в логе `teleport … logged`.
   Вернуть: `hoe.Flag.Set AntiCheat.Enforce reset`.
2. `hoe.Flag.Set AntiCheat.DebugRpcs 0` → клавиша `C` (debug-ресурсы) → ресурсы **не выданы**, в логе `debug_rpc/hard: rejected`.
   Вернуть: `hoe.Flag.Set AntiCheat.DebugRpcs reset`.
3. Через командную строку: `-HoeFlag=AntiCheat.Enforce:0`. Через ini: `bEnabled=False` в `[/Script/HOE.HoeAntiCheatSettings]` выключает весь контур.

## Шаг 4 — отчёты
- `.` (экспорт G2/G3) → `HOE/Saved/PlaytestMetrics/latest_g3_alpha_gate.json` содержит `anticheat_active: true`, `anticheat_hard_violations`, ….
- `hoe.Shard.Report` → `HOE/Saved/ShardTelemetry/<session>.json` содержит секцию `"anticheat"`.

## Что прислать
- «Шаг 1 PASS / Шаг 2 PASS» или вывод агрегатора;
- при ложных срабатываниях — строки `"type":"anomaly"` из `HOE/Saved/AntiCheat/*.jsonl` (поля `kind`, `value`, `limit`, `note`) и что делал в этот момент.
