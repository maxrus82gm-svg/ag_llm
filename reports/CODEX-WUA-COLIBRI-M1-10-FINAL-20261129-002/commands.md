# Команды и фактические результаты

Все команды выполнены из корня Studio. Git/GitHub-команд не было.

```text
python tools/task_slot_rotate.py check
OK: TASK ID подтверждён, БЛОК 1 занят текущей задачей.

.venv/Scripts/python.exe .../home_readonly_probe.py --phase offline-check
READY; network_requests=0.

.venv/Scripts/python.exe .../home_readonly_probe.py --phase before
PASS; разрешённые route classes: Client GET Manager /v1/snapshot, Bridge GET /health, GET /models.

Computer Use: точный Chrome window title "Студия Нейрополис - Google Chrome"; Control+R; post-reload observation
PASS; refreshed_at=2026-11-29T14:03:23.228Z.

.venv/Scripts/python.exe .../home_readonly_probe.py --phase after --studio-refreshed-at 2026-11-29T14:03:23.228+00:00
PASS; before/after occupancy, target/instance and state unchanged.

.venv/Scripts/python.exe .../offline_runner.py -q test_m1_10_preflight.py test_web_alarm_colibri_bridge_transport.py test_web_alarm_ultra_connections.py test_web_alarm_launcher.py --junitxml=...
62 passed, 124 subtests passed in 27.71s.

node --test --test-reporter=junit --test-reporter-destination=... test_web_alarm_evm_ui.js
54 tests, 0 failures.

.venv/Scripts/python.exe .../offline_runner.py -q test_web_alarm_evm_unified.py --junitxml=...
4 passed in 0.41s.
```

Штатное завершение отдельно фиксируется receipt-файлами `finish_check`, `finish_dry_run`, `finish_apply` и readback.
