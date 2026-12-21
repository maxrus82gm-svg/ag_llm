# ROUTES-LOOPBACK-01 · Первый транспортный отказ

В первоначальном пакете из 148 тестов наблюдался один ERROR. Сценарий
ModelDiagnostics.test_exact_context_identity_ledger_replay_and_zero_working_history
остановился на test_web_alarm_api_model_diagnostics.py:88 при ожидании HTTP 403.
Стек завершился на http.client.getresponse → socket.recv_into с
ConnectionAbortedError [WinError 10053].

Тот же сценарий прошёл на исходной и итоговой копиях с синтетическим HTTP и одним
набором зависимостей. Первый результат 147 PASS и 1 ERROR сохранён. Каждый повтор
дал один PASS. Источник первого сетевого сбоя не установлен.

Локальные журналы находятся в 09-route-regressions/, 12-diagnostics-baseline/
и 13-diagnostics-repeat/ каталога задачи.
