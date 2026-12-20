# ENV-FS-01 · Ссылки в изолированных каталогах

- D7 завершился с 11 PASS, 1 FAIL и 1 ERROR. Первый стек дошёл до `test_readonly_recovery.py:91` → `test_web_alarm_ultra_chat.py:125` → `_winapi.CreateJunction`, где получен `WinError 5`. Контроль N05 остановился на исходном позитивном сценарии.
- В группе чата та же среда остановила три сценария Ultra Chat на создании junction и `Recovery.test_link_and_hardlink_fail_closed` на `os.link`.
- Адресные повторы вне ограничений Codex прошли. D7 — 13 из 13, включая ожидаемый RED N05. Три проверки Ultra Chat и проверка hardlink — PASS. Исходные проверки сохранены.

Локальные журналы `d7.log`, `py-chat.log`, `d7-host.log`, `py-chat-junction.log` и `py-chat-links.log`.
