# QUICKSTART — Сезон S1 «Пепел» как Game Feature-плагин (Спринт 28 / F4.3)

План: [16_f4_alpha_beta_plan.md §4](16_f4_alpha_beta_plan.md#4-спринт-28-f43--контент-фазы).
GUI не нужен: проверка идёт через консоль (`~`), HUD-строку и JSON.

## Что появилось
- **Плагин `HOE/Plugins/GameFeatures/GF_Season1_Ashes/`** (модуль `HoeSeasonAshes`): в нём весь код кампании S1 —
  менеджер, шрам, каталог глав. Ядро `HOE` знает только интерфейс `IHoeSeasonProvider`.
- **`UHoeSeasonSubsystem`** — фасад сезона в ядре:
  - включает и выключает плагин по расписанию волн;
  - без активного сезона: HUD «межсезонье», стенд и `[Enter]` отвечают «контент-волна не активна»;
  - прогресс сезона при этом сохраняется.
- **Расписание и флаги:** `[/Script/HOE.HoeLiveOpsSettings]` в `HOE/Config/DefaultGame.ini`
  (Project Settings → Game → **HOE LiveOps**).
- **Консоль:**
  - `hoe.Season.Status`;
  - `hoe.Season.Activate [GF_Season1_Ashes]`, `hoe.Season.Deactivate`, `hoe.Season.Schedule`;
  - `hoe.Season.AddPoints <craft|recon|combat> <N>` (отладка);
  - `hoe.Flag.List`, `hoe.Flag.Set <Name> <0|1|reset>`.
- **Командная строка:** `-HoeSeason=off` | `-HoeSeason=GF_Season1_Ashes`, `-HoeFlag=Season.DirectSupply:0`.

## Шаг 0 — сборка и GameFeatureData (один раз, ~5 минут)
1. `git pull`. Затем правый клик по `HOE/HOE.uproject` → **Generate Visual Studio project files**.
   Это нужно, потому что появился новый модуль плагина.
2. Собрать `Development_Editor`. Если линковка или компиляция упадёт, пришли первые ошибки — исправлю отдельным PR.
3. Открыть редактор. `init_unreal.py` сам создаст недостающий ассет `GameFeatureData`. В Output Log будет:
   `[GF S1 ASHES] created /GF_Season1_Ashes/GF_Season1_Ashes` и `action HoeGameFeatureAction_RegisterSeason added`.
   - Если этого нет, запусти скрипт вручную: **Tools → Execute Python Script…** → `tools/ue-editor/create_season_game_feature_data.py`,
     или в консоли (режим Cmd): `py "E:/HOE_5/HOE_U/tools/ue-editor/create_season_game_feature_data.py"`.
   - Если не помог и скрипт:
     1. Content Browser → Settings → **Show Plugin Content** → папка `GF_Season1_Ashes Content`.
     2. Правый клик → Miscellaneous → Data Asset → **GameFeatureData**, имя `GF_Season1_Ashes`.
     3. Открыть ассет → Actions → `+` → **HOE: Register Season (S1 Ashes)** → Save.
4. Закоммитить через LFS:
   ```
   git lfs lock "HOE/Plugins/GameFeatures/GF_Season1_Ashes/Content/GF_Season1_Ashes.uasset"
   git add HOE/Plugins/GameFeatures/GF_Season1_Ashes/Content
   git commit -m "GF_Season1_Ashes: GameFeatureData + DA_SeasonCampaign_S1_Ashes"
   git push
   ```

## Шаг 1 — сезон включён по расписанию (2 минуты)
1. **Play**. Консоль: `hoe.Season.Status`. Ожидается:
   `[HOE SEASON] режим schedule · нужно: GF_Season1_Ashes (wave:Alpha_S1_Ashes) · активен: S1_Ashes (GF_Season1_Ashes)`.
   - Строка `... активен без действия регистрации` значит, что в `GameFeatureData` нет действия → вернись к шагу 0.3.
2. HUD (строка VWS) показывает `Сезон S1 «Пепел» [Enter]: 1/4 Разведка ...`.
3. Встань у Стенда Летописца, нажми `E` или `Enter`. Сводка и вклад работают так же, как в Спринте 24.
   Например, `C` (+50 колёс), затем `Enter` → «оплачен дорожный пай 18 колёс (+80 вклада S1)».

## Шаг 2 — выключить и включить без пересборки (3 минуты)
1. `hoe.Season.Deactivate`. Ожидается:
   - тост `[КОНТЕНТ-ВОЛНА] Сезон 1 «Пепел» закрыт. Прогресс сохранён...`;
   - HUD: `Сезон: межсезонье (контент-волна не активна)`;
   - `Enter` → `[ЛЕТОПИСЕЦ] Межсезонье...`;
   - в `HOE/Saved/Persistence/region_ashwood.json` блок `"season_s1_campaign"` с твоими очками.
2. `hoe.Season.Schedule`. Сезон снова активен, HUD показывает **те же очки**.
3. Финал и шрам:
   1. `hoe.Season.AddPoints combat 400` → тост финала, Шрам Осколка в мире.
   2. `hoe.Season.Deactivate` → шрам и его 2 жилы исчезли.
   3. `hoe.Season.Activate` → шрам вернулся на прежнее место.

## Шаг 3 — kill-switch, окно волны, флаги (3 минуты)
1. Kill-switch:
   1. В `HOE/Config/DefaultGame.ini` поставь `bSeasonsEnabled=False`. Пересборка не нужна: перезапусти PIE.
      Достаточно Stop → Play, если редактор перечитал ini; надёжнее перезапустить редактор.
   2. `hoe.Season.Status` → `нужно: межсезонье (kill_switch)`.
   3. Верни `True`.
2. Окно волны: поменяй `StartUtc` первой волны на `2027-01-01T00:00:00Z` → после перезапуска PIE решение `no_open_wave`
   (вторая волна стартует 2027-03-01). Верни прежнее значение.
3. Командная строка: в Standalone или через ярлык — `-HoeSeason=off` → межсезонье при любом расписании.
4. Флаги:
   - `hoe.Flag.Set Season.DirectSupply 0` → стенд: «Поставки ... временно закрыты». `hoe.Flag.Set Season.DirectSupply reset` — вернуть;
   - `hoe.Flag.Set Season.FinaleRewards 0`, затем `hoe.Season.AddPoints combat 400` на свежем прогрессе
     → финал со шрамом, но без трофея и +60 колёс.
     Чтобы сбросить прогресс, удали блок `season_s1_campaign` из `region_ashwood.json` при выключенном PIE.

## Шаг 4 — KPI
После сессии в `HOE/Saved/PlaytestMetrics/latest_g3_alpha_gate.json` → `f3_g3_alpha_gate` появились поля
`season_active_id`, `season_control_mode`, `season_wave_reason`. Поля `season_s1_*` остались прежними.

## Что прислать
- Результат шагов 1–3: `ok` или первое расхождение.
- Если ошибка — строки лога с `[HOE SEASON]`, `[GF S1 ASHES]` или первые ошибки компиляции.

## Известные ограничения альфы
- Активация Game Feature действует на процесс. Отдельный клиент (не PIE) применяет то же расписание из своего ini.
  `hoe.Season.Activate`/`Deactivate` на сервере удалённым клиентам не передаётся. Доставка с метасервера — Спринт 30.
- Одновременно активен один сезон. Регистрация второго снимает первый, и его прогресс уходит в сейв.
