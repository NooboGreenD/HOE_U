param([ValidateSet('Forgebox_NarrowPassengerWalkTest','Forgebox_NarrowMultiCollisionTest')][string]$Map='Forgebox_NarrowPassengerWalkTest')
# Launch the approved full-size sandbox only, visible and with audio if the user requests it.
# User profile is guarded by the companion Python script; original play-location is restored below.
$ErrorActionPreference='Stop'
$root='E:\HOE_5\HOE_U'
if((Get-PSDrive C).Free -lt 1GB){throw 'C below 1GiB; free disk before launching Unreal.'}
if(Get-Process UnrealEditor,ShaderCompileWorker,UnrealBuildTool -ErrorAction SilentlyContinue){throw 'Stop previous editor/build first.'}
$env:TEMP='D:\HOEForgeboxBuilds\Forgebox_029_BeforeRailManualQA\Temp';$env:TMP=$env:TEMP
$ini=Join-Path $root 'HOE\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini'
$enc=[Text.Encoding]::GetEncoding(28591)
$raw=$enc.GetString([IO.File]::ReadAllBytes($ini))
$desired=[ordered]@{
 LastExecutedPlayModeLocation='PlayLocation_DefaultPlayerStart'
 PlayNetMode='PIE_Standalone'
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
    [Environment]::SetEnvironmentVariable('HOE_STANDARD_SAFE_LAUNCH','1','Process')
    $p=Start-Process 'D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' -ArgumentList @("$root\HOE\HOE.uproject",('/Game/HOE/Maps/'+$Map),'-NoSplash',"-ExecutePythonScript=$root\tools\ue-editor\start_forgebox_play_safe.py") -WindowStyle Normal -PassThru
    $p.WaitForExit()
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
