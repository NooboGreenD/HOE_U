# QUICKSTART — Прототип уровня «Бор-Пассаж» (Спринт 25 / Фаза F4)

Уровня `BorPassazh.umap` в репозитории **пока нет**. Прототип строится процедурно
акторами — тем же способом, что и полигон F3 (хоткеи `U` / `,`), но из фиксированных
мировых координат, чтобы грузился «из коробки».

## Главное: всё автоматически (Спринт 25 закрыт)

1. `git pull` → пересобрать `Development_Editor` → открыть редактор.
2. При **первом** запуске `BorPassazh.umap` ещё нет: редактор откроет пустую карту, а через
   несколько секунд `HOE/Content/Python/init_unreal.py` сам соберёт и откроет
   `/Game/HOE/Maps/BorPassazh` (в `Output Log`: `[BOR-PASSAZH] DONE: ... 14/14`).
3. Дальше карта открывается сама — она прописана как `EditorStartupMap` и `GameDefaultMap`
   в `Config/DefaultEngine.ini`. Жмите **Play**: станция, «Вечный Состав», перрон, верстак, враги,
   Молельня, Стенд S1, караван и «Шов» уже стоят; экономику/биомы/погоду/кампанию поднимает
   `UHoeLevelBootstrapSubsystem`. Хоткей `,` на этой карте ничего не дублирует.
4. Закоммитьте карту (LFS): `git lfs lock HOE/Content/HOE/Maps/BorPassazh.umap` → `git add` → `git commit`.

Отключить автосборку: переменная окружения `HOE_SKIP_AUTOBUILD=1` перед запуском редактора.
Пересобрать карту с нуля: удалить `Content/HOE/Maps/BorPassazh.umap` и перезапустить редактор.

Проверка согласованности раскладки (C++ ↔ Python ↔ спека), без Unreal:
```
python3 tools/ue-editor/check_borpassazh_layout.py
```

## Обратная синхронизация: карта → код (после ручных правок в редакторе)

Агент не видит редактор напрямую, поэтому канал связи — git:

1. Откройте `BorPassazh` и запустите экспортёр
   (`Tools → Execute Python Script…` или в `Output Log`, режим **Cmd**):
   ```
   py "E:/HOE_5/HOE_U/tools/ue-editor/export_borpassazh_layout.py"
   ```
   Он запишет `docs/borpassazh_layout.json`: все актёры карты (класс, метка, папка, координаты,
   поворот, масштаб) и хвост предупреждений/ошибок из `Saved/Logs/HOE.log`.
2. Закоммитьте и запушьте JSON:
   `git add docs/borpassazh_layout.json && git commit -m "Export BorPassazh layout" && git push`.
3. Агент по нему переносит координаты в C++ bootstrap, editor-сборщик и спеку.

Проверка расхождений (без Unreal):
```
python3 tools/ue-editor/check_borpassazh_layout.py            # код ↔ спека ↔ реальная карта
python3 tools/ue-editor/check_borpassazh_layout.py --suggest  # строки LAYOUT, снятые с карты
```

## Способ A — консольная команда (разово, в PIE)
1. Запустите игру (PIE) на любой карте.
2. Откройте консоль (`~`) и введите:
   ```
   hoe.BuildBorPassazhLevel
   ```
3. В точке `(0,0,0)` мира разворачивается: станция «Бор-Пассаж» + «Вечный Состав»
   (4 вагона, купе VWS), перрон 36 м, Аукцион/Цех/Почта, 3 вехи кольца, верстак +
   норы слева, боевая поляна справа, Молельня Синода, Стенд Летописца S1, паровой
   караван и дальний Разлом «Шва».

## Способ B — авто-развёртывание при старте мира
```
hoe.AutoBuildBorPassazh 1
```
Затем перезагрузите/откройте карту — уровень построится на `BeginPlay` игрового мира
(работает в Standalone / Listen-Server / Dedicated Server; на чистом клиенте не спавнится).
По умолчанию **выключено (0)**, чтобы не менять текущие тесты.

## Способ C — ручной `.umap` (для художников/левел-дизайнеров)

`.umap` — это **бинарный ассет уровня**, который создаётся внутри редактора UE (из этой
среды я сгенерировать его не могу). Но создать его проще всего **одной командой** через
`tools/ue-editor/build_borpassazh_level.py` — скрипт сам создаёт `BorPassazh.umap`,
заселяет актёров и сохраняет карту.

**Подготовка:** плагины `PythonScriptPlugin` и `EditorScriptingUtilities` уже включены в
`HOE.uproject` — просто перезапустите редактор после `git pull` (и пересоберите проект).

**Вариант C1 — через меню (проще всего, ничего не печатать):**
`Tools → Execute Python Script…` → выбрать файл
`E:\HOE_5\HOE_U\tools\ue-editor\build_borpassazh_level.py` → **Open**.

**Вариант C1b — одной строкой в консоли** (`Output Log`, слева режим **Cmd**, как для обычных команд):
```
py "E:/HOE_5/HOE_U/tools/ue-editor/build_borpassazh_level.py"
```

Скрипт откроет/создаст `Content/HOE/Maps/BorPassazh.umap`, положит пол 1×1 км, солнце, небо,
туман и `PlayerStart`, расставит все актёры прототипа и сохранит карту. В конце лога:
`[BOR-PASSAZH] DONE: new HOE actors placed 14/14`. Повторный запуск безопасен — уже стоящие
актёры пропускаются.

**Сделать картой по умолчанию:** `Edit → Project Settings → Maps & Modes` →
`Editor Startup Map` и `Game Default Map` = `BorPassazh`. При загрузке этой карты
`UHoeLevelBootstrapSubsystem` сам поднимает директоров мира (экономика/биомы/погода/кампания).

**Вариант C2 — чисто вручную (без скрипта):**
1. `Content Browser → ПКМ → Level` (или `File → New Level → Empty`), сохранить как
   `BorPassazh` в `Content/HOE/Maps/`.
2. Расставить актёры вручную по таблице из [LEVEL_BORPASSAZH_PROTOTYPE.md](LEVEL_BORPASSAZH_PROTOTYPE.md)
   (либо запустить `b.build()` уже на открытой пустой карте — он добавит актёры).
3. Добавить террейн/свет/навмеш/DataLayers погоды по той же спецификации.

**В Git:** `.umap`/`.uasset` — бинарники под **git-lfs** (см. `docs/09 §10`). Агент их в репозиторий
не коммитит; вы коммитите карту сами: `git lfs lock Content/HOE/Maps/BorPassazh.umap` →
`git add` → `git commit` (правило «один владелец на ассет»). Обычный текст (C++/конфиги/Python) — без LFS.

## Проверка (чек-лист)
- [ ] У перрона стоит Вагон 3 (VWS) на стыке 36 м; `SplinePoint(0) = (-3250, 260, 0)`.
- [ ] `BackSpace` рядом с поездом → стойка купе VWS / полевой павильон; купить стиль за 20 колёс.
- [ ] `Enter` → прямая поставка в Сезон 1 «Пепел» (+50 очков S1).
- [ ] `,` по-прежнему разворачивает тот же полигон F3 (дубли не создаются — есть проверка `GetActorOfClass`).
- [ ] `.` → экспорт Альфа-гейта G3 (`Saved/PlaytestMetrics/latest_g3_alpha_gate.json`).

## Где код
`HOE/Source/HOE/{Public,Private}/Level/HoeLevelBootstrapSubsystem.{h,cpp}`
(подсистема мира `UWorldSubsystem`, CVar `hoe.AutoBuildBorPassazh`, команда `hoe.BuildBorPassazhLevel`).
