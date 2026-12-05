# Quickstart: подключение UE-проекта HOE к Git (10 минут)

Пошаговая шпаргалка для разработчика. Полные конвенции: [09_ue_project_setup.md](09_ue_project_setup.md).
**Предпосылка:** PR #2 (infra: `.gitignore` + `.gitattributes` LFS) смержен в `main`.

---

## Шаг 0 — слить инфраструктуру в main
На GitHub: PR #2 → **Merge** (или попроси агента: «сmerge PR 2»).

## Шаг 1 — поставить Git + LFS (Windows)
1. [git-scm.com](https://git-scm.com/download/win) → Git for Windows (в установщике отметить **Git LFS**; в свежих сборках он в комплекте).
2. Проверка в терминале:
   ```
   git --version
   git lfs version
   ```

## Шаг 2 — склонировать репозиторий
```
git clone https://github.com/NooboGreenD/HOE_U.git
cd HOE_U
git lfs install
```
Авторизация: при первом push GitHub откроет окно браузера (Git Credential Manager) — логин через аккаунт GitHub. Без токенов в чате/файлах.

## Шаг 3 — поместить проект в репозиторий
- **Проект ещё не создан (лучший случай):** в UE создать проект **HOE** прямо в корне клона — чтобы `HOE.uproject` лежал рядом с `docs/`.
- **Проект уже создан где-то:** скопировать в корень репо **только**: `HOE.uproject`, `Config/`, `Content/`, `Source/`, `Build/` (иконки). **НЕ копировать:** `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/`, `.vs/`, `*.sln` — они игнорируются и не нужны.

### Шаг 3-бис — проект уже лежит в `E:\HOE_5\HOE`

**Вариант A (рекомендуемый): репозиторий = `E:\HOE_5\HOE_U`, проект внутри как `HOE\`**
```bat
cd /d E:\HOE_5
git clone https://github.com/NooboGreenD/HOE_U.git
cd HOE_U
git lfs install
move E:\HOE_5\HOE E:\HOE_5\HOE_U\HOE
git status
git checkout -b feat/ue-project-hoe
git add .
git commit -m "feat: UE project HOE 5.8 (layout: repo root + HOE)"
git push -u origin feat/ue-project-hoe
```
После `move` открывай проект по новому пути `E:\HOE_5\HOE_U\HOE\HOE.uproject` (правый клик → Generate Visual Studio project files — путь сменился).

**Вариант B: оставить путь `E:\HOE_5\HOE` как корень репозитория** (docs/ окажутся внутри папки проекта)
```bat
cd /d E:\HOE_5\HOE
git clone https://github.com/NooboGreenD/HOE_U.git _tmp_repo
move _tmp_repo\.git .git
copy /Y _tmp_repo\.gitignore .
copy /Y _tmp_repo\.gitattributes .
xcopy _tmp_repo\docs docs\ /E /I /Y
rmdir /s /q _tmp_repo
git lfs install
git status
git checkout -b feat/ue-project-hoe
git add .
git commit -m "feat: UE project HOE 5.8 (layout: project root = repo root)"
git push -u origin feat/ue-project-hoe
```
⚠️ Вариант B: если в папке проекта уже есть свой `.git` (кто-то делал `git init`) — сначала удали его (`rmdir /s /q .git`), иначе два репозитория конфликтуют. Правила `.gitignore`/`.gitattributes` не-якорные — работают на любой глубине, оба варианта легальны ([09 §2](09_ue_project_setup.md)).

## Шаг 4 — проверить, что правила работают
```
git status
```
Ожидаемо: только `HOE.uproject`, `Config/`, `Content/`, `Source/`, `docs/`.
Не должно быть: `Binaries/`, `Intermediate/`, `Saved/`, `.vs/`, `*.sln`.

## Шаг 5 — первый коммит и push
```
git checkout -b feat/ue-project-hoe
git add .
git commit -m "feat: UE project HOE 5.8 (blank)"
git push -u origin feat/ue-project-hoe
```
GitHub вернёт ссылку на создание PR — открыть, ревьюит агент, merge.

## Шаг 6 — Git через редактор UE (можно без консоли!)

**Да, повседневная работа с Git возможна прямо из UE** — встроенный плагин «Git Source Control». Он закрывает ежедневные операции с ассетами:

| Из редактора можно | Из редактора НЕЛЬЗЯ (один раз — снаружи) |
|---|---|
| Подключиться к репо, статус файлов | Первый клон репозитория (Шаг 2) |
| Submit (коммит) выделенных ассетов/чанков | Создание/переключение веток |
| Sync/Pull (получить мои правки) | Слияния (merge) и разбор конфликтов |
| LFS File Locking (лок/анлок `.uasset`) | Установка Git+LFS (Шаг 1), `git lfs install` |
| Diff версий ассета | Push в некоторых сборках ненадёжен — лучше снаружи |

### Настройка (5 минут)
1. `Edit → Plugins` → поиск «**Git**» → плагин **Git Source Control** (встроенный) — включить → Restart Editor.
2. Правый нижний угол тулбара → иконка Source Control → **Connect to Source Control**.
3. Provider: **Git**.
4. **Repository root:** корень репозитория (для варианта A — `E:\HOE_5\HOE_U`; плагин найдёт проект в подкаталоге).
5. Включить чекбокс **Use Git LFS File Locking** (локи для `.uasset/.umap`).
6. Accept — статус-иконка станет жёлтой/зелёной, файлы в Content получат пометки.

### Рабочая связка (рекомендация)
- **UE-плагин** — ассеты: правка → Submit to Source Control (коммит) → Sync (получить моё).
- **[GitHub Desktop](https://desktop.github.com)** (бесплатный, визуальный, без консоли) — ветки, переключение, merge, push, разбор конфликтов. Альтернатива консоли для тех, кто не хочет командную строку: клон, ветка, пуш — три клика.
- **Консоль** — только для необычных ситуаций (ренормализация LFS, разбор конфликтов — таблица ниже).

⚠️ Правила неизменны: перед правкой бинарного ассета — лок (`git lfs lock` или через Source Control меню редактора); не редактируй `Source/` вне согласования со мной ([09 §10](09_ue_project_setup.md)); перед стартом сессии — Sync (получить мои коммиты), перед Submit — проверить, что не тащишь чужие файлы в коммит.

## Доступ агента — ничего передавать не нужно
- GitHub-доступ агента настроен через Arena: он коммитит в сессионные ветки, пушит, открывает и мержит PR сам.
- Цикл: **ты push → агент fetch/pull в песочнице → правки агентом → PR → ты ревью/merge.**
- Канал обратной связи: логи/скриншоты в чат или файлами в `reports/` (коммитом).
- Правило владения: агент не трогает `.uasset` (не может), разработчик не правит `Source/` руками без согласования ([09 §10](09_ue_project_setup.md)).

## Если что-то пошло не так
| Симптом | Лечение |
|---|---|
| Закоммитил ассеты **до** `git lfs install` | `git lfs install && git add --renormalize . && git commit -m "chore: renormalize LFS"` — до первого push |
| `git add .` тянет Binaries/ | проверить, что `.gitignore` из корня репо на месте (не из шаблона UE) |
| Push отклонён (large file) | файл > 100 МБ не должен попадать в Git: исходники PSD/FBX держать вне репо, в репо только экспорт |
| Конфликт `.uasset` | бинарники не мерджатся: взять свою версию, попросить вторую сторону пересохранить; впредь — лок (Шаг 6) |
