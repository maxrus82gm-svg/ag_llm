# Команды и оракулы D1/D2

Рабочий каталог `M:/GitHub/ag_llm`. Windows, Python 3.12.10 и Node 22.20.0. Python использует рабочую .venv и адресный runner H64 с loopback-only audit guard. AppData/Temp тестов изолированы. HTTP storage и launcher наборы зарегистрировали 0 внешних отказов.

| ID | Постоянный селектор | Оракул |
|---|---|---|
| D1 | `test_web_alarm_chat_sidebar.CompactSidebarTests.test_personal_containers_stay_personal_across_storage_changes_and_restart` | Две смены папки с пробелами и кириллицей. Доступ через новый API, прежний личный контейнер после переименования, обычные Workspace в своей категории, сохранённый RAW, новая запись в текущем месте, конфликт занимающего подпапку Workspace. |
| D2 | `test_web_alarm_chat_sidebar.CompactSidebarTests.test_archiving_former_personal_container_is_refused_without_hiding_its_chats` | Точный ответ 409 и `personal_workspace_protected` от POST archive для прежнего контейнера. Штатный архив одного чата и неизменный RAW. |
| H64 legacy | `test_web_alarm_chat_sidebar.CompactSidebarTests.test_sidebar_recovers_h64_personal_group_hidden_before_upgrade` | Узнавание H64 контейнера в более раннем произвольном каталоге. Байт-в-байт исходные метаданные и история после GET и отказа POST. |

~~~powershell
$id = 'CODEX-WUA-CHAT-STORAGE-REGRESSION-20261204-001'
$out = "reports/$id/evidence"
$env:CODEX_REVIEW_ARENA = (Get-Location).Path
$env:CODEX_REVIEW_SANDBOX = Join-Path $env:CODEX_REVIEW_ARENA "runtime/$id/red-h64-export"
./.venv/Scripts/python.exe -B -u -X utf8 "$out/offline_runner.py" script "$out/replay_h64.py" test_web_alarm_chat_sidebar.CompactSidebarTests.test_personal_containers_stay_personal_across_storage_changes_and_restart test_web_alarm_chat_sidebar.CompactSidebarTests.test_archiving_former_personal_container_is_refused_without_hiding_its_chats test_web_alarm_chat_sidebar.CompactSidebarTests.test_sidebar_recovers_h64_personal_group_hidden_before_upgrade
$env:CODEX_REVIEW_SANDBOX = Join-Path $env:CODEX_REVIEW_ARENA "runtime/$id/storage-final"
./.venv/Scripts/python.exe -B -u -X utf8 "$out/offline_runner.py" unittest test_web_alarm_chat_sidebar test_web_alarm_workspace_registry
$env:CODEX_REVIEW_SANDBOX = Join-Path $env:CODEX_REVIEW_ARENA "runtime/$id/app-regression"
./.venv/Scripts/python.exe -B -u -X utf8 "$out/offline_runner.py" unittest test_web_alarm_ultra_chat_storage.WriteTests.test_w3_create_and_rename_are_seen_by_the_web_the_core_and_the_tk_readers_and_survive_a_restart test_web_alarm_ultra_chat_storage.WorkspaceUxTests.test_w16_workspace_rename_error_and_restart_preserve_identity_paths_and_raw_history test_web_alarm_launcher.RunTests.test_r1_standard_self_test_serves_the_unchanged_page_from_the_standard_storage test_web_alarm_launcher.RunTests.test_r2_test_profile_uses_its_own_temp_storage_and_marks_the_page test_web_alarm_launcher.RunTests.test_r8_a_refused_configuration_stops_with_a_red_message_and_nothing_starts
node --test --test-name-pattern 'Studio chat folder settings|Compact sidebar|Compact sections|Personal chat button' test_web_alarm_ultra_chat_ui.js
./.venv/Scripts/python.exe -B -X utf8 tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
./.venv/Scripts/python.exe -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $id --no-chat-amendment --headless
./.venv/Scripts/python.exe -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $id --no-chat-amendment --headless --apply
~~~

RED использует сохранённый H64 файл с SHA256 `a6450d4f19ae2e28dd00083a411423ca21a042295bd9089f591c813f46f4145f`. Это также SHA256 файла до исправления в рабочей копии. Первичный пробный runner остановился на ошибке параметра setup синтетического RAW. [Первичный лог](evidence/test-fixture-error.log). После исправления setup два адресных кейса отказали по заявленным причинам. [Первый RED](evidence/red.log). Итоговые селекторы воспроизвели три отказа. [Итоговый RED](evidence/red-h64-export.log).

Логи содержат синтетические ID временных чатов. Source SHA и независимые ссылки из карточки учтены как переданные данные. Git blob тестов №749 и локальный Git HEAD не установлены. Локальные байты проверяемого кода, тестов, зависимостей и runner закреплены в manifest.
