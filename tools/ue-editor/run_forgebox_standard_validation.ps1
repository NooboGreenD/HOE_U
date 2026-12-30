param(
 [ValidateSet('Live','Net','NarrowRegression','Safe','Camera','Turnout','TurnoutNet','TurnoutSafe')] [string]$Mode='Live',
 [ValidatePattern('^[A-Za-z0-9_]+$')] [string]$Label='Final'
)
$ErrorActionPreference='Stop'
$root='E:\HOE_5\HOE_U'
if(Get-Process UnrealEditor -ErrorAction SilentlyContinue){throw 'Editor already open'}
$ini=Join-Path $root 'HOE\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini'
$enc=[Text.Encoding]::GetEncoding(28591)
$orig=[IO.File]::ReadAllBytes($ini)
$backup='D:\HOEForgeboxBuilds\Forgebox_StandardBackup_20261229'
[IO.File]::WriteAllBytes((Join-Path $backup ('EditorPerProjectUserSettings.before_'+$Mode+'_'+$Label+'.ini')),$orig)
$raw=$enc.GetString($orig)
$desired=[ordered]@{
 LastExecutedPlayModeLocation='PlayLocation_DefaultPlayerStart'
 PlayNetMode=$(if($Mode -in @('Net','TurnoutNet')){'PIE_Client'}else{'PIE_Standalone'})
 RunUnderOneProcess='True'
 PlayNumberOfClients='1'
}
$old=@{}
foreach($key in $desired.Keys){
 $rx='(?m)^'+[regex]::Escape($key)+'=[^\r\n]+'
 $matches=[regex]::Matches($raw,$rx)
 if($matches.Count -ne 1){throw "Missing or ambiguous play preference $key; no changes made"}
 $old[$key]=$matches[0].Value
 $raw=[regex]::Replace($raw,$rx,$key+'='+$desired[$key])
}
[IO.File]::WriteAllBytes($ini,$enc.GetBytes($raw))
try {
 [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\UnrealLocalDDC','Process')
 if($Mode -in @('Safe','TurnoutSafe')){[Environment]::SetEnvironmentVariable('HOE_STANDARD_SAFE_LAUNCH','1','Process')}
 $map='/Game/HOE/Maps/Forgebox_StandardSteamPlayTest'
 $script='validate_forgebox_standard_steam_live.py'
 if($Mode -eq 'Net'){$script='validate_forgebox_standard_steam_net.py'}
 elseif($Mode -eq 'Safe'){$script='validate_forgebox_standard_safe_manual.py'}
 elseif($Mode -eq 'Camera'){$script='validate_forgebox_standard_camera.py'}
 elseif($Mode -eq 'TurnoutSafe'){
  $map='/Game/HOE/Maps/Forgebox_StandardTurnoutPlayTest';$script='validate_forgebox_standard_turnout_safe_manual.py'
 }
 elseif($Mode -eq 'TurnoutNet'){
  $map='/Game/HOE/Maps/Forgebox_StandardTurnoutPlayTest';$script='validate_forgebox_standard_turnout_net.py'
 }
 elseif($Mode -eq 'Turnout'){
  $map='/Game/HOE/Maps/Forgebox_StandardTurnoutPlayTest';$script='validate_forgebox_standard_turnout_live.py'
 }
 elseif($Mode -eq 'NarrowRegression'){
  $map='/Game/HOE/Maps/Forgebox_NarrowRailDriveTest';$script='validate_forgebox_driver_live.py'
 }
 $log=Join-Path $root ('HOE\Saved\Logs\Forgebox_27_Standard_'+$Mode+'_'+$Label+'_20261229.log')
 $args=@("$root\HOE\HOE.uproject",$map,'-NoSplash','-NoSound','-unattended',"-ExecutePythonScript=$root\tools\ue-editor\$script","-abslog=$log")
 if($Mode -notin @('Live','Camera','Turnout')){$args+= '-NullRHI'}
 $p=Start-Process 'D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList $args -WindowStyle Hidden -PassThru
 $p.WaitForExit()
 Write-Output "EXIT $($p.ExitCode)"
} finally {
 $now=$enc.GetString([IO.File]::ReadAllBytes($ini))
 foreach($key in $desired.Keys){
  $rx='(?m)^'+[regex]::Escape($key)+'=[^\r\n]+'
  if([regex]::IsMatch($now,$rx)){$now=[regex]::Replace($now,$rx,$old[$key])}
  else{$now=$now.Replace('[/Script/UnrealEd.LevelEditorPlaySettings]','[/Script/UnrealEd.LevelEditorPlaySettings]'+[Environment]::NewLine+$old[$key])}
 }
 [IO.File]::WriteAllBytes($ini,$enc.GetBytes($now))
 foreach($key in $desired.Keys){Write-Output ("Restored "+$old[$key])}
}
