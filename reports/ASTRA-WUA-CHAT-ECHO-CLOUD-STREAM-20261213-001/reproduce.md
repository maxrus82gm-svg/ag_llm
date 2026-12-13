# Воспроизведение для WEB_52

Рабочий каталог — корень проверяемой копии. Среда — Windows, .venv Python 3.12.10, Node v22.20.0, Edge headless. [Фактические версии и pip check](evidence/environment.json). Локальный jsonschema 4.26.0 отличается от 4.23.0 в workflow. Сеть провайдера заменена httpx.MockTransport либо CloudRuFixture. Для Node применены тестовые DOM и CDP на loopback с временным профилем. Сценарии не требуют настоящих данных. Команды рассчитаны на новые каталоги reports/_local. При повторе выбрать другое имя каталога. Не запускать с -O.

## Проверка готового пакета

~~~powershell
$py = '.venv/Scripts/python.exe'
$id = 'ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001'
$p = "reports/$id"
$w = 'reports/_local/review81'
$r = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
& $py -B -X utf8 "$p/audit.py"
& $py -B -X utf8 "$p/timings.py"
& $py -B -X utf8 "$p/replay.py" $w
& $py -B -X utf8 "$p/red.py" $w
~~~

replay.py проверяет кандидата, восстанавливает все исходные 459 файлов и применяет семь изменений повторно в отдельных каталогах. red.py меняет только тесты копии dev на исходной базе. Ожидаются четыре новых отказа JS, в Python отсутствие partial_answer и несовместимость старой сигнатуры с progress. Проверены [первый RED](evidence/logs/redStream.txt) и [повтор из обратного патча](evidence/red_replay/redStream.txt). Содержимое исходников рабочей папки скрипты не заменяют.

## Браузер и исходные проверки

~~~powershell
$edge = 'reports/_local/review81_browser'
New-Item -Path $edge -ItemType Directory
Copy-Item -LiteralPath "$w/restored" -Destination "$edge/base" -Recurse
Copy-Item -LiteralPath "$w/final" -Destination "$edge/dev" -Recurse
foreach ($label in 'edgeRed7','edgeQuiet','edgeRedVisibility3','edgeVisibility3','edgeRecovery2') {
  & $py -B -X utf8 "$p/run_edge.py" $edge $label
}
& $py -B -X utf8 $r $edge controls dev direct $guard script "../../../$id/ast_review.py" controls
~~~

Имена edgeRed указывают на базу без правок. Успех самого драйвера на старом коде означает завершение измерения. В логах обязательны две записи GAP без первого текста и BARRIER без реплики. В новом прогоне BARRIER фиксирует реплику до приёма, а GAP — первый текст в отсутствие полного ответа. Чтобы проверить новое сравнение, вызвать функцию build из timings.py для двух новых файлов logs/edgeRed7.txt и logs/edgeQuiet.txt. Оригинальный edgeRed7 сохранён с его [драйвером](evidence/early/edge-red7.cjs.txt) и [серверным наблюдателем](evidence/early/browser-red7.py.txt). Последующие добавления проверяют метрики, восстановление и ожидание окончания отрисовки после F5.

## Штатные группы

~~~powershell
$test = 'reports/_local/review81_regress'
foreach ($group in 'gates','app','providers','ordinary','d7','boundary') {
  & $py -B -X utf8 "$p/verify.py" $test $group
}
& $py -B -X utf8 "$p/verify.py" $test turn turns stage5
& $py -B -X utf8 "$p/cmd_env.py" "$test/turn"
& $py -B -X utf8 $r $test core-bridge turn tests test_ordinary_chat_service test_web_alarm_ordinary_admission test_web_alarm_ordinary_core_bridge test_web_alarm_ordinary_test_activation
& $py -B -X utf8 $r $test early-guard turn early test_web_alarm_ultra_chat_turn_s4b.OfflineTurnTests.test_no_oauth_http_or_credentials_and_guard_controls test_web_alarm_ultra_chat_s5.HttpAndTkTests.test_guard_and_provider_controls test_ordinary_chat_service.OfflineBoundary.test_early_process_guard_negative_controls
& $py -B -X utf8 $r $test finalView turn tests test_web_alarm_ui
& $py -B -X utf8 "$p/oracles.py" "${test}_prior" prior
& $py -B -X utf8 "$p/oracles.py" "${test}_green" green
& $py -B -X utf8 "$p/repeat_ui.py" $test
~~~

В командах для новой проверки временная .venv создаётся заранее после копирования Turn. Она использует только установленный набор зависимостей без загрузок. Исторический запуск до создания .venv и адресное восстановление приведены в [реестре](registry_delta.md). Не устанавливать новые версии и не повышать тайм-ауты. Обрыв контрольного POST без Origin проверяется отдельно на том же каталоге через runner с аргументами green-retry-control79 dev direct, путём к offline_runner.py, режимом script и ../control79.py. Провайдер в этом тесте синтетический.

[Все 78 записей](evidence/runs.json) содержат фактические команды, раскладку, время, код выхода, SHA-256 исходного лога и путь к очищенной копии. Ранние отказы и промежуточные измерения разобраны в [package_notes.json](evidence/package_notes.json). Восстановление исходной версии выполнять только на новых копиях. В проверенной папке не запускать рабочий сервер, настоящую генерацию и команды публикации.
