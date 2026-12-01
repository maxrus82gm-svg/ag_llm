# OFFLINE reproduction commands

Run from `M:\GitHub\ag_llm` on Windows with the repository `.venv` (Python 3.12.10, httpx 0.28.1, pywin32 available). All fixtures are synthetic. The reused runner isolates HOME, TEMP and APPDATA, strips provider/proxy variables and denies external socket/DNS calls.

```powershell
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001'
.\.venv\Scripts\python.exe -B -X utf8 'reports/CODEX-WUA-UNIFIED-API-CHAT-20261201-001/offline_runner.py' script 'reports/CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001/evidence/baseline_red.py' > 'reports/CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001/evidence/baseline_red.log' 2>&1
.\.venv\Scripts\python.exe -B -X utf8 'reports/CODEX-WUA-UNIFIED-API-CHAT-20261201-001/offline_runner.py' unittest test_web_alarm_external_api.ExternalApiTests test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_model_cards test_web_alarm_ultra_connections > 'reports/CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001/evidence/offline_green_final.log' 2>&1
.\.venv\Scripts\python.exe -B -X utf8 'reports/CODEX-WUA-UNIFIED-API-CHAT-20261201-001/offline_runner.py' unittest test_web_alarm_ordinary_application.CloudRuApplicationTests.test_external_and_local_catalogs_keep_independent_choices test_web_alarm_ordinary_application.CloudRuApplicationTests.test_disabled_external_model_keeps_history_and_refuses_new_send test_web_alarm_ordinary_application.CloudRuApplicationTests.test_disabled_external_model_is_not_offered_to_new_chat test_web_alarm_evm_unified.EvmTurnHandoff > 'reports/CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001/evidence/final_python.log' 2>&1
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js > 'reports/CODEX-WUA-UNIFIED-MODEL-REGISTRY-20261201-001/evidence/final_ui.log' 2>&1
git diff --check
```

Baseline RED deliberately replaces only `OrdinaryApplicationChatService.capability` in a scratch process with its exact method from Studio #725. Its expected result is two failures and wrapper exit 0 only when both defects reproduce. No repository source is changed by that diagnostic.
