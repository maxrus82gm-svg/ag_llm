# Команды и результаты

Source MAIN fa76646416a6ae9aed8dec92344c951ca71ec5ce; WEB40 0bd7236260af76d45def09a75dba8872f910b456; merge 934fc44d9e37858171067af1addabb0ec3864ce5.

```powershell
python -B tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md" --repo .
# exit 0, result OK, exact TASK ID, original card SHA ef87cb6ebdb1803afdca930bafd38b10dba727db1ace5451b382c1086fefcf9c

git status --short
git branch --show-current
git rev-parse HEAD
git fetch origin main agent-core/web40-a1b
git rev-parse origin/main origin/agent-core/web40-a1b
git merge-base origin/main origin/agent-core/web40-a1b
# exit 0, exact pinned source hashes

python -B tools/shared_integration_plan.py read
# exit 0; PLAN_SHA256 5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948

# create_worktree platform tool at main exact SHA; isolated checkout only
git switch -c integration/agent-chat-ag0006
git merge --no-ff --no-edit 0bd7236260af76d45def09a75dba8872f910b456
# exit 0; ort, no conflicts, merge 934fc44d9e37858171067af1addabb0ec3864ce5

.venv/Scripts/python.exe -B _ultra_agent_test/CODEX-WUA-AGENT-A1E-20261130-001/offline_runner.py test_web_alarm_agent_chat.AgentChatTests test_web_alarm_agent_tool_runtime test_web_alarm_agent_loop test_web_alarm_agent_legacy_read test_web_alarm_agent_provider_codec test_web_alarm_colibri_standard_wiring.StandardWiringTests test_web_alarm_colibri_bridge_transport test_web_alarm_ordinary_application test_web_alarm_ultra_chat_turn_service test_web_alarm_ordinary_core_bridge test_web_alarm_ultra_connections test_web_alarm_launcher
# affected_final.log: exit 0, 224 collected / 223 PASS / 1 POSIX SKIP, 236.677 s

.venv/Scripts/python.exe -B _ultra_agent_test/CODEX-WUA-AGENT-A1E-20261130-001/offline_runner.py test_web_alarm_agent_chat.AgentChatTests
# agent_final.log: exit 0, 11 PASS, 53.127 s after final fixture fingerprint hardening

node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
# ui_final_v2.log: exit 0, 214 PASS, 0 FAIL/SKIP

.venv/Scripts/python.exe -B _ultra_agent_test/CODEX-WUA-AGENT-A1E-20261130-001/negative_control.py
# negative_control.log: exit 0, permission and duplicate-JSON controls EXPECTED_RED True

git diff --check
# exit 0

.venv/Scripts/python.exe -m py_compile web_alarm/agent_loop.py web_alarm/agent_provider_codec.py web_alarm/agent_tool_runtime.py web_alarm/agent_legacy_read.py web_alarm/turn_service.py web_alarm/ordinary_provider.py web_alarm/ultra_chat.py web_alarm/ui.py test_web_alarm_agent_chat.py
# exit 0
```

Все Python tests запускались из основного проекта через guard, который меняет cwd/sys.path на интеграционный worktree и выделяет task-local TEMP/APPDATA. Node работал внутри интеграционного worktree с DOM fixtures, без браузера/API. Независимый CI, physical GUI, REAL NOT RUN. Синтетические HTTP URL в логах не означают внешних socket calls.

Перенос worktree для WORKSPACE-ISOLATION-01: git worktree move получил exit 1 Permission denied. Вместо повторения выполнена сохраняющая исходник копия, побайтовая сверка, штатный git worktree repair нового адреса и сохранение прежнего .git pointer под отдельным именем. Команды finish и их JSON включаются в finish/ после завершения.
