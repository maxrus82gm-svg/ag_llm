# Exact author OFFLINE commands

Run from `M:\GitHub\ag_llm` in PowerShell. All Python runs used `evidence/offline_runner.py` with isolated HOME/TEMP/APPDATA, stripped provider/proxy variables and an audit hook denying external socket/DNS. Bridge traffic in tests is synthetic `httpx.MockTransport`. The task did not run real Client, Manager or LLM.

```powershell
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001'
$runner='reports/CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001/evidence/offline_runner.py'
$evidence='reports/CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001/evidence'

# Initial RED before the single-flight production change: expected exit 1, 2 probes.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_reconcile_overlap_keeps_first_success_and_one_probe > "$evidence/red_overlap.log" 2>&1

# The unmodified independent WEB43 probe was extracted from the locally supplied workflow.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest web43_original_probe.IndependentRecovery > "$evidence/green_web43_original.log" 2>&1

# Exact local RED using the prior H59 raw source snapshot in a new disposable tree.
python -B "$evidence/prepare_h59_replay.py" > "$evidence/h59_replay_prepare.log"
$env:PYTHONPATH='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001\h59_guard'
Push-Location 'M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001\h59_replay'
& 'M:\GitHub\ag_llm\.venv\Scripts\python.exe' -B -X utf8 'M:\GitHub\ag_llm\reports\CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001\evidence\offline_runner.py' unittest web43_original_probe.IndependentRecovery > 'M:\GitHub\ag_llm\reports\CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001\evidence\red_web43_original_replay.log' 2>&1
Pop-Location
Remove-Item Env:PYTHONPATH
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001'

# Additional launch-change RED before the protected Discovery recheck: expected exit 1.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_launch_change_during_probe_cannot_publish_stale_catalog > "$evidence/red_launch_change.log" 2>&1

# Final addressed catalog tests and original H59 selectors plus six new permanent cases.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests > "$evidence/green_catalog_targeted.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_external_api.ExternalApiTests test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_model_cards test_web_alarm_ultra_connections test_web_alarm_evm_unified.EvmTurnHandoff > "$evidence/python_final_regression.log" 2>&1
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js > "$evidence/ui_final_regression.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_launcher > "$evidence/launcher_offline_regression.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 $runner script "$evidence/guard_negative_control.py" > "$evidence/guard_negative_control.log" 2>&1

# Slot lifecycle after final report and transfer package are prepared.
python -B tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
python -B tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001 --no-chat-amendment --headless
python -B tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-COLIBRI-RECOVERY-RACE-20261202-001 --no-chat-amendment --headless --apply
```

The first 114-test `python_final_regression.log` was an intermediate PASS before the final Discovery recheck; the final run overwrites it with 115 tests on the final source. Exact WEB43 code is preserved as `evidence/web43_original_probe.py`; the permanent regression in `test_web_alarm_colibri_bridge_transport.py` retains its first-result oracle and adds the one-flight assertion.
