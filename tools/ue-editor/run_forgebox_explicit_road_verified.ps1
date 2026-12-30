param([ValidateSet('build','automation','smoke','all')][string]$Mode='all')
$ErrorActionPreference='Stop'
$root='E:\HOE_5\HOE_U';$project=Join-Path $root 'HOE\HOE.uproject';$engine='D:\UE_5.8';$out=Join-Path 'D:\HOEForgeboxBuilds' ("RoadExplicitCrossSections_20261230_Run_"+(Get-Date -Format 'yyyyMMdd_HHmmss'))
if(Get-Process -Name UnrealEditor,UnrealEditor-Cmd,blender,UnrealBuildTool -ErrorAction SilentlyContinue){throw 'Exclusive slot busy'}
if((Get-PSDrive C).Free -lt 1GB){throw 'C space insufficient'}
if(Test-Path $out){throw 'Run output exists'};New-Item -ItemType Directory -Path $out | Out-Null
$env:TEMP='D:\HOEForgeboxBuilds\DistrictBuildTemp';$env:TMP=$env:TEMP;Set-Item 'Env:UE-LocalDataCachePath' 'D:\UnrealLocalDDC'
$pref=Join-Path $root 'HOE\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini';$pb=Join-Path $out 'BeforeEditorPreferences.ini';Copy-Item -LiteralPath $pref -Destination $pb
function MapHashes {
 $files=Get-ChildItem (Join-Path $root 'HOE\Content\HOE\Maps') -Filter '*.umap' -File
 $h=[ordered]@{};foreach($f in $files|Sort-Object Name){$h[$f.Name]=(Get-FileHash -LiteralPath $f.FullName).Hash};return $h
}
$before=MapHashes;$before|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $out 'map_sha_before.json') -Encoding utf8
$summary=[ordered]@{mode=$Mode;status='INCOMPLETE';run_dir=$out;map_count=$before.Count}
try{
 if($Mode -in @('build','all')){
  $bl=Join-Path $out 'UBT.log';$batch=Join-Path $engine 'Engine\Build\BatchFiles\Build.bat'
  & $batch HOEEditor Win64 Development "-Project=$project" -WaitMutex -NoHotReloadFromIDE "-Log=$bl" -MaxParallelActions=4
  $ec=$LASTEXITCODE;$summary['build_exit']=$ec;if($ec -ne 0){throw "UBT failed: $ec"}
 }
 if((Get-PSDrive C).Free -lt 1GB){throw 'C space after build insufficient'}
 $cmd=Join-Path $engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
 if($Mode -in @('automation','all')){
  $log=Join-Path $out 'NativeAutomation.log'
  $p=Start-Process -FilePath $cmd -ArgumentList @($project,'/Game/HOE/Maps/Forgebox_NarrowRailDriveTest','-NoSplash','-NoSound','-NullRHI','-unattended','-nop4','-NoLiveCoding','-NoAutoSave','-ExecCmds="Automation RunTests HOE.Forgebox"','-TestExit="Automation Test Queue Empty"',"-abslog=$log") -Wait -WindowStyle Hidden -PassThru
  $summary['automation_exit']=$p.ExitCode
  $old='D:\HOEForgeboxBuilds\DistrictV1_CompiledNative_20261229\HOE\Saved\Logs\Forgebox_DistrictV1_FullNative.log'
  $pattern='Test Completed\. Result=\{([^}]+)\}.*Path=\{([^}]+)\}'
  $oldMatches=[regex]::Matches([IO.File]::ReadAllText($old),$pattern);$required=@($oldMatches|ForEach-Object {$_.Groups[2].Value})
  if($required.Count -ne 30){throw 'Accepted baseline test list changed'}
  $required+=@('HOE.Forgebox.Road.ExplicitCrossSections.Interpolation','HOE.Forgebox.Road.ExplicitCrossSections.GeometryAndValidation')
  $matches=[regex]::Matches([IO.File]::ReadAllText($log),$pattern);$results=@($matches|ForEach-Object {[ordered]@{status=$_.Groups[1].Value;path=$_.Groups[2].Value}})
  $summary['native_tests']=$results;$summary['required_test_count']=$required.Count
  if($p.ExitCode -ne 0 -or $results.Count -lt 32 -or @($results|Where-Object status -ne 'Success').Count -ne 0){throw 'Native suite failed or incomplete'}
  $names=@($results|ForEach-Object {$_.path});foreach($req in $required){if($req -notin $names){throw "Missing accepted/new native test: $req"}}
  if(-not (Select-String -LiteralPath $log -SimpleMatch 'Automation Test Queue Empty')){throw 'Native test queue did not finish'}
 }
 if((Get-PSDrive C).Free -lt 1GB){throw 'C space after automation insufficient'}
 if($Mode -in @('smoke','all')){
  $log=Join-Path $out 'ExplicitNativeSmoke.log';$script=Join-Path $root 'tools\ue-editor\smoke_forgebox_explicit_road.py';$env:HOE_EXPLICIT_ROAD_SMOKE_AUTHORIZE='1';$env:HOE_EXPLICIT_ROAD_RUN_DIR=$out
  $p=Start-Process -FilePath $cmd -ArgumentList @($project,'/Engine/Maps/Entry','-NoSplash','-NoSound','-NullRHI','-unattended','-nop4','-NoLiveCoding','-NoAutoSave',"-ExecutePythonScript=$script","-abslog=$log") -Wait -WindowStyle Hidden -PassThru
  $summary['smoke_exit']=$p.ExitCode;$smokep=Join-Path $out 'explicit_native_smoke.json';if(-not(Test-Path $smokep)){throw 'Independent smoke report missing'}
  $report=Get-Content -Raw -LiteralPath $smokep|ConvertFrom-Json;$summary['smoke_report_sha']=(Get-FileHash $smokep).Hash
  if($p.ExitCode -ne 0 -or $report.status -ne 'PASS' -or $report.checks.Count -ne 189 -or -not $report.no_map_save -or -not $report.original_actors_unchanged){throw 'Independent explicit road smoke failed'}
 }
 $summary['status']='PASS'
}catch{$summary['status']='FAIL';$summary['error']=$_.ToString();throw}
finally{
 if((Get-FileHash -LiteralPath $pref).Hash -ne (Get-FileHash -LiteralPath $pb).Hash){Copy-Item -LiteralPath $pb -Destination $pref -Force}
 $summary['prefs_exact']=((Get-FileHash $pref).Hash -eq (Get-FileHash $pb).Hash)
 $after=MapHashes;$after|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $out 'map_sha_after.json') -Encoding utf8
 $same=$after.Count -eq $before.Count;foreach($k in $before.Keys){if($after[$k] -ne $before[$k]){$same=$false}}
 $summary['all_project_maps_exact']=$same;$summary['free_c_gib']=[math]::Round((Get-PSDrive C).Free/1GB,3)
 if(-not $same -or -not $summary['prefs_exact']){$summary['status']='FAIL_PERSISTENCE'}
 $summary|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $out 'run_summary.json') -Encoding utf8
 "EXPLICIT ROAD $($summary['status']) output=$out all maps exact=$same C=$($summary['free_c_gib'])"
 if(-not $same -or -not $summary['prefs_exact']){throw 'Unexpected project persistence, stop and investigate'}
}