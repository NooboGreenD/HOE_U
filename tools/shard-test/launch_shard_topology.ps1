<#
.SYNOPSIS
    Топология шарда (Спринт 30 / F4.5): метасервер + 2 dedicated-зоны (West/East) + безголовые клиенты с handoff.
.DESCRIPTION
    1. Метасервер tools/metaserver (`go run .`) на порту -MetaPort — реестр зон, токены handoff, кампания и экономика шарда.
    2. Зоны — отдельные процессы `UnrealEditor.exe HOE.uproject <Map> -server -HoeShardZone=<West|East> -port=<P>`;
       полосы X и порты — [/Script/HOE.HoeShardSettings] в HOE/Config/DefaultGame.ini (West: X < 1500, East: X >= 1500).
    3. Клиенты `-game -nullrhi` подключаются к своей зоне с `?HoePlayerId=<id>` — стабильный слот Player_<id> между процессами.
    4. -PingPongSec > 0: каждая зона раз в N с перебрасывает своих игроков за границу -> автоматический soak handoff
       (игрок уходит West -> East -> West ... без ручной беготни).
    Итог: python tools\shard-test\check_shard_topology.py (PASS/FAIL по /shard/stats метасервера).
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_shard_topology.ps1
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_shard_topology.ps1 -ClientsPerZone 4 -PingPongSec 30 -DurationMin 15
    powershell -ExecutionPolicy Bypass -File tools\shard-test\launch_shard_topology.ps1 -ClientsPerZone 0 -PingPongSec 0 -DurationMin 0 -PlayClient
        # только зоны + одно окно клиента в West (HoePlayerId=me): играть руками, идти на восток за X = 1500
#>
param(
    [string]$EngineRoot = $env:UE5_ROOT,
    [string]$MapPath = "/Game/HOE/Maps/BorPassazh",
    [int]$ClientsPerZone = 2,
    [int]$BotsPerZone = 0,
    [int]$MetaPort = 8080,
    [double]$PingPongSec = 45,
    [double]$DurationMin = 10,
    [int]$ClientDelaySec = 25,
    [switch]$NoMetaserver,
    [switch]$PlayClient,
    [string]$PlayerId = "me"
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

# Зоны должны совпадать с +Zones=(...) в DefaultGame.ini.
$Zones = @(
    @{ Name = "West"; Port = 7777; Tag = "w" },
    @{ Name = "East"; Port = 7778; Tag = "e" }
)
$MetaUrl = "http://127.0.0.1:$MetaPort"

$ExitArg = @()
if ($DurationMin -gt 0) {
    $ExitArg = @("-HoeExitAfterMin=$DurationMin")
}

Write-Host "=== [HOE SHARD] Топология шарда: зон $($Zones.Count), клиентов на зону $ClientsPerZone, пинг-понг $PingPongSec с ===" -ForegroundColor Cyan
Write-Host "UE 5.8:      $EditorExe"
Write-Host "Метасервер:  $MetaUrl"

# --- 1. Метасервер ---
if (-not $NoMetaserver) {
    $MetaDir = Join-Path $RepoRoot "tools\metaserver"
    $GoExe = (Get-Command go -ErrorAction SilentlyContinue)
    if ($GoExe) {
        Write-Host "  метасервер: go run . -addr :$MetaPort (окно 'HOE metaserver')" -ForegroundColor Yellow
        Start-Process -FilePath "cmd.exe" -ArgumentList "/k title HOE metaserver && go run . -addr :$MetaPort" -WorkingDirectory $MetaDir
        Start-Sleep -Seconds 4
    } else {
        Write-Warning "Go не найден в PATH: запустите метасервер вручную (cd tools\metaserver; go run .) или поставьте Go 1.22+ (https://go.dev/dl/). Без метасервера границы зон будут закрыты."
    }
}

# --- 2. Зоны ---
foreach ($Z in $Zones) {
    $ServerArgs = @(
        "`"$UProjectPath`"",
        $MapPath,
        "-server",
        "-log",
        "-port=$($Z.Port)",
        "-HoeShardZone=$($Z.Name)",
        "-HoeMetaServer=$MetaUrl",
        "-HoeTelemetryTag=shard_$($Z.Name)",
        "-HoeBots=$BotsPerZone"
    ) + $ExitArg
    if ($PingPongSec -gt 0) {
        $ServerArgs += "-HoeShardPingPongSec=$PingPongSec"
    }
    Write-Host "  зона $($Z.Name) -> UDP $($Z.Port)" -ForegroundColor Yellow
    Start-Process -FilePath $EditorExe -ArgumentList ($ServerArgs -join " ")
}

if ($ClientsPerZone -gt 0 -or $PlayClient) {
    Write-Host "Ждём $ClientDelaySec с, пока зоны загрузят карту и зарегистрируются в метасервере..."
    Start-Sleep -Seconds $ClientDelaySec

    # --- 3. Клиенты ---
    foreach ($Z in $Zones) {
        for ($c = 0; $c -lt $ClientsPerZone; $c++) {
            $ClientId = "$($Z.Tag)$c"
            $ClientArgs = @(
                "`"$UProjectPath`"",
                "127.0.0.1:$($Z.Port)?HoePlayerId=$ClientId",
                "-game",
                "-nullrhi",
                "-nosound",
                "-nosplash",
                "-unattended",
                "-HoeTelemetryTag=shard_$ClientId"
            ) + $ExitArg
            Start-Process -FilePath $EditorExe -ArgumentList ($ClientArgs -join " ") -WindowStyle Hidden
        }
        if ($ClientsPerZone -gt 0) {
            Write-Host "  клиентов к $($Z.Name) запущено: $ClientsPerZone (HoePlayerId $($Z.Tag)0..$($Z.Tag)$($ClientsPerZone - 1))"
        }
    }

    if ($PlayClient) {
        $PlayArgs = @(
            "`"$UProjectPath`"",
            "127.0.0.1:$($Zones[0].Port)?HoePlayerId=$PlayerId",
            "-game",
            "-windowed",
            "-ResX=1280",
            "-ResY=720",
            "-log"
        )
        Write-Host "  окно игрока -> $($Zones[0].Name) (HoePlayerId=$PlayerId)" -ForegroundColor Yellow
        Start-Process -FilePath $EditorExe -ArgumentList ($PlayArgs -join " ")
    }
}

Write-Host ""
Write-Host "Живой статус:  curl $MetaUrl/shard/stats   ·   $MetaUrl/shard/zones   ·   $MetaUrl/campaign" -ForegroundColor Green
Write-Host "Консоль зоны:  hoe.Shard.Status  ·  hoe.Shard.Push [индекс]"
Write-Host "Вердикт:       python tools\shard-test\check_shard_topology.py --url $MetaUrl --min-handoffs 10"
Write-Host "Играть руками: клиент -> open 127.0.0.1:7777?HoePlayerId=me  (идите на восток за X = 1500 -> переход в East)"
