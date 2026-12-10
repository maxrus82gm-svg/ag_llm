# Повтор OFFLINE

Запуск из корня проверенного дерева на Windows. Нужны Python 3.12.10 с уже установленными зависимостями и Node 22.20.0. [Проверка среды и документов](evidence/preflight.json) включает pip check, httpx 0.28.1 и pywin32 312. Входом служат 455 файлов H72 либо соответствующие пути кандидата плюс этот пакет. Использовать короткий путь на выбранном локальном диске, пустые имена опытов и отдельное хранилище. Пользовательские каталоги чатов, конфиги доступа, удалённые репозитории и установка пакетов не требуются.

```powershell
$id = 'CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001'
$p = "reports/$id"
$d = "$p/diagnostics"
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$b = 'reports/_local/repeat73old'
$f = 'reports/_local/repeat73new'
& $py -B -X utf8 "$d/prepare.py" $b --original
if ($LASTEXITCODE) { throw 'baseline mismatch' }
& $py -B -X utf8 "$d/prepare.py" $f
if ($LASTEXITCODE) { throw 'candidate mismatch' }
function Trial($dir,$group,$label) {
    & $py -B -X utf8 "$d/replay.py" $dir $group $label
}
Trial $b before-ssd stall-1024
Trial $f after-ssd stall-1024
Trial $f after-ssd red-full
Trial $f after-ssd target
& $py -B -X utf8 "$d/controls.py" $f
```

`prepare.py` проверяет SHA-256 LF и вычисленный из байтов идентификатор объекта, восстанавливает обе стороны единого патча и сверяет исходные байты девяти файлов. Вызов без каталога выполняет только проверку. `g` содержит 455 путей. `s` содержит ровно 265 путей STANDARD без reports. В `r` на исходном production установлены финальные тесты. `x` используется только для мутаций, `m` добавляет два контроля H70 из одного модуля, `a` изолирует физический TEST. Вариант `--original` меняет g и s. Группа rebuilt-hdd получена вызовом Trial на заново восстановленной раскладке с аргументами after-ssd target. [Проверка совпадений](evidence/identity.json).

Каждая строка [индекса запусков](evidence/runs.json) указывает группу и метку. Одноимённый JSON содержит аргументы без сокращений, exit, время, SHA первичного stdout+stderr и контрольные байты исходников. TXT сохраняет полный вывод с нормализованными переводами строк и обезличенными локальными путями. Файл guard хранит события ранней защиты. Исходные байты остаются локально. Метки уникальны в пределах каталога опыта. Для другой серии или носителя использовать свежую пару каталогов. `development` относится к промежуточным версиям и сохраняется для аудита. Исходный дефект воспроизводится на итоговом наборе через `red-full`, включая исходную проверку блокировки.

```powershell
foreach ($k in 'base-s2','base-safety','base-boundary','policy','context-limit') {
    Trial $b before-ssd $k
}
foreach ($k in 'raw','web-storage','turn','s4-s5','s5-normal','bridge','context','ordinary','standard',
    'agent','colibri','s1','s2','safety','policy','context-limit','d7d8','external-serial','external-controls',
    'h70-controls','launcher','js','js-standard','smoke','green-original','green-all','green-rollback',
    'green-guard','green-final') {
    Trial $f after-ssd $k
}
& $py -B -X utf8 "$d/launcher_env.py" "$f/a"
Trial $f after-ssd activation
foreach ($n in 32,256,1024,2100,3072) {
    foreach ($i in 1,2) {
        Trial $b before-ssd "ssd-$n-$i"
        Trial $f after-ssd "ssd-$n-$i"
    }
}
foreach ($k in 'stall-2100','ordinary-32','ordinary-252','ordinary-256','ordinary-1024','title-1024','detail-1024','detail-2100') {
    Trial $b before-ssd $k
    Trial $f after-ssd $k
}
```

Для HDD заменить ssd на hdd в основной матрице и выбрать этот том для дерева и scratch. Дополнительная последовательная серия `paired-N-I` чередует версии в каждой паре, начиная с исходной в нечётной паре. SSD имеет 6, 3 и 2 пары при 32, 256 и 2100. HDD имеет 3 и 1 пару при 32 и 2100. Основной BEFORE был снят до правок production, затем отдельно AFTER. Статистику и классификацию опубликованных логов воспроизводят `aggregate.py` и `matrix.py` рядом с копией пакета. Для новых опытов нужен собственный индекс тех же полей. Не дописывать данные в сданный пакет.

`run.py` создаёт отдельные HOME, TEMP, APPDATA и профиль, передаёт ограниченное окружение, отключает pyc и пользовательские пакеты. Используются штатный offline_runner, ранний sitecustomize для физических отрицательных проб S4/S5, дополнительный аудит loopback H71 для обеих раскладок, собственные точки входа S1, S2 и Node. Нельзя запускать физические пробы без их guard. В S5 тест с проверкой capability идёт через обычный защищённый runner отдельной строкой `s5-normal`. В `activation` тест сам задаёт синтетический профиль и перехватывает открытие браузера.

Сверять причину и достигнутую фазу по [матрице](evidence/matrix.json). Ожидается ненулевой exit исходного stall, red-full и отдельных мутаций. `controls.py` проверяет точный признак, затем восстанавливает копию. Ошибки настоящих gates остаются ошибками. Нулевой exit наблюдателя `policy` означает только успешное получение графа. `context-limit` и временные измерения фиксируют также штатные отказы. Воспроизведение сдачи через повторный finish для тестирования не требуется.
