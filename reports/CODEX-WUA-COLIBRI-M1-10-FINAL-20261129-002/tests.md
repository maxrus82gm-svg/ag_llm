# Проверки

## Актуальность H48

Проверены SHA-256 текущих `colibri_bridge_transport.py`, `colibri_binding.py`, Client `bridge_runtime.py` и `chat_client.py`: все четыре совпали с H48. Production-код в этой задаче не изменялся. Поэтому полная H48-регрессия не повторялась; выбраны контракты и маршруты, непосредственно затронутые M1-10.

## HOME read-only

1. `home_readonly_probe.py --phase offline-check` — PASS, 0 network requests.
2. `home_readonly_probe.py --phase before` — PASS.
3. Chrome: единственное окно `Студия Нейрополис`, browser reload — PASS.
4. `home_readonly_probe.py --phase after --studio-refreshed-at ...` — PASS.

Оракулы: точный HOME profile; slot2; Qwen; единый active instance; matching producer/Bridge target; protocol/identity/permissions; separate scheduler active/queued/capacity; exact before/after state equality; 10-minute deadline. Любая неоднозначность fail-closed останавливает сценарий.

## OFFLINE

- `test_m1_10_preflight.py`, `test_web_alarm_colibri_bridge_transport.py`, `test_web_alarm_ultra_connections.py`, `test_web_alarm_launcher.py`: **62 passed, 124 subtests passed**.
- `test_web_alarm_evm_unified.py`: **4 passed**.
- `test_web_alarm_evm_ui.js`: **54 passed, 0 failed**.

Изоляция: отдельные TEMP/TMP/LOCALAPPDATA/APPDATA; credentials env очищены; pytest plugin autoload отключён; audit hook запрещает внешние socket connect/getaddrinfo и Git/GitHub subprocess.

NOT RUN: full H48/S1, REAL generation, paid/cloud API, restart/recovery, disconnect/rebind, model control, M1-11. Причина: отсутствие изменений соответствующего production-кода и прямые ограничения постановки.
