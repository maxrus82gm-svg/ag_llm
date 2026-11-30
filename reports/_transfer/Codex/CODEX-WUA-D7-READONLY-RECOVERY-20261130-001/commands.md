# Запуски и границы доказательств

Среда Windows, Python 3.12.10, Node 22.20.0, pytest 9.1.1. Каждый Python запуск использует `offline_runner.py` из локальной task-папки. Входные деревья `baseline_713`, `baseline_714`, `candidate` и `negative_controls/source` выбраны явно. `CODEX_REVIEW_ARENA` указывает на `_ultra_agent_test/CODEX_D7_RECOVERY_20261130`, `CODEX_REVIEW_SANDBOX` на отдельную свежую папку под `runtime`. TEMP/TMP/TMPDIR и APPDATA/LOCALAPPDATA отделены. Python audit hook запрещает non-loopback socket/DNS. Статические S1 и полный S2 сохраняют собственные штатные guards. Node UI подменяет fetch.

В примерах `REPORT` означает каталог этого пакета. Команды запускаются имеющимся Python из штатной `.venv`.

```text
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_ultra_chat.DataTests.test_d7_every_get_leaves_storage_and_workspaces_unchanged
python -B -X utf8 REPORT/offline_runner.py script REPORT/trace_d7.py
python -B -X utf8 REPORT/offline_runner.py script REPORT/trace_d7.py colibri-status
python -B -X utf8 REPORT/offline_runner.py tests test_readonly_recovery.ReadOnlyRecoveryTests
python -B -X utf8 REPORT/offline_runner.py tests test_d7_negative_controls.D7NegativeControls
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_ultra_chat test_web_alarm_ordinary_application
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_external_api test_web_alarm_model_cards test_web_alarm_ultra_connections test_web_alarm_colibri_bridge_transport test_web_alarm_launcher
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_ultra_chat_turn_service test_web_alarm_ultra_chat_turn_http test_web_alarm_perchat_usage_settings test_web_alarm_agent_chat.AgentChatTests
python -B -X utf8 REPORT/offline_runner.py tests test_web_alarm_standard_live test_web_alarm_live_bootstrap test_web_alarm_gigachat_multimodel test_web_alarm_gigachat_live_control
python -B -X utf8 REPORT/offline_runner.py module pytest -p no:cacheprovider --basetemp=<task-runtime>/pytest-tmp -q test_run_store_v2.py test_ultra_chat_storage.py
python -B -X utf8 REPORT/offline_runner.py script reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py
python -B -X utf8 REPORT/offline_runner.py script test_rt002_s2_budget_policy.py
python -B -X utf8 REPORT/offline_runner.py tests test_wua_666_gates
node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js test_web_alarm_operator_ui.js
```

| Источник / запуск | Exit | PASS / FAIL / SKIP | Evidence |
|---|---:|---|---|
| D7, №713 | 1 | 0 / 1 / 0 | `d7-713.log` |
| D7, №714 | 1 | 0 / 1 / 0 | `d7-714.log` |
| D7, №714 + patch, 10 новых процессов | 0 каждый | 10 отдельных PASS | `d7-repeats.txt`, `d7-repeat-1.log` … `d7-repeat-10.log` |
| HTTP и ordinary app, включая D7/D8 | 0 | 36 / 0 / 0 | `http.log` |
| External API, cards, connections, Bridge и launcher | 0 | 107 / 0 / 0 | `bindings.log` |
| Turn, usage и Agent READ | 0 | 47 / 0 / 0 | `turn-agent.log` |
| STANDARD OFFLINE | 0 | 57 / 0 / 0 | `standard.log` |
| Run Store и Context Storage | 0 | 118 / 0 / 4, subtests 161 PASS | `storage-final.log` |
| EVM, Ultra Chat и Operator JS | 0 | 217 / 0 / 0 | `js.log` |
| S1 STATIC | 0 | 16 / 0 / 0 | `s1-final.log` |
| S2 FULL | 0 | 73 / 0 / 0 | `s2-full.log`, `s2-result.json`, `s2-tests.log` |
| Штатные S1/S2 negatives | 0 | 5 / 0 / 0 | `safety-negatives.log` |
| Новый адресный D7 набор | 0 | 8 / 0 / 0 | `d7-focused.log` |
| Новый D7 набор мутаций | 0 | 5 ожидаемых RED, ошибок oracle 0 | `d7-negative-final.log` |

Четыре skip дополнительной группы происходят в существующих тестах создания симлинков без привилегии Windows. Junction и hard-link проверки остались в исполненном наборе. pytest запущен с `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. Первый запуск pytest не дошёл до collection из-за отсутствовавшего режима module в обёртке. Первый запуск обоих baseline не дошёл до tests из-за layout-guard обёртки. Эти логи сохранены как `storage.log` и `d7-*-runner-initial.log`. Guard проверяет точный task root, а тесты и ожидаемые результаты baseline прежние.

В раннем прогоне `quick.log` зафиксированы 29 PASS на промежуточных правках. `s1-static.log` и `d7-negative.log` также ранние. Пересекающиеся наборы и повторы не суммируются. Возможные строки httpx с именем провайдера относятся к MockTransport, не к сети. Исторический hosted D7 FAIL известен по постановке, полный журнал run отсутствовал среди входных файлов.
