# QUICKSTART — Стенд ЗБТ и бета-гейт G4, шард-тест 1–3k CCU (Спринт 31 / F4.6)

План: [16_f4_alpha_beta_plan.md §7](16_f4_alpha_beta_plan.md#7-спринт-31-f46--стенд-збт-и-гейт-g4).
GUI не нужен: всё проверяется по логам, JSON-отчётам и вердиктам Python-скриптов.

## Что появилось
- **`tools/beta-gate/build_g4_beta_gate.py`** — сводный гейт G4. Читает `Saved/ShardTelemetry`, `EconomyLedger`,
  `PlaytestMetrics`, `AntiCheat` (и, по желанию, `/shard/stats` метасервера) и пишет
  `HOE/Saved/BetaGate/latest_g4_beta_gate.json` с вердиктом `PASS` / `FAIL` / `INCOMPLETE`.
- **`tools/shard-test/analyze_load_test.py`** — одновременный CCU шарда по всем зонам и лестница ступеней
  250 / 500 / 1000 / 2000 / 3000.
- **`tools/shard-test/launch_load_test.ps1`** — одна и та же команда для серверной машины (`-Role Server`) и для
  генератора нагрузки (`-Role LoadGen`).
- **C++:**
  - `UHoeLoadClientSubsystem` — автопилот безголового клиента (`-HoeLoadClient`): ходит, прыгает, возвращается к точке появления;
  - `tester_cohort.json` теперь хранит `active_days_utc` — дни игры, по ним считаются D1 и D7;
  - кольцо сэмплов телеметрии зоны — 4 ч вместо 1 ч.

## Шаг 0 — сборка (один раз)
1. `git pull` → правый клик по `HOE/HOE.uproject` → **Generate Visual Studio project files** (новый файл `Zone/HoeLoadClientSubsystem.*`).
2. Собрать `Development_Editor`. Если упадёт — пришли первые ошибки, исправлю отдельным PR.
3. Python-проверки (из корня репо):
   ```
   python tools\beta-gate\build_g4_beta_gate.py --self-test
   python tools\shard-test\analyze_load_test.py --self-test
   python tools\ue-editor\hoe_editor_pipeline.py --audit-repo
   ```
   Ожидается `self-test OK …` дважды и `PASS` аудита.
4. **Удержание:** PIE → поиграть минуту → `.` (экспорт KPI) → в `HOE\Saved\PlaytestMetrics\tester_cohort.json` у тестера
   появилось поле `"active_days_utc": ["2026-12-…"]`.

## Шаг 1 — смоук шард-теста на одной машине (~25 минут, ≈ 10 ГБ ОЗУ)
1. Сервер: 1 зона, нарочно маленький лимит 8 мест.
   ```
   powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role Server -Zones 1 -MaxPlayers 8 -BotsPerZone 100 -DurationMin 23
   ```
2. Через ~30 с, когда зона загрузит карту, генератор: 10 клиентов.
   ```
   powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role LoadGen -Zones 1 -Clients 10 -DurationMin 20
   ```
3. Что проверить:
   - в логах клиентов (`HOE\Saved\Logs\HOE*.log`): `[HOE LOAD] Клиент нагрузки: автопилот включён`;
   - в логе зоны сэмплы `[HOE SHARD] … клиентов 8`: двоих отклонил лимит `MaxPlayers` (без него UE пускает только 16);
   - можно подключиться руками третьим окном (`open 127.0.0.1:7777`): его не пустят — лимит работает.
4. После того как все процессы закроются сами (~23 мин):
   ```
   python tools\shard-test\analyze_load_test.py HOE\Saved\ShardTelemetry --since-minutes 40 --stages 4,8 --target 8 --sustain-min 10
   python tools\anticheat\aggregate_anticheat.py HOE\Saved\AntiCheat --since-minutes 40
   python tools\beta-gate\build_g4_beta_gate.py --since-minutes 40
   ```
   Ожидается:
   - анализатор: `ступень 8 CCU: PASS` → `VERDICT: PASS`;
   - анти-чит: органических `hard` 0 (автопилот ходит легально);
   - гейт: `tick_budget PASS`, `economy_integrity PASS` или «нет данных» (боты не тратят колёса), итог `INCOMPLETE` — для смоука это норма:
     сессий меньше 100, когорты ЗБТ ещё нет.
5. Пришли вывод трёх команд и `HOE\Saved\BetaGate\latest_g4_beta_gate.json`.

## Шаг 2 — протокол шард-теста 1–3k CCU (на ЗБТ)
**CCU** — одновременные клиентские подключения ко всем зонам шарда в одну минуту UTC. Боты роя в CCU не входят:
это серверная нагрузка без сетевого клиента.

### 2.1. Парк машин (оценка, уточнить смоуком)
| Роль | Сколько | Что запускать |
|---|---|---|
| Сервер зон | 1 машина на 2–4 зоны (8+ ядер, 32+ ГБ) | `-Role Server -Zones 4 -MaxPlayers 300 -BotsPerZone 100` |
| Генератор | ОЗУ / ~1 ГБ клиентов на машину на `UnrealEditor`; упакованный клиент (`-ClientExe ...\HOE.exe`) легче | `-Role LoadGen -ServerHost <IP сервера> -Clients N` |
| Метасервер | опционально | `go run .` в `tools\metaserver` — для критерия `handoff` |

Для 1000 CCU: 4 зоны × 250 + генераторы на 1000 клиентов. Для 3000: 10–12 зон на 3–4 серверных машинах.
На каждом генераторе свой `-MachineTag`: он входит в `HoePlayerId` и в тег телеметрии, ID не пересекаются.
Порты зон `7777..7777+K-1` по UDP открыть в брандмауэре серверов.

### 2.2. Лестница
Ступени 250 → 500 → 1000 (→ 2000 → 3000), каждая держится 30 мин. Генераторы добавляют клиентов ступенями:
`-StepClients` каждые `-StepMinutes 35` (5 мин запаса на разгон). Пример на 4 генератора по 250 клиентов, 4 зоны:
```
# сервер (4 ч)
powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role Server -Zones 4 -MaxPlayers 300 -BotsPerZone 100 -DurationMin 145
# каждый генератор: +63 клиента каждые 35 мин -> 252 / 500 / 750 / 1000 CCU на 4 генераторах
powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role LoadGen -ServerHost 10.0.0.5 -Zones 4 -Clients 250 -StepClients 63 -StepMinutes 35 -DurationMin 140 -MachineTag lg1
```
Правила прогона:
- генераторы стартуют в пределах минуты друг от друга, сервер — за 1–2 мин до них;
- за ОЗУ и CPU генераторов следить: при > 90% ОЗУ клиенты падают, и это портит `crash_free`. Тогда убавить `-Clients`
  и добавить машину;
- ничего не убивать руками: все процессы выходят сами (`-HoeExitAfterMin`). Убитый процесс = «крэш» в маркерах.

### 2.3. Сбор и вердикт
1. С каждой машины скопировать `HOE\Saved\ShardTelemetry` (сервера и генераторы), с серверов — ещё `EconomyLedger`
   и `AntiCheat`, в одну папку, например `D:\zbt\run1\<машина>\…`.
2. Анализ нагрузки только по серверным отчётам (клиентские анализатор и так пропускает):
   ```
   python tools\shard-test\analyze_load_test.py D:\zbt\run1\srv1\ShardTelemetry D:\zbt\run1\srv2\ShardTelemetry --json D:\zbt\run1\load.json
   ```
   Вывод: CCU и статус по каждой ступени, `Наивысшая пройденная ступень`. `FAIL` на ступени = CCU набрали, но зоны не
   уложились в тик-бюджет (смотри `здоровых %` и хитчи). Это сигнал снижать `MaxPlayers` на зону и добавлять зоны.
   `NOT_REACHED` = не хватило клиентов или времени.

## Шаг 3 — гейт G4 по итогам ЗБТ
ЗБТ идёт не меньше 8 дней (раньше D7 не посчитать). Тестеры присылают свои `HOE\Saved\PlaytestMetrics\tester_cohort.json`.
Файлы можно переименовать в `tester_cohort_<ник>.json` и сложить в одну папку: профили сливаются по `tester_uuid`.
```
python tools\beta-gate\build_g4_beta_gate.py ^
  --telemetry D:\zbt\srv1\ShardTelemetry D:\zbt\srv2\ShardTelemetry D:\zbt\lg1\ShardTelemetry ^
  --econ D:\zbt\srv1\EconomyLedger D:\zbt\srv2\EconomyLedger ^
  --anticheat D:\zbt\srv1\AntiCheat D:\zbt\srv2\AntiCheat ^
  --metrics D:\zbt\testers ^
  --load-json D:\zbt\run1\load.json ^
  --metaserver http://127.0.0.1:8080
```
Читать вывод так:
- строки со `*` — обязательные критерии; `нет данных` / `мало данных` / `не набрано` → итог `INCOMPLETE`;
- `VERDICT G4: PASS` и `"g4_passed": true` в JSON = гейт пройден, переход к релизу ([07 §8](07_roadmap_milestones.md));
- `crash_free` — чистые сессии / все сессии, отдельно по ролям (`dedicated`, `client`, `standalone`) в `details.by_role`;
  список упавших сессий — `details.crashed_sessions`. Их логи и дампы — в `Saved\Logs` и `Saved\Crashes` той машины;
- пороги в отчёте (`thresholds`); D7 15% — допущение спринта, поменять: `--d7 20`.

## Если что-то не так
- **Клиенты подключаются, но стоят:** нет строки `[HOE LOAD]` → не передан `-HoeLoadClient` (или запуск без `-Role LoadGen`).
- **В зоне не больше 16 клиентов:** зона запущена не этим лаунчером (без `?MaxPlayers=`). Добавить `?MaxPlayers=300` к карте.
- **`crash_free` проваливается сразу после прогона:** анализ запущен, пока процессы ещё живы (их маркеры `clean_exit=false`).
  Дождаться выхода всех процессов или отфильтровать `--since-minutes`.
- **`load_ccu` = `NOT_REACHED` при живых клиентах:** у зон разные часы. Сэмплы сводятся по `started_utc` каждого процесса,
  поэтому на всех машинах должно быть синхронизировано время (Windows Time / NTP).
