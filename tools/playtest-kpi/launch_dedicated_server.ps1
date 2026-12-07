<#
.SYNOPSIS
    Профиль запуска Dedicated-сервера вертикал-слайса «Пепельный бор» (Спринт 18, гейт G2).
.DESCRIPTION
    Запускает автономный сервер UE 5.8 (`UnrealEditor.exe HOE.uproject <Map> -server -log -port=7777`)
    с включённым автосохранением Persistence (`Saved/Persistence/`) и телеметрией G2.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools\playtest-kpi\launch_dedicated_server.ps1
    powershell -ExecutionPolicy Bypass -File tools\playtest-kpi\launch_dedicated_server.ps1 -Port 7777 -NetTickRate 60
#>
param(
    [string]$EngineRoot = $env:UE5_ROOT,
    [string]$MapPath = "",
    [int]$Port = 7777,
    [int]$NetTickRate = 30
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

$ArgsList = @(
    "`"$UProjectPath`""
)
if ($MapPath -and $MapPath.Trim().Length -gt 0) {
    $ArgsList += $MapPath
}
$ArgsList += @(
    "-server",
    "-log",
    "-port=$Port",
    "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:NetServerMaxTickRate=$NetTickRate"
)

Write-Host "=== [HOE G2] Запуск Dedicated-сервера «Пепельный бор» ===" -ForegroundColor Cyan
Write-Host "UE 5.8:  $ResolvedEditorExe"
Write-Host "Проект:  $UProjectPath"
Write-Host "Порт:    UDP $Port (NetServerMaxTickRate=$NetTickRate Гц)"
Write-Host "Снапшоты: HOE\Saved\Persistence\ | Метрики: HOE\Saved\PlaytestMetrics\" -ForegroundColor Yellow

Start-Process -FilePath $ResolvedEditorExe -ArgumentList ($ArgsList -join " ")
