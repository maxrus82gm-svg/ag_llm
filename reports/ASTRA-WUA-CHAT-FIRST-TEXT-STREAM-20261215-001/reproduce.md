# Воспроизведение WEB_54 и откат

Рабочий каталог для повторения — корень отдельной копии со всеми материалами reports и установленными зависимостями. Оригинальный запуск на Windows 11, Python 3.12.10, Node 22.20, Edge 159.0.4402.55. [Зафиксированная среда](evidence/environment.json), [использованные помощники](evidence/dependencies.json). Сеть провайдеров, настоящие учётные данные, действующая установка, её порты и рабочая история не нужны. Скрипты запускаются без оптимизации Python. Использовать уникальное имя под reports/_local. Тестовые копии и временные профили могут занимать значительное место.

## Проверка отчёта, возврат к базе и RED

~~~powershell
$id = 'ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001'
$p = "reports/$id"
$py = '.venv/Scripts/python.exe'
$w = 'reports/_local/review85'
$r = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
if (Test-Path -LiteralPath $w) { throw 'Choose an unused review directory' }
& $py -B -X utf8 "$p/audit.py"
if ($LASTEXITCODE) { throw 'audit' }
& $py -B -X utf8 "$p/metrics.py"
if ($LASTEXITCODE) { throw 'samples' }
& $py -B -X utf8 "$p/replay.py" $w
if ($LASTEXITCODE) { throw 'replay' }
& $py -B -X utf8 "$p/red.py" $w
if ($LASTEXITCODE) { throw 'unexpected RED' }
~~~

audit.py проверяет переданные доказательства в постоянном каталоге. metrics.py заново собирает данные из исходных логов и DOM и проверяет распределения. Штатный запуск обоих выполняет только чтение. replay.py создаёт отдельные деревья final и restored с исходными переводами строк из манифеста. Восстанавливаются все 459 файлов H84. Дополнительно прямой патч проверяется в applied. Опция --baseline предназначена только для сборки авторского пакета. red.py переносит в отдельную копию H84 два итоговых набора тестов. Исходная реализация должна дать семь отказов Node из восьми и десять сообщений FAIL с учётом подслучаев в восьми методах Python. Контроль RED завершается с 0 при подтверждении ожидаемого воспроизведения.

## Штатные проверки

~~~powershell
foreach ($group in 'gates','ordinary','providers','directory','turn','core') {
    & $py -B -X utf8 "$p/verify.py" $w $group
    if ($LASTEXITCODE) { Write-Warning "Inspect $group" }
}
& $py -B -X utf8 $r $w protocol final direct $guard script "../../../$id/protocol_checks.py"
& $py -B -X utf8 $r $w cadence final direct $guard script "../../../$id/cadence.py"
& $py -B -X utf8 $r $w astBefore restored direct $guard script "../../../$id/ast_review.py"
& $py -B -X utf8 $r $w finalControls final direct $guard script "../../../$id/ast_review.py" controls
$python = (Resolve-Path -LiteralPath $py).Path
Push-Location -LiteralPath "$w/final"
try { & $python -B -X utf8 -m py_compile web_alarm/ui.py } finally { Pop-Location }
~~~

Состав групп и команды — [verify.py](verify.py), [runs.json](evidence/runs.json). Проверить результаты каждой группы, включая пропуски и повторы. Проверки junction требуют права создавать NTFS junction в одноразовой папке. Три случая с требованием устанавливать защиту до импортов вынесены в early-guard. Если нужное условие окружения отсутствует, сохранить первый отказ, подтвердить его причину и повторить адресно с тем же guard. Нельзя считать пропуски пройденными только по коду возврата всей группы.

### Доказательство реакции на старые эталоны

Только в отдельной копии сделать следующее. Проверяемый программный код остаётся итоговым. В копии drift заменить эталоны их точными версиями H84. Ожидаются отличия в пяти объектах и шести модулях. Полные исходные отказы S1/S2, в том числе первичная форма проверки модели, оставлены в evidence/runs.

~~~powershell
Copy-Item -LiteralPath "$w/final" -Destination "$w/drift" -Recurse
foreach ($file in 'rt002_multimodel_reconciliation.json','test_rt002_s1_routes.py') {
    Copy-Item -LiteralPath "$w/restored/$file" -Destination "$w/drift/$file"
}
& $py -B -X utf8 $r $w astFinalDrift drift direct $guard script "../../../$id/ast_review.py" drift
& $py -B -X utf8 $r $w oldS1 drift direct reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py
& $py -B -X utf8 $r $w oldS2 drift direct test_rt002_s2_budget_policy.py
~~~

## Фактический Edge и независимые измерения

После окончания дисковых тестов выполнить последовательно. Имена edgeRed берут H84 и его sources.json. Остальные получают манифест кандидата. Каждый запуск использует свой каталог профиля и собственный loopback. Нужен установленный Edge в стандартном каталоге Program Files (x86). Все события, обмен, время отключения и результат направляются во временные папки `$w/logs`, `$w/<label>-shots`. В поставке журналы лежат в evidence/runs из-за правил исключения logs/.

~~~powershell
Copy-Item -LiteralPath "$w/restored" -Destination "$w/base" -Recurse
Copy-Item -LiteralPath "$w/final" -Destination "$w/dev" -Recurse
foreach ($label in 'edgeRedBenchPro1','edgeRedBenchCloud1','edgeRedBenchUltra1','edgeGreenBenchPro3','edgeGreenBenchCloud3','edgeGreenBenchUltra3','edgeRedSwitch1','edgeGreenSwitch1','edgeGreenRecovery1','edgeGreenNetwork1','edgeGreenLookup1','edgeGreenC1','edgeGreenRetryC2') {
    & $py -B -X utf8 "$p/run_edge.py" $w $label
    if ($label -eq 'edgeRedSwitch1') {
        if ($LASTEXITCODE -ne 1 -or -not (Select-String -LiteralPath "$w/logs/$label.txt" -SimpleMatch 'AssertionError: H85 missing saved HTTP 429' -Quiet)) { throw 'Unexpected switch result' }
    } elseif ($LASTEXITCODE) { throw $label }
}
~~~

- Сравнить первую строку каждой серии в dom.json и события barrier, released, publish, body_end в SERVER. Контроль версии H84 считается воспроизведённым при gateVisible=false у Pro и Ultra, у Cloud.ru должен быть true. Базовые драйверы измерений возвращают 0 за корректно проведённый опыт, в том числе для исходной версии. Статус исправления определяет сравнение. Для кандидата нужны три true, реальные видимые промежуточные кадры, уникальные ID и точный wire.
- Сверить фактический HTTP 429 имитатора, повторный вход, выбор Ultra и второй успешный ответ. Подтвердить 2 намеренных POST, 2 попытки и 3 RAW. При проверке 06–09 использовать исходные барьеры и сохранять все журналы, в том числе при тайм-аутах. Проверять в DOM слова, порядок и ID обеих страниц, черновик, редактируемость, положение чтения, состояние Turn и фактическую выдачу после F5.
- Для пересчёта собственных данных проверяющего использовать копию metrics.py и соответствующую структуру evidence с собственными логами, DOM, receipt и новыми пустыми путями таблиц. Ключ --build только создаёт новые файлы. Сохранённые данные автора не перезаписывать.

## Безопасный откат

Сначала сверить [11 файлов](changes.json) с текущими SHA и сохранить их копии. При изменениях других исполнителей остановить замену и сопоставить дельту. В отдельной копии выполнить replay.py и подтвердить [SHA H84](evidence/replay-verify.json) по каждому файлу. Для согласованного полного отката возвращать из restored только эти 11 файлов вместе с прежними тестами и их соответствующими контрольными отпечатками. Сверить [rollback.json](rollback.json), выполнить S1/S2/D8 и тесты исходной версии. Откат восстанавливает прежние ограничения показа прямого ответа и общий текст ошибки. До отката исключить активные отправки. Не пытаться переигрывать READY, ATTEMPTING или UNKNOWN другой версией. Не откатывать историю TASK, отчёты, данные, учёт, настройки профилей и пользовательские RAW.
