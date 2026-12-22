# SOL-WUA-GET-DISCONNECT-20261222-001 — №37.304

Сол Макс / Codex 007 · Windows OFFLINE · 23.12.2026 (+05)  
**Итог: PARTIAL / FINISH BLOCKED.** Исправление WEB_59 №1220 на трёх GET — PASS, продуктовые изменения не требуются. Качество исходного теста — чувствительный, но неполный контроль; покрытие дополнено. Собственные тесты — на независимую приёмку WEB_61. Один естественный клиентский WinError 10053 в смежной проверке POST без Origin остался без полной корреляции первого эпизода; диагностический повтор 50/50 PASS. Историческая точная причина H81/H96 OPEN. HISTORY ID присваивает штатный finish, адрес task_record.json в этом пакете.

## Вход и изоляция

R = M:\GitHub\ag_llm; S = M:\GitHub\ag_llm\_ultra_agent_test\S61\src. Штатный check R: OK, TASK, ID совпадает, SHA-256 карточки 41012bddca3c3d703aca7f5688b996043f222c5f07850b7d8aa6745df22228d1. Исполнена только вложенная постановка строк 82–132; WAITING в S ожидаем. Revision из manifest: GPT №1224 6648ac559fcbd302a958fa11c2b3e1dd8a9fd386; root точный, 12/12 critical совпали до тестов по байтам и SHA-256. Входной server.py 8d77daf019fe48167f9fc85fb8cefad4f1b5250dab15c1f4fd9c82627483fcde — тот же после сдачи. Исходный тест cd5bb2183d298ce1d12b222e71c8a48c510a7b28108b8604d079b68fe1c5d43d; дополненный f0afe0f65e2c0bf049a30ef6d4932e7bee17fd76bf78386de4f634c865f0f982. Другие critical 11/11 неизменны. BLOCK-READ (вход и сдача): 6648ac559fcbd302a958fa11c2b3e1dd8a9fd386 / 4b66848ec5c9bee1045fc6ff31524d2abc0b173a / NONE. SHA-256 Блокировка.md 297454dfe36a871bd32001c48f063d9d755cad633ad85b553503524fb5f407fa. Сверены сигналы №000, правила карточки, DOC-WORK-EFFICIENCY-01, профиль/матрица №36.2 и адресные нормы №18, №36.1/36.4/36.5, №37.304, №06.1 и FOLLOWUP-WUA-WEB59-CI-REVIEW-001, H51. 

Python 3.12.10 / httpx 0.28.1 из R/.venv; системный Python 3.13 не содержит httpx, тесты там не запускались. Штатный offline_runner: временные HOME, TEMP и APPDATA в S61/CODEX_REVIEW_SANDBOX рядом с src, переменные credentials/proxy удалены из процесса, исходящие сокеты запрещены audit hook кроме loopback. ModelDiagnostics и реальный HTTP-сервер с динамическим портом 127.0.0.1, web_alarm_offline_chat = None; импорт server.py проверен по абсолютному пути S; синтетические настройки на временной ФС. Контроль RED — отдельная S61/control_without_1220, отдельный CODEX_REVIEW_SANDBOX_RED. В RED из server.py удалена ровно одна строка трёх маршрутов (SHA fb448dfb0d122118d1596d93fcf9a0c7578752ccceff377b63721a9e0bd379eb), исходник S не менялся. Реальные провайдеры не использовались.

## Результаты пунктов 1–5

| Пункт | Результат | Факты |
|---|---|---|
| 1 | PASS | 12 контролируемых случаев: три GET × заголовки/тело × OSError.winerror 10053/10054. Ещё 4 случая query refresh. Везде один статус, один отказ в заданной фазе и штатный возврат _send_json, следующий корректный GET 200 с проверкой JSON. При сбое заголовков клиент не получил статуса, при сбое тела получил только заголовки. |
| 2 | PASS | Windows loopback: 6/6 реальных TCP RST (три GET × две фазы), WinError 10054 из фактической записи, 3/3 реальных FIN (уход до заголовков, заголовки записаны, реальный 10053 при теле). Один начатый 200, завершение и закрытие, следующий GET 200. H51 delivery.py отдельно 3/3 реальных 10053 после ухода клиента. |
| 3 | PASS | Первичный RED: исходный ChatDelivery на трёх путях дал 6 ошибок; независимый контроль дал 12 повторных 500. После усиления оракула, фиксирующего штатный возврат, RED: 16 FAIL + 22 ERROR subtests, 4 unittest, exit 1. В основных 12 случаях [200,500], query 4 раза [400] и исключение наружу. Capability на RED остаётся PASS. GREEN: 16/16 контролируемых, 6/6 RST, 3/3 FIN; ChatDelivery 3/3. |
| 4 | PASS с оговоркой | 112 прямых отрицательных/позитивных комбинаций маршрутов, методов, фаз и типов OSError; новые постоянные 60 комбинаций. Посторонний OSError, /status и POST не поглощаются; обычный чат/messages и обе capabilities 200. Ранний POST без Origin: H51 denied 72/72 client 403, 0 вызовов; дополнительный адресный повтор 50/50 server/client 403, 0 вызовов, _read_body не вызван, SHA настроек прежний. В промежуточной регрессии естественный клиентский 10053 — отдельный OPEN (пункт 5). |
| 5 | PARTIAL | Реальные 10053 на FIN и при намеренно задержанной доставке генерации сопоставлены по монотонным меткам и ID. Отдельный естественный клиентский 10053 в первом регрессионном POST (исходный ERROR) не имеет полного двустороннего лога. Повтор с корреляцией 50/50 не воспроизвёл отказ. Старые H81/H96 точно не атрибутированы. |

### Уточнение query и качество тестов

Реальный GET /ultra/model-cards?refresh=1 штатно отвечает 400 invalid_model_card_request (model_routes.py отклоняет параметры). Исходный ChatDelivery создавал искусственный status=200 для этого адреса, проверяя handler напрямую; чистый /ultra/model-cards отсутствовал в списке. На RED для query второй статус закономерно не возникает, поскольку ответ 400 формируется в except ApiError; исключение при записи выходит из обработчика. Поэтому независимый оракул дополнен проверкой **нормального возврата**, независимо от статусов. Защита #1220 корректно охватывает и 400. Следующий *корректный* GET /ultra/model-cards даёт 200. Никаких изменений маршрутов не требуется.

Изменён только S/test_web_alarm_chat_recovery.py, класс ChatDelivery: добавлен test_windows_disconnect_codes_are_limited_to_get_routes (60 subtests: 5 путей × 2 метода × 2 фазы × 3 значения winerror, свежие моки, проверка идентичности стороннего исключения, отсутствия body при ошибке headers и единственного статуса). Старые тесты сохранены без изменений. RED на отдельной копии новый тест дал 16 ошибок именно на защищённых GET, GREEN PASS; это покрывает явную ветку plain OSError.winerror, включая 10053/10054, и POST. Реальные сокеты и контроль _run_inner — в локальных скриптах, не выданы за unit test.

### Сопоставление генерации и естественного ERROR

H51 delayed исходный сценарий PASS: два явных успешных действия, 2 synthetic provider posts, после задержки превышен штатный timeout 12 с, replay по прежнему ключу GET 200 SUCCEEDED, отсутствует повторный POST. Дополнительная трасса с ID (run-03/correlated_delayed.log): client_begin 4000 ms; commit 6890 ms; client_timeout_closed 16000 ms; поздний статус 200 и успешная запись заголовков 16203 ms; запись тела в 16203 ms дала реальный 10053, обработчик завершился close_connection=true; GET по тому же ключу и тому же turn_id в 16250 ms вернул SUCCEEDED, posts=2. ID и SHA ключа сохранены локально. Сценарий намеренно задерживает отправку после commit; доказан механизм, не причина реальной прошлой задержки.

Первый естественный ERROR run-02/green_regression.log, independent_delivery.Independent.test_negative_and_normal, клиент HTTPConnection.getresponse -> socket.recv_into, WinError 10053. Не получен статус клиентом, полная трасса его конкретной серверной стороны отсутствует; поэтому статус эпизода OPEN. Связанный диагностический повтор run-04 записал 2 headers-only + 24 обычных + 24 body-after-decision, всего 50, из которых 50 server 403 и 50 client 403, не было _read_body, внешних запросов и изменения настроек. Нельзя считать первый ERROR исправленным; изменение ранней защиты запрещено scope и не предлагается.

## Запуски и оракулы

Локальные журналы от R: reports/_local/SOL-WUA-GET-DISCONNECT-20261222-001/. Все тесты запускались из S или отдельного RED из Python R/.venv/Scripts/python.exe с -B. Runner tools/ci/offline/offline_runner.py. PYTHONPATH адресует локальный независимый скрипт своего run-id. Exit коды и counts:

| Run | Команда после offline_runner.py | Журнал | Результат |
|---|---|---|---|
| 01 | unittest test_web_alarm_chat_recovery.ChatDelivery | original_chatdelivery.log | 2/2 exit 0 |
| 01 | unittest independent_delivery.Independent | independent_green.log | 3/3 exit 0, 22 доставки, 112 unit комбинаций |
| 01 RED | unittest test_web_alarm_chat_recovery.ChatDelivery independent_delivery.Independent.test_controlled | red.log | exit 1, 12 FAIL + 6 ERROR, ожидаемый отрицательный контроль |
| 01 | script reports/CHATGPT-WUA-PRE-AGENTS-20261222-001/checks/delivery.py | h51_delivery.log | 3/3 exit 0 |
| 01 | script reports/CHATGPT-WUA-PRE-AGENTS-20261222-001/checks/sockets.py delayed | h51_delayed.log | PASS exit 0 |
| 01 | script reports/CHATGPT-WUA-PRE-AGENTS-20261222-001/checks/sockets.py denied | h51_denied.log | 72/72 exit 0 |
| 02 RED | unittest test_web_alarm_chat_recovery.ChatDelivery independent_delivery.Independent.test_controlled | red.log | exit 1, 16 FAIL + 22 ERROR (subtests), усиленный оракул |
| 02 | unittest test_web_alarm_chat_recovery.ChatDelivery independent_delivery.Independent test_web_alarm_model_routes test_web_alarm_api_model_diagnostics.ModelDiagnostics test_web_alarm_ultra_chat_turn_http test_web_alarm_server | green_regression.log | 42/43 PASS, 1 ERROR, exit 1, 0 SKIP, 143.785 s |
| 03 | unittest independent_delivery.Independent.test_real_fin | fin.log | 1/1 exit 0, 3/3 WinError 10053 при теле |
| 03 | script correlated_sockets.py delayed | correlated_delayed.log | PASS exit 0, адресный повтор для ID и фаз |
| 04 | unittest independent_delivery.Independent.test_negative_and_normal | negative_diagnostic.log | PASS 1/1 exit 0, 50/50 ответов 403, 112/112 прямых комбинаций |

Во всех unittest runner сообщил OFFLINE_NETWORK_DENIALS=0. В script mode исходный runner не выводит счётчик, но устанавливает тот же audit hook; проверки H51 используют mock provider. Полный сводный исход 42 PASS + 1 ERROR с успешным адресным повтором, без подмены первоначального результата. Невыполнено (NOT RUN): LIVE, Git/GitHub/CI, браузерные проверки и полный WUA общий CI, отдельные S1/S2 — вне данного узкого задания, продукт S побайтно неизменен; никаких разрешений merge. STANDARD HTTP проверен с изолированной фикстурой, CMD и launcher/storage не менялись; ручной запуск launchers не применим. Не разрешены работы WEB_60, №37.403/404. 

Эффективность: пакетные unittest запуски и H51 script probes, 11 процессов runner; повтор RED нужен после добавления проверки возврата и нового постоянного теста, повтор FIN/генерации нужен для фазы и ID; повтор negative нужен после первого ERROR. Время основной регрессии 143.785 s; действительное время отдельных запусков в журналах. Токены: нет данных. Лишнее действие — первичное чтение manifest целиком в инструменте; далее только critical/адресные извлечения. Автоматизированы матрица, сверка хешей, трассы, exit/counts, агрегирование. Улучшение: всегда фиксировать двусторонний ID даже в первичном отрицательном HTTP POST, т.к. ранний отказ может гоняться с отправкой тела. 

## Итог и передача

- Продуктовый код: НЕ МЕНЯЛСЯ. Исправление WEB_59 подтверждено на GPT №1224 в scope трёх GET, с фактическим срабатыванием обеих фаз и без повторного 500.
- Собственное изменение: только постоянный тест S/test_web_alarm_chat_recovery.py. Откат — убрать добавленную test_windows_disconnect_codes_are_limited_to_get_routes (исходный SHA выше), без затрагивания защиты.
- OPEN: первый естественный клиентский 10053 (POST без Origin), точная причина старых H81/H96; не расширять защиту и не задерживать 403. Независимая приёмка тестовых изменений/результата WEB_61. Ни одной новой искусственной блокировки.
- DOC IMPACT: WEB_61 ведёт №06.1 п.07, №05 FOLLOWUP-WUA-WEB59-CI-REVIEW-001 и №37.304. Передать факты пунктов 1–5 и не закрывать историческую причину. Общие документы и чужие карточки не изменялись.
- NEXT: WEB_61 проверяет сданный пакет и тестовый diff, при естественном повторе захватить корреляцию до первого запроса; не повторять POST генерации. Изменения в main отсутствуют; Git, GitHub и LIVE не использовались. 

## Механическая сдача — BLOCKED

Штатный check_report_scope.py --task: exit 0. Штатный task_slot_rotate.py finish --apply --chat-amendment с expected-card-sha256 выполнен из R. check OK, dry-run OK, copied_exact=true, outside_slots_unchanged=true, chat_amendments=1. Протокол отказа finish.json: exit 3, ARCHIVE_CREATE_FAILED, handoff_task.md: PermissionError; независимый probe os.link на одноразовых файлах в разрешённой локальной папке вернул WinError 5 (access denied). Причину отказа ОС/среды не обходим изменением скрипта. После отказа check OK, карточка сохраняет исходный SHA и TASK, предыдущий BLOCK 1.1 H-CODEX-000097. H-CODEX-000098 был предложен dry-run, **не зарегистрирован**. task_record.json и handoff_task.md отсутствуют; назначение сохранено.
Постановка и дословный AMENDMENT сохранены в исходной карточке и reports/_local/SOL-WUA-GET-DISCONNECT-20261222-001/run-01/chat_amendment.md. Для возобновления нужен тот же штатный finish в среде, поддерживающей os.link, с теми же аргументами и неизменной карточкой. Никаких ручных переносов, изменений скрипта и прав. После успешной сдачи обновить manifest с созданными файлами и повторить check_report_scope.
