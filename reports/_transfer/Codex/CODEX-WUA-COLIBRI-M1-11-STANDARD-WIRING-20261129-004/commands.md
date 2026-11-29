# Команды и фактические результаты

```text
python tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md" --repo .
OK; текущий TASK ID точный; исходная карточка SHA-256 e3a9eb93f03cbe58438dac62272f4951d432b5e5f1d51824de1a23473f927720.

python tools/shared_integration_plan.py read
PLAN_SHA256=5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948; MVP1 IN_PROGRESS.

.venv/Scripts/python.exe _ultra_agent_test/CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004/offline_runner.py test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_colibri_bridge_transport test_web_alarm_ordinary_application test_web_alarm_ultra_chat_turn_service test_web_alarm_ordinary_core_bridge test_web_alarm_ultra_connections test_web_alarm_launcher
exit 0; 116 PASS, 0 FAIL/ERROR/SKIP; affected.log.

COLIBRI_WIRING_NEW_TESTS=1 .venv/Scripts/python.exe _ultra_agent_test/CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004/offline_runner.py test_web_alarm_colibri_standard_wiring.StandardWiringTests
exit 0; 11 PASS, 0 FAIL/ERROR/SKIP; new_tests.log.

node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
exit 0; 212 PASS, 0 FAIL/SKIP; ui.log.

.venv/Scripts/python.exe _ultra_agent_test/CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004/negative_control.py
exit 0; expected one FAIL / 200 instead of 403 after grant-check bypass; negative_control.log.

.venv/Scripts/python.exe -m py_compile web_alarm/colibri_bridge_transport.py web_alarm/colibri_turn.py web_alarm/turn_service.py web_alarm/ordinary_provider.py web_alarm/ultra_chat.py test_web_alarm_colibri_standard_wiring.py
exit 0.
```

Python 3.12.10, Node 22.20.0, Microsoft Windows NT 10.0.26300.0, existing `.venv`. Client calls in test intercepted by `httpx.MockTransport`, test server loopback, task-local TEMP/APPDATA. No production endpoint, REAL API, generation, Git/GitHub or working STANDARD data touched.
