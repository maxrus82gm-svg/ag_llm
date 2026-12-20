# CI-LOOPBACK-01 · Первый HTTP-отказ Colibri

В первом пакете `client-launcher` получено 60 PASS и 1 ERROR. Сценарий `ReadOnlyCatalogTests.test_managed_http_requires_registered_standard_origin_and_write_token` остановился в `test_web_alarm_colibri_bridge_transport.py:1010` → `http.client.getresponse` → `socket.recv_into` с WinError 10053. Локальное соединение закрылось до ожидаемого HTTP 403. Зафиксировано 0 отказов OFFLINE guard.

Тот же сценарий прошёл на обоих изолированных снимках. Полный повтор пакета после переноса — 61/61, exit 0. Журналы находятся в `client-launcher.log`, `managed-old.log`, `managed-new.log` и `client-launcher-repeat.log`. Причина первого сетевого обрыва не установлена.

В разреженной копии STANDARD отдельно зафиксирован WinError 10053 в `CloudRuApplicationTests.test_constructor_catalog_is_read_only_scoped_and_filtered` на `test_web_alarm_ordinary_application.py:363`, также до получения ожидаемого 403. В первом пакете 178 PASS и 1 ERROR. Полный первый стек сохранён в `standard-sparse.log`. Адресный повтор на той же копии — 1/1, exit 0, журнал `standard-sparse-case.log`.
