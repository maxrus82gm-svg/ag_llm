# Команды и границы доказательств

Рабочий каталог `M:\GitHub\ag_llm`. Исходные и итоговые версии локальных файлов сверены SHA256 в manifest. Использованы PowerShell, Python 3.12.10 из локальной .venv и Node v22.20.0.

```powershell
$id = 'CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001'
$probes = "reports/$id/evidence"
$env:CODEX_REVIEW_ARENA = (Get-Location).Path
$env:CODEX_REVIEW_SANDBOX = Join-Path $env:CODEX_REVIEW_ARENA "runtime/$id/group-chat-final"
.\.venv\Scripts\python.exe -B -u -X utf8 "$probes/offline_runner.py" unittest test_web_alarm_colibri_standard_wiring test_web_alarm_colibri_bridge_transport test_web_alarm_ultra_chat_turn_service test_web_alarm_ultra_chat_turn_http test_web_alarm_ultra_chat_s5 test_web_alarm_ultra_chat_s5_recovery test_web_alarm_ultra_chat_storage test_web_alarm_chat_sidebar test_web_alarm_workspace_registry
node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js
$env:CODEX_REVIEW_SANDBOX = Join-Path $env:CODEX_REVIEW_ARENA "runtime/$id/provider-focus"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.\.venv\Scripts\python.exe -B -u -X utf8 "$probes/offline_runner.py" module pytest -x -vv -p no:cacheprovider --basetemp "$env:CODEX_REVIEW_SANDBOX/pytest" test_web_alarm_persistent_connection.py
.\.venv\Scripts\python.exe -B -X utf8 "$probes/real_standard.py" --owner-approved-standard-chat
node "$probes/real_browser_readback.js" '<локальная папка прогона REAL из инициализатора>'
Invoke-RestMethod -TimeoutSec 6 'http://127.0.0.1:8765/ui/ultra-chat/capability'
.\.venv\Scripts\python.exe -B -X utf8 tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
.\.venv\Scripts\python.exe -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $id --no-chat-amendment --headless
.\.venv\Scripts\python.exe -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $id --no-chat-amendment --headless --apply
```

Для RED запускаются те же пять адресных browser-оракулов в отдельном каталоге со снимком `ui.py` из передачи H63. Логи содержат вывод до исправления. При первоначальном RED выбора папки runner ошибочно считал `-v` отдельным тестом. Сохранены ожидаемый 404 на штатном селекторе и отдельный GREEN с исправленной командой.

Физический отрицательный контроль `python -B -u -X utf8 -m unittest -v test_web_alarm_ultra_chat_s5.HttpAndTkTests.test_guard_and_provider_controls` запущен с `PYTHONPATH` на `reports/CODEX-WUA-CHAT-S5-OFFLINE-FULL-CHAT-001/guard`, `ORDINARY_GUARD_NETWORK=loopback` и TEMP/APPDATA, локализованными в каталоге задачи. Две промежуточные попытки загрузить ранний guard поверх другого runner остановились на отбрасывании переменных credentials до сбора теста. Итоговый адресный прямой запуск получил ровно три ожидаемых отказа.

Коды выхода итоговых команд: UI RED 1, UI GREEN 0, первоначальный RED папки 1, GREEN папки 0, основной Python 0, фактический отрицательный контроль 0, регрессия авторизации 0, точный GREEN статистики 0, launcher 0, REAL генерация 0, перезапуск Edge 0, поздний повтор метаданных 1 (цели недоступны, 0 вызовов inference). Активный GigaChat capability GET 200, без inference. Штатные check/dry-run/finish сверяются по JSON в evidence.

OFFLINE Python ограничил сетевые обращения loopback и использовал временные каталоги задачи. OFFLINE Node подставлял ответы HTTP в VM. REAL использовал отдельный STANDARD с проверкой пути к коду и данным, уже работающие модели и доверенное связывание Client. Браузер повторно открыл тот же тестовый store. Логи содержат состояния, тайминги и счётчики. Локальные данные runtime не входят в пакет.
