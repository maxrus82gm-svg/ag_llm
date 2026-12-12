# Воспроизведение OFFLINE

Windows, CPython 3.12.10 из .venv, Node 22.20.0. Зависимости и инструменты указаны в [provenance](evidence/provenance.json). Сверить [точные файлы](sources.json), [первичные попытки](evidence/input_runs.json), [итог](evidence/runs.json) и [квитанции групп](evidence/groups.json). В записях cmd хранятся argv дочернего процесса, в args — селекторы. Время в секундах. <repo>, <scratch>, <node> обозначают заменённые локальные пути. Первичные несокращённые RAW остаются в reports/_local. Строки журналов в evidence/runs очищены от машинных путей. Привязка к оригиналу дана по raw_sha256.

## Итоговая проверка

Запуск из корня проекта, без установки пакетов. Имена временных каталогов для каждого воспроизведения должны быть свободны. Команды ниже последовательно выполняют проверку в новых каталогах. В авторской сессии использовались имена x76, y76, z76. Во время авторских прогонов часть независимых групп шла параллельно на разных копиях. Для проверки таймингов запускать измерения по одному.

~~~powershell
$py = '.venv/Scripts/python.exe'
$task = 'ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001'
$pkg = "reports/$task"
$runner = 'reports/ASTRA-WUA-UNIFIED-API-CONSTRUCTOR-20261211-001/repro_helpers/run.py'
$guard = 'reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py'
$detail = '../../../CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001/diagnostics/detail.py'
$x = 'reports/_local/x76new'
$y = 'reports/_local/y76new'
$z = 'reports/_local/z76new'
function Invoke-IntegrationCheck {
    & $py -B -X utf8 @args
    if ($LASTEXITCODE -ne 0) { throw "Exit $LASTEXITCODE" }
}
Invoke-IntegrationCheck "$pkg/replay.py" $x
Invoke-IntegrationCheck $runner $x audit-input integrated direct $guard script "../../../$task/audit.py"
Invoke-IntegrationCheck $runner $x audit-final final direct $guard script "../../../$task/audit_final.py"
Invoke-IntegrationCheck $runner $x s1 final direct reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py
Invoke-IntegrationCheck $runner $x s2 final direct test_rt002_s2_budget_policy.py
Invoke-IntegrationCheck $runner $x safety final tests test_wua_666_gates
Invoke-IntegrationCheck "$pkg/verify.py" $y app api-extra
Invoke-IntegrationCheck "$pkg/verify.py" $z app web50 external ordinary http auth-launch
Invoke-IntegrationCheck "$pkg/verify.py" $z gates negative read-error
Invoke-IntegrationCheck "$pkg/verify.py" $z storage turn-http-agent colibri
Invoke-IntegrationCheck "$pkg/cmd_recheck.py" $x
Invoke-IntegrationCheck $runner $x cold-base base direct $guard script $detail turn 1024
Invoke-IntegrationCheck $runner $x cold-final final direct $guard script $detail turn 1024
~~~

Проверка из рабочего снимка по умолчанию читает diff/rollback и сверяет оба направления на копиях. Скрипт reconstruct.py сохраняет прежнее назначение для чистой базы №780. Повторно накладывать патчи на HOME нельзя. Команда audit-input выше проверяет реконструированную интеграцию. В сессии она выполнялась на эквивалентном r76/final до правки, label ast-review.

Для запуска физического TEST CMD в disposable fixture нужен интерпретатор рядом с CMD. Поэтому в группе storage отдельно перечислены нужные строки, а core-bridge выполняет cmd_recheck.py. Он воспроизводит исходные четыре модуля, использует launcher_env.py из H73, изолирует TEMP, запускает pip check и проверяет импорты httpx, win32api, win32con, win32security в двух интерпретаторах. Подключены уже установленные локальные пакеты, без загрузки. Штатный тест подавляет открытие браузера, требует синтетический профиль, проверяет невозможность REAL, replay, изоляцию двух чатов, остановку и удаление временного хранилища. Обычная пользовательская Studio не запускается.

Наборы с Windows junction требуют прав на создание junction в тестовом каталоге. При WinError 5 анализировать окружение по №22 §4.0. Реальные ключи в тесты не передаются. Серверы используют loopback. Указание адреса провайдера в логе Agent порождено httpx с OfflineHTTPFixture в test_web_alarm_agent_chat.py. Положительные и отрицательные вызовы транспорта проверяются синтетически, число запретных попыток фиксируется в OFFLINE_NETWORK_DENIALS.

## Исходная проверка и отрицательные результаты

1. Снимок №783 в f76. `verify.py reports/_local/f76 gates negative ui read-error`, `verify.py reports/_local/f76 app external ordinary http auth-launch api-extra`, `verify.py reports/_local/f76 storage`. Для точечного junction использовался run.py с labels junction и junction-win на gates, один селектор test_independent_external_api.IndependentExternalApiTests.test_reparse_storage_refused_before_secret_write. Смена прав только у тестового процесса. Отсутствие .venv в копии воспроизведено в core-bridge, после чего тот же набор выполнен через cmd_recheck.py на r76.
2. r76/base, 779 и 780 восстановлены из сверенной i76/base с двумя пакетами. Ответы раннего replay записаны в [replay.json](evidence/replay.json) и [replay_from_final.json](evidence/replay_from_final.json). Дельта WEB_ALARM_START.md сохранена отдельно от 14 путей задачи. В r76/final проверены S1, S2, Safety, audit.py и замер cold-1024. Сведения WEB_50 за №782 сохранены отдельно. Отрицательные логи прежнего исполнителя i76 с обрывами не засчитаны.
3. Для сравнения H33 использованы два селектора из run-h33-base и run-h33-final. Обозначение final в этой паре означает входящую интеграцию до исправления. Для повторения использовать деревья base и integrated из текущего replay. H33 вызывает настоящий OrdinaryCoreChatService на синтетическом HTTP-транспорте. Варианты policy и transport проверяют изменения после получения токена.
4. Для RED нового теста взять в новой копии integrated только test_web_alarm_ordinary_application.py из final. Для GREEN дополнительно взять web_alarm/turn_service.py из final. Такой порядок сохраняет старый S2 до проверки прежнего отпечатка. В n76/red запускался один класс OrdinaryTerminalBindingTests. В n76/green — он же и два селектора H33. Старая защита S2 обязана дать RED. Затем в final изменён ровно один отпечаток, повторены S2 и контроли. Точные исходники идентифицируются через [дельту](evidence/candidate.json) и отпечатки контрольных деревьев.
5. Для полного повтора двух неизменённых групп можно выполнить `verify.py reports/_local/u76new gates ui` и `verify.py reports/_local/u76new storage storage`. Их результаты на входе сохранены отдельно от повторных запусков итоговой конфигурации.

## Штатная сдача

Точный протокол в evidence/finish.json, проверка чтения в evidence/readback.json. Команда относится к уже выполненной сдаче и не входит в повтор технических проверок.

~~~powershell
python -B -X utf8 tools/task_slot_rotate.py check --card "Документация/000_Задачи Codex.md"
python -B -X utf8 tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id $task --chat-amendment "$pkg/amendment_01.md" --headless --apply
~~~
