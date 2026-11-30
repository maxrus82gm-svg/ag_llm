# Команды и фактические результаты

Все команды выполнялись из `M:/GitHub/ag_llm`. Идентификаторы процессов, порты, raw identity, пути профилей, token material и имена локальных моделей в публикуемый пакет не включены.

```text
.venv/Scripts/python.exe -B tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md" --repo .
OK; TASK ID и исходная версия 05496e32c5f18c80290240f080cddb6363f8cf1d подтверждены; исходный SHA-256 карточки 4a369ee1530ea4a8050628e11b3bde92dedadf05997d2c2087ece1123e43aaec.

.venv/Scripts/python.exe -B tools/shared_integration_plan.py read
PLAN_SHA256=5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948; WUA MVP1=IN_PROGRESS; план не изменялся.

.venv/Scripts/python.exe -B -X utf8 reports/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001/diagnostics_live_readonly.py
READ_ONLY; только loopback GET и чтение защищённых локальных metadata. Studio endpoints 200; binding UNAVAILABLE/identity_mismatch; current stable Bridge ID совпадает, origin/launch identity изменились; API=6, local=0. Authenticated Bridge health/catalog timed out, unauthenticated routes ответили 401/200. До/после hashes/mtime binding, Discovery и credential metadata не изменились. Generation/process/settings/binding actions=0.

.venv/Scripts/python.exe -B -X utf8 reports/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001/offline_reconnect_diagnostics.py current
exit 0; 2 PASS; подтверждены metadata-only restore и блокировка health каталоговым lock.

.venv/Scripts/python.exe -B -X utf8 reports/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001/offline_reconnect_diagnostics.py desired
exit 1 ожидаемо; 2 expected FAIL: нет auto refresh сохранённой привязки, health блокируется Manager refresh.

.venv/Scripts/python.exe -B -X utf8 reports/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001/run_selected_tests.py
exit 0; 106 Python PASS за 144.245s и 54 Node PASS за 1.765s. Python non-loopback socket guard включён; task-local TEMP/APPDATA; REAL API не вызывался.

.venv/Scripts/python.exe -B -X utf8 -m py_compile <four task-local diagnostic/runner files>
exit 0.
```

Python 3.12, Node 22, Windows. Полные тестовые логи находятся в `evidence/`. Сообщение httpx о `https://api.giga.chat/...` в AgentChat тесте произведено `MockTransport` и имеет синтетический HTTP 200; сетевой guard запрещал Python-процессу non-loopback socket. Git publish/commit/push/merge, REAL generation, рестарты, model management и изменение рабочих STANDARD/Client/Manager данных не выполнялись.

Штатный `finish`, HISTORY ID и readback фиксируются отдельно в `finish_receipt.md` после готовности пакета.
