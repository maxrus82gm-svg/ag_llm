# Воспроизведение OFFLINE

Windows, PowerShell, запуск из корня проекта. [Среда](evidence/environment.json), [проверка зависимостей](evidence/initial/pip.txt), [исходная база](baseline.json), [кандидат](source_manifest.json). Достаточны проверенные 455 путей №770 либо соответствующие пути кандидата и этот пакет. Использовать установленные зависимости, локальный loopback и пустые рабочие каталоги. Для CMD, Git, REAL или рабочего Workspace эти команды не предназначены.

```powershell
$id = 'CODEX-WUA-RAW-PUBLICATION-ORDER-20261210-001'
$p = "reports/$id"
$d = "$p/diagnostics"
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$red = 'reports/_local/r72-original'
$green = 'reports/_local/r72-candidate'
& $py -B -X utf8 "$d/prepare.py"
& $py -B -X utf8 "$d/prepare.py" $red --original
& $py -B -X utf8 "$d/prepare.py" $green
function RunCase($tree,$group,$label) {
    $j = Get-Content -Raw -Encoding utf8 "$p/evidence/$group/$label.json" | ConvertFrom-Json
    $items = @($j.args)
    & $py -B -X utf8 "$d/run.py" $tree $label $j.layout $j.kind @items
    Write-Output "$label exit $LASTEXITCODE"
}
'red-original','red-guard','red-all','red-rollback' | ForEach-Object { RunCase $red initial $_ }
'green-original','green-guard','green-all','green-rollback','red-final','green-final' | ForEach-Object { RunCase $green final $_ }
& $py -B -X utf8 "$d/mutations.py" $green
'raw','web-storage','turn','s4-s5','s5-normal','bridge','context','ordinary','standard','s1','s2','safety','d7d8','external-serial','external-controls','h70-controls','launcher','js','js-standard','smoke','extra' | ForEach-Object { RunCase $green final $_ }
RunCase $green prefetch-ssd context-baseline
RunCase $green prefetch-ssd s5-original
& $py -B -X utf8 "$d/run.py" $green before r bench
& $py -B -X utf8 "$d/run.py" $green after g bench
RunCase $green final nested
RunCase $green final restart
```

Имена каталогов и меток должны быть свежими. Скрипт подготовки проверяет все LF-отпечатки, прямое и обратное применение патча и байты шести файлов с исходными окончаниями строк. [Проверена сборка из №770](evidence/roundtrip.json). Без аргумента он только проверяет. Обычная копия g содержит 455 путей, s воспроизводит STANDARD из 265 путей без reports, b0 содержит исходные 455, r сочетает старое ядро и новые тесты, m предназначена для временных контролей. В режиме --original также g и s получают старый код и тесты. Абсолютный путь к подготовленному интерпретатору можно передать из отдельной локальной среды.

## Runner и интерпретация

- [Индекс запусков](evidence/runs.json) содержит длительность, результат процесса и SHA256 исходного stdout со stderr. Рядом с каждым текстовым журналом лежит JSON с аргументами, командой дочернего процесса и хешами шести файлов при завершении. Машинные пути заменены обозначениями. Группы с одинаковыми selectors не суммировать. Для независимого прогона использовать отдельный каталог. Архивные run_initial.py и run_benchmark_host.py дополнительно пропускали ещё не начатые задания на выведенных из работы копиях. В run.py удалена только эта локальная диспетчеризация.
- В каждом опыте отдельные TEMP, HOME, USERPROFILE, APPDATA и LOCALAPPDATA, очищенное окружение, отключены запись pyc и установка пакетов. В g применён существующий offline_runner с блокировкой внешних соединений и DNS, в s также аудит H71. S1, S2 и JS используют собственные точки входа. GET, mock wire, процессы, настоящий файловый lock, аварийное завершение и HTTP loopback проверяются локально. Отрицательные физические пробы S4/S5 идут только под наследуемым sitecustomize. [Шесть ожидаемых отказов](evidence/final/s4-s5.guard) сохранены.
- Строгий старый guard отказывает даже при обращении к имени отсутствующей переменной авторизации. Совместный S4/S5 дал [29 PASS и ERROR capability](evidence/prefetch-ssd/s4-s5.txt), дополнительный отказ виден в соседнем .guard. Тот же [ERROR на исходной базе](evidence/prefetch-ssd/s5-original.txt). В итоговой матрице этот один обычный HTTP-сценарий отдельно запущен штатным offline_runner с пустым окружением и запретом внешних соединений. Все 30 исходных имён учтены ровно по одному. Физические отрицательные пробы остаются под ранним guard. Защита приложения и тестовые утверждения не менялись.
- Исходные четыре RED и red-final должны вернуть 1. В red-final есть подслучаи с отсутствующим полем номера у старого ядра. Контроли mutations.py требуют падения конкретного теста на мутанте, возвращают исходные байты в finally и записывают идентичность. Ожидаемые ошибки старых тестов вынесены в дельту реестра. Повторять прогоны до случайного PASS нельзя.
- Бенчмарки сравнивают одинаковые сценарии на разных локальных носителях. Первичные журналы с префиксом prefetch для замера **до** используют исходное ядро в r. Их хеш ядра совпадает с №770. Подробности в [измерениях](performance.md).

## Сохранённые промежуточные результаты

Все версии ниже отделены от итоговой матрицы. [Промежуточные патчи](evidence/versions/) построены независимо от исходной базы, каждый применяется к №770.

1. initial содержит исходные четыре RED, эксперимент red-new с менявшейся во время запуска диагностической копией и NameError. Этот эксперимент исключён из доказательства. red-clean повторён на замороженном ядре и ранних тестах. Первый focus был промежуточным, его PASS не переносится. Полная пара с окончательными тестами находится в final.
2. На первом ускорении импорт с теми же размером и mtime дал [повтор 3](evidence/initial/stamp-before.txt). После проверки ChangeTime получен [4](evidence/change-time/stamp-green.txt). Для повторения отдельной пробы передать абсолютный путь к diagnostics/stamp.py как аргумент режима direct на соответствующей копии.
3. change-time зафиксировал [тайм-аут другого писателя](evidence/change-time/raw.txt) и [срыв измерителя](evidence/change-time/after-bench.txt). [Тест холодного чтения](evidence/prefetch-hdd/cold-red.txt) сначала увидел чтение только внутри lock. [После подготовки](evidence/prefetch-hdd/cold-green.txt) он проверяет повторную сверку при изменении файла и карточки. Во вложенной сессии остаточный риск BUSY измерен отдельно.
4. prefetch-hdd и prefetch-ssd относятся к версии до последней проверки типа роли. Повреждённая роль-массив вызвала [TypeError при сверке](evidence/final/damage-red.txt). Исправление проверено [адресно](evidence/final/damage-green.txt) и в повторной матрице на точном финальном ядре. Для воспроизведения этого RED совместить ядро prefetch с итоговыми тестами. Для cold-red использовать ядро change-time и тесты prefetch.
5. Неполные STANDARD в initial, change-time и prefetch-hdd остановлены автором при замене проверяемой версии. Их exit и частичный вывод сохранены, статус ABORTED. Незавершённые запланированные запуски на устаревших копиях пропущены. Действительный полный STANDARD находится в final. Архивные хеши на выходе не доказывают неизменность прерванных экспериментов.
6. Первый External API на финальном коде выполнялся одновременно с другими локальными группами. После WinError 10053 тот же selector проверен в STANDARD и профиль один раз изолирован от параллельной нагрузки. Причинная связь с нагрузкой не доказана. Оба исхода сохранены. Повторить исходный профиль можно через RunCase с меткой external.
