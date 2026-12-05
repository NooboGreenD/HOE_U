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

## Шаг 6 — Source Control в редакторе (опционально)
`Edit → Editor Preferences → Source Control → Git`: enable, репозиторий = корень, **Locking** включить (GitHub поддерживает LFS File Locking для `.uasset/.umap`). Лок перед правкой бинарного ассета: `git lfs lock Content/.../MyAsset.uasset`, после — `git lfs unlock`.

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
