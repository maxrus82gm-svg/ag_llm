# Рабочая карточка исполнителя — Codex 007

**DOC-OWNER-TASK-ASSIGN-01:** только владелец назначает новую TASK штатным assign после просмотра полного текста в чате. Координатор не пишет в БЛОК 1; подготовка задачи, согласование этапа и публикация документов не являются назначением. Исполнитель выполняет только назначенную владельцем TASK. Штатный finish без изменений.

**USER GO 04.11.2026 / история по ID; уточнено распоряжением владельца 29.11.2026:** порядок общего №000 и №18 имеет приоритет над старыми рабочими формулировками. После завершения доступного объёма и готовности итогового пакета исполнитель или пользователь запускает штатный `finish` при любом исходе — PASS, PARTIAL, FAIL, BLOCKED или NOT RUN: сохранение источников и HISTORY ID → проверка → перенос БЛОК 1 в 1.1. Независимая приёмка координатором выполняется после сдачи и не является условием `finish`. Номер и адрес записи видны в 1.1/протоколе; повтор не создаёт новый номер. Веб-координатор проверяет запись по этому ID и ведёт короткие индексы №001/05. Полные постановки в №001 больше не вставлять; последние десять строк не заменяют очередь всех OPEN. Для старой 1.1 без H-номера использовать точный TASK ID и протокол, не переписывать постановку.

**Назначение:** персональная TASK и factual результаты Codex 007. Текущее состояние определяется только фактическими БЛОКАМИ1/1.1 ниже и штатной проверкой скрипта; пролог не дублирует статус. БЛОКИ2–4 содержат историю и независимые verdict. Правила скриптовой сдачи уточнены USER GO 2026-11-04; новых implementation GO этот пролог не даёт.

## Рабочий порядок

1. Действовать по конкретной утверждённой TASK/прямому поручению пользователя в разрешённом scope. Обычное новое назначение пользователь помещает в БЛОК 1; адресное поручение текущего чата не требует искусственного повторного GO. Старый NEXT не является запуском новой задачи. Уточнения привязывать к TASK/версии как AMENDMENT, не подменять исходную постановку.
2. Читать собственные Правила, относящиеся БЛОКИ 1/4; применимые разделы №08/34/профиля и тестовых контрактов по read matrix. Нормы №18 получать адресно со всеми requires при пробеле/конфликте. Общий №000 и весь №18/05 не загружать механически; архивы №001 не читать/искать рекурсивно. INDEPENDENT_PLAN сохраняет BLIND-START.
3. Git/GitHub запрещены без отдельного явного разрешения на операции и scope, включая чтение через CLI/UI/API/скрипты. Работать с локальными исходниками. Не менять чужие scope, live-storage, права, секреты, runtime/CI вне назначения. Публикация обычно за пользователем. Подробно: №18 → DOC-GIT-01/DOC-PARALLEL-01.
4. Исследовать причины и существующие механизмы; самостоятельно проверить релевантные edge cases и соседние инварианты. Исправлять подтверждённое внутри scope; находки вне scope сохранять с evidence и предложением. Не повторять одинаковые неудачные действия без новой диагностики. Проверки по риску и профилю №36.1/36.2/36.3; для чистой документации — смысл/сохранность/адреса/граф.
5. По каждой TASK при любом исходе — PASS, PARTIAL, FAIL, BLOCKED или NOT RUN — сохранить внутри разрешённой публикуемой части проекта полный report, manifest и безопасные evidence. Указать версии, изменения, команды/exit/counts, исходные FAIL, NOT RUN, риски, причины блокировки, OPEN, NEXT и DOC IMPACT. Не оставлять результат только в TEMP/переписке. Когда весь доступный в действующем scope объём завершён и итоговый пакет готов, исполнитель обязан выполнить штатный `finish` независимо от результата. Пока работа фактически продолжается либо пакет ещё DRAFT, преждевременно не ротировать.
6. Завершение и механическая сдача исполнителем отделены от независимой приёмки координатором. `finish` сохраняет исходную постановку, AMENDMENT, отчёт, evidence, OPEN/причины блокировки и историю, переносит TASK в БЛОК 1.1 и освобождает БЛОК 1. Ожидание independent review, внешнего разрешения или следующего этапа после готовности пакета не является причиной удерживать БЛОК 1 занятым. Координатор проверяет уже сданный результат и при недостатках или необходимости продолжения готовит текст новой корректирующей/продолжающей TASK с новым TASK ID и ссылкой на предыдущую, показывает в чате; владелец назначает её штатным assign. PARTIAL/BLOCKED/FAIL/NOT RUN не означают техническую приёмку, снятие ограничений или разрешение следующего этапа. Исполнитель не ротирует БЛОКИ 2–4 и не пишет №001/общую документацию вне прямого поручения; БЛОК 4 READ-ONLY для автора результата, self-PASS не является VERIFIED. Противоречащий текст внутри исторической постановки сохраняется как история и не заменяет этот постоянный рабочий порядок.
7. Для каждой технической TASK проверить launcher: один Start_WebAlarm.bat, штатный STANDARD; разрешённый TEST с TASK ID/целью; автор переключения возвращает STANDARD. При недоказанном восстановлении RESTORE_BLOCKED, без ложного зелёного. Не ослаблять backup/rollback или безопасность данных. №18 → DOC-WUA-LAUNCH-01.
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
Уважаемый агент 007 (Codex)!

# M1-11 — завершение STANDARD local chat после H50

**TASK ID:** `CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004`

**Приоритет:** P0.

**Координатор:** ChatGPT WEB39.

**Предыдущая задача:** H-CODEX-000050.

**Исходный код:** №705, `35feece47e87b884d38462ed28e1e0a21b82269d`.

Документация и независимое рассмотрение H50 — №706–707.

**Режим:** OFFLINE ONLY.

## 1. Цель

Завершить полноценное подключение локальных LLM к стандартному чату Студии Нейрополис.

Не начинать очередную изолированную транспортную реализацию. Предыдущая задача уже добавила StandardColibriTransport.

Необходимо обеспечить полную цепочку:

Studio Chat → Client → Manager → модель → Client → Studio Chat.

Использовать существующие механизмы Turn, RAW, Run и истории чата.

## 2. Подготовка

- Прочитать LOCAL-PLAN-01.
- Ознакомиться с применимыми разделами №08, №18, №34, №36.1–36.4 и №40.
- Прочитать отчёт H50 и независимое заключение WEB39.
- Учитывать документ «Локальные LLM — подключение и статистика».
- Сохранить действующий контракт Client Bridge v1.

## 3. Реализация

### 3.1. Интеграция STANDARD

Подключить существующий транспорт к стандартному чату, не подменяя его временным Workspace или OFFLINE-приложением.

Обеспечить:

- Серверное разрешение на выполнение запроса для конкретного чата.
- Однозначную идентификацию Client, Manager, target, slot и instance.
- Проверку актуальности подключения и разрешения непосредственно перед отправкой.
- Одноразовое разрешение на будущий первый LIVE-запрос с возможностью отзыва и ограничением срока действия.
- Обязательную проверку instance_id.
- Корректную обработку недоступности, занятости и смены экземпляра модели.
- Отсутствие автоматической повторной отправки или переключения на другую модель.

READY не является доказательством отсутствия активных запросов.

В рамках этой задачи использовать исключительно синтетические разрешения и имитированный транспорт.

### 3.2. Единый селектор моделей

Реализовать согласованный интерфейс выбора модели непосредственно в чате Студии.

Группы:

- Локальные LLM.
- API.

Для локальной модели отображать:

- Название модели.
- Manager и номер слота.
- CPU/CUDA — при наличии достоверных данных.
- Скорость генерации — исключительно при наличии соответствующих данных Client.

Неизвестные показатели обозначать прочерком.

Сохранять выбор модели отдельно для каждого чата. Одинаковые модели на разных Manager должны однозначно различаться.

При исчезновении выбранной модели не переключаться автоматически на другую.

### 3.3. Ответы и история

Обеспечить:

- Потоковое получение ответа SSE.
- Отображение reasoning при наличии соответствующей capability.
- Получение usage и статистики из существующего контракта.
- Отмену запроса.
- Корректную обработку частичного ответа и UNKNOWN.
- Сохранение истории без дублирования.
- Восстановление истории без повторной генерации.
- Неизменность активного Turn при смене выбранной модели.

Сохранить работоспособность существующих API-моделей.

### 3.4. Архитектурные ограничения

Manager является источником состояния моделей и измерений.

Client является единственным маршрутом взаимодействия Studio с локальными LLM.

Studio отображает полученные данные и обеспечивает пользовательский интерфейс.

Запрещается:

- Прямое взаимодействие Studio с Manager.
- Отдельная тестовая генерация из EVM.
- Автоматический запуск моделей.
- Автоматический fallback на API.
- Дублирование существующего транспорта.
- Изменение контракта Colibri.
- Обход защитных проверок.

Согласованность каталога проверять с учётом штатной последовательности models → health. Нормальное обновление ревизии каталога не считать дефектом.

## 4. Обязательные тесты

Главный критерий — сквозная проверка настоящего STANDARD-пути с имитированным Client.

Один пользовательский запрос должен приводить к:

- Одному имитированному POST.
- Одному потоку SSE.
- Одному завершённому Turn.
- Одному сохранённому результату RAW/Run/history.

Необходимо проверить отрицательные сценарии:

- Отсутствующее, просроченное или отозванное разрешение.
- Несовпадение Client, target, instance или chat.
- Недоступная, остановленная или занятая модель.
- Подмена полномочий со стороны браузера.
- Повторный dispatch.
- Ошибка потока SSE.
- Неопределённый результат UNKNOWN.
- Отмена запроса.
- Смена модели во время активного Turn.
- Сохранение выбора после повторного открытия чата.

Запрещённые операции должны приводить к нулю отправленных запросов.

Добавить негативный контроль, подтверждающий, что отключение защитного механизма действительно приводит к падению соответствующего теста.

## 5. Накопительный реестр тестов

Обязательно использовать №36.4 и TEST-REGISTRY-01.

75 успешных авторских тестов H50 сохраняются как исторические доказательства. Не объявлять их новым независимым PASS.

Повторять изменённые и затронутые тесты, обязательные проверки безопасности и необходимые регрессии. Не повторять всю неизменённую базу без инженерного обоснования.

Сохранить точные команды, результаты, хеши, окружение и фактические логи.

## 6. Ограничения

OFFLINE ONLY.

Запрещены реальные обращения к Client/Manager/API, генерация, активация настоящих разрешений, перезапуски моделей, изменение рабочих настроек и истории, развёртывание STANDARD.

Не обращаться к действующим локальным endpoint даже в ходе автоматических тестов. Использовать изолированные фикстуры и имитированные HTTP-границы.

M1-11 LIVE остаётся HOLD.

## 7. Порядок выполнения

A. Полностью связать STANDARD backend и подтвердить сквозной имитированный запрос.

B. Реализовать селектор моделей, сохранение выбора, историю и необходимые регрессии.

C. Подготовить итоговый отчёт и доказательства.

Изолированный транспорт без интеграции со стандартным чатом не является выполнением задачи.

При наличии реального блокирующего обстоятельства зафиксировать его точную причину и вернуть PARTIAL/BLOCKED, не обходя защиту.

## 8. Сдача

Подготовить постоянный отчёт, manifest и санитизированный пакет доказательств в:

`reports/_transfer/Codex/CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004/`

Указать результаты, ограничения, OPEN, NEXT и DOC IMPACT.

Выполнить штатный finish после завершения доступного объёма при любом итоговом статусе.

После сдачи — независимая проверка WEB39. Реальная генерация допускается исключительно по отдельному разрешению владельца.
###### ▲ КОНЕЦ ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:END

---

# БЛОК 1.1 — ПОСЛЕДНЯЯ СДАННАЯ ЗАДАЧА

###### ▼ НАЧАЛО КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:BEGIN
**SUBMITTED / REVIEW PENDING** · TASK ID `CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003` · перенесено 2026-11-29 · SHA-256 копии `e71462ebaa86a6708fc123bcf7752f578497a54a23275ca0ba3c752752ec4154` · CHAT-ONLY AMENDMENT: нет · снимок `reports/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/handoff_task.md` · отчёт `reports/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/report.md` · HISTORY ID `H-CODEX-000050` · запись `reports/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/task_record.json`

Уважаемый агент 007 (Codex)!

# M1-11 — локальные LLM в стандартном чате Нейрополис

**TASK ID:** `CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003`

**Дата:** 29.11.2026. **Приоритет:** P0. **Координатор:** ChatGPT WEB39. **OWNER GO:** source implementation + OFFLINE tests only. Предшественник H-CODEX-000049 / CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002. База Studio #703 `b4f3785f07d7b21df770364c892482d198d86b43` (следующий коммит — постановка/документация). Client producer contract v1, pinned #184 `52595b63a9d7efae74a4efa30ab785fe932751b9`. M1-10 OWNER ACCEPTED WITH LIMITATIONS; точная аттестация loaded build NOT AVAILABLE и independent automated GUI NOT RUN отложены владельцем, не выдумывать PASS. Реальный M1-11 LIVE HOLD. Прочитать LOCAL-PLAN-01 при старте, применимые №08/18/34/36.1–36.4/40, текущий TASK и профильные требования «Локальные LLM — подключение и статистика.md», H49 evidence reports/CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002/home_web39_20261129.md, предыдущий H48 checklist. GitHub First для координатора; локальный Codex без самостоятельных Git/GitHub операций. Обновление локальной базы делает владелец. Не менять producer/contract.

## 1. Реализация

1. Подключить существующий проверенный Client Bridge v1 execution adapter к STANDARD Neuropolis Chat через единый Turn/RAW/Run и существующий lifecycle, а не второй чат/sender и не TEST/TEMP transport. EVM сохраняет read-only каталог и явную привязку Client; исполнение local chat — отдельный scoped grant. По умолчанию без разрешения real send недоступен. Чётко разделить runtime READY, chat capability, admission и explicit owner execution scope. Запрещены прямые обращения Studio к Manager, автоматический запуск моделей, fallback на API/другой target, implicit retry, обход guard. Повторное использование existing production primitives — после аудита, не дублировать.
2. Единый селектор модели чата: группы «Локальные LLM» и «API», один выбранный исполнитель, компактная строка в раскрытии и закрытом состоянии. Local: только реально запущенные доступные допущенные цели, имя + Manager/slot, стабильный target_id, при отправке точный instance_id и текущий CPU/CUDA если поле известно. AVG decode tok/s только из authoritative Client telemetry при наличии контрактного поля, иначе «—». Не придумывать цифры или fake READY. Макеты владельца описаны в профильном документе WEB37/38/39; не требовать доступа к скриншотам из чата. Длинные имена/одинаковые модели различимы, ширина адаптивна, доступность клавиатуры, текущие API UX/выбор сохраняются. Последний явно выбранный target хранится per chat; исчезновение/остановка — понятная недоступность, не тихое переключение; новый instance не молчаливая замена зафиксированного активного Turn.
3. Send: freeze exact bridge/manager/target/instance, ordered context и chat/turn identity; валидировать binding/launch/grant/target и состояние непосредственно перед отправкой, fail closed при stale/mismatch/busy/unknown. Передавать через Client единственным допустимым v1 route; stream SSE, cancel/status, terminal/UNKNOWN after ambiguous start, usage/reasoning по capability; history exactly once, без дубля ответа/истории/Run, не фальсифицировать токены. Не менять активный Turn при смене модели. Сохранять существующие API provider handling, Workspace, history, RAW и cancellation semantics; no implicit paid request.
4. Без отдельной генерации «Проверить чат» для локальных LLM в EVM. Manager — authoritative runtime и измерения, Client — маршрутизация и агрегация, Studio — UI/потребитель. Не добавлять wire-поля, lifecycle control (Start CPU/CUDA/Stop), новую статистическую БД, автоматическое polling, аттестацию сборки или restart/rebind fix в эту TASK; отдельные FOLLOWUP сохраняются. Нормальная смена revision при GET /models не дефект; использовать подтверждённый coherent bounded read models→health для контрольного preflight, не требовать equality с устаревшей pre-refresh health и не добавлять бесконечные retries.

## 2. Проверки / TEST-REGISTRY-01

Сначала audit existing source/contract/test inventory. Использовать действующий штатный TEST/OFFLINE с mock/fake bridge, запретом реальных внешних вызовов. Минимум: exact target/instance и одинаковое имя в разных Manager/slot, denied/missing grant, stale launch/target, stopped/busy, revision refresh, unavailable Client, selector persistence per chat, model switch during active turn, ordered context, normal SSE success, cancellation, malformed/duplicate event, ambiguous transport loss → UNKNOWN, no automatic retry/fallback, exactly-once RAW/Run/history, usage null/known, API regression, secret isolation, TEST/STANDARD launcher safety. Сверить уже существующие тесты и добавить только отсутствующие либо улучшить слабый oracle; негативный контроль должен ловить дефект. Использовать накопительный реестр №36.4: selector, source/test/dependency blobs, env/runner, counts/exit/log, previous evidence REUSED / NOT RERUN только при доказанной неизменности. Обязательные safety/affected regression gates и соответствующий Windows scoped CI profile не ослаблять. CI — после публикации владельцем, независимая проверка WEB39; локальные результаты AUTHOR PASS, не independent VERIFIED. Не запускать полный неизменный набор ради числа тестов. При необходимости обосновать расширение.

## 3. Ограничения и сдача

OFFLINE ONLY. Никаких live POST/инференса/оплачиваемых запросов, реальных Client/Manager вызовов, запусков/перезапусков, выкладки STANDARD, изменения настроек/разрешений или рабочих историй. Не менять чужие ветки/производителя/контракт/CI вне scope; если существующий API или gate не позволяет безопасную реализацию — BLOCKED с точным источником и предложением, не обходить. Проверить launcher, изоляцию TEST и возврат STANDARD только в безопасной тестовой среде; рабочий STANDARD не трогать. После завершения доступного объёма: report + manifest + sanitized evidence в reports/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/ и reports/_transfer/Codex/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/; конкретный diff scope, commands/logs/exit/counts, initial failures, NOT RUN/OPEN/NEXT, DOC IMPACT, рекомендованный план будущего одного LIVE запроса. Запустить штатный task_slot_rotate.py finish при любом конечном результате после готовности пакета; HISTORY ID выдаёт скрипт. БЛОК 1.1 не редактировать вручную, БЛОК 4 только координатор. Отдельный owner merge/sync; после независимой приёмки кандидат на один реальный запрос к заранее выбранному и повторно подтверждённому свободному HOME Qwen slot2 — только новая точная OWNER GO, без auto-start/retry/fallback. M1-11 LIVE остаётся HOLD, M1-12 отдельно.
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

## WEB39 — исправление процедуры назначения

**WEB39 / 29.11.2026 / DOC-OWNER-TASK-ASSIGN-01 — OWNER ONLY ASSIGN.** Владелец подтвердил: координатор обязан показать полный текст TASK в чате заранее; назначение только владельцем через штатный assign. #706 содержал преждевременно заполненный БЛОК 1, не принятый в main. Исправление #707 восстанавливает в GPT исключительно исходное WAITING из main #705, отменяя ошибочную неопубликованную владельцем постановку; это не очистка действующей локальной задачи и не новый finish. БЛОК 1.1 H50 и все результаты/восстановленные реестры из #706 сохранены. CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004 остаётся DRAFT / PROPOSED / UNASSIGNED до личного assign владельца после merge/sync. Точный текст доступен в #706 и выдаётся в чат. M1-11 OFFLINE scope unchanged, LIVE HOLD. Не запускать Codex до штатного назначения. Локальные файлы и работающие процессы не изменялись.


## WEB39 — H50 / REVIEW PARTIAL

**WEB39 / 29.11.2026 — H50 source/evidence review PARTIAL.** #705 35feece47e87b884d38462ed28e1e0a21b82269d: 11/11 transfer payloads verified (2 CRLF logs reconstructed), 8/8 reported source/test hashes matched; author 75 PASS + expected RED corroborated from logs, independent execution NOT RUN, exact #705 Actions runs 0 at check. StandardColibriTransport source candidate only; real STANDARD factory/Turn/selector not wired, dispatch-time explicit grant and exact instance guard remain mandatory. reports/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/review_web39.md. M1-10 owner limited acceptance unchanged; M1-11 LIVE HOLD. Successor proposed CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004, OFFLINE only, owner merge/sync. LOCAL-PLAN-01 read 5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948; overall MVP1 IN_PROGRESS. No source, tests or runtime changed by review. H50 transfer retained. **DOC INCIDENT:** WEB39 #704 accidentally blanked unaffected lines in 05/001; restored exact #703 baseline and reapplied H49 acceptance/H50 updates; compare unaffected lines and all full registry IDs before publishing; history preserved.


## WEB39 — H49 / OWNER ACCEPTED WITH LIMITATIONS

**WEB39 / 29.11.2026 / EVT-WUA-WEB39-M1-10-OWNER-ACCEPTANCE-20261129 — M1-10 OWNER ACCEPTED WITH LIMITATIONS; M1-11 OFFLINE IMPLEMENTATION AUTHORIZED.** По прямому распоряжению владельца в чате: принять H49 и #703 как достаточные для ограниченной M1-10 READ_ONLY приёмки. Подтверждены owner GUI reconnect/catalogue/refresh и независимая проверка HOME 2.45 s: 9/9 disk blobs, process identity, ACL, 3 Manager/11 targets, HOME Qwen slot2 0/0/1, selected-target journal 0, same target/instance, two neighbor slot projections and tracked files unchanged, coherent post-refresh revision. Evidence reports/CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002/home_web39_20261129.md; #703 b4f3785f07d7b21df770364c892482d198d86b43 merged main/GPT identical. Ответ Colibri Ultra 23 CHATGPT-WUA-UL-M1-10-COORDINATION-20261129-001: source review complete / architecture agreed, pinned #184 52595b63a9d7efae74a4efa30ab785fe932751b9. WEB39 independently checked bridge_runtime.py 354–409, 1073–1110: /models refreshes revision, /health reads current, штатный _check models→health; normal revision change not defect. No unconditional revision equality with pre-refresh health. https://github.com/maxrus82gm-svg/local_LLM/blob/52595b63a9d7efae74a4efa30ab785fe932751b9/Client_Ultra_LLM/bridge_runtime.py. Ограничения владельца: штатной аттестации фактически загруженных bytes/build нет — NOT AVAILABLE, не считать disk hashes/launch identity/protocol доказательством loaded source; independent automated GUI trace NOT RUN, принять ручную проверку как достаточную для M1-10. Оба вопроса сохраняются deferred, не блокируют M1-11; broad restart/rebind/disconnect, full private RAW and own-test independent review remain separate OPEN, не превращать в PASS. EVM для локальных LLM не генерирует отдельные проверки; Client единственный маршрут; Manager источник состояния/метрик. OWNER GO только разработка и OFFLINE verification M1-11, НЕ REAL/LIVE/paid, не deployment/restart/Manager control. M1-11 real first turn HOLD until independent scoped Windows CI, separate fresh safety preflight and exact owner one-request GO. MVP1 IN_PROGRESS, M1-09/M1-12 remain open. LOCAL-PLAN-01 read 2d65fc8e04af0de91b03c7ff939b00c8059419ad8271e005b888782429ab89a3 before assignment. Новая TASK CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003.


## WEB39 / 29.11.2026 — H-CODEX-000049 supplemental HOME evidence / REVIEW PARTIAL

**WEB39 — 29.11.2026 / EVT-WUA-WEB39-M1-10-HOME-READONLY-20261129.** OWNER GUI: reconnect and «Обновить каталог» PASS; initial perceived EVM connection reset cause UNKNOWN. Independent bounded HOME 20:36:54–20:36:56 +05 (2.45 s): 9/9 disk pins, unique Client/process unchanged, ACL, 3 Manager / 11 targets, HOME Qwen slot2 exact same target/instance, before/after active/queued/capacity 0/0/1, selected-target journal nonterminal/UNKNOWN 0, two neighboring HOME slot projections and seven tracked files unchanged, post-refresh health/models revision match. [HOME WEB39 evidence](../reports/CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002/home_web39_20261129.md). Exact loaded-source attestation NOT AVAILABLE; independent browser trace NOT RUN, owner manual refresh recorded. M1-10 PARTIAL / M1-11 HOLD. No generation, restarts, changes to settings/permissions/history in tracked scope. LOCAL-PLAN-01 reread SHA 2d65fc8e04af0de91b03c7ff939b00c8059419ad8271e005b888782429ab89a3; stage unchanged. Colibri: agree served build identity and catalogue coherence; no new source task until gate disposition. Owner reconfirmed Studio uses Client only for local LLM status/telemetry/requests; no separate EVM test inference; preserve the two supplied UI reference designs.

БЛОК 1/1.1 и авторский отчёт не изменены. Предыдущая оценка ниже сохранена исторически.

## WEB39 / 29.11.2026 — H-CODEX-000048 / H-CODEX-000049 — REVIEW PARTIAL

**WEB39 — 29.11.2026 / EVT-WUA-WEB39-H48-H49-AUDIT-20261129. REVIEW PARTIAL.** H48 CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001: 35/35 + manifest; H49 CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002: 17/17 + manifest, all sizes/SHA256 verified. H49 author 120 tests + 124 subtests corroborated, HOME 47 sec, exact target Qwen slot2 among 11, before/after 0/0/1 and identity/revision/state evidence match; seven disk source files equal pinned GitHub bytes after LF→CRLF. Excerpt diagnostic 7 PASS / 1 RED hypothesis: health/models revision coherence (producer refresh can legitimately change revision). Remaining browser trace, loaded source, nonterminal journal and neighbor evidence OPEN. Six portable wire regression candidates added to existing test file, no production/CI changes; Windows CI and independent review pending. M1-10 PARTIAL / M1-11 HOLD; no generation or new task. LOCAL-PLAN-01 restored/read 29.11.2026 ~19:50 +05 SHA 2d65fc8e04af0de91b03c7ff939b00c8059419ad8271e005b888782429ab89a3; shared stage unchanged, no local write. Review: [H48/H49](../reports/CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002/review_web39.md); FOLLOWUP-WUA-M1-10-CATALOG-COHERENCE-001; existing transfer packages retained. #700 base aa3b05b50d60e35eca126aaf9e3ee6cacea105a4.

БЛОК 1 и 1.1 без изменения. Авторские отчёты сохранены. Windows CI кандидата / M1-10 acceptance pending.

## WEB36 / 26.11.2026 — H-CODEX-000047 — BOUNDED INDEPENDENT WINDOWS OFFLINE PASS

**TASK:** `CODEX-WUA-WINDOWS-CI-ACL-REPAIR-001`; source #683 `47191f3`, tested merge `0e7adfb692c65a6d329e1d8e17fb65b05f6b4f16`. [CI 45804549718](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/45804549718), job 139856212527: 39 Bridge/binding/launcher, S1 STATIC16, S2 73, D8 1, negatives5, HTTP36, JS211 PASS. [Smoke 45804549500](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/45804549500) four PASS, one skipped. Author FULL S1/isolated CMD remain author evidence. H47 DOC CLOSED repair only; H46 PARTIAL, H27 observed CI no self-review. Actual Client/Manager/model, GUI, full S1 independent, broad packaging NOT RUN. Review `reports/CHATGPT-WEB36-H47-REVIEW-20261126/review.md`. M1-10/11 separate GO. B1/1.1 unchanged.

---

## WEB30 / 15.11.2026 — H-CODEX-000036 — TEST per-chat model persistence owner+CI accepted

**TASK:** `CODEX-WUA-CHAT-TEST-PER-CHAT-MODEL-PERSIST-001`; original source `main@9dd93ba09408217781c9b8f423a9cecf5bd264aa`; [Windows run 43635085454](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/43635085454) **SUCCESS 2/2**; old failing oracle expected RED, fixed code model/HTTP/UI + regression safety GREEN. **OWNER TEST GUI 15.11 BOUNDED ACCEPTED:** Lightning/Ultra remain assigned to separate chats after switches and F5; synthetic message handled. **H36 DOC CLOSED / BOUNDED INDEPENDENT OFFLINE + USER TEST GUI PASS.** All real/paid/S3b+ and independent historical S1 RAW remain HOLD/NOT RUN. `reports/CHATGPT-WEB30-H36-REVIEW-20261115/review.md`; H36 B1/1.1 already script-rotated, unchanged. H35 STANDARD owner GUI separately accepted for history/independent settings/F5 (`reports/CHATGPT-WEB30-H35-OWNER-GUI-20261115/review.md`); H35 author REAL BLOCKED remains.

## WEB29 / 14.11.2026 — H-CODEX-000035 — STANDARD Ordinary Core bounded independent review

**TASK:** `CODEX-WUA-CHAT-GIGACHAT-ONE-MODEL-REAL-PREFLIGHT-001`, published source `main@cd0e4d943bb8d341baf07eef2a1d5c2a1619035a` №604; independent CI-only #605–607 `GPT@1c2930e0aedcebbcae01dd6455e8a6a532cf1d6e`. [Windows run 43598906253](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/43598906253) **SUCCESS / 3 jobs + 3 artifacts**: source18/18, actual STANDARD9+10, Core263+266, legacy244+110, S2 73, quality52+7, JS61, 4 expected RED, no unexpected guard; compile/Tk PASS. First CI RED from missing sparse history source, second from stale app count, both independently fixed in CI only; product code unchanged. **Verdict: PASS BOUNDED INDEPENDENT WINDOWS OFFLINE for STANDARD integration; author PARTIAL, TECHNICAL REAL NOT READY/FACTORY BLOCKED/RELEASE HOLD. USER UX PENDING; physical CMD/Chrome/F5, real OAuth/API/paid/provider caps, S1 historical RAW, full S3b/S3c/S9/S13a NOT RUN.** Separate global full smoke checkout long path FOLLOWUP. Review `reports/CHATGPT-WEB29-H35-REVIEW-20261114/review.md` and `reports/CHATGPT-WEB29-H35-REVIEW-20261114/independent_runs.json`. B1 WAITING, B1.1 H35 immutable; no automatic OWNER GO.

## WEB29 / 14.11.2026 — H-CODEX-000034 — seven legacy sends bounded independent PASS

TASK CODEX-WUA-CHAT-GIGACHAT-REAL-READINESS-S3B-001, author source main #595 db34931753ad1a6af88434a4ffe6b1097032070f; CI-only #602 5eafbbe2a036738723dc7d2b9c1409f8f518c554. [Windows run 43576129606](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/43576129606) **SUCCESS / 3 jobs** with artifacts 14106478799 / 14106388326 / 14106099308: source SHA16/16, legacy244+110, regression254+256, S2 73, quality52+6, 7-site denial1+7, UI57, 3 expected RED, guard0, compile/Tk smoke PASS. Initial CI #601 SHA LF/CRLF false RED preserved, corrected only CI. **VERDICT DOC CLOSED / PASS BOUNDED INDEPENDENT WINDOWS OFFLINE**; S1 historical RAW, physical CMD/browser/F5, real OAuth/API/paid, model caps, full S3b/S3c/S9/S13a NOT RUN/OPEN; REAL HOLD. Review reports/CHATGPT-WEB29-H34-REVIEW-20261114/review.md, receipts reports/CHATGPT-WEB29-H34-REVIEW-20261114/independent_runs.json. B1 WAITING / B1.1 H34 unchanged; no REAL authorization.

## WEB29 / 13.11.2026 — H-CODEX-000033 — GigaChat MockTransport bounded independent PASS

**TASK:** `CODEX-WUA-CHAT-GIGACHAT-TRANSPORT-OFFLINE-GATE-001`, source `main@56e7f33c351624de94db77e080767930b8cf3d38` №592; CI-only `GPT@397040862b63fb23f7f3b51e1e1e1d793fee5179` №593. Independent [Windows run 43478748679](https://github.com/maxrus82gm-svg/ag_llm/actions/runs/43478748679) **SUCCESS**, job 132069412034, artifact 14062849789 (29 files): H33 **18 PASS + 36 subtests**, H32/core regression **236 PASS + 220 subtests**, S2 **73 PASS**, isolation **52 PASS + 5 subtests**, Node UI **57 PASS**, **2 expected RED**, unexpected guards 0. Exact-wire/ledger/terminal/reopen verified in synthetic `httpx.MockTransport`, real_available=false. **VERDICT: PASS / H33 DOC CLOSED STRICTLY BOUNDED INDEPENDENT WINDOWS OFFLINE.** Historical S1 pinned RAW NOT RUN (author 69 is not independent), physical CMD/browser/F5 NOT RUN, real provider caps/OAuth/paid, all-route S3b/S3c/S9/S13a, old-audit migration/capacity and host fencing OPEN. **REAL/Stage6 full/Stage7 HOLD**, no user live GO. Review `reports/CHATGPT-WEB29-H33-REVIEW-20261113/review.md`, №06 `EVT-WEB29-H33-MOCK-HTTP-CLOSEOUT-20261113`. БЛОК 1 WAITING, БЛОК 1.1 immutable H33.

## WEB28 / 13.11.2026 — H-CODEX-000032 — прежний bounded independent OFFLINE PASS

Ordinary fake one-send; independent Windows runs 43417573566 and 43416113378 SUCCESS, 236/74/52/57 and two expected RED. Full `reports/CHATGPT-WEB28-H32-REVIEW-20261113/review.md`, №06; no REAL/full S3b.

## WEB29 / 12.11.2026 — H-CODEX-000031 — прежний bounded independent OFFLINE PASS

TEST launcher F-01 Windows independent 21 PASS, physical CMD/browser/F5 NOT RUN. Full `reports/CHATGPT-WEB29-H31-F01-REVIEW-20261112/review.md`, №06.

**Снимок вытесненной старой записи H30 и БЛОКОВ 2–4:** `reports/CHATGPT-WEB29-H33-REVIEW-20261113/prior_closeout_snapshot.md`; исходные evidence/№06 сохранены.
