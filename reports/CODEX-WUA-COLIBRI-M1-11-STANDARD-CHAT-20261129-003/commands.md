# Команды и результаты

```text
python tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md" --repo .
OK; TASK ID точный; исходный card SHA-256 2a656392988df87f374d8c1843c9aec316da97728d77bce82894850616be3aa4.

python tools/shared_integration_plan.py read
PLAN_SHA256=5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948; MVP1 IN_PROGRESS.

.venv/Scripts/python.exe -m unittest -v test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests.test_standard_execution_primitive_requires_pinned_launch_and_private_discovery
PASS after fixture correction.

.venv/Scripts/python.exe _ultra_agent_test/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/offline_runner.py test_web_alarm_colibri_bridge_transport test_web_alarm_ultra_connections test_web_alarm_ordinary_application test_web_alarm_launcher
exit 0; 75 tests, 0 failures, 0 errors, 0 skipped; 65.619 s.

.venv/Scripts/python.exe _ultra_agent_test/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/negative_control.py
exit 0; one intentionally failing test when pinned launch check is removed; failure is BridgeFault not raised.
```

Тестовый runner изолирует TEMP/TMP/LOCALAPPDATA/APPDATA, очищает GigaChat environment, запрещает внешние socket connect/getaddrinfo и Git/GitHub subprocess. Local loopback mock server разрешён. Реальные Client/Manager/prod STANDARD не тронуты.
