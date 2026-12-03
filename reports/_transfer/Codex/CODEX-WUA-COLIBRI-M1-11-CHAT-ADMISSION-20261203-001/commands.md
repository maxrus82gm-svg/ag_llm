# Команды и окружение

PowerShell из корня Studio. Windows 11 10.0.26300, Python 3.12.10, Node v22.20.0, httpx 0.28.1, pywin32 312, jsonschema 4.26.0. Python использовал сохранённый H61 runner. Для каждой группы отдельные HOME, USERPROFILE, APPDATA и TEMP внутри runtime задачи. Runner снимает переменные провайдеров и proxy, запрещает внешние socket/DNS через audit hook. Studio HTTP слушал синтетический loopback. Ответы Client, провайдеров и подтверждение Windows в тестах подменены.

```powershell
$task='CODEX-WUA-COLIBRI-M1-11-CHAT-ADMISSION-20261203-001'
$ev="reports/$task/evidence"
$env:CODEX_REVIEW_ARENA='M:\GitHub\ag_llm'
$env:CODEX_REVIEW_SANDBOX="M:\GitHub\ag_llm\runtime\$task"

# RED, на исходном production до добавления маршрута, exit 1.
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_colibri_standard_wiring.StandardWiringTests.test_owner_admission_route_keeps_unverified_capacity_closed > "$ev/red.log" 2>&1

$env:CODEX_REVIEW_SANDBOX="M:\GitHub\ag_llm\runtime\$task\bridge"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_colibri_standard_wiring test_web_alarm_colibri_bridge_transport > "$ev/bridge.log" 2>&1

$env:CODEX_REVIEW_SANDBOX="M:\GitHub\ag_llm\runtime\$task\app"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_ordinary_admission test_web_alarm_ordinary_application test_web_alarm_ultra_chat_turn_service test_web_alarm_external_api.ExternalApiTests > "$ev/app.log" 2>&1

# Первая попытка: sandbox launch, лог launch.log, exit 1.
$env:CODEX_REVIEW_SANDBOX="M:\GitHub\ag_llm\runtime\$task\launch_final"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_launcher.StableEntryTests test_web_alarm_launcher.RunTests.test_r1_standard_self_test_serves_the_unchanged_page_from_the_standard_storage test_web_alarm_launcher.RunTests.test_r2_test_profile_uses_its_own_temp_storage_and_marks_the_page test_web_alarm_ultra_connections test_web_alarm_evm_unified.EvmTurnHandoff > "$ev/launch_final.log" 2>&1

$env:CODEX_REVIEW_SANDBOX="M:\GitHub\ag_llm\runtime\$task\choice_retry"
.\.venv\Scripts\python.exe -B -X utf8 "$ev/offline_runner.py" unittest test_web_alarm_ultra_connections.SelectionTests.test_concurrent_choices_leave_one_valid_file > "$ev/choice_retry.log" 2>&1

node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js > "$ev/ui_final.log" 2>&1

python -B -X utf8 tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $task --no-chat-amendment --headless
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $task --no-chat-amendment --headless --apply
```

Для адресного прогона `green_target.log` использованы `StandardWiringTests.test_owner_confirmation_does_not_transfer_to_replaced_instance`, `StandardWiringTests.test_dispatch_rechecks_capacity_and_client_reachability`, `StandardWiringTests.test_stale_instance_refused_before_post_and_stream_loss_unknown_once` из `test_web_alarm_colibri_standard_wiring`. Промежуточный `wiring_first.log` собран через тестовый модуль целиком. Оба прогона exit 0.
