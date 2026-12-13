# Рабочая карточка исполнителя — Codex 007

**DOC-OWNER-TASK-ASSIGN-01:** только владелец назначает новую TASK штатным assign после просмотра полного текста в чате. Координатор не пишет в БЛОК 1; подготовка задачи, согласование этапа и публикация документов не являются назначением. Исполнитель выполняет только назначенную владельцем TASK. Штатный finish без изменений.

**USER GO 04.11.2026 / история по ID; уточнено распоряжением владельца 29.11.2026:** порядок общего №000 и №18 имеет приоритет над старыми рабочими формулировками. После завершения доступного объёма и готовности итогового пакета исполнитель или пользователь запускает штатный `finish` при любом исходе — PASS, PARTIAL, FAIL, BLOCKED или NOT RUN: сохранение источников и HISTORY ID → проверка → перенос БЛОК 1 в 1.1. Независимая приёмка координатором выполняется после сдачи и не является условием `finish`. Номер и адрес записи видны в 1.1/протоколе; повтор не создаёт новый номер. Веб-координатор проверяет запись по этому ID и ведёт короткие индексы №001/05. Полные постановки в №001 больше не вставлять; последние десять строк не заменяют очередь всех OPEN. Для старой 1.1 без H-номера использовать точный TASK ID и протокол, не переписывать постановку.

**Назначение:** персональная TASK и factual результаты Codex 007. Текущее состояние определяется только фактическими БЛОКАМИ1/1.1 ниже и штатной проверкой скрипта; пролог не дублирует статус. БЛОКИ2–4 содержат историю и независимые verdict. Правила скриптовой сдачи уточнены USER GO 2026-11-04; новых implementation GO этот пролог не даёт.

## Рабочий порядок

**OWNER GO 12.12.2026 — обязательное чтение при входе:** текущий продукт разрабатывается в одной рабочей версии STANDARD; отдельная пользовательская Studio TEST не обязательна. Читать соответствующее решение в №08 и DOC-WUA-LAUNCH-01; полный применимый цикл №36.1/36.5, CI, независимая приёмка, изоляция технических тестов и откат сохраняются. Не вводить искусственные блокировки. INDEPENDENT_PLAN получает только разрешённый норматив, не чужие планы.

1. Действовать по конкретной утверждённой TASK/прямому поручению пользователя в разрешённом scope. Новое назначение — только владельцем штатным assign по общему №000 → DOC-OWNER-TASK-ASSIGN-01. Прямое поручение в чате разрешает только указанную работу, не изменение слота. Старый NEXT не является запуском новой задачи. Уточнения привязывать к TASK/версии как AMENDMENT, не подменять исходную постановку.
2. Читать собственные Правила, относящиеся БЛОКИ 1/4; применимые разделы №08/34/профиля и тестовых контрактов по read matrix. Нормы №18 получать адресно со всеми requires при пробеле/конфликте. Общий №000 и весь №18/05 не загружать механически; архивы №001 не читать/искать рекурсивно. INDEPENDENT_PLAN сохраняет BLIND-START.
3. Git/GitHub запрещены без отдельного явного разрешения на операции и scope, включая чтение через CLI/UI/API/скрипты. Работать с локальными исходниками. Не менять чужие scope, live-storage, права, секреты, runtime/CI вне назначения. Публикация обычно за пользователем. Подробно: №18 → DOC-GIT-01/DOC-PARALLEL-01.
4. Исследовать причины и существующие механизмы; самостоятельно проверить релевантные edge cases и соседние инварианты. Исправлять подтверждённое внутри scope; находки вне scope сохранять с evidence и предложением. Не повторять одинаковые неудачные действия без новой диагностики. Проверки по риску и профилю №36.1/36.2/36.3; для чистой документации — смысл/сохранность/адреса/граф.
5. По каждой TASK при любом исходе — PASS, PARTIAL, FAIL, BLOCKED или NOT RUN — сохранить внутри разрешённой публикуемой части проекта полный report, manifest и безопасные evidence. Указать версии, изменения, команды/exit/counts, исходные FAIL, NOT RUN, риски, причины блокировки, OPEN, NEXT и DOC IMPACT. Не оставлять результат только в TEMP/переписке. Когда весь доступный в действующем scope объём завершён и итоговый пакет готов, исполнитель обязан выполнить штатный `finish` независимо от результата. Пока работа фактически продолжается либо пакет ещё DRAFT, преждевременно не ротировать.
6. Завершение и механическая сдача исполнителем отделены от независимой приёмки координатором. `finish` сохраняет исходную постановку, AMENDMENT, отчёт, evidence, OPEN/причины блокировки и историю, переносит TASK в БЛОК 1.1 и освобождает БЛОК 1. Ожидание independent review, внешнего разрешения или следующего этапа после готовности пакета не является причиной удерживать БЛОК 1 занятым. Координатор проверяет уже сданный результат и при недостатках или необходимости продолжения готовит текст новой корректирующей/продолжающей TASK с новым TASK ID и ссылкой на предыдущую, показывает в чате; владелец назначает её штатным assign. PARTIAL/BLOCKED/FAIL/NOT RUN не означают техническую приёмку, снятие ограничений или разрешение следующего этапа. Исполнитель не ротирует БЛОКИ 2–4 и не пишет №001/общую документацию вне прямого поручения; БЛОК 4 READ-ONLY для автора результата, self-PASS не является VERIFIED. Противоречащий текст внутри исторической постановки сохраняется как история и не заменяет этот постоянный рабочий порядок.
7. Для каждой технической TASK определить затронутые launchers и применимые проверки по DOC-WUA-LAUNCH-01. Имена обоих CMD сохранять. STANDARD — основной рабочий режим; при изменении launcher/storage проверить target/root, при использовании/затрагивании TEST — profile/root, fail-closed, cleanup и изоляцию. Не требовать отдельного пользовательского запуска TEST для обычной разработки. Не ослаблять backup/rollback или безопасность данных; RESTORE_BLOCKED при недоказанном необходимом восстановлении.
8. Финал в чате — один самодостаточный копируемый text-блок: TASK, статус, изменения, проверки/NOT RUN, риски, DOC IMPACT, NEXT и отчётный путь. Полный фактический пакет остаётся в проекте. Прямая отправка другому чату/агенту требует разрешения на эту передачу; старый транспортный smoke не даёт постоянного права.

Локальный исполнитель не создаёт Remote-continuity сессии Alarm/ALARM_TASK_SESSION и пооперационные INTENT/DONE-журналы по привычке. Специальный аудит/защита — только если отдельно предусмотрены задачей; штатные runtime backup/rollback и существующая история при этом сохраняются.

**Обязательная сдача слота / распоряжение владельца 29.11.2026 / №18 → DOC-BLOCK1-SLOT-01:** после завершения доступного объёма и готовности финального пакета запустить `finish` при любом результате, не ожидая независимой приёмки. Не запускать его только пока работа фактически продолжается или пакет не готов:

```powershell
python -B tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id TASK-ID --no-chat-amendment --apply
```

При отдельных поправках вместо --no-chat-amendment передать --chat-amendment FILE для каждой. Скрипт сам делает check/dry-run/apply/readback, находит точный предыдущий снимок по ссылке в 1.1, переиспользует его или сначала сохраняет отсутствующую копию. Прежние snapshots не перезаписываются. Утраченные поправки, разные тексты одного ID, конфликт/ошибка записи — NO ROTATE. Никаких ручных переносов/очистки. JSON и handoff_task.md сохранить в пакете, затем актуализировать manifest. ALREADY_ROTATED — успешный повтор без записи; ожидание никогда не переносится в 1.1. Локальное сохранение не доказывает публикацию/независимую приёмку.

**Временный обмен доказательствами через GitHub / распоряжение владельца 29.11.2026:** при каждой сдаче Codex формирует отдельный санитизированный пакет `reports/_transfer/Codex/<TASK-ID>/`, не перезаписывая пакет, который ещё не проверен. В пакет входят описание работы, фактические тестовые логи, команды и результаты, временные диагностические скрипты/тесты, ошибки и проблемы, manifest с SHA-256, сведения о проверенной версии исходников, рекомендации, OPEN и NEXT. Токены, пароли, персональные данные, приватные идентификаторы и иные секреты запрещены; при необходимости публикуется санитизированная копия с хешем локального источника. Локальные оригиналы `reports/_local/` остаются local-only и не публикуются. Владелец публикует `_transfer`, координатор получает его по GitHub First, проверяет полноту и достоверность, выполняет независимые проверки и сохраняет постоянные отчёт/evidence/verdict. После завершения проверки координатор обязан удалить только обработанную папку этой TASK из актуального дерева в том же едином итоговом коммите; чужие, непроверенные и нужные открытому расследованию пакеты не удалять. Удаление из дерева не удаляет данные из истории Git. `_transfer` не является архивом: постоянные report/history/TASK ID/HISTORY ID и регрессионные тесты остаются в штатных каталогах. Desktop Commander применяется только для проверок, невозможных через GitHub. Это правило не даёт Codex самостоятельного права на Git/GitHub-публикацию.

Окно: tools/task_slot_debug.json, enabled true/false; --monitor на один запуск, --headless без окна. Ярлык «Карточка Codex — статус» открывает наблюдение, обновление30 минут/по кнопке. Пользователь может завершить TASK через finish либо назначить новую через «Новая задача…» справа вверху, только когда БЛОК1 WAITING; форма запускает проверенный assign и не запускает агента автоматически. Только пользователь назначает следующую TASK между постоянными маркерами БЛОКА1. БЛОК1.1 заполняет только скрипт; БЛОКИ2–4/001 не затрагивать.

**Канон сопровождения:** №18 → DOC-CONTEXT-OPS-01, DOC-TASK-CLOSEOUT-OWNER-01, DOC-LOCAL-REPORT-HANDOFF-01, DOC-HISTORY-ACCESS-01, DOC-VERIFIER-BLOCK4-01@2 и DOC-TEST-LIFECYCLE-01. Формы — №07. Новый координационный порядок не меняет технические статусы, B2/WA4-R/EVM/live/paid/MCP freeze и права предыдущих TASK.

# Задачи Codex

Действующие общие правила — раздел «Рабочий порядок» выше и №18 → DOC-CONTEXT-OPS-01.

## Правила

Действующие общие правила — раздел «Рабочий порядок» выше и №18 → DOC-CONTEXT-OPS-01.

[[000_Задачи для агента]]

[[001_История выполненных задач Codex]]

**РАСПОРЯЖЕНИЕ ВЛАДЕЛЬЦА 29.11.2026 / единый обязательный автоматизм:** после завершения доступного объёма и готовности пакета запускать `tools/task_slot_rotate.py finish` (check→dry-run→apply→readback) при PASS, PARTIAL, FAIL, BLOCKED или NOT RUN. Independent review, внешний GO и следующий этап ожидаются уже после сдачи и не удерживают БЛОК 1; преждевременная ротация запрещена только при реально продолжающейся работе или неготовом пакете. Ручной перенос и очистка БЛОКОВ1/1.1 запрещены. Скрипт сначала сохраняет/проверяет снимки и историю; повтор не переносит ожидание и не дублирует TASK. Watch/ярлык только наблюдает, а отдельные кнопки запускают `finish`/`assign`. Новая TASK допускается только в WAITING, без замены занятого слота; продолжение/коррекция получает новый TASK ID и ссылку на предыдущую.

# БЛОК 1 — ТЕКУЩАЯ ЗАДАЧА

###### ▼ НАЧАЛО ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:BEGIN
**ОЖИДАНИЕ НОВОЙ ЗАДАЧИ.**
###### ▲ КОНЕЦ ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:END

---

# БЛОК 1.1 — ПОСЛЕДНЯЯ СДАННАЯ ЗАДАЧА

###### ▼ НАЧАЛО КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:BEGIN
**SUBMITTED / REVIEW PENDING** · TASK ID `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001` · перенесено 2026-12-13 · SHA-256 копии `0d74f97eedd92148f0573f943e610dff113c88ea5cdb0c0683aa39591408d323` · CHAT-ONLY AMENDMENT: нет · снимок `reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/handoff_task.md` · отчёт `reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/report.md` · HISTORY ID `H-CODEX-000080` · запись `reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/task_record.json`

**TASK ID:** `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001`
Порядок записи результатов диагностики EVM · 13.12.2026 · v1.0
Предложение WEB_51 по H-CODEX-000079 · назначает Сильвер
Astra / Codex 007 · M:/GitHub/ag_llm · Документация/000_Задачи Codex.md
FOLLOWUP-WUA-H79-DIAGNOSTIC-ORDER-001 · REVISE
Код №793 9e4cab7029fd0832018bff4b2548b09a503caf3c
TASK_PREP_READ: GPT №794, HEAD ниже. №08/000/07/18, №05/34/37/40/45, №36–36.5. GitHub и HOME — БЛОК 1 WAITING, 1.1 H-CODEX-000079.
PLAN_READ: HOME 13.12.2026 19:41:14 +05, e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954. WUA-COLIBRI-BRIDGE-001/MVP1 обе стороны IN_PROGRESS.
BLOCK-READ: HEAD dc7855aeff0ce6ba21c9f49be32be75ef1668245 / blob SHA Блокировка.md e1e605030e52d30ea808e48356fa2f074d6a2d6f / LEGACY-LIVE-01 и LEGACY-CAPACITY-01 REMOVE PENDING, LEGACY-H62-DIALOG-01 REVIEW / REMOVE PENDING, LEGACY-WAPI-01 REVIEW OPEN.

Перед стартом перечитать №000 «Сигналы владельцу» и Блокировка.md, №34.1 через tools/shared_integration_plan.py read. №08/18 — вход и сдача, №05/34/40 — открытые задачи. PRIMARY №37 этап 4 E1, SECONDARY этапы 6–7. №45 §5 — интерфейс, №36–36.5 — проверки, №22 §4.0 — сбои среды.

Прочитать reports/ASTRA-WUA-H78-CHECK-RESULT-20261213-001/review_web51.md и evidence/web51/{control79.py,ordering79.py,projection79.py,reopen79.cjs}.txt в этом отчёте.

Для одной модели, профиля и версии настроек задержать A после завершения TurnService.submit до record_chat_*. Завершить B с другим request_id, прочитать B и отпустить A. Сейчас A вытесняет B. Учитывать порядок завершения проверок. Время записи карточки ненадёжно.

После отказа B (401) или тайм-аута UNKNOWN успех A виден только как предыдущий. После успеха B последний успех тоже B. Сверить результат, время и индикатор в api_checks.json, GET, двух окнах, после F5 и перезапуска. Сохранить историю, разделение профилей и версий. Повтор обоих ID оставляет ровно две отправки MockTransport и две попытки BudgetLedger на пару.

Переиспользовать web_alarm/ordinary_provider.py и web_alarm/model_cards.py (_record, record_chat_*, _mark_chat_turn). Изменения только там, в test_web_alarm_api_model_diagnostics.py, при необходимости test_web_alarm_evm_ui.js и пакете сдачи. Сохранить обычный чат и выбор моделей. Не менять TurnService, контрольные AST, CI, Client/Manager. Без запрета параллельных проверок.

Только OFFLINE, loopback, временные данные. Без REAL, рабочих ключей, рабочей Студии и Git/GitHub. Постоянный тест с управляемой задержкой. До правки RED, после GREEN 5×3, контроль без задержки 3/3. Проверить H77/H78, READ_ONLY 409 без транспорта, профили, конструктор, диагностику, EVM JS, Ordinary, H46 и launcher, S1 STATIC/S2/D7/D8. Windows с pywin32. Указать FAIL/SKIP.

Сдать reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/report.md, manifest и безопасные логи RED/GREEN. DOC IMPACT №05/06/34/36.4/36.5/37/40/45 для WEB. Пакет reports/_transfer/Codex/<ID>/, finish и readback по №18. При выполнении критериев RESULT READY / REVIEW PENDING. Далее независимая проверка WEB_51 и Windows CI точного SHA.
###### ▲ КОНЕЦ КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:END

# БЛОК 2 — ПЯТЬ ПОСЛЕДНИХ ЗАДАЧ (КОМПАКТНО)

Предыдущая редакция БЛОКОВ 2–4 сохранена в immutable Git 0e7adfb; прежние snapshots и все records остаются. B1/1.1 неизменны.

- **26.11 / H-CODEX-000047:** Windows CI ACL fixture + sparse checkout; bounded independent OFFLINE PASS, LIVE HOLD.
- **26.11 / H-CODEX-000046:** READ_ONLY реального каталога; scoped Windows CI PASS / PARTIAL, real GUI/catalogue NOT RUN.
- **26.11 / H-CODEX-000045:** EVM common indicators; owner GUI bounded PASS, independent technical/REAL OPEN.
- **25.11 / H-CODEX-000044:** persistent consent / GigaChat; owner restart bounded PASS, author PARTIAL, independent OPEN.
- **17.11 / H-CODEX-000043:** graceful exit/legacy recovery; author PARTIAL, personal account recovery bounded, full CI/REAL OPEN.

---

# БЛОК 3 — КРАТКИЕ ФАКТИЧЕСКИЕ ИТОГИ

- **H47:** exact 0e7adfb Windows run 45804549718 SUCCESS; 39 Bridge/binding/launcher, 211 JS, S1 STATIC16, S2 73, D8+5, HTTP36. Prior failure preserved. H47 repair DOC CLOSED, real HOLD.
- **H46:** 39 combined scoped CI PASS; no actual catalogue/physical GUI, broader gates OPEN.
- **H45:** author OFFLINE, owner restart/defaults/F5 bounded PASS; full TEST, independent, live OPEN.
- **H44:** owner real restart bounded PASS; expiry/technical and remaining model cases OPEN.
- **H43:** author PARTIAL; owner-authorised personal recovery separate; independent/real gates remain.

---

# БЛОК 4 — НЕЗАВИСИМАЯ ПРИЁМКА

**WEB49 / 11.12.2026 — H-CODEX-000074 / H73 successor: PARTIAL / SCOPED INDEPENDENT PASS OF SUPPLEMENT.** H74 исходная сдача VERIFIED FAIL (3 PASS/2 RED); дополнение #777 e3a9be06: независимый HOME OFFLINE 125/125, S1 18/18, S2 73/73, Safety 7/7, External/N08 2/2, lifecycle 12/12, protocol 6/6, authority 7/7; N08 ожидаемый RED, guard denials 0; cold1024 peer committed 124,115 мс (wait 0,330 мс), 7/1032 payload reads под writer. Полная приёмка, hosted CI, REAL/GUI/loaded-build и остаточные FOLLOWUP OPEN. Owner merge e886224a9001d5c60269e3133a9bbacdad861a0d unchanged source 455/455. [WEB49 review](../reports/H74-publication-authority-fix/review_web49.md). БЛОК 1/1.1 сохранены; следующая TASK только owner assign; no new REAL GO.

**WEB46 / 08.12.2026 — H-CODEX-000066 / WUA-UNIFIED-API-REAL-20261205-001: PARTIAL / REVIEW DIAGNOSTIC RECORDED.** H66 #754: independent SSE 11/11 (parent 9/11), fields 10/10, grouping 6/6; 34+43 evidence, 9 source/257 deps LF fingerprints match; hosted 134 Python +151 JS PASS, S1 STATIC 13/16 FAIL; REAL/OWNER GUI after fix NOT RUN. [Review](../reports/WUA-UNIFIED-API-REAL-20261205-001/review_web46.md). S1→S2/D8, REAL, GUI, progressive stream, deployment-version provenance OPEN. Author finish retained; no new assignment, code, CI change or merge.

**WEB46 / H65:** exact #749 independent 18/18 scoped OFFLINE PASS, [CI 47405857044](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/47405857044); full product OPEN; metadata review pending.

**WEB45 / H64:** 2 original HTTP storage FAIL, 22 Python +149 JS scoped PASS; [review](../reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/review_web45.md); H65 successor scoped PASS.

Полный прежний БЛОК 4 сохранён на [#754](https://github.com/maxrus82gm-svg/ag_llm/blob/a097a8511f42f64a9b34fd49415f7c0d1312e2ee/Документация/000_Задачи%20Codex.md), архив в №06.
