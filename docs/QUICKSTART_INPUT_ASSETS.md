# Quickstart: перевод ввода в ассеты (IMC_Combat / IA_*)

Сейчас ввод прототипа собран **программно** в `AHoeCharacter` (см. `EnsureProtoInputAssets`) — это осознанное решение, чтобы не создавать бинарные `.uasset` руками на старте. Когда будете готовы перейти к контентной работе — вот путь миграции (~15 минут). C++ уже поддерживает оба режима.

---

## Шаг 1 — создать ассеты ввода (в редакторе)

Папка: `Content/HOE/Core/Input/`

**Input Actions** (ПКМ → Input → Input Action), тип значения — все `Axis1D`:

| Ассет | Тип |
|---|---|
| `IA_MoveForward` | Axis1D |
| `IA_MoveRight` | Axis1D |
| `IA_LookYaw` | Axis1D |
| `IA_LookPitch` | Axis1D |
| `IA_AttackLight` | Axis1D |
| `IA_AttackHeavy` | Axis1D |
| `IA_Block` | Axis1D |
| `IA_Parry` | Axis1D |
| `IA_Dodge` | Axis1D |
| `IA_Sprint` | Axis1D |
| `IA_Jump` | Axis1D |

**Input Mapping Context:** `IMC_Combat` (ПКМ → Input → Input Mapping Context). Маппинги (как в программном IMC):

| Клавиша | Действие | Модификаторы |
|---|---|---|
| W | IA_MoveForward | — |
| S | IA_MoveForward | Negate |
| D | IA_MoveRight | — |
| A | IA_MoveRight | Negate |
| Mouse X | IA_LookYaw | — |
| Mouse Y | IA_LookPitch | Negate |
| ЛКМ | IA_AttackLight | — |
| ПКМ | IA_AttackHeavy | — |
| F | IA_Block | — |
| Q | IA_Parry | — |
| Left Ctrl | IA_Dodge | — |
| Left Shift | IA_Sprint | — |
| Space | IA_Jump | — |
| E | IA_Interact | — |
| G | IA_Shove | — |
| 1 | IA_DebugSpawnDummy | — |
| 2 | IA_DebugSpawnWalker | — |
| 3 | IA_DebugSpawnPressurer | — |
| 4 | IA_DebugSpawnShieldbearer | — |
| 5 | IA_DebugSpawnCrowd | — |
| 0 | IA_DebugCycleState | — |
| B | IA_DebugSpawnBotSwarm | — |
| V | IA_DebugSpawnZones | — |
| T | IA_DebugSpawnStress | — |
| Y | IA_DebugSpawnContractBoard | — |
| U | IA_DebugSpawnStation | — |
| 6 | IA_DebugSpawnCliff | — |
| 7 | IA_DebugSpawnFire | — |
| 8 | IA_DebugSpawnBarrel | — |
| 9 | IA_DebugSpawnVent | — |
| C | IA_DebugGrantResources | — |
| X | IA_DebugAddTaint | — |
| N | IA_DebugSpawnNodeBrass | — |
| M | IA_DebugSpawnNodeVein | — |

> NB: debug-спавны — на **цифрах 1–9**: F-клавиши перехватываются редактором в PIE (F1 — справка, F8 — консоль).

## Шаг 2 — BP-наследник персонажа

1. ПКМ на `Content/HOE/Core/` → Blueprint Class → родитель **HoeCharacter** → имя `BP_HoeResonator`.
2. Открыть BP → панель Class Defaults → категория **HOE|Input** → **Imported IMC** = `IMC_Combat`.
3. Compile + Save.

`AHoeCharacter::SetupPlayerInputComponent` уже умеет: если `ImportedIMC` задан — он используется, программный IMC игнорируется ([HoeCharacter.cpp](../HOE/Source/HOE/Private/Character/HoeCharacter.cpp)).

## Шаг 3 — подставить BP-персонажа в игру

Вариант через World Settings (для карты PIE):
1. Открыть карту → Window → World Settings → Game Mode → расширить **GameMode Override** (создать `BP_HoeGameMode` от `HoeGameMode`, Default Pawn Class = `BP_HoeResonator`) — либо просто перебить Default Pawn Class в World Settings через BP-GameMode.

## Шаг 4 — проверка

PIE → консоль (`) → `showdebug enhancedinput` — увидеть активный IMC и маппинги. Поведение должно полностью совпасть с программным вводом.

## Правила дальнейшего

- Новые действия (интеракт-кольцо, «Чутьё») добавляются **в ассеты**, программный IMC больше не расширяется.
- IMC-наслоение: `IMC_OnFoot` (база) / `IMC_Combat` (бой) / `IMC_UI` — подключение контекстное ([04 §1](04_gameplay_systems.md)), конвенция имён — [09 §7](09_ue_project_setup.md).
