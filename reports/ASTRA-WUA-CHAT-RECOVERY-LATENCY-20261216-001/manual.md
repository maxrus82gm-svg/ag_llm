# Передача и ручная проверка

## Сильвер · Chrome

Убедиться, что проверяется заявленная версия и выбран правильный корень истории. Рабочую установку исполнитель не перезапускал. Основной пользовательский запуск — Start_WebAlarm_Standard.cmd. Имена обоих CMD и ярлыки оставлены прежними. Для действий с моделью нужна отдельно согласованная среда. Перечисленные ниже испытания передачи проводятся с имитатором и временными профилями.

1. В длинном личном диалоге открыть последние сообщения. Перенести ползунок к середине, проверить поиск и копирование кода. Сменить ширину, вернуться из другого чата. Читаемый фрагмент должен сохраниться. Нажать «К последнему».
2. На имитаторе один раз нажать Enter. Увидеть собственный вопрос, затем текст модели и статус записи. Читать выше, пока продолжается ответ. Открыть соседний чат и вернуться.
3. В соседнем окне обновить страницу при незавершённой отправке. Ожидаются доступная история с правильным названием, одна реплика и одна итоговая пара. Ввести новый черновик после подтверждения вопроса и сверить его после F5.
4. На имитаторе остановить поток после первого подтверждения. Сравнить текст и копию черновика после обновления. Проверить текущий статус, возможность открыть другой диалог и отсутствие автоматической генерации.
5. Открыть «Настройки этого чата» → «Лимиты». Сменить модель, проверить пересчёт и UTF-8. Для сохранённого отказа 429 после F5 пояснение остаётся у исходного вопроса.
6. Восстановление до и после RAW проверять на синтетической копии. В двух окнах ожидаются одинаковые постоянные ID вопроса и ответа и один учёт. Не завершать рабочий сервер и не заполнять диск.

## Повтор WEB_54

Использовать отдельную локальную копию исходников, новых временных каталогов и журналов с тем же TASK ID. Для внешних дисков требуется собственное разрешение на временные пути. Скрипты не предназначены для запуска на рабочих данных. Оригинальные протоколы и снимки не перезаписывать.

Среда автора — Windows, CPython 3.12.10 с зависимостями проекта и Node 22.20, установленный Chrome и Edge. Запускать из корня. Ниже пример для **новой** изолированной копии. Все проверки должны запускаться без оптимизации Python.

~~~powershell
$id = 'ASTRA-WUA-CHAT-RECOVERY-LATENCY-20261216-001'
$r = "reports/$id"
$work = "reports/_local/$id"
$py = '.venv/Scripts/python.exe'
$run = "$r/evidence/tests/run.py"
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
& $py -B "$r/evidence/ast/replay.py" "$work/base"
Copy-Item 'reports/ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001/sources.json' "$work/base.json"
& $py -B "$r/evidence/tests/layout.py" checked
& $py -B $run $work reviewS1 checked direct reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py
& $py -B $run $work reviewS2 checked direct test_rt002_s2_budget_policy.py
& $py -B $run $work reviewControls checked direct $guard script (Resolve-Path "$r/evidence/ast/audit.py").Path
& $py -B $run $work reviewCrash checked direct $guard script (Resolve-Path "$r/evidence/recovery/std86c.py").Path
& $py -B $run $work reviewRecovery checked tests test_web_alarm_chat_recovery test_web_alarm_chat_performance test_web_alarm_graceful_exit
& $py -B $run $work reviewNode checked js test_web_alarm_ultra_chat_ui.js test_web_alarm_evm_ui.js test_web_alarm_operator_ui.js
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgecheckedBenchNetworkChromeT01
& $py -B -X utf8 "$r/evidence/browser/launch.py" $work edgecheckedBenchNetworkEdgeT01
& $py -B -X utf8 "$r/evidence/browser/launch_stop.py" $work edgecheckedBenchStopChromeJ1
& $py -B $run $work pairHistoryP checked direct $guard script (Resolve-Path "$r/evidence/performance/history.py").Path 3 base checked
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgebaseBenchProChromeSoloP
& $py -B -X utf8 "$r/evidence/performance/launch.py" $work edgecheckedBenchProChromeSoloP
& $py -B -X utf8 "$r/evidence/performance/launch_open.py" $work edgecheckedBenchOpenChromeW1
~~~

Каждый запуск получает уникальную метку. Префикс edge исторический и определяет только формат имени. Chrome выбирается словом Chrome. Для 09 задаются T01–T10 на каждый браузер, одна инъекция на опыт. Критерий — все десять подряд с сохранением неудач. Суффиксы C1ChromeCheck, C2ChromeCheck, LookupChromeCheck, RecoveryChromeCheck, SwitchChromeCheck выбирают соответствующий опыт. Для повторения первой серии N понадобится копия драйвера initial_network.cjs вместо корневого файла в отдельной копии со своим новым манифестом. Действующую версию регрессионного теста не подменять.

Время измеряется с вариантами base и checked, маршрутами Pro, Ultra, Cloud, двумя браузерами и режимами Solo или Peer. Внутри каждой группы запускать обе версии поочерёдно, меняя порядок в следующей группе. Скрипт проверки статистики использует каталоги runs/M, runs/S и runs/C рядом с ним. В них лежат файлы <метка>.txt и <метка>.json из logs, а также <метка>.dom.json из <метка>-shots/dom.json. Для отдельных опытов Stop и Network источники находятся в соседнем evidence/browser/runs. Пересчёт сохранённого набора — команда Python -B для evidence/performance/summarize.py на копии пакета. Функции сравнивают количество исходов, точные хеши переданных запросов, расписание и длину текстов. Все значения p95 рассчитываются по ближайшему рангу. Полные команды и метаданные профилей — в одноимённых JSON возле журналов.

Для TEST CMD внутри тестовой копии нужна локальная .venv. При проверке использованы копии pyvenv.cfg и Scripts/python.exe с указанием на проектные библиотеки через Lib/site-packages/project.pth в одноразовой .venv. Для CloudRuOracleControls использован тест из reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers. Обычные запуски групп на M использовали run.py из того же каталога. Включённый evidence/tests/run.py адаптирован для временных путей задачи. Проверки отрицательных сценариев early запускались до загрузки модулей. Для ссылок и дочерних процессов нужны возможности Windows на тестовом каталоге.

## Откат

[Проверка дельты](evidence/ast/replay.py) сравнивает хеши текущих исходников, разворачивает изменения в памяти к H86, проверяет 464 суммы LF и снова применяет дельту к 465 файлам. Аргумент задаёт новый каталог под reports/_local. При расхождении остановиться. Выборочно заменять только отпечатки AST нельзя.

Перед эксплуатационным возвратом сохранить более поздние изменения, завершить активные попытки, проверить резервную копию и дождаться владельца. Старый код ограничивает аварийный буфер шестнадцатью записями. До возврата скопировать неподтверждённое и проверить доступность RAW. Откат кода не отменяет оплату, не требует изменения формата постоянной истории и не откатывает карточку исполнителя, счётчик или архив. Не удалять журналы вручную.

