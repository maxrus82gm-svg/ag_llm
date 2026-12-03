# OFFLINE author commands (PowerShell, repository root)

```powershell
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001'
$runner='reports/CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001/evidence/offline_runner.py'
$evidence='reports/CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001/evidence'

# Before the production edit. Both commands exited 1 with the expected FAIL.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest web43_h60_original_probe.IndependentTrustRace > "$evidence/red_h60_original.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_connect_publication_rejects_late_failed_poll > "$evidence/red_permanent.log" 2>&1

# After the one-line commit-boundary fix; exit 0.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest web43_h60_original_probe.IndependentTrustRace test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_connect_publication_rejects_late_failed_poll > "$evidence/green_h60_targeted.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_connect_publication_rejects_late_failed_poll test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_connect_publication_rejects_late_successful_poll test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_two_explicit_connects_keep_newer_launch test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_disconnect_and_delete_reject_late_explicit_connect test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_failed_connect_preserves_trust_and_later_probe_detects_outage > "$evidence/green_race_matrix.log" 2>&1

# Affected H60 Python selectors plus five new permanent tests; exit 0.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_external_api.ExternalApiTests test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_model_cards test_web_alarm_ultra_connections test_web_alarm_evm_unified.EvmTurnHandoff > "$evidence/python_final_regression.log" 2>&1

# Final affected test class after a test-only barrier cleanup; exit 0.
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests > "$evidence/catalog_final.log" 2>&1

# Launcher/TEST isolation uses a separate guarded sandbox; exit 0.
$env:CODEX_REVIEW_SANDBOX='M:\GitHub\ag_llm\runtime\CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001\launcher'
.\.venv\Scripts\python.exe -B -X utf8 $runner unittest test_web_alarm_launcher.StableEntryTests test_web_alarm_launcher.RunTests.test_r2_test_profile_uses_its_own_temp_storage_and_marks_the_page > "$evidence/launcher_targeted.log" 2>&1

# Mechanical closeout after report and transfer package are ready.
python -B -X utf8 tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001 --no-chat-amendment --headless
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-COLIBRI-TRUST-PUBLICATION-RACE-20261203-001 --no-chat-amendment --headless --apply
```

The original WEB43 oracle body was extracted from the locally available workflow's PowerShell here-string and dedented for a standalone Python module, without changing its assertions or scheduling. `offline_runner.py` isolates HOME/TEMP/APPDATA, removes provider/proxy environment variables, and denies external socket/DNS attempts. Python tests use synthetic Bridge responses; actual Client, Manager and LLM were not contacted.
