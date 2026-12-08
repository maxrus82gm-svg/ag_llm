$ErrorActionPreference='Stop'
$root=Join-Path ([IO.Path]::GetTempPath()) ('wua66-'+[guid]::NewGuid().ToString('N'))
if([IO.Path]::GetFullPath($root).StartsWith((pwd).Path,[StringComparison]::OrdinalIgnoreCase)){throw 'Use TEMP outside repository'}
mkdir $root |Out-Null
foreach($name in 'TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','USERPROFILE','HOME'){Set-Item "env:$name" $root}
$env:PYTHONPATH=(pwd).Path
& $py -B -m unittest -v test_web_alarm_ordinary_test_activation.ActivationTests.test_permanent_cmd_chat_flow_and_cleanup *> "$e/cmd-final.log"
if($LASTEXITCODE){throw 'CMD test failed'}
$env:ORDINARY_GUARD_ROOT=(pwd).Path
$env:ORDINARY_GUARD_LOG="$root/guard.jsonl"
$env:ORDINARY_GUARD_NETWORK='loopback'
$env:PYTHONPATH="$pwd/reports/CODEX-WUA-CHAT-ORDINARY-CORE-BRIDGE-001/guard;$pwd"
& $py -B -m unittest -v test_ordinary_chat_service.OfflineBoundary.test_early_process_guard_negative_controls *> "$e/guard-final.log"
if($LASTEXITCODE){throw 'guard controls failed'}
Get-Content $env:ORDINARY_GUARD_LOG | ForEach-Object {($_|ConvertFrom-Json).boundary} |Add-Content "$e/guard-final.log"
