# Воспроизведение и окружение

PowerShell из корня Studio. Windows 11, Python .venv 3.12.10, Node v22.20.0, httpx 0.28.1, pywin32 312, jsonschema 4.26.0. LOCAL-PLAN-01 выполнен через `python -B tools/shared_integration_plan.py read`. Локальные Git/GitHub операции не выполнялись.

```powershell
$id='CODEX-WUA-LIVE-TRANSPORT-20261204-001'
$ev="reports/$id/evidence"
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$sandbox="M:\GitHub\ag_llm\runtime\$id"

# RED на исходном коде и изменённом oracle. Exit 1.
$env:CODEX_REVIEW_SANDBOX="$sandbox\red"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_colibri_standard_wiring.StandardWiringTests.test_default_standard_send_uses_managed_trust > "$ev/red-local.log" 2>&1

# Итоговый адресный Bridge/Cloud.ru/Turn regression.
$env:CODEX_REVIEW_SANDBOX="$sandbox\release"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_colibri_standard_wiring test_web_alarm_colibri_bridge_transport test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_ultra_chat_turn_service > "$ev/release.log" 2>&1

# Сохранённые смежные прогоны, exit 0.
$env:CODEX_REVIEW_SANDBOX="$sandbox\core"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_ordinary_admission test_web_alarm_ordinary_application.ApplicationTests test_web_alarm_ultra_chat_turn_service test_web_alarm_launcher.StableEntryTests test_web_alarm_launcher.RunTests.test_r2_test_profile_uses_its_own_temp_storage_and_marks_the_page > "$ev/core.log" 2>&1
$env:CODEX_REVIEW_SANDBOX="$sandbox\api-final"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_external_api.ExternalApiTests > "$ev/api-final.log" 2>&1
$env:CODEX_REVIEW_SANDBOX="$sandbox\cmd"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_launcher.RunTests.test_r1_standard_self_test_serves_the_unchanged_page_from_the_standard_storage test_web_alarm_launcher.RunTests.test_r2_test_profile_uses_its_own_temp_storage_and_marks_the_page > "$ev/cmd.log" 2>&1
node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js > "$ev/ui-final.log" 2>&1

# REAL, не входит в OFFLINE guard. Каждая команда один раз создаёт свой
# STANDARD sandbox и использует новые чаты и нейтральные сообщения.
.\.venv\Scripts\python.exe -B -X utf8 "$ev/real_standard.py" --owner-approved-real-smoke > "$ev/real.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 "$ev/real_standard.py" --owner-approved-catalog-and-cancel > "$ev/real-final.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 "$ev/real_standard.py" --owner-approved-final-recheck > "$ev/real-recheck.log" 2>&1
.\.venv\Scripts\python.exe -B -X utf8 "$ev/real_standard.py" --owner-approved-cloud-diagnostic > "$ev/real-cloud-diagnostic.log" 2>&1

python -B -X utf8 tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $id --no-chat-amendment --headless
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $id --no-chat-amendment --headless --apply
```

Промежуточный `affected.log`, exit 1, запускался с `test_web_alarm_colibri_standard_wiring test_web_alarm_ordinary_application.CloudRuApplicationTests test_web_alarm_external_api.ExternalApiTests`. Первый ERROR связан с WinError 32 при очистке TEMP. `api-final.log` и `release.log` повторяют затронутый тест. `catalog-green.log` является адресным запуском `test_standard_uses_configured_cloudru_through_shared_turn`. `local-first.log`, `api-first.log`, `ui-first.log` сохраняют первые успешные групповые прогоны. Коды выхода REAL runner показывают завершение испытательного процесса, а не результат каждого Turn.
