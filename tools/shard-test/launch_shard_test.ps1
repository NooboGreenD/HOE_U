<#
.SYNOPSIS
    Шард-стенд (Спринт 26 / F4.1): K dedicated-зон + M безголовых клиентов на зону + серверный рой ботов.
.DESCRIPTION
    Каждая зона — отдельный процесс `UnrealEditor.exe HOE.uproject <Map> -server` на своём порту (7777, 7778, ...).
    Клиенты — `-game -nullrhi -nosound` (без окна и рендера), подключаются к своей зоне.
    Телеметрия каждого процесса пишется в HOE\Saved\ShardTelemetry\ (UHoeServerTelemetrySubsystem).
    При -DurationMin > 0 все процессы штатно завершаются сами (-HoeExitAfterMin) -> маркеры clean_exit=true.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_shard_test.ps1
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_shard_test.ps1 -Zones 2 -ClientsPerZone 8 -BotsPerZone 300 -DurationMin 10
#>
param(
    [string]$EngineRoot = $env:UE5_ROOT,
    [string]$MapPath = "/Game/HOE/Maps/BorPassazh",
    [int]$Zones = 1,
    [int]$ClientsPerZone = 4,
    [int]$BotsPerZone = 200,
    [int]$BasePort = 7777,
    [int]$NetTickRate = 30,
    [double]$DurationMin = 10,
    [int]$ClientDelaySec = 20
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
if (-not $EditorExe) {
    throw "UnrealEditor.exe (UE 5.8) не найден. Укажите -EngineRoot 'D:\UE_5.8' или переменную окружения UE5_ROOT."
}

$ExitArg = @()
if ($DurationMin -gt 0) {
    $ExitArg = @("-HoeExitAfterMin=$DurationMin")
}

Write-Host "=== [HOE SHARD] Шард-стенд: зон $Zones, клиентов на зону $ClientsPerZone, ботов на зону $BotsPerZone ===" -ForegroundColor Cyan
Write-Host "UE 5.8:   $EditorExe"
Write-Host "Карта:    $MapPath | тикрейт $NetTickRate Гц | длительность $(if ($DurationMin -gt 0) { "$DurationMin мин" } else { 'до ручной остановки' })"

for ($z = 0; $z -lt $Zones; $z++) {
    $Port = $BasePort + $z
    $Tag = "zone$z"
    $ServerArgs = @(
        "`"$UProjectPath`"",
        $MapPath,
        "-server",
        "-log",
        "-port=$Port",
        "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=$NetTickRate",
        "-HoeTickHz=$NetTickRate",
        "-HoeTelemetryTag=$Tag",
        "-HoeBots=$BotsPerZone"
    ) + $ExitArg
    Write-Host "  сервер $Tag -> UDP $Port" -ForegroundColor Yellow
    Start-Process -FilePath $EditorExe -ArgumentList ($ServerArgs -join " ")
}

Write-Host "Ждём $ClientDelaySec с, пока зоны загрузят карту..."
Start-Sleep -Seconds $ClientDelaySec

for ($z = 0; $z -lt $Zones; $z++) {
    $Port = $BasePort + $z
    for ($c = 0; $c -lt $ClientsPerZone; $c++) {
        $Tag = "zone${z}_c$c"
        $ClientArgs = @(
            "`"$UProjectPath`"",
            "127.0.0.1:$Port",
            "-game",
            "-nullrhi",
            "-nosound",
            "-nosplash",
            "-unattended",
            "-HoeTickHz=$NetTickRate",
            "-HoeTelemetryTag=$Tag"
        ) + $ExitArg
        Start-Process -FilePath $EditorExe -ArgumentList ($ClientArgs -join " ") -WindowStyle Hidden
    }
    Write-Host "  клиентов к zone$z запущено: $ClientsPerZone"
}

$TelemetryDir = Join-Path $RepoRoot "HOE\Saved\ShardTelemetry"
Write-Host ""
Write-Host "Телеметрия: $TelemetryDir" -ForegroundColor Green
Write-Host "Сводка после завершения:"
Write-Host "  python tools\shard-test\aggregate_shard_telemetry.py HOE\Saved\ShardTelemetry --since-minutes 60"
