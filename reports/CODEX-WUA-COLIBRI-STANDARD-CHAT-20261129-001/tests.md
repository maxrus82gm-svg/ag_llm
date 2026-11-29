# OFFLINE-проверки

Среда: Windows 11 10.0.26300, Python 3.12.10 из `.venv`, Node.js 22.20.0. Рабочий каталог — корень WUA. Git/GitHub и реальные provider/Bridge/Manager endpoints не использовались.

Python запускался через существующий `offline_runner.py`: отдельные TEMP/TMP/TMPDIR/APPDATA/LOCALAPPDATA, очищенные GigaChat variables, отключённый pytest plugin autoload, audit-hook с запретом внешних socket/DNS и Git/gh. S1 provider HTTP использует MockTransport. Launcher smoke использует одноразовое AppData, свободные loopback ports и дочерний network guard.

## Команды

```powershell
$runner = '_ultra_agent_test/CODEX-WUA-WINDOWS-CI-ACL-REPAIR-001/offline_runner.py'
$env:PYTHONDONTWRITEBYTECODE = '1'

$env:WUA_OFFLINE_RUN = 'm110_focused'
.\.venv\Scripts\python.exe -B -u -X utf8 $runner -q -rs -p no:cacheprovider `_ultra_agent_test/CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001/test_m1_10_preflight.py

$env:WUA_OFFLINE_RUN = 'm110_producer'
.\.venv\Scripts\python.exe -B -u -X utf8 $runner -q -rs -p no:cacheprovider `
  M:\GitHub\local_LLM\Manager_Ultra_LLM\test_live_manager.py `
  M:\GitHub\local_LLM\Client_Ultra_LLM\test_client_bridge.py `
  -k 'ready_requires_trustworthy_scheduler or ready_unreserved_is_not_a_lease or unpermitted_client_cannot_read_slot_details or busy_and_unknown_mapping_not_selectable or catalog_identity_stable_on_restart_and_distinct_across_managers'

$env:WUA_OFFLINE_RUN = 'm110_root'
.\.venv\Scripts\python.exe -B -u -X utf8 $runner -q -rs -p no:cacheprovider `
  test_web_alarm_colibri_bridge_transport.py test_web_alarm_ultra_connections.py `
  test_web_alarm_model_cards.py test_web_alarm_ordinary_admission.py `
  test_web_alarm_ordinary_application.py test_web_alarm_ordinary_core_bridge.py `
  test_web_alarm_ultra_chat_turn_service.py test_web_alarm_ultra_chat_turn_http.py `
  test_web_alarm_evm_unified.py test_web_alarm_launcher.py

node --test test_web_alarm_evm_ui.js test_web_alarm_ultra_chat_ui.js

$script = "import runpy,sys; runpy.run_path(sys.argv[1]); sys.argv=[sys.argv[2]]; runpy.run_path(sys.argv[0],run_name='__main__')"
$env:WUA_OFFLINE_RUN = 'm110_s1'
Remove-Item Env:RT002_S1_EVIDENCE_ROOT -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -B -u -X utf8 -c $script $runner test_rt002_s1_routes.py
$env:WUA_OFFLINE_RUN = 'm110_s2'
.\.venv\Scripts\python.exe -B -u -X utf8 -c $script $runner test_rt002_s2_budget_policy.py

$env:WUA_OFFLINE_RUN = 'm110_cmd'
.\.venv\Scripts\python.exe -B -u -X utf8 `_ultra_agent_test/CODEX-WUA-WINDOWS-CI-ACL-REPAIR-001/launcher_smoke.py
```

Root test files дополнительно повторены по одному с уникальными `WUA_OFFLINE_RUN`; все повторные результаты также PASS. Это исключило неоднозначность от задержанного возврата агрегированного console session.

## Результаты

| Лог | Итог |
| --- | --- |
| `focused.log` | 8 PASS, 11 subtests |
| `producer.log` | 5 PASS, 33 deselected |
| `root.log` | 169 PASS, 275 subtests |
| `js.log` | 134 PASS |
| `s1.log` | 69 PASS; gate PASS; 0 failures/errors/skips/isolation/evidence problems |
| `s2.log` | 73 PASS; gate PASS; 0 failures/errors/skips/isolation problems |
| `launcher_smoke.log` | STANDARD PASS; TEST PASS; provider calls 0; TEST EVM GET/POST denied, no settings file |

## Negative controls и oracles

- Bridge schemas отклоняют occupancy extensions; READ_ONLY имеет только два GET и не имеет execution API.
- Missing/invalid scheduler → UNKNOWN; active/queued occupancy → BUSY; неразрешённый principal не получает scheduler/PID/model details.
- Client status mapping не выдаёт raw counters и не превращает `ready_unreserved` в lease.
- Источник проверен по AST: точный `/v1/snapshot`, отсутствие payload (GET), schema/source/manager/viewer/admission/reservation guards.
- Transport source проверен на TLS 1.2 minimum, bearer, no proxy и no redirect.
- S1/S2 штатно проверили route/evidence/budget invariants и собственные negative controls.

## NOT RUN

Все реальные HOME/LIVE/LLM/cloud действия, физический browser acceptance, process disconnect/restart/recovery, independent GitHub CI и M1-11 production tests — до соответствующих gate/разрешений.
