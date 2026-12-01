# Reproduction commands (Windows, repository root)

The saved Python runner isolates HOME, TEMP and APPDATA, removes provider/proxy variables and rejects external socket/DNS access. All tests use synthetic fixtures.

```powershell
# RED: run after the test-only change and before the ui.py fix; expected exit 1, two failures.
node --test test_web_alarm_evm_ui.js > reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/red_ui.log 2>&1
# RED: run after the empty-state test change and before the corresponding ui.py fix; expected exit 1, one failure.
node --test --test-name-pattern='STANDARD picker shows an empty catalog' test_web_alarm_ultra_chat_ui.js > reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/red_standard_empty.log 2>&1

# GREEN after the ui.py fix.
node --test test_web_alarm_evm_ui.js > reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/green_evm_ui.log 2>&1
node --test --test-name-pattern='STANDARD picker shows an empty catalog' test_web_alarm_ultra_chat_ui.js > reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/green_standard_empty.log 2>&1
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js > reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/green_ui_combined.log 2>&1
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-MODEL-PICKER-FILTER-20261201-001'
.\.venv\Scripts\python.exe -B -X utf8 reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/offline_runner.py unittest test_web_alarm_external_api.ExternalApiTests test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_model_cards test_web_alarm_ultra_connections test_web_alarm_evm_unified.EvmTurnHandoff > reports/CODEX-WUA-MODEL-PICKER-FILTER-20261201-001/evidence/green_python.log 2>&1
```

The previous task's guarded runner was copied byte for byte to `evidence/offline_runner.py` before the Python run. The RED log proves the initial HTML/JS defect against the local source before implementation; it is not a test of a historical Git blob.
