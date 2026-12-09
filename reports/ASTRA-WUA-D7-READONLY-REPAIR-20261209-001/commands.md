# Воспроизведение D7

Windows HOME, Python 3.12.10, httpx 0.28.1, jsonschema 4.26.0, MCP 2.2.0, pywin32 312. Скопированы пути из `reports/CODEX-WUA-RT002-S2-RECOVERY-20261208-001/source_fingerprints.json`. В RED значения `tested.sha256_lf` совпали 455/455. Для GREEN три файла в `snapshot/` заменяют соответствующие пути. Повторная сверка подтверждает ровно три изменения и сохранность 452 остальных. Source manifest выводит адрес H68 и хеши изменений. При проверке путей и состава исключены пользовательские каталоги, профили и ключи.

В каждом запуске текущая папка — нужная копия `src` под `runtime/A69`, `$py` — абсолютный путь к штатному Python .venv. `CODEX_REVIEW_SANDBOX` — новая папка рядом с `src`, по одной на Python suite. Для S1/S2 TEMP/TMP направлены в отдельные локальные папки той же копии. Раннер ограничивает сокеты и DNS loopback, S1/S2 используют собственные guards. PYTHONPATH содержит `src` и каталог исходных D7-тестов. До запуска убраны переменные с ключами, прокси и credentials. Доступна только синтетическая генерация на mock-транспортах.

```powershell
$D7='reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001'
$runner='reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
$env:PYTHONPATH=(Get-Location).Path+[IO.Path]::PathSeparator+(Join-Path (Get-Location).Path $D7)
& $py -B -X utf8 $runner tests test_readonly_recovery.ReadOnlyRecoveryTests test_d7_negative_controls.D7NegativeControls
& $py -B -X utf8 $runner tests test_web_alarm_ultra_chat.DataTests.test_d7_every_get_leaves_storage_and_workspaces_unchanged
& $py -B -X utf8 $runner script "$D7/trace_d7.py"
& $py -B -X utf8 $runner script "$D7/trace_d7.py" colibri-status
& $py -B -X utf8 $runner tests test_web_alarm_ultra_chat.D7ManagedReadOnlyTests
& $py -B -X utf8 $runner tests test_web_alarm_ultra_chat test_web_alarm_ordinary_application
& $py -B -X utf8 'reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py'
& $py -B -X utf8 test_rt002_s2_budget_policy.py
& $py -B -X utf8 $runner tests test_wua_666_gates
& $py -B -X utf8 $runner tests test_web_alarm_colibri_bridge_transport test_web_alarm_launcher test_web_alarm_colibri_standard_wiring test_web_alarm_operation_store_concurrency test_web_alarm_ultra_connections
& $py -B -X utf8 $runner tests test_web_alarm_model_cards test_web_alarm_chat_sidebar test_web_alarm_ultra_chat_turn_service
& $py -B -X utf8 $runner tests test_web_alarm_colibri_standard_wiring.StandardWiringTests.test_one_standard_turn_one_post_one_history_and_reopen
```

- RED: 11/13 D7, 0/1 исходный HTTP D7, 0/4 новых теста при замене только тестового файла. Трасса RED завершилась с exit 0 и флагом `unchanged=false`. Первый вариант нового теста пытался хешировать файл внутри занятого byte-lock и получил ошибку Windows. Исправлена проверка снимка, финальные RED/GREEN используют один и тот же тест. [Исходный журнал](evidence/red-new-oracles.txt)
- GREEN: 17/17 D7 с четырьмя новыми тестами. 51/51 HTTP с теми же четырьмя тестами, повторно учтены в отдельном наборе. Повторные трассы завершились с `unchanged=true`. S1 18/18, S2 73/73, negative gates 7/7, D8 подтверждён в HTTP. [D7](evidence/green-d7.txt) · [HTTP](evidence/green-http.txt) · [S1](evidence/green-s1.txt) · [S2](evidence/green-s2.json) · [S2 raw oracle](evidence/green-s2-unittest.txt)
- Контроль первого писателя: в копии GREEN убраны только условие повторного захвата отсутствовавшего lock и повторный `_check_store()`. Один тест `test_first_binding_writer_invalidates_old_lockless_snapshot` выдал ожидаемый FAIL. [Контроль](evidence/red-mutation.txt)
- Соседние проверки: 66/66 PASS. В группе из 95 тестов один синтетический HTTP-сценарий дал два ERROR по одному selector. Сначала истёк таймаут клиента, затем тест не смог убрать занятый lock. Изолированный повтор на тех же исходниках PASS. Состояния живых процессов и рабочее хранилище не участвовали. [Первый прогон](evidence/green-managed-launcher.txt) · [Повтор](evidence/green-managed-retry.txt)
- BLOCK-READ выполнен при входе и сдаче. LOCAL-PLAN-01 — чтение физического №34.1 штатным helper. SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`. MVP1 IN_PROGRESS, задача меняет только локальный путь GET. [Отпечатки](evidence/preflight.json)
