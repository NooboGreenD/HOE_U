param([ValidateSet("LampImport","Roadside","Junction","PlantImport","Aquatic","Bank","Obstacle","AquaticReload","RoadsideReload","JunctionReload","RoadsideWP","RoadsideWPLive","JunctionAquaticWP","JunctionAquaticWPLive")][string]$Mode,[switch]$EditorSlotConfirmed)
$ErrorActionPreference='Stop'
if(!$EditorSlotConfirmed){throw "Explicit exclusive editor handoff required"}
if(Get-Process UnrealEditor,ShaderCompileWorker,UnrealBuildTool -ErrorAction SilentlyContinue){throw "Editor/tool already running"}
$root='E:\HOE_5\HOE_U\HOE';$tools='E:\HOE_5\HOE_U\tools\ue-editor'
$beforeFree=(Get-PSDrive C).Free;if($beforeFree-lt 1GB){throw "C free below 1GiB: no editor launched"}
$temp='D:\HOEForgeboxBuilds\RoadsideJunctionAquaticTemp';New-Item $temp -ItemType Directory -Force|Out-Null
$env:TEMP=$temp;$env:TMP=$temp;[Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\UnrealLocalDDC','Process')
$ini="$root\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini";$enc=[Text.Encoding]::GetEncoding(28591);$raw=$enc.GetString([IO.File]::ReadAllBytes($ini));$keys='LastExecutedPlayModeType|LastExecutedPlayModeLocation|PlayNumberOfClients|PlayNetMode|RunUnderOneProcess|bLaunchSeparateServer';$rx="(?m)^($keys)=[^\r\n]+";$old=@{};[regex]::Matches($raw,$rx)|ForEach-Object{$old[$_.Groups[1].Value]=$_.Value}
$map='/Game/HOE/Maps/Forgebox_RoadNaturalQATest';$nullRHI=$false;$except=''
switch($Mode){
 'JunctionAquaticWP'{$script='prepare_forgebox_junction_aquatic_wp.py';$nullRHI=$true;$marker='HOE JUNCTION AQUATIC WP MAP SAVED';$except='Forgebox_JunctionAquaticWPTest.umap'}
 'JunctionAquaticWPLive'{$map='/Game/HOE/Maps/Forgebox_JunctionAquaticWPTest';$script='run_forgebox_junction_aquatic_wp_live.py';$nullRHI=$true;$marker='HOE JUNCTION AQUATIC WP LIVE SESSION PASS'}
 'LampImport'{$script='import_forgebox_road_lamps.py';$marker='HOE ROAD LAMPS IMPORT THREE PROFILE VARIANTS PASS'}
 'RoadsideWP'{$script='prepare_forgebox_roadside_wp.py';$nullRHI=$true;$marker='HOE ROADSIDE WP MAP SAVED';$except='Forgebox_RoadsideWPTest.umap'}
 'RoadsideWPLive'{$map='/Game/HOE/Maps/Forgebox_RoadsideWPTest';$script='run_forgebox_roadside_wp_live.py';$nullRHI=$true;$marker='HOE ROADSIDE WP LIVE SESSION PASS'}
 'Roadside'{$script='prepare_forgebox_roadside_qa.py';$nullRHI=$true;$marker='HOE ROADSIDE ACTUAL MAP SAVED';$except='Forgebox_RoadsideQATest.umap'}
 'Junction'{$script='prepare_forgebox_road_junction_qa.py';$nullRHI=$true;$marker='HOE ROAD JUNCTION MAP SAVED';$except='Forgebox_RoadJunctionQATest.umap'}
 'PlantImport'{$map='/Game/HOE/Maps/Forgebox_RiverNaturalTransitionTest';$script='import_forgebox_river_aquatic_art.py';$marker='HOE AQUATIC THREE SPECIES IMPORT PASS'}
 'Aquatic'{$map='/Game/HOE/Maps/Forgebox_RiverNaturalTransitionTest';$script='prepare_forgebox_river_natural_aquatic.py';$nullRHI=$true;$marker='HOE AQUATIC ACTUAL PLACEMENT PASS';$except='Forgebox_RiverNaturalAquaticTest.umap'}
 'Bank'{$map='/Game/HOE/Maps/Forgebox_RiverNaturalAquaticTest';$script='prepare_forgebox_river_natural_bank_contact.py';$nullRHI=$true;$marker='HOE NATURAL BANK CLUSTERS PASS';$except='Forgebox_RiverNaturalAquaticTest.umap'}
 'Obstacle'{$map='/Game/HOE/Maps/Forgebox_RiverNaturalAquaticTest';$script='prepare_forgebox_river_natural_obstacles.py';$marker='HOE NATURAL EXPLICIT OBSTACLE MATERIAL PASS';$except='Forgebox_RiverNaturalAquaticTest.umap'}
 'AquaticReload'{$map='/Game/HOE/Maps/Forgebox_RiverNaturalAquaticTest';$script='run_forgebox_river_natural_aquatic_reload.py';$marker='HOE AQUATIC RELOAD ACTUAL SESSION PASS'}
 'RoadsideReload'{$map='/Game/HOE/Maps/Forgebox_RoadsideQATest';$script='run_forgebox_roadside_reload.py';$marker='HOE ROADSIDE RELOAD ACTUAL SESSION PASS'}
 'JunctionReload'{$map='/Game/HOE/Maps/Forgebox_RoadJunctionQATest';$script='run_forgebox_road_junction_reload.py';$nullRHI=$true;$marker='HOE ROAD JUNCTION RELOAD ACTUAL SESSION PASS'}
}
$protected=@(Get-ChildItem "$root\Content\HOE\Maps" -Filter 'Forgebox_*.umap' -File |Where-Object Name -ne $except;Get-ChildItem "$root\Saved\Persistence" -Filter '*.json' -Recurse -File;Get-Item "$root\Config\DefaultEngine.ini","$root\Config\DefaultGame.ini";Get-ChildItem "$root\Content\HOE\Art\Environment\Forgebox\RiverLookdev","$root\Content\HOE\Art\Environment\Forgebox\RiverBankArt","$root\Content\HOE\Art\Infrastructure\Forgebox\RoadProfiles","$root\Content\HOE\Art\Environment\Forgebox\RiverNaturalLookdev","$root\Content\HOE\Art\Infrastructure\Forgebox\RoadProfilesNatural" -Recurse -File)
$protected+=@(Get-ChildItem "$root\Content\__ExternalActors__\HOE\Maps\Forgebox_RiverWPSectionsTest","$root\Content\__ExternalObjects__\HOE\Maps\Forgebox_RiverWPSectionsTest","$root\Content\__ExternalActors__\HOE\Maps\Forgebox_RoadWPSectionsTest","$root\Content\__ExternalObjects__\HOE\Maps\Forgebox_RoadWPSectionsTest" -Recurse -File -ErrorAction SilentlyContinue)
$protected+=@(Get-ChildItem "$root\Content\__ExternalActors__\HOE\Maps\Forgebox_RoadsideWPTest","$root\Content\__ExternalObjects__\HOE\Maps\Forgebox_RoadsideWPTest" -Recurse -File -ErrorAction SilentlyContinue)
if($Mode-eq 'JunctionAquaticWPLive'){$protected+=@(Get-ChildItem "$root\Content\__ExternalActors__\HOE\Maps\Forgebox_JunctionAquaticWPTest","$root\Content\__ExternalObjects__\HOE\Maps\Forgebox_JunctionAquaticWPTest" -Recurse -File -ErrorAction SilentlyContinue)}
$hash=@{};$protected|Get-FileHash|ForEach-Object{$hash[$_.Path]=$_.Hash}
$log="$root\Saved\Logs\Forgebox_Expanded_$($Mode)_20261229.log"
if(Test-Path $log){$log="$root\Saved\Logs\Forgebox_Expanded_$($Mode)_Retry_$([DateTime]::UtcNow.ToString('HHmmss'))_20261229.log"}
try {
 $args=@("$root\HOE.uproject",$map,'-NoSplash','-NoSound','-unattended','-nop4','-NoLiveCoding',"-ExecutePythonScript=$tools\$script","-abslog=$log")
 if($nullRHI){$args+='-NullRHI'}
 $p=Start-Process 'D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList $args -WindowStyle Hidden -PassThru
 $p.WaitForExit();"EXIT $($p.ExitCode)"
 (Select-String $log -Pattern 'HOE .*PASS|HOE .*FAIL|HOE .*SAVED|LogPython: Error|Failed to compile Material'|Select-Object -Last 35).Line
 if($p.ExitCode-ne 0 -or !(Select-String -Path $log -Pattern $marker -SimpleMatch -Quiet)){throw "No verified marker: $marker; review $log"}
} finally {
 $now=$enc.GetString([IO.File]::ReadAllBytes($ini));$changes=0
 foreach($k in $old.Keys){$r="(?m)^$k=[^\r\n]+";$m=[regex]::Match($now,$r);if($m.Success -and $m.Value-ne $old[$k]){$now=[regex]::Replace($now,$r,$old[$k]);$changes++}}
 if($changes){[IO.File]::WriteAllBytes($ini,$enc.GetBytes($now))}
 $bad=@($protected|Get-FileHash|Where-Object {$hash[$_.Path]-ne $_.Hash})
 "PREFS RESTORED $changes";"PROTECTED $($hash.Count), CHANGED $($bad.Count)";$bad|Format-Table -AutoSize
 "C FREE BEFORE $beforeFree AFTER $((Get-PSDrive C).Free)"
}

