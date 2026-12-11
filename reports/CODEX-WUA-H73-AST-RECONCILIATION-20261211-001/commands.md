# Воспроизведение H74 в PowerShell

Запуск из корня ag_llm с проверенным `.venv` Windows и пакетами H73/H74 в `reports`. Используйте новое имя локального каталога для каждого прогона. Команды подготовки сверяют манифесты, сборку исходников и хеш эталона. Runner H73 создаёт отдельные HOME, APPDATA и TEMP, очищает переменные доступа и использует штатный OFFLINE guard. Для S2 нужен запуск самого файла с его standalone-проверками. [Среда](evidence/preflight.json) · [Проверка трёх собранных копий](evidence/reconstruction.json)

```powershell
$py = '.venv/Scripts/python.exe'
$task = 'reports/CODEX-WUA-H73-AST-RECONCILIATION-20261211-001'
$old = 'reports/CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001'
$runner = "$old/diagnostics/run.py"
$scratch = "reports/_local/h74-$([guid]::NewGuid().ToString('N').Substring(0,8))"
& $py -B -X utf8 "$task/diagnostics/prepare.py" $scratch
if ($LASTEXITCODE) { throw 'Ошибка сборки исходников H73' }
& $py -B -X utf8 "$task/diagnostics/prior.py" $scratch
if ($LASTEXITCODE) { throw 'Ошибка сверки исходников H72' }
& $py -B -X utf8 "$task/diagnostics/compare.py" "$scratch/prior" "$scratch/r"
```

`g` содержит точные исходники H73. `v` отличается от `g` единственным значением `policy_gates.web_alarm.turn_service` в экспериментальной копии эталона. В `r` сохранён поставляемый эталон и добавлены пять регрессий H74. `prior` содержит три исходных production-файла до H73. Их байты восстанавливаются штатной обратной дельтой H73 и сверяются с исходным манифестом. Независимый экспорт WEB49 имеет LF вместо локального CRLF, нормализованное содержимое всех трёх совпало. [Сверка исходников до H73](evidence/restored-prior.json)

## Фактическая поставка и новые проверки

```powershell
$safety = 'test_wua_666_gates.GateReview.test_s2_real_unreviewed_policy_import_fails'
$external = 'test_independent_external_api.IndependentExternalApiTests.test_s2_policy_boundary'
$n08 = 'test_negative_controls.NegativeControls.test_N08'
$authority = 'test_web_alarm_ordinary_application.PublicationAuthorityTests'
$turn = 'test_web_alarm_ordinary_application.PublicationTurnRaceTests'
& $py -B -X utf8 $runner $scratch final-risk r tests $authority $turn
& $py -B -X utf8 $runner $scratch final-s2 r direct test_rt002_s2_budget_policy.py
& $py -B -X utf8 $runner $scratch final-dependent r tests $safety $external $n08
```

Ожидаемые exit соответственно 1, 1, 1. В первом запуске из пяти тестов падают два, во втором из 73 падает один, в третьем падают три из трёх. Каждый вызов пишет отдельные `logs/<label>.raw`, `.txt` и `.json`. [Вывод адресных тестов](evidence/runs/final-risk.txt) · [Исполненные команды](evidence/runs.json)

## Калибровка только в одноразовой копии

```powershell
& $py -B -X utf8 $runner $scratch pin-s2 v direct test_rt002_s2_budget_policy.py
& $py -B -X utf8 $runner $scratch pin-safety v tests test_wua_666_gates
& $py -B -X utf8 $runner $scratch pin-external v tests $external
& $py -B -X utf8 $runner $scratch pin-n08 v tests $n08
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
$probe = '../../../CODEX-WUA-H73-AST-RECONCILIATION-20261211-001/diagnostics/policy.py'
$priorTurn = '../prior/web_alarm/turn_service.py'
& $py -B -X utf8 $runner $scratch policy-shipped g direct $guard script $probe $priorTurn shipped
& $py -B -X utf8 $runner $scratch policy-control v direct $guard script $probe $priorTurn hypothesis
```

Все шесть команд возвращают 0. Первые четыре выполняют 73, 7, 1 и 1 тестов соответственно. Последние две фиксируют результаты наблюдения. В исходных запусках путь `$priorTurn` указывал на `../../h73-web49-001650/before/web_alarm/turn_service.py`. Команды выше используют переносимую копию того же нормализованного источника.

## Прослеживаемость

Точные параметры каждого выполненного вызова, состав и SHA тестируемого модуля, exit, очистка путей и контрольные суммы первичного вывода зафиксированы в `evidence/runs/`. Передаваемые `.txt` содержат первичный вывод с заменой локальных путей. SHA исходных необработанных логов сохранены в квитанциях. Две промежуточные версии тестового модуля восстанавливаются соответствующими дельтами из `evidence/development/` поверх поставляемого модуля H73. Они фиксируют первоначальный RED и его уточнение. Для приёмки достаточно команд выше. [Реестр запусков](evidence/runs.json) · [Проверка реконструкции](evidence/reconstruction.json)

После готовности пакета исполнитель использует `tools/task_slot_rotate.py finish` с идентификатором задачи, входным хешем карточки и флагами `--no-chat-amendment --headless --apply`, затем `tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"`. Итоговое значение HISTORY ID и независимое чтение записаны в квитанции сдачи. [Проверка истории](evidence/history-verification.json)
