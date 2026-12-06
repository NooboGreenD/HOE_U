# QUICKSTART — Шард-стенд и телеметрия зоны (Спринт 26 / F4.1)

План: [16_f4_alpha_beta_plan.md §2](16_f4_alpha_beta_plan.md). GUI не нужен — всё через логи, JSON и консоль.

## Что появилось
- **`UHoeServerTelemetrySubsystem`** работает в каждом игровом мире (PIE, сервер, клиент) сам, без хоткеев:
  - раз в 5 с в лог строка `[HOE SHARD] zone0: 29.9 Гц, кадр p95 33.9 / max 41.0 мс (бюджет 33.3), хитчей 0, клиентов 4, ...`;
  - отчёт `HOE/Saved/ShardTelemetry/<сессия>.json` каждые 30 с и при закрытии мира;
  - маркер сессии `HOE/Saved/ShardTelemetry/sessions/<сессия>.json`: `clean_exit=false` на старте → `true` при штатном закрытии.
    Маркер, оставшийся `false`, — это крэш или убитый процесс (метрика «крэш-фри сессии» для гейта G4).
- **Параметры командной строки:** `-HoeTickHz=30` (бюджет кадра), `-HoeTelemetryTag=zoneA` (метка в имени файла),
  `-HoeBots=300` (серверный рой ботов при старте), `-HoeExitAfterMin=10` (штатный выход через N минут; в PIE не действует).
- **Консоль:** `hoe.Shard.Report` (отчёт сейчас), `hoe.Shard.SpawnBots 300` (рой ботов на сервере), `hoe.Telemetry.TargetTickHz 60`.

## Шаг 1 — быстрая проверка в PIE (2 минуты)
1. `git pull` → пересобрать `Development_Editor` → **Play** на `BorPassazh`.
2. В `Output Log` каждые 5 с появляются строки `[HOE SHARD] ...`.
3. Консоль (`~`): `hoe.Shard.SpawnBots 300` → в логе `Серверный рой: запрошено 300 ботов`, кадр p95 растёт.
4. `hoe.Shard.Report`, затем остановить PIE → в `HOE/Saved/ShardTelemetry/` есть `<сессия>.json`, в `sessions/` маркер с `"clean_exit": true`.

> В PIE сервер и клиенты делят один процесс с редактором, поэтому кадр — это кадр всего редактора. Честные цифры сервера — только шаг 2.

## Шаг 2 — шард-стенд (dedicated + безголовые клиенты)
```
powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_shard_test.ps1 -Zones 1 -ClientsPerZone 4 -BotsPerZone 300 -DurationMin 10
```
- Запускает dedicated-зону `zone0` на UDP 7777 (`BorPassazh`, 30 Гц, 300 ботов) и через 20 с 4 клиента `-nullrhi` без окон.
- Через 10 минут все процессы сами штатно закрываются (`-HoeExitAfterMin`). Окно сервера можно закрыть и раньше (`Ctrl+C`).
  Убийство через диспетчер задач = «крэш» в метрике (так и проверяется критерий 2 ниже).
- Варианты: `-Zones 2` (порты 7777, 7778), `-NetTickRate 60`, `-DurationMin 0` (до ручной остановки).

## Шаг 3 — сводка и вердикт
```
python tools\shard-test\aggregate_shard_telemetry.py HOE\Saved\ShardTelemetry --since-minutes 60
```
Пример вывода:
```
tag            role          min   Hz/target    p95/budget   worst hitch%  conn   out KB/s   KB/s/cl  mem MB  verdict
zone0          dedicated    10.0  29.9/30      33.9/33.3     101.7   0.10     4      160.0      40.0    2048  PASS
zone0_c0       client       10.0  90.0/30      12.0/33.3      36.0   0.00     0        0.0         -    2048  client

crash-free sessions: 5/5 = 100.00% (G4 target > 99%) -> PASS
VERDICT: PASS
```
- Сервер PASS: тикрейт ≥ 95% цели, кадр p95 ≤ 115% бюджета, хитчи (> 2× бюджета) ≤ 1% кадров.
- Простаивающий dedicated-сервер спит до бюджета тика, поэтому кадр ≈ бюджету — это норма. Перегрузка видна как
  кадр > бюджета и тикрейт ниже цели.
- `--json summary.json` сохраняет сводку; `--self-test` проверяет логику агрегатора без данных.

## Критерии приёмки спринта
1. Dedicated с `-HoeBots=300 -HoeTickHz=30` пишет `Saved/ShardTelemetry/*.json` с ненулевыми сэмплами.
2. Процесс, убитый через диспетчер задач, оставляет маркер `clean_exit=false`; штатно закрытый — `true`.
3. Агрегатор печатает таблицу и вердикт.

## Что прислать после теста
`git add HOE/Saved/ShardTelemetry` не нужно (`Saved/` в `.gitignore`). Достаточно скопировать в чат вывод шага 3
или положить `summary.json` в `docs/` и закоммитить.
