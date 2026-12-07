<#
.SYNOPSIS
    Профиль запуска Standalone-клиентов закрытого теста «Пепельного бора» (Спринт 18, гейт G2).
.DESCRIPTION
    Запускает 1 или N автономных игровых окон (`UnrealEditor.exe HOE.uproject -game`) без редактора:
    - в режиме подключения к Dedicated-серверу (`-ServerEndpoint 127.0.0.1:7777`), либо
    - в локальном Standalone-режиме (`-Standalone`).
    После завершения сессии напоминает команду сводного KPI-отчёта `aggregate_g2_kpis.py`.
.EXAMPLE
    # Локальный Standalone-прогон 1 окна без редактора:
    powershell -ExecutionPolicy Bypass -File tools\playtest-kpi\launch_closed_playtest.ps1 -Standalone

    # Два клиента закрытого теста к локальному или удалённому Dedicated-серверу:
    powershell -ExecutionPolicy Bypass -File tools\playtest-kpi\launch_closed_playtest.ps1 -ServerEndpoint "127.0.0.1:7777" -Clients 2
#>
param(
    [string]$EngineRoot = $env:UE5_ROOT,
    [string]$ServerEndpoint = "127.0.0.1:7777",
    [switch]$Standalone,
    [int]$Clients = 1,
    [int]$ResX = 1600,
    [int]$ResY = 900,
    [switch]$ShowLog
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

$ResolvedEditorExe = $null
foreach ($Root in $CandidateRoots) {
    $CandidateExe = Join-Path $Root "Engine\Binaries\Win64\UnrealEditor.exe"
    if (Test-Path $CandidateExe) {
        $ResolvedEditorExe = $CandidateExe
        break
    }
}

if (-not $ResolvedEditorExe) {
    throw "UnrealEditor.exe (UE 5.8) не найден. Укажите -EngineRoot 'D:\UE_5.8' или переменную окружения UE5_ROOT."
}

$ClientCount = [Math]::Max(1, [Math]::Min(4, $Clients))

Write-Host "=== [HOE G2] Профиль запуска закрытого плейтеста «Пепельный бор» ===" -ForegroundColor Cyan
Write-Host "Режим:   $(if ($Standalone) { 'Standalone (-game)' } else { "Сетевой клиент -> $ServerEndpoint ($ClientCount ок.)" })"
Write-Host "Памятка: [,] развернуть слайс | [] фауна | [\] баррикада | [;] сохр. профиль | [.] G2 отчёт | [/] баг-метка" -ForegroundColor Green

for ($i = 0; $i -lt $ClientCount; $i++) {
    $WinX = 40 + ($i * 120)
    $WinY = 40 + ($i * 60)

    $ArgsList = @(
        "`"$UProjectPath`""
    )
    if (-not $Standalone) {
        $ArgsList += $ServerEndpoint
    }
    $ArgsList += @(
        "-game",
        "-windowed",
        "-ResX=$ResX",
        "-ResY=$ResY",
        "-WinX=$WinX",
        "-WinY=$WinY",
        "-NoSplash"
    )
    if ($ShowLog) {
        $ArgsList += "-log"
    }

    Start-Process -FilePath $ResolvedEditorExe -ArgumentList ($ArgsList -join " ")
    if ($i -lt ($ClientCount - 1)) {
        Start-Sleep -Seconds 2
    }
}

Write-Host "После завершения сессий соберите сводку когорты G2:" -ForegroundColor Yellow
Write-Host "  python tools\playtest-kpi\aggregate_g2_kpis.py"
