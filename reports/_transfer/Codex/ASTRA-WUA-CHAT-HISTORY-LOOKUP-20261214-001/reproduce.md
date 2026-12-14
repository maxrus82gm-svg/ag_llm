# Воспроизведение для WEB_53

Из корня проверяемой версии в Windows PowerShell, на отдельной копии. Использовать текущую .venv Python 3.12 с установленными зависимостями, Node 22 и установленный Microsoft Edge. Нужна поддержка тестовых NTFS junction в рабочем временном каталоге. Интернет, учётные данные, запуск установленных серверов и запись в рабочие диалоги исключены. [Среда](evidence/environment.json) · [входные файлы и SHA](evidence/dependencies.json).

## Контроль состава и восстановление RED

~~~powershell
$id = 'ASTRA-WUA-CHAT-HISTORY-LOOKUP-20261214-001'
$p = "reports/$id"
$py = '.venv/Scripts/python.exe'
$w = 'reports/_local/review83'
$r = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
& $py -B -X utf8 "$p/audit.py"
& $py -B -X utf8 "$p/replay.py" $w
& $py -B -X utf8 "$p/red.py" $w
~~~

Выбрать новое имя $w при каждом повторе. Скрипты не редактируют исходники проекта. audit.py проверяет комплект доказательств, 459 файлов, версии, причины пропусков, RED, GREEN, фактическое состояние DOM и содержимое manifest, если он присутствует. replay.py восстанавливает H82 в $w/restored, сверяет каждый SHA и в другую копию применяет прямую дельту. При сборке пакета использовался режим replay.py reports/_local/lookup83_replay --baseline reports/_local/lookup83/base с замороженной базой. Для проверки готового пакета --baseline не нужен.

red.py переносит в копию H82 только итоговый набор JS. Внутренний node --test --test-name-pattern=H83 test_web_alarm_ultra_chat_ui.js должен дать exit 1, 12 FAIL и 3 PASS. Контроль RED завершается с 0 только при совпадении номеров отказов и обеих записей before manual refresh. [Повтор](evidence/logs/redReplay.txt). Исходный первый RED A1/A2 сохранён в [redA.txt](evidence/logs/redA.txt).

## Проверяемая версия

~~~powershell
& $py -B -X utf8 $r $w target final js --test-name-pattern=H83 test_web_alarm_ultra_chat_ui.js
foreach ($group in 'gates','ordinary','turn','core') {
    & $py -B -X utf8 "$p/verify.py" $w $group
    if ($LASTEXITCODE -ne 0) { throw $group }
}
$python = (Resolve-Path -LiteralPath $py).Path
Push-Location -LiteralPath "$w/final"
try { & $python -B -X utf8 -m py_compile web_alarm/ui.py } finally { Pop-Location }
~~~

Ожидается 15 из 15 в target. Группа gates содержит полный node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js, S1 STATIC, S2 FULL, D8 и отрицательные контроли. Каждая группа работает в своей копии с проверкой состава на входе и выходе. Три теста, требующих раннего guard, выполняются через отдельный процесс в группе turn. Точные команды и время для каждого журнала содержатся в [runs.json](evidence/runs.json). В исходной проверке использован layout dev с тем же агрегатом из 459 файлов.

## Два настоящих окна Edge и защита H82

~~~powershell
Copy-Item -LiteralPath "$w/restored" -Destination "$w/base" -Recurse
Copy-Item -LiteralPath "$w/final" -Destination "$w/dev" -Recurse
foreach ($label in 'edgeRedLookup3','edgeGreenLookup2','edgeRedC1','edgeGreenC1','edgeRedC2','edgeGreenC2','edgeGreenRecovery2') {
    & $py -B -X utf8 "$p/run_edge.py" $w $label
    if ($label -eq 'edgeRedLookup3') {
        if ($LASTEXITCODE -ne 1) { throw 'Expected RED' }
        if (-not (Select-String -LiteralPath "$w/logs/$label.txt" -SimpleMatch 'AssertionError: WEB_52 F5 history lookup' -Quiet)) { throw 'Invalid RED' }
    } elseif ($LASTEXITCODE -ne 0) { throw $label }
}
~~~

Имена edgeRed выбирают H82, остальные проверяют кандидата. Для каждого запуска отдельный пустой профиль. В драйверах используется локальный msedge.exe из Program Files (x86), loopback и CDP. HTTP приложения, capability, TurnService, RAW и BudgetLedger работают на синтетических данных. Доступ к внешней модели заменён MockTransport. Контроль идентичности и счётчики проверяются в browser.py на стороне тестового сервера.

* Lookup запускает два окна. Первая отправка задержана до приёма на 10 секунд. Во втором окне после первоначального показа чата выполняется Page.reload с подтверждением смены timeOrigin. Только в новом документе окна Б заменяется один ответ GET /by-key/ на 503 turn_storage_unavailable. История проходит через исходный fetch, копия ответа читается для контроля. Второй GET статуса получает штатный 404. Сначала сохраняется after_reload, далее ручная проверка, пагинация при доступной кнопке и лишь затем ↻. Сверить $w/<label>-shots/dom.json и $w/logs/<label>.txt с [сводкой](evidence/edge.json). Нужны совпадение ID, текста, title, видимой области и счётчиков. В исходной ветке RED кнопка отсутствует. Изменение стенда, возвращающее прокрутку вниз перед контрольным ↻, в этой ветке не исполняется.
* В C1 задерживается выдача клиенту уже запрошенной предыдущей страницы. В C2 сначала Enter. Приём удержан 5 секунд. Проверить 100 прежних ID, 101 узел, одну собственную реплику, её статус и отклонение якоря не более 1 px.
* Recovery2 проверяет повторный Enter, F5 до приёма и во время потока, новый черновик и единственный финал. Перед закрытием двух окон дополнительно дожидается ответа истории и отрисовки обеих строк. [Протокол расхождений стенда](evidence/package_notes.json).

## Безопасный откат

Сначала сверить источники и подтвердить отсутствие последующих правок в двух изменённых файлах. Остановиться при любом расхождении. Проверить [обратное описание](rollback.json) и [патч](rollback.patch) через replay.py в отдельном каталоге. Для отката согласованно взять только web_alarm/ui.py и test_web_alarm_ultra_chat_ui.js из проверенного restored. Убедиться в совпадении с H82 по всем 459 SHA. Прежние данные чатов, конфигурация, история заданий, отчёты и механизмы проверки не требуют отката. На H82 снова воспроизводится ошибка 08.
