param([ValidateSet("RiverGeometry","RiverMaterial","RiverObstacle","RoadGeometry","RoadMaterial","RoadReload","RoadLamps")][string]$Mode,[switch]$EditorSlotConfirmed)
$ErrorActionPreference='Stop'
if(!$EditorSlotConfirmed){throw "Explicit exclusive editor handoff required"}
if(Get-Process UnrealEditor,ShaderCompileWorker,UnrealBuildTool -ErrorAction SilentlyContinue){throw "Editor/tool already running"}
$root='E:\HOE_5\HOE_U\HOE';$tools='E:\HOE_5\HOE_U\tools\ue-editor'
$beforeFree=(Get-PSDrive C).Free;if($beforeFree-lt 1GB){throw "C free below 1GiB guard; no process launched"}
$temp='D:\HOEForgeboxBuilds\NaturalStageTemp';New-Item $temp -ItemType Directory -Force|Out-Null
$env:TEMP=$temp;$env:TMP=$temp;[Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\UnrealLocalDDC','Process')
$ini="$root\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini";$enc=[Text.Encoding]::GetEncoding(28591);$raw=$enc.GetString([IO.File]::ReadAllBytes($ini));$keys='LastExecutedPlayModeType|LastExecutedPlayModeLocation|PlayNumberOfClients|PlayNetMode|RunUnderOneProcess|bLaunchSeparateServer';$rx="(?m)^($keys)=[^\r\n]+";$old=@{};[regex]::Matches($raw,$rx)|ForEach-Object{$old[$_.Groups[1].Value]=$_.Value}
$protected=@(Get-ChildItem "$root\Content\HOE\Maps" -Filter 'Forgebox_*.umap' -File | Where-Object Name -notin @('Forgebox_RiverNaturalTransitionTest.umap','Forgebox_RoadNaturalQATest.umap');Get-ChildItem "$root\Saved\Persistence" -Filter '*.json' -Recurse -File;Get-Item "$root\Config\DefaultEngine.ini","$root\Config\DefaultGame.ini";Get-ChildItem "$root\Content\HOE\Art\Environment\Forgebox\RiverLookdev","$root\Content\HOE\Art\Environment\Forgebox\RiverBankArt","$root\Content\HOE\Art\Infrastructure\Forgebox\RoadProfiles" -Recurse -File)
$hash=@{};$protected|Get-FileHash|ForEach-Object{$hash[$_.Path]=$_.Hash}
$map='/Game/HOE/Maps/Forgebox_RiverNaturalTransitionTest';$nullRHI=$false
switch($Mode){
 'RiverGeometry'{$map='/Game/HOE/Maps/Forgebox_RiverLandscapeLookdevTest';$script='prepare_forgebox_river_natural_transition.py';$nullRHI=$true;$marker='HOE NATURAL RIVER MAP SAVED'}
 'RiverMaterial'{$script='run_forgebox_river_natural_material_fixture.py';$marker='HOE NATURAL MATERIAL ACTUAL SESSION PASS'}
 'RiverObstacle'{$script='prepare_forgebox_river_natural_obstacles.py';$marker='HOE NATURAL EXPLICIT OBSTACLE MATERIAL PASS'}
 'RoadMaterial'{$map='/Game/HOE/Maps/Forgebox_RoadNaturalQATest';$script='run_forgebox_road_natural_material_fixture.py';$marker='HOE ROAD NATURAL MATERIAL ACTUAL SESSION PASS'}
 'RoadReload'{$map='/Game/HOE/Maps/Forgebox_RoadNaturalQATest';$script='run_forgebox_road_natural_reload_live.py';$nullRHI=$true;$marker='HOE ROAD NATURAL RELOAD SIE SESSION PASS'}
 'RoadLamps'{$map='/Game/HOE/Maps/Forgebox_RoadNaturalQATest';$script='import_forgebox_road_lamps.py';$nullRHI=$true;$marker='HOE ROAD LAMPS IMPORT THREE PROFILE VARIANTS PASS'}
 'RoadGeometry'{$map='/Game/HOE/Maps/Forgebox_RoadProfilesTest';$script='prepare_forgebox_road_natural_qa.py';$nullRHI=$true;$marker='HOE ROAD NATURAL MAP SAVED'}
}
$log="$root\Saved\Logs\Forgebox_Natural_$($Mode)_20261229.log"
if(Test-Path $log){$log="$root\Saved\Logs\Forgebox_Natural_$($Mode)_Retry_$([DateTime]::UtcNow.ToString('HHmmss'))_20261229.log"}
try {
 $args=@("$root\HOE.uproject",$map,'-NoSplash','-NoSound','-unattended','-nop4','-NoLiveCoding',"-ExecutePythonScript=$tools\$script","-abslog=$log")
 if($nullRHI){$args+='-NullRHI'}
 $p=Start-Process 'D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList $args -WindowStyle Hidden -PassThru
 $p.WaitForExit();"EXIT $($p.ExitCode)"
 (Select-String $log -Pattern 'HOE .*PASS|HOE .*FAIL|HOE .*SAVED|LogPython: Error|Failed to compile Material'|Select-Object -Last 25).Line
 if($p.ExitCode-ne 0 -or !(Select-String -Path $log -Pattern $marker -SimpleMatch -Quiet)){throw "No verified marker: $marker; review $log"}
} finally {
 $now=$enc.GetString([IO.File]::ReadAllBytes($ini));$changes=0
 foreach($k in $old.Keys){$r="(?m)^$k=[^\r\n]+";$m=[regex]::Match($now,$r);if($m.Success -and $m.Value-ne $old[$k]){$now=[regex]::Replace($now,$r,$old[$k]);$changes++}}
 if($changes){[IO.File]::WriteAllBytes($ini,$enc.GetBytes($now))}
 $bad=@($protected|Get-FileHash|Where-Object {$hash[$_.Path]-ne $_.Hash})
 "PREFS RESTORED $changes";"PROTECTED $($hash.Count), CHANGED $($bad.Count)";$bad|Format-Table -AutoSize
 "C FREE BEFORE $beforeFree AFTER $((Get-PSDrive C).Free)"
}
