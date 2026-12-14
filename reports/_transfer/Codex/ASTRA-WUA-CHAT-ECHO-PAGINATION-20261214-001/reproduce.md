# Повторная проверка WEB_52

ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001 · команды PowerShell из корня проверяемой версии. Для каждой сессии выбрать новый каталог внутри reports/_local. Среда и локальные зависимости указаны в [environment.json](evidence/environment.json) и [dependencies.json](evidence/dependencies.json). Нужны штатная .venv с Python 3.12, Windows с правом создавать тестовые NTFS junction, Node 22 и установленный Edge. Загрузка пакетов, рабочая установка и ключи не нужны. Внешние обращения не разрешены.

## Контроль состава и обратимости

~~~powershell
$id = 'ASTRA-WUA-CHAT-ECHO-PAGINATION-20261214-001'
$p = "reports/$id"
$py = '.venv/Scripts/python.exe'
$w = 'reports/_local/review82'
$r = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
& $py -B -X utf8 "$p/audit.py"
& $py -B -X utf8 "$p/replay.py" $w
& $py -B -X utf8 "$p/red.py" $w
~~~

Первый скрипт повторно проверяет привязку свидетельств к исходникам и правила подсчёта. Второй в изоляции восстанавливает H81 из rollback.patch, сверяет 459 SHA и повторно применяет diff.patch через ранее использовавшийся prepare.py. Эти скрипты не исправляют рабочие файлы автоматически. Для отката взять только два файла из $w/restored после успешной проверки и сверки отсутствия последующих изменений. Дополнительно сравнить [до](rollback.json) и [после](changes.json). При формировании исходного пакета применялся replay.py reports/_local/echo82_replay --baseline reports/_local/echo82/base. Эта опция при повторной проверке не нужна.

red.py переносит в копию H81 только итоговый файл JS с тестами. Внутренний Node обязан вернуть 1 с 13 FAIL и 5 PASS. Скрипт проверяет точные номера, показатели A1/A2, отсутствие дублей в финале и завершает проверку воспроизведения кодом 0. [Фактический повтор](evidence/logs/redReplay.txt).

## Регрессии

~~~powershell
foreach ($group in 'gates','ordinary','turn','core') {
    & $py -B -X utf8 "$p/verify.py" $w $group
}
~~~

Каждая группа работает в отдельной копии. Проверяются источники до и после. В gates включён полный вызов node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js. Для адресной проверки можно после создания $w/gates выполнить следующую команду.

~~~powershell
& $py -B -X utf8 $r $w target gates js --test-name-pattern=H82 test_web_alarm_ultra_chat_ui.js
~~~

При недоступности NTFS junction в исходной песочнице пять методов получили WinError 5. Повторить только их с правом создания junction в собственной одноразовой копии. При рабочем окружении без таких ошибок данный повтор избыточен. В исходной проверке использован layout dev с теми же 459 файлами. Три проверки ранней изоляции идут в группе turn отдельной командой early-guard.

~~~powershell
$cases = @(
    'test_web_alarm_ultra_chat.DataTests.test_d2_chats_list_shows_damaged_and_link_entries_and_hides_foreign_ones'
    'test_web_alarm_ultra_chat.DataTests.test_d5_partial_empty_too_large_and_unavailable_histories_are_told_apart'
    'test_web_alarm_ultra_chat.DataTests.test_d7_every_get_leaves_storage_and_workspaces_unchanged'
    'test_web_alarm_ultra_chat_turn.TurnPrerequisiteTests.test_audit_junction_must_not_write_outside_workspace'
    'test_web_alarm_ultra_chat_turn_service.TurnTests.test_turn_audit_junction_refused_without_external_bytes'
)
& $py -B -X utf8 $r $w ntfs final tests @cases
~~~

## Настоящий Edge

~~~powershell
Copy-Item -LiteralPath "$w/restored" -Destination "$w/base" -Recurse
Copy-Item -LiteralPath "$w/final" -Destination "$w/dev" -Recurse
foreach ($label in 'edgeRed1','edgeGreen1','edgeRecovery1') {
    & $py -B -X utf8 "$p/run_edge.py" $w $label
}
~~~

У каждого запуска отдельный профиль. Имя edgeRed выбирает базу H81. В остальных случаях используется проверяемая версия. Путь браузера в [edge.cjs](edge.cjs). Транспорт приложения заменён внутри изолированного процесса через MockTransport. Сервер, capability, POST, сохранение, история и учёт работают штатно на синтетической базе. Стенд использует только loopback и профиль, созданный в собственном каталоге. Вариант Recovery запускает [две страницы](recovery.cjs). Рабочие серверы, браузерные профили и диалоги не используются.

Для RED обязательны exit 1 по WEB_52 pagination echo, строка IDENTITY OK и фактические показатели BEFORE/AFTER. Иная ошибка не подтверждает воспроизведение. Для GREEN проверить DOM, видимость, статус и идентификаторы до ответа, один POST, попытку, RAW и поток по [критериям](timings.md). Журналы находятся в $w/logs, данные и снимки в $w/<label>-shots. Для сопоставления с исходным пакетом см. [сводку](evidence/edge.json). Идентификаторы синтетической фикстуры создаются заново в каждом опыте.

Фактические команды с селекторами, время, выход, SHA и логи находятся в [runs.json](evidence/runs.json). Обозначение <venv-python> соответствует $py. Оригинальные журналы остаются внутри reports/_local. Очищенные копии предназначены для передачи.
