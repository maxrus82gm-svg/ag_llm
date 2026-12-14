# Независимое воспроизведение WEB_53

Из корня отдельной копии проверяемой версии с полным каталогом reports. Нужны Windows с NTFS, существующая .venv Python 3.12 и зависимости [стенда](evidence/environment.json), Node 22, установленный Microsoft Edge. Проверки junction требуют соответствующих локальных прав. Внешняя сеть и учётные данные не нужны. Не использовать рабочие папки диалогов, профиль браузера владельца или рабочие серверы. [Зависимости и контрольные суммы](evidence/dependencies.json). Начать с нового каталога внутри reports/_local. Пример для PowerShell.

~~~powershell
$id = 'ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001'
$p = "reports/$id"
$py = '.venv/Scripts/python.exe'
$w = 'reports/_local/review84'
$r = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
if (Test-Path -LiteralPath $w) { throw 'Choose an unused review directory' }
& $py -B -X utf8 "$p/audit.py"
if ($LASTEXITCODE) { throw 'audit' }
& $py -B -X utf8 "$p/replay.py" $w
if ($LASTEXITCODE) { throw 'replay' }
& $py -B -X utf8 "$p/red.py" $w
if ($LASTEXITCODE) { throw 'baseline mismatch' }
~~~

audit.py проверяет переданные результаты и ссылки, манифест, контрольные суммы 459 исходников по LF, серии тестов Node, соответствие DOM и серверных событий. Ожидаемые отрицательные исходы тоже проверяются. Это проверка сохранённых доказательств, свежие испытания выполняются следующими командами. Скрипт предназначен для постоянного каталога отчёта. Если в постоянном каталоге нет материалов после публикации, сначала сравнить список с манифестом и копией передачи и сообщить недостачу.

replay.py строит final, восстанавливает H83 в restored через rollback.patch, проверяет 459 байтовых SHA, затем накладывает diff.patch в отдельную копию. Опция --baseline нужна только при первичной сборке. red.py меняет в новой копии H83 исключительно тестовый файл на итоговый. Внутренний Node для H84 должен завершиться с 1, 14 FAIL, 9 PASS, включая 0/0/50 для A1–A3. Сам red.py завершается с 0 при точном соответствии. [Повтор RED](evidence/runs/redReplay.txt).

## Проверяемая версия

~~~powershell
& $py -B -X utf8 $r $w target final js '--test-name-pattern=H8[234]' test_web_alarm_ultra_chat_ui.js
if ($LASTEXITCODE) { throw 'target' }
foreach ($group in 'gates','ordinary','turn','core') {
    & $py -B -X utf8 "$p/verify.py" $w $group
    if ($LASTEXITCODE) { throw $group }
}
$python = (Resolve-Path -LiteralPath $py).Path
Push-Location -LiteralPath "$w/final"
try {
    & $python -B -X utf8 -m py_compile web_alarm/ui.py
    if ($LASTEXITCODE) { throw 'compile' }
} finally { Pop-Location }
~~~

Ожидаются 56/56 адресно и 307/307 в группе gates. Полная команда `node --test test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js`. Группа turn отдельно запускает три случая с ранней защитой. Команды, коды возврата и длительность приведены в [runs.json](evidence/runs.json). На каждый запуск создаётся своя директория. Сверить отрицательные контроли, состав источников и число уникальных тестов по [дельте](registry_delta.md).

## Настоящий Edge

~~~powershell
Copy-Item -LiteralPath "$w/restored" -Destination "$w/base" -Recurse
Copy-Item -LiteralPath "$w/final" -Destination "$w/dev" -Recurse
foreach ($label in 'edgeRedNetwork1','edgeGreenNetwork1','edgeGreenLookup1','edgeGreenRetryC1','edgeGreenRetryC2','edgeGreenRecovery1') {
    & $py -B -X utf8 "$p/run_edge.py" $w $label
    if ($label -eq 'edgeRedNetwork1') {
        if ($LASTEXITCODE -ne 1) { throw 'Expected RED' }
        if (-not (Select-String -LiteralPath "$w/logs/$label.txt" -SimpleMatch 'AssertionError: WEB_53 ConnectionClosed' -Quiet)) { throw 'Invalid RED' }
    } elseif ($LASTEXITCODE) { throw $label }
}
~~~

Имена edgeRed берут манифест H83 и каталог base. Остальные получают собственный манифест и dev. В каждом запуске проверяются все исходники до и после. Приложение обращается к временному loopback. Вместо внешнего провайдера подключён httpx.MockTransport. Edge headless открыт через CDP с отдельным профилем. В первых запусках применялся [исходный browser.py](evidence/iterations/browser.initial.py.txt). Итоговая версия дополняет запись ошибок сокета с момента создания стенда, без изменения порогов.

1. Для №09 открыть A и Б, 224 RAW, страницы по 50. POST в A удерживается на 10 секунд. В Б после начальной загрузки поставить Fetch.enable на `*/turns/by-key/*`, стадия Request, и выполнить Page.reload. Для первого GET проверяются origin, loopback и новый loader. Один Fetch.failRequest с ConnectionClosed, остальные запросы пропускаются. Сопоставить новый timeOrigin, HTTP 200 и исходные ID, отказ fetch без HTTP, следующий 404. 
2. Сравнить в `$w/$label-shots/dom.json` и PNG after_reload, after_status, after_older до ↻ и after_refresh. H83 даёт 0/0/недоступно/50, кандидат 50/50/100/50. Проверить черновик, ключ, заголовок, курсор, видимость и сдвиг якоря. Проверить два терминальных окна, исходный и новый черновики, запись SERVER, IDENTITY OK и COUNTS. В [визуальном указателе](visual.md) приведены отдельные кадры.
3. Для №08 используется собственный сценарий с HTTP 503. В C1 и C2 Enter и предыдущая страница идут в противоположном порядке. В каждом случае 101 строка до подтверждения, статус и одна копия. Recovery отдельно проверяет двойной Enter, два окна и F5 при потоке на коротком диалоге. Коды возврата не заменяют проверки DOM и RAW.
4. Для №07 сохранить полные журналы включая исключения, метки F5, Close, LOOPBACK, WRITE_FAILURE и SERVER. Сопоставлять абсолютное время с тем же прогоном. Повторять после завершения тяжёлых групп. Отказ стенда при инициализации или отсутствии итоговой сверки записей нельзя засчитывать как PASS.

## Безопасный откат

Сначала сверить текущие файлы с [changes.json](changes.json) и [sources.json](sources.json). При отличиях прекратить замену и разобрать параллельную правку. Сохранить исходные байты обоих файлов. В отдельной копии запустить replay.py и убедиться в результате PASS с SHA H83 из [протокола](evidence/replay-verify.json). Для полного отката этой дельты после решения владельца вернуть из restored только web_alarm/ui.py и test_web_alarm_ultra_chat_ui.js, подтвердить байтовые SHA [rollback.json](rollback.json) и прежние регрессии. Такой откат вернёт отказ №09. Не переносить каталоги данных, настройки, общие документы, карточку, записи истории или счётчики. Миграций нет.
