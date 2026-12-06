<#
.SYNOPSIS
    Шард-тест 1–3k CCU (Спринт 31 / F4.6, гейт G4): серверная машина с K зонами или генератор нагрузки.
.DESCRIPTION
    Протокол — docs/QUICKSTART_G4_BETA_GATE.md §3. Один и тот же скрипт запускается в двух ролях:

    -Role Server   K dedicated-зон на этой машине (порты BasePort..BasePort+K-1), лимит игроков на зону
                   -MaxPlayers (передаётся в URL карты: по умолчанию в UE AGameSession держит только 16),
                   серверный рой -BotsPerZone (симулированная нагрузка, в CCU не входит), телеметрия Спринта 26.
                   Зоны — независимые экземпляры региона («каналы»), handoff не участвует.

    -Role LoadGen  -Clients безголовых клиентов (`-game -nullrhi -nosound`) с автопилотом -HoeLoadClient,
                   равномерно по портам зон сервера -ServerHost. Клиенты стартуют ступенями: по -StepClients
                   каждые -StepMinutes (лестница CCU), внутри ступени — не быстрее -RampPerMin в минуту.
                   У каждого клиента стабильный ID `HoePlayerId=<MachineTag>-<N>` и тег телеметрии.
                   Все клиенты штатно выходят к концу -DurationMin (маркеры clean_exit=true -> крэш-фри).

    Стоимость клиента: UnrealEditor -game -nullrhi ~ 0.6–1.2 ГБ ОЗУ и заметный CPU; на 3k CCU нужен парк машин
    или упакованный клиент (-ClientExe путь к HOE.exe Development, без редактора). Сначала прогоните -Clients 20.
.EXAMPLE
    # сервер: 4 зоны по 300 мест, 100 ботов на зону, 4 ч
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role Server -Zones 4 -MaxPlayers 300 -BotsPerZone 100 -DurationMin 240
.EXAMPLE
    # генератор: 250 клиентов к 4 зонам сервера 10.0.0.5, ступени по 63 клиента каждые 35 мин
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role LoadGen -ServerHost 10.0.0.5 -Zones 4 -Clients 250 -StepClients 63 -StepMinutes 35 -DurationMin 235
.EXAMPLE
    # смоук на одной машине: 2 зоны + 20 клиентов, 15 мин
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role Server -Zones 2 -DurationMin 18
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_load_test.ps1 -Role LoadGen -Zones 2 -Clients 20 -DurationMin 15
#>
param(
    [ValidateSet("Server", "LoadGen")]
    [string]$Role = "LoadGen",
    [string]$EngineRoot = $env:UE5_ROOT,
    [string]$ClientExe = "",
    [string]$MapPath = "/Game/HOE/Maps/BorPassazh",
    [int]$Zones = 4,
    [int]$BasePort = 7777,
    [int]$MaxPlayers = 300,
    [int]$BotsPerZone = 100,
    [int]$NetTickRate = 30,
    [double]$DurationMin = 60,
    [string]$ServerHost = "127.0.0.1",
    [int]$Clients = 20,
    [int]$StepClients = 0,
    [double]$StepMinutes = 35,
    [int]$RampPerMin = 60,
    [string]$MachineTag = $env:COMPUTERNAME,
    [double]$LoadRadiusCm = 2500,
    [switch]$NoAutopilot
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$UProjectPath = Join-Path $RepoRoot "HOE\HOE.uproject"
if (-not (Test-Path $UProjectPath)) {
    throw "Не найден файл проекта: $UProjectPath"
}

$CandidateRoots = @(
    $EngineRoot,
    "D:\UE_5.8",
    "C:\Program Files\Epic Games\UE_5.8",
    "E:\UE_5.8"
) | Where-Object { $_ -and $_.Trim().Length -gt 0 }

$EditorExe = $null
foreach ($Root in $CandidateRoots) {
    $Candidate = Join-Path $Root "Engine\Binaries\Win64\UnrealEditor.exe"
    if (Test-Path $Candidate) {
        $EditorExe = $Candidate
        break
    }
}

if (-not $MachineTag -or $MachineTag.Trim().Length -eq 0) {
    $MachineTag = "lg"
}
$MachineTag = ($MachineTag -replace "[^A-Za-z0-9_]", "").ToLower()

$TelemetryDir = Join-Path $RepoRoot "HOE\Saved\ShardTelemetry"

# ------------------------------------------------------------------ Server
if ($Role -eq "Server") {
    if (-not $EditorExe) {
        throw "UnrealEditor.exe (UE 5.8) не найден. Укажите -EngineRoot 'D:\UE_5.8' или переменную окружения UE5_ROOT."
    }
    $ExitArg = @()
    if ($DurationMin -gt 0) {
        # Зоны живут на 3 мин дольше клиентов: клиенты успевают выйти штатно, а последние сэмплы попадают в отчёт.
        $ExitArg = @("-HoeExitAfterMin=$($DurationMin + 3)")
    }
    Write-Host "=== [HOE LOAD] Сервер шард-теста: зон $Zones x до $MaxPlayers игроков, ботов на зону $BotsPerZone, $NetTickRate Гц ===" -ForegroundColor Cyan
    Write-Host "UE 5.8: $EditorExe"
    for ($z = 0; $z -lt $Zones; $z++) {
        $Port = $BasePort + $z
        $Tag = "load_zone$z"
        $ServerArgs = @(
            "`"$UProjectPath`"",
            "$($MapPath)?MaxPlayers=$MaxPlayers",
            "-server",
            "-log",
            "-port=$Port",
            "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=$NetTickRate",
            "-HoeTickHz=$NetTickRate",
            "-HoeTelemetryTag=$Tag",
            "-HoeBots=$BotsPerZone"
        ) + $ExitArg
        Write-Host "  зона $Tag -> UDP $Port" -ForegroundColor Yellow
        Start-Process -FilePath $EditorExe -ArgumentList ($ServerArgs -join " ")
    }
    Write-Host ""
    Write-Host "Откройте UDP $BasePort..$($BasePort + $Zones - 1) в брандмауэре для генераторов нагрузки." -ForegroundColor Green
    Write-Host "После прогона соберите HOE\Saved\ShardTelemetry со всех машин и выполните:"
    Write-Host "  python tools\shard-test\analyze_load_test.py <папки ShardTelemetry серверов> --json load.json"
    Write-Host "  python tools\beta-gate\build_g4_beta_gate.py --telemetry <папки серверов и генераторов> --load-json load.json"
    return
}

# ------------------------------------------------------------------ LoadGen
$LaunchExe = $EditorExe
$ProjectArg = @("`"$UProjectPath`"")
if ($ClientExe -and $ClientExe.Trim().Length -gt 0) {
    if (-not (Test-Path $ClientExe)) {
        throw "Не найден упакованный клиент: $ClientExe"
    }
    $LaunchExe = $ClientExe
    $ProjectArg = @()
}
if (-not $LaunchExe) {
    throw "UnrealEditor.exe (UE 5.8) не найден. Укажите -EngineRoot 'D:\UE_5.8', UE5_ROOT или -ClientExe."
}
if ($Clients -le 0) {
    throw "-Clients должен быть > 0"
}
if ($StepClients -le 0) {
    $StepClients = $Clients
}
$RampPerMin = [Math]::Max(1, $RampPerMin)
$DelayMs = [int](60000 / $RampPerMin)

$AutopilotArgs = @()
if (-not $NoAutopilot) {
    $AutopilotArgs = @("-HoeLoadClient", "-HoeLoadRadius=$LoadRadiusCm")
}

Write-Host "=== [HOE LOAD] Генератор $MachineTag : $Clients клиентов -> $ServerHost : $BasePort..$($BasePort + $Zones - 1) ===" -ForegroundColor Cyan
Write-Host "Исполняемый файл: $LaunchExe"
Write-Host "Ступени: +$StepClients клиентов каждые $StepMinutes мин, не быстрее $RampPerMin/мин; длительность $DurationMin мин; автопилот: $(-not $NoAutopilot)"

$StartTime = Get-Date
$Launched = 0
$StepIndex = 0
while ($Launched -lt $Clients) {
    $StepTarget = [Math]::Min($Clients, ($StepIndex + 1) * $StepClients)
    $StepAt = $StartTime.AddMinutes($StepIndex * $StepMinutes)
    $Wait = ($StepAt - (Get-Date)).TotalSeconds
    if ($Wait -gt 0) {
        Write-Host "  ступень $($StepIndex + 1): ждём $([int]$Wait) с до старта (+$($StepTarget - $Launched) клиентов)"
        Start-Sleep -Seconds ([int][Math]::Ceiling($Wait))
    }
    while ($Launched -lt $StepTarget) {
        $Elapsed = ((Get-Date) - $StartTime).TotalMinutes
        $ExitArg = @()
        if ($DurationMin -gt 0) {
            $Left = [Math]::Round([Math]::Max(1.0, $DurationMin - $Elapsed), 1)
            $ExitArg = @("-HoeExitAfterMin=$Left")
        }
        $Port = $BasePort + ($Launched % $Zones)
        $ClientId = "$MachineTag-$Launched"
        $ClientArgs = $ProjectArg + @(
            "$($ServerHost):$($Port)?HoePlayerId=$ClientId",
            "-game",
            "-nullrhi",
            "-nosound",
            "-nosplash",
            "-unattended",
            "-HoeTickHz=$NetTickRate",
            "-HoeTelemetryTag=lg_$($MachineTag)_$Launched"
        ) + $AutopilotArgs + $ExitArg
        Start-Process -FilePath $LaunchExe -ArgumentList ($ClientArgs -join " ") -WindowStyle Hidden
        $Launched++
        Start-Sleep -Milliseconds $DelayMs
    }
    Write-Host "  ступень $($StepIndex + 1): запущено клиентов $Launched / $Clients ($([int](((Get-Date) - $StartTime).TotalMinutes)) мин от старта)" -ForegroundColor Yellow
    $StepIndex++
}

Write-Host ""
Write-Host "Все клиенты запущены. Телеметрия клиентов: $TelemetryDir" -ForegroundColor Green
Write-Host "Следите за ОЗУ/CPU генератора: при > 90% ОЗУ клиенты начнут падать и испортят крэш-фри."
