# Exact author OFFLINE commands

Run from `M:\GitHub\ag_llm` in PowerShell. All Python runs used the saved `evidence/offline_runner.py`: isolated HOME/TEMP/APPDATA, stripped provider/proxy variables, external socket and DNS denied. Bridge replies and generation were synthetic. `CODEX_REVIEW_SANDBOX` was `M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001`.

```powershell
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001'
$runner='reports/CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001/evidence/offline_runner.py'
$evidence='reports/CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001/evidence'

# RED, after adding two tests and before production changes; expected exit 1.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_trusted_binding_recovers_new_launch_and_disconnect_requires_new_consent test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_standard_degraded_health_keeps_ready_target_addressable > "$evidence/red_recovery.log" 2>&1

# Final Python regression, including H57/H58 neighbors.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_external_api.ExternalApiTests test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_model_cards test_web_alarm_ultra_connections test_web_alarm_evm_unified.EvmTurnHandoff > "$evidence/python_final_regression.log" 2>&1

# EVM and both STANDARD/legacy selector paths.
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js > "$evidence/ui_final_regression.log" 2>&1

# Slot lifecycle after final report and transfer package are prepared.
python -B tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
python -B tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001 --no-chat-amendment --headless
python -B tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-COLIBRI-CATALOG-RECOVERY-20261202-001 --no-chat-amendment --headless --apply
```

`python_final_addressed.log` records a 47-test intermediate failure caused by the new test assuming a fresh Studio process had cached targets before its first catalog read. The corrected test first reads the catalog while Client is present, then observes the offline gray state and automatic recovery. Its one-test confirmation is `temporary_recovery_final.log`; the full final regression supersedes that intermediate run.
