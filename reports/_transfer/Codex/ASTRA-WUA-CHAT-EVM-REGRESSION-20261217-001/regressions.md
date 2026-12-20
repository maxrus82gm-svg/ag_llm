# Постоянные регрессии WEB_56

На базе H90 заменены только девять тестовых файлов. Отпечатки этой сборки и файлов приведены в [сверке](evidence/same-tests.json). У окончательной версии те же байты тестов. Ранние RED из хода разработки также сохранены в [журнале](checks.md).

На исходной реализации запуск [corpusWeb](evidence/runs/M/corpusWeb.txt) охватил 12 методов, в том числе один прежний контроль диагностики. В unittest 18 отказов и 4 ошибки с учётом подслучаев. При повторе [finalweb56](evidence/runs/M/finalweb56.txt) прошли все 12. Отдельно сопоставлены 19 пар из [priorPairs](evidence/runs/M/priorPairs.txt) и [группы контекста](evidence/runs/S/finalSSDcontext.txt). Контроль Run Store — [5 чтений вместо 1](evidence/runs/M/corpusIndex.txt) и [1 чтение](evidence/runs/M/finalio.txt).

В [corpusHandlers](evidence/runs/M/corpusHandlers.txt) под фильтром WEB56 найдено 19 проверок JS, из них 11 красных, 8 зелёных. Семь существовали ранее. Новый тест отказа fsync и ряд прежних положительных контролей прошли на обоих срезах. В [общем пакете Node](evidence/runs/M/finalNode.txt) прошли все 352, включая 12 новых. Отдельно выполнен [базовый пакет из 340 тестов](evidence/runs/M/baseUI.txt).

## Новые методы Python и pytest

| Файл и строка | Метод | H90 с новыми проверками | Итог |
|---|---|---|---|
| `test_web_alarm_chat_context_limits.py#137` | `StandardWindow.test_web56_unknown_window` | RED · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_chat_context_limits.py#140` | `StandardWindow.test_web56_smaller_confirmed_window` | PASS · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_chat_context_limits.py#143` | `StandardWindow.test_web56_matching_window` | PASS · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_chat_context_limits.py#146` | `StandardWindow.test_web56_nineteen_pairs_and_restart` | PASS · priorPairs | PASS · finalSSDcontext |
| `test_web_alarm_model_cards.py#245` | `ApiStatus.test_web56_chat_success_is_verified_for_thirty_days` | RED · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_model_cards.py#269` | `ApiStatus.test_web56_late_success_does_not_replace_a_newer_success_or_another_profile` | RED · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_ordinary_application.py#212` | `CloudRuApplicationTests.test_web56_selection_disk_failure_and_enrollment_are_distinct` | RED · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_ordinary_application.py#237` | `CloudRuApplicationTests.test_web56_same_provider_uses_one_durable_commit` | PASS · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_colibri_standard_wiring.py#124` | `StandardWiringTests.test_web56_two_local_successes_refresh_only_the_bound_target` | RED · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_colibri_standard_wiring.py#171` | `StandardWiringTests.test_web56_local_cuda_and_cpu_have_separate_evidence` | RED · corpusWeb | PASS · finalweb56 |
| `test_web_alarm_api_model_diagnostics.py#500` | `NativeDiagnostics.test_web56_consent_is_bound_to_authority_not_answer_age` | PASS · corpusWeb | PASS · finalweb56 |
| `test_run_store_v2.py#815` | `test_web56_one_verified_locator_per_stream_scan` | RED · corpusIndex | PASS · finalio |
| `test_web_alarm_chat_recovery.py#622` | `StandardRestart.test_web56_recovered_ordinary_success_uses_original_terminal_time` | RED · corpusWeb | PASS · finalweb56 |

## Новые проверки обработчиков JS

| Файл и строка | Исполненное имя | H90 | Итог |
|---|---|---|---|
| `test_web_alarm_ultra_chat_ui.js#3619` | WEB56 no stale model during a delayed save: Enter | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3619` | WEB56 no stale model during a delayed save: double Enter | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3619` | WEB56 no stale model during a delayed save: button | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3638` | WEB56 saved selection with accounting unavailable survives reload and another window | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3652` | WEB56 changed consent can be confirmed from chat without sending the draft | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3679` | WEB56 general settings tabs keep folder picker in header | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3693` | WEB56 a late list must not remove the refreshed dialog or its visible messages | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3711` | WEB56 stale workspace snapshots cannot replace the active chat after a new successful refresh | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3723` | WEB56 replacing a delayed model GET must not replace the newer selection or the draft | RED | PASS |
| `test_web_alarm_ultra_chat_ui.js#3739` | WEB56 failed fsync leaves Pro and the next draft in place | PASS | PASS |
| `test_web_alarm_ultra_chat_ui.js#3759` | WEB56 a thumb jump into an unloaded page wins over an older non-follow resize anchor | RED | PASS |
| `test_web_alarm_evm_ui.js#2195` | WEB56 normal chat and diagnostics retain verified status through day 29 | RED | PASS |

В этих двух таблицах 25 новых исполняемых проверок, включая раздельные события Enter, двойной Enter и кнопку. Из них 19 воспроизвели дефект или отсутствие нового поля/контракта, остальные стали положительными контролями. Охват тестовых методов не равен числу внутренних утверждений.

## Интерпретация отказов

- **№13.** На контроле A происходит 400 limit_window. Б и В работают на обеих версиях. N−1, N и N+1 используют управляемый счётчик. Для случая WEB_56 проверяется значение 150 135, в том числе 128 зарезервированных токенов. Сверяются полное тело, проекция, уникальность и затраты. Дополнительно — [точный JSON](evidence/runs/M/finalexactjson.txt) и [рост с 2 000 до 2 024 сообщений](evidence/runs/S/finalSSDextended.txt).
- **№15.** При старом ID до проверки прав получался 403 вместо 409. В браузерном обработчике исходный ответ с persisted=true, enrolled=false оставлял Pro. Все три способа запуска во время записи вызывали старый маршрут. Зафиксированы как отдельные RED. Настоящий отказ синхронизации, одна запись и отсутствие автоматической генерации являются положительными контролями. [Аварийный выход до и после записи](evidence/runs/M/finalmodelCrash.txt) дал Pro и Max соответственно.
- **№32.** За два успешных локальных Turn получено 0 вызовов вместо 2. В H90 отсутствовали verified и аргумент completed_at. Эти ошибки интерфейса тестируемой функции выделены отдельно от нарушений поведения. Восстановление не публиковало дату, а интерфейс зависел от diagnostic. Положительные тесты старого согласия оставляют 403 при изменении прав, новый обработчик позволяет подтвердить их явно. Перенос срока через F5, повтор, ошибку и запоздалый результат проверен отдельно.
- **№27, 30, 31.** Два детерминированных отказа на просроченных списках, один на запоздалой модели и один на переходе ползунка закреплены в тестах JS. В [первом тесте ползунка](evidence/runs/M/thumbRed.txt) движение к 1240 возвращало к 1993. В test_web_alarm_chat_recovery_browser.cjs добавлена функция monitorChatFrames с контролем строки и содержимого. Наблюдатель проверяет кадры после первого совместного показа обеих частей и исключает скрытый документ. Исчезновение всей области без активного ID или с нулевой высотой отдельно этим датчиком не определяется. Порядок ответов проверяется тестами состояния независимо от кадров. [Серия браузеров](network.md).
- **Настройки.** У нового меню был отдельный дефект доступности вкладок. [Chrome](evidence/runs/M/virtualPanelRedChrome.txt) и [Edge](evidence/runs/M/virtualreviewLimitsEdge.txt) зафиксировали перекрытие. После исправления [Chrome](evidence/runs/M/virtualfinalLimitsChrome.txt) и [Edge](evidence/runs/M/virtualfinalLimitsEdge.txt) прошли адресную проверку попадания указателя.

## AST и повторяемость

Сохранены [основания для каждого ключа](evidence/ast/changes.json) и [вычисленные различия](evidence/ast/latestDiff.txt). В JSON изменены три pins, четыре policy_gates и один references. В S1 синхронизирован только OrdinaryCoreAdapter. Предыдущие значения отклоняют изменённый код в [S1](evidence/ast/latestS1.txt) и [S2](evidence/ast/latestS2.txt). Сопоставьте [исходный S1](evidence/ast/baseS1.txt) и [исходный S2](evidence/ast/baseS2.txt) с [новым S1](evidence/ast/finalS1.txt), [новым S2](evidence/ast/finalS2.txt) и [22 отрицательными мутациями](evidence/ast/finalControls.txt). Код S2 и OFFLINE_ADMISSION_GATES сохранён. Логика защитных тестов не менялась.

Подготовка временной копии и команды приведены в [инструкции](manual.md). Полный перечень исходных имён и строк доступен в [JSON](evidence/detected-tests.json).
