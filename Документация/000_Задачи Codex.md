# Рабочая карточка исполнителя — Codex 007

**DOC-OWNER-TASK-ASSIGN-01:** только владелец назначает новую TASK штатным assign после просмотра полного текста в чате. Координатор не пишет в БЛОК 1; подготовка задачи, согласование этапа и публикация документов не являются назначением. Исполнитель выполняет только назначенную владельцем TASK. Штатный finish без изменений.

**USER GO 04.11.2026 / история по ID; уточнено распоряжением владельца 29.11.2026:** порядок общего №000 и №18 имеет приоритет над старыми рабочими формулировками. После завершения доступного объёма и готовности итогового пакета исполнитель или пользователь запускает штатный `finish` при любом исходе — PASS, PARTIAL, FAIL, BLOCKED или NOT RUN: сохранение источников и HISTORY ID → проверка → перенос БЛОК 1 в 1.1. Независимая приёмка координатором выполняется после сдачи и не является условием `finish`. Номер и адрес записи видны в 1.1/протоколе; повтор не создаёт новый номер. Веб-координатор проверяет запись по этому ID и ведёт короткие индексы №001/05. Полные постановки в №001 больше не вставлять; последние десять строк не заменяют очередь всех OPEN. Для старой 1.1 без H-номера использовать точный TASK ID и протокол, не переписывать постановку.

**Назначение:** персональная TASK и factual результаты Codex 007. Текущее состояние определяется только фактическими БЛОКАМИ1/1.1 ниже и штатной проверкой скрипта; пролог не дублирует статус. БЛОКИ2–4 содержат историю и независимые verdict. Правила скриптовой сдачи уточнены USER GO 2026-11-04; новых implementation GO этот пролог не даёт.

## Рабочий порядок

1. Действовать по конкретной утверждённой TASK/прямому поручению пользователя в разрешённом scope. Новое назначение — только владельцем штатным assign по общему №000 → DOC-OWNER-TASK-ASSIGN-01. Прямое поручение в чате разрешает только указанную работу, не изменение слота. Старый NEXT не является запуском новой задачи. Уточнения привязывать к TASK/версии как AMENDMENT, не подменять исходную постановку.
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
**TASK ID:** `CODEX-WUA-UNIFIED-API-CHAT-20261201-001`

**Название:** Подключение внешних API к единому чату Neuropolis Studio.

**Версия:** 1.0.
**Координатор:** WEB41.
**Режим:** реализация и OFFLINE-тестирование.
**Исходная версия:** main после merge №716, `c78705a18ff47e7c032c35f2f491f6f903a12c15`.

### 1. Цель

Подготовить полноценную работу GigaChat 4 через Cloud.ru в существующем STANDARD-чате Neuropolis Studio, сохранив совместимость с локальными LLM через Colibri Client Bridge.

### 2. Интерфейс внешних API

- Разделить добавление нового подключения и редактирование существующего.
- Новая форма должна открываться с пустыми полями и поясняющими подсказками.
- Предусмотреть явный выбор шаблона Cloud.ru с заполнением рекомендуемых параметров.
- Сохранить уже настроенное подключение и защищённый API-ключ.
- Использовать существующие окна и элементы управления EVM: настройки, проверка связи, отключение, внешнее окно.
- Не создавать отдельный чат для внешних API.
- Неподдерживаемые функции обозначать явно.

На первом этапе разрешён только подтверждённый адрес Cloud.ru. Не разрешать произвольную отправку ключей на непроверенные URL.

### 3. Архитектура

Переиспользовать существующие ModelRegistryView, OrdinaryApplicationChatService, TurnService, RAW History, Run Store и защищённое хранилище DPAPI.

Подготовить адаптер OpenAI Compatible для Cloud.ru:

- Base URL: `https://foundation-models.api.cloud.ru/v1`;
- модель: `GigaChat/GigaChat-4-708B-A41`;
- авторизация API-ключом;
- потоковая передача ответа;
- обработка ошибок, отмены и статистики токенов;
- сохранение истории через штатный Turn.

Не дублировать ядро, реестр моделей и историю.

Локальные LLM оставить в едином селекторе. Сохранить ограничения Colibri по занятости, идентичности экземпляра и одноразовому разрешению запроса. Не менять контракт Client Bridge.

### 4. Область изменений

Существующие модули:

- `web_alarm/model_cards.py`
- `web_alarm/external_api_secrets.py`
- `web_alarm/ultra_connections.py`
- `web_alarm/ordinary_provider.py`
- `web_alarm/ordinary_chat_bridge.py`
- `web_alarm/turn_service.py`
- `web_alarm/server.py`
- `web_alarm/ui.py`
- `model_registry.py`

Допускается отдельный модуль адаптера Cloud.ru и адресное расширение существующих тестов. Обосновать новые компоненты в отчёте.

### 5. Проверки

- Сохранение и повторное открытие существующего подключения.
- Пустая форма добавления и явное применение шаблона.
- Защита ключа и неизменность требований Windows ACL.
- Синтетическая проверка каталога и потокового ответа.
- Один запрос — один Turn — одна история.
- Отсутствие повторной отправки при восстановлении чата.
- Изоляция облачных и локальных моделей.
- Затронутые S1/S2, D7/D8 и UI-регрессии.

Использовать накопительный реестр №36.4. Не повторять неизменённые наборы без обоснования.

### 6. Ограничения

Реальные API-запросы, платная генерация, автоматические повторные запросы и переключение на другого провайдера запрещены до отдельного OWNER GO.

Не запускать и не останавливать локальные модели или Manager.

Git/GitHub-операции исполнителя запрещены.

### 7. Сдача

Прочитать применимые разделы №08, №000, №18, №34, №36–36.4 и №40.

TASK_PREP_READ: актуальный main проверен, локальный слот Codex WAITING, LOCAL-PLAN-01 прочитан, SHA256 `5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`.

Подготовить отчёт, manifest, доказательства тестирования и дельту реестра тестов в штатном каталоге задачи и reports/_transfer/Codex. Выполнить штатный finish.

NEXT: проверка координатором, Windows CI и пользовательская проверка Studio. Реальный запрос — отдельный допуск.
###### ▲ КОНЕЦ ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:END

---

# БЛОК 1.1 — ПОСЛЕДНЯЯ СДАННАЯ ЗАДАЧА

###### ▼ НАЧАЛО КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:BEGIN
**SUBMITTED / REVIEW PENDING** · TASK ID `CODEX-WUA-D7-READONLY-RECOVERY-20261130-001` · перенесено 2026-11-30 · SHA-256 копии `abb93bac82adc1bd74f42c0ae63b8984622a716a25f5c4ecbbf5f07ebb8853bd` · CHAT-ONLY AMENDMENT: нет · снимок `reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/handoff_task.md` · отчёт `reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/report.md` · HISTORY ID `H-CODEX-000055` · запись `reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/task_record.json`

**TASK ID:** `CODEX-WUA-D7-READONLY-RECOVERY-20261130-001`

# Устранение регрессии D7 — сохранение неизменности хранилища при чтении истории чатов Neuropolis Studio

**Версия постановки:** 1.0.

**Источник:** прямое поручение владельца от 30.11.2026.

**Координатор:** Сервер WEB40.

**Исполнитель:** Codex 007.

**Репозиторий:** `maxrus82gm-svg/ag_llm`

**Основной каталог:** `M:\GitHub\ag_llm`

**Приоритет:** P0 — блокирует объединение №714 и дальнейшее развитие внешних API.

**PRIMARY PROFILE:** Web Alarm Workspace / Neuropolis Studio / Chat.

**SECONDARY PROFILE:** общее хранилище контекста, Turn Service, Run Store, RT-002.

**Режим:** диагностика, адресное исправление, OFFLINE-тестирование.

**Статус:** DRAFT / UNASSIGNED до штатного назначения владельцем.

## 1. Исходное состояние

Опубликованный main:

- Коммит №713.
- SHA: `8ad09d0ef4fa50627ef6f9722fc493ee7dc00a23`

Опубликованная ветка GPT:

- Коммит №714.
- SHA: `bfb143b661dc4d9e44b6acd17f58608b252e79d9`

Коммит №714 содержит:

- Оснастку подключения внешних API.
- Защищённое хранение API-ключей.
- Исправления безопасности H-CODEX-000054.
- Восстановленный тестовый барьер S2.
- Обновлённую документацию и реестр тестов.

Объединение №714 в main не разрешено из-за обнаруженного FAIL D7.

Предыдущая задача:

`CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001`

HISTORY ID: `H-CODEX-000054`.

Сохранить все её исправления и подтверждённые результаты.

## 2. TASK_PREP_READ

Координатор сверил актуальные main/GPT, правила №000, форму №07, маршрут №08, актуальные разделы №34/40/05, целевую карточку и применимые тестовые регламенты.

Часть объёмных документов проверена адресно. Полное повторное чтение всех обязательных разделов не подтверждено; обязательный preflight перед назначением сохраняется.

Локальная карточка Codex:

- БЛОК 1 — WAITING.
- БЛОК 1.1 — H-CODEX-000054.
- SHA-256 карточки до назначения:

`052f1dbe4017d7a031d4bd21d4129f0f7396a83dddaceaea6da35f4457b3387b`

LOCAL-PLAN-01 прочитан 30.11.2026 в 22:18:54 +05:00.

PLAN_SHA256:

`5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`

Integration ID:

`WUA-COLIBRI-BRIDGE-001/MVP1`

Общий интеграционный план не изменять.

## 3. Основание задачи

GitHub Actions на точном SHA №714:

| Workflow | Run ID | Результат |
|---|---|---|
| WUA 666 S1/S2/D8 | 46468278335 | FAIL |
| STANDARD OFFLINE | 46468278503 | SUCCESS |
| Web Alarm Smoke | 46468278447 | SUCCESS |

Неуспешный Windows job:

`142022890623`

Источник:

https://github.com/maxrus82gm-svg/ag_llm/actions/runs/46468278335

Упавший тест:

`test_web_alarm_ultra_chat.DataTests.test_d7_every_get_leaves_storage_and_workspaces_unchanged`

Файл:

`test_web_alarm_ultra_chat.py`

Строка наблюдаемого отказа: 486.

Проверка:

`self.assertEqual(snapshot(self.base), before)`

Результат группы:

- 36 тестов.
- 35 PASS.
- 1 FAIL.

В журнале зафиксировано изменение снимка хранилища, включая появление или изменение каталога `storage/locks` и изменение временных меток.

Из-за FAIL последующие этапы были пропущены:

- H46 / managed Client binding.
- External API DPAPI and HTTP authorization.
- Browser UI JavaScript regression.

Это SKIPPED вследствие отказа предыдущего этапа, а не PASS.

## 4. Цель задачи

Установить точную первопричину изменения хранилища при GET-запросах и устранить её без ослабления существующей безопасности.

Основной инвариант:

**Операция чтения не должна создавать, изменять, удалять или автоматически восстанавливать постоянные данные Workspace, Chat, Turn, RAW, Run Store, Task Store и служебные структуры хранилища.**

Необходимо сохранить штатную работу статистики, историю чатов, учёт токенов, механизмы исполнения и защиту от конкурентных изменений.

## 5. Подготовленные входные снимки

Координатор подготовил исходные архивы непосредственно из точных Git-ревизий.

Каталог:

`M:\GitHub\ag_llm\_ultra_agent_test\CODEX_D7_INPUT_20261130`

### Снимок №713

Файл: `713.zip`

Размер: 2 004 906 байт.

SHA-256:

`95bd3ef08ab14936fd2e646eb70a5ad6e6c3b2981ebec5d8e6766dad595c550b`

### Снимок №714

Файл: `714.zip`

Размер: 2 020 316 байт.

SHA-256:

`9c2b2864648d4a5a6bf2880160c62f6ad5f051ecdcd7c7dc0a5724b177c7b666`

Дополнительно предоставлен `manifest.json` с версиями, хешами и областью включённых исходников.

Архивы содержат scoped source snapshot, а не полную копию исторического репозитория.

Использовать их для диагностики без самостоятельных Git-операций.

При недостающей зависимости запросить её у координатора. Не подменять отсутствующие файлы произвольными версиями.

## 6. WORKSPACE-ISOLATION-01

Создать собственную изолированную область:

`M:\GitHub\ag_llm\_ultra_agent_test\CODEX_D7_RECOVERY_20261130`

Внутри предусмотреть:

- `baseline_713`
- `baseline_714`
- `candidate`
- `negative_controls`
- `runtime`
- `evidence`

Проверить хеши входных архивов перед извлечением.

Исходные снимки №713 и №714 не изменять.

Исправления выполнять только в `candidate`, созданном из №714.

Изолировать TEMP, TMP, APPDATA, LOCALAPPDATA, тестовые настройки и хранилища.

Использовать штатные OFFLINE guards.

Не работать с действующими пользовательскими Workspace.

## 7. REUSE CHECK

Координатор предварительно проверил исходники следующих модулей:

| Модуль | Назначение |
|---|---|
| `web_alarm/ordinary_provider.py` | OrdinaryApplicationChatService, чтение истории и статистики |
| `web_alarm/ultra_chat.py` | Общий интерфейс чтения Chat, usage projection |
| `web_alarm/turn_service.py` | Turn, session, доступ к общему хранилищу |
| `web_alarm/server.py` | GET-маршруты и разграничение полномочий |
| `web_alarm/chat_sidebar.py` | Персональный Workspace и навигация |
| `web_alarm/workspace_registry.py` | Регистрация и чтение Workspace |
| `context_storage.py` | Общие RAW и Context Storage |
| `run_store.py` | Run Store, индексы и состояние исполнения |

Проверить существующие механизмы безопасного ограниченного чтения и переиспользовать их.

Особое внимание обратить на предварительно выявленную цепочку:

`OrdinaryApplicationChatService.messages()`

→ `_project_message_usage()`

→ `chat_usage()`

→ `turns._session()`

→ `core._existing_workspace_writer()`

В исходниках видно, что чтение статистики использует контекст существующего writer.

Это обоснованная диагностическая гипотеза, но ещё не доказанная первопричина конкретного FAIL.

Также проверить:

- Получение capability.
- Чтение персональной регистрации.
- Чтение списков Workspace и Chat.
- Ленивую инициализацию зависимостей.
- Создание служебных lock-каталогов.
- Неявную инициализацию Run Store и Task Store.

Не создавать второе хранилище, новый механизм истории или параллельный Turn Service.

## 8. Диагностика

### Этап A — сравнение ревизий

Выполнить один и тот же неизменённый D7-тест:

1. На №713.
2. На №714.

Использовать одинаковую среду Windows/Python и одинаковый тестовый сценарий.

Установить:

- FAIL существовал до №714.
- FAIL появился в №714.
- FAIL зависит от среды или порядка тестов.
- FAIL является нестабильным.

При необходимости использовать дополнительные исторические исходники только после получения их от координатора.

### Этап B — детальная локализация

Создать отдельный диагностический тест или скрипт.

Для каждого GET-запроса сохранить снимки до и после обращения.

Зафиксировать:

- Точный маршрут.
- HTTP-статус.
- Созданные каталоги и файлы.
- Изменённые файлы.
- Удалённые объекты.
- Изменения размера, SHA-256 и времени модификации.
- Модуль и функцию, инициирующие изменение.

Получить точную цепочку вызовов до первой операции записи или создания каталога.

Секретные данные и содержимое рабочих чатов не использовать.

### Этап C — установить первопричину

Определить, относится ли дефект к:

- Использованию writer-контекста при чтении.
- Неявному созданию служебных блокировок.
- Ленивой инициализации постоянного хранилища.
- Чтению статистики через изменяющий состояние runtime.
- Побочному эффекту capability.
- Другой подтверждённой причине.

Не исправлять проблему предположительно, до получения воспроизводимого evidence.

## 9. Требования к исправлению

Чтение должно использовать безопасный read-only путь.

При отсутствии необходимых данных:

- Возвращать корректный статус недоступности.
- Не создавать недостающие данные автоматически.
- Не подменять неизвестную статистику нулевыми значениями.
- Не восстанавливать повреждённое хранилище через GET.

При конкурентном изменении данных обеспечить согласованное ограниченное чтение либо корректный отказ.

Запрещено просто удалять блокировки из общей системы или заменять проверяемое чтение небезопасным прямым доступом к файлам.

Сохранить:

- Идентичность Workspace и Chat.
- Проверку путей и junction/reparse points.
- Ограничения объёма чтения.
- Защиту от повреждённых данных.
- Неизменность RAW.
- Состояния Turn и Run.
- Отсутствие повторной генерации при чтении истории.
- Корректность учёта токенов.
- Разграничение READ/WRITE.

## 10. Обязательные сценарии проверки

| ID | Проверка |
|---|---|
| D7-01 | Исходный D7 на №713 |
| D7-02 | Исходный D7 на №714 |
| D7-03 | Определение первого изменяющего GET |
| D7-04 | Чтение списка Workspace |
| D7-05 | Чтение списка Chat |
| D7-06 | Чтение RAW-истории |
| D7-07 | Чтение статистики токенов |
| D7-08 | GET capability |
| D7-09 | Workspace без истории |
| D7-10 | Workspace без Run Store |
| D7-11 | Отсутствующие lock-каталоги |
| D7-12 | Повреждённые индексы |
| D7-13 | Чужой Chat ID |
| D7-14 | Junction/reparse-point |
| D7-15 | Конкурентное чтение и запись |
| D7-16 | Повторные GET без изменений хранилища |
| D7-17 | Корректная статистика существующих Turn |
| D7-18 | Сохранение UNKNOWN и повреждённых состояний |
| D7-19 | Изоляция STANDARD и TEST |
| D7-20 | Сохранение оснастки внешних API |

Исходный D7 должен проходить без изменения его требований.

Провести не менее 10 последовательных изолированных повторов исправленного D7.

Если обнаружена нестабильность, сохранить все результаты и исследовать её отдельно.

## 11. Негативные контроли

В отдельной одноразовой копии искусственно воспроизвести:

- N01 — создание служебного каталога через GET.
- N02 — изменение файла или индекса через GET.
- N03 — возврат пути чтения к изменяющему хранилище writer.
- N04 — попытку обхода проверки принадлежности Chat.
- N05 — ослабление защиты от junction/reparse points.

Каждая применимая мутация должна приводить к ожидаемому RED соответствующего теста.

Не вносить мутации в основной кандидат.

## 12. Обязательная регрессия

Выполнить:

- `test_web_alarm_ultra_chat`
- `test_web_alarm_ordinary_application`
- `test_web_alarm_external_api`
- `test_web_alarm_model_cards`
- `test_web_alarm_ultra_connections`
- `test_web_alarm_colibri_bridge_transport`
- `test_web_alarm_launcher`
- `test_web_alarm_evm_ui.js`
- `test_web_alarm_ultra_chat_ui.js`
- `test_web_alarm_operator_ui.js`

Дополнительно — адресные тесты Context Storage, Run Store, Turn Service и агентского режима, выбранные по фактическому dependency impact.

Обязательные safety gates:

- S1 STATIC.
- S2 FULL.
- D8.
- Применимые негативные контроли S1/S2.
- STANDARD OFFLINE.

Сохранить результаты предыдущих тестов H54 как исторические доказательства.

Не складывать повторные и пересекающиеся тестовые наборы в один показатель уникальных тестов.

TEST-REGISTRY-01 обязателен.

## 13. Особое требование к S2

В H54 уже устранена регрессия устаревших AST-отпечатков.

При изменении production-модулей, контролируемых S2:

1. Установить точный semantic diff.
2. Проверить отсутствие новых путей обхода бюджетной политики.
3. Зафиксировать прежний и новый AST SHA-256.
4. Обосновать необходимость изменения каждого отпечатка.
5. Сохранить исходный механизм аудита импортов.
6. Повторно выполнить полный S2 и негативные проверки.

Запрещена автоматическая массовая актуализация отпечатков без анализа изменений.

## 14. Матрица обязательного чтения

| Документ / источник | Раздел и цель |
|---|---|
| №08 Старт | Обязательный маршрут исполнителя |
| Общий №000 | DOC-OWNER-TASK-ASSIGN-01 |
| Персональный №000 Codex | Назначенная TASK и полномочия |
| №07 | Форма сдачи и independent review |
| №18 | WORKSPACE-ISOLATION-01, LOCAL-PLAN-01, finish |
| №34 | Текущая часть и состояние H54 |
| №40 | Пересечения направлений |
| №05 | OPEN/FOLLOWUP по Chat, API, RT-002 и Bridge |
| №36 | Архитектура тестирования |
| №36.1 | TEST-FULL-CYCLE-01, TEST-COLLAB-01, TEST-SCOPE-01 |
| №36.2 | Профиль Web Alarm Workspace |
| №36.4 | TEST-REGISTRY-01 и затронутые тестовые группы |
| №43.3 | Инварианты агентской архитектуры |
| H54 report и review_web40.md | Сохранение предыдущих исправлений |
| CI 46468278335 | Точный FAIL D7 |
| Исходный D7 | Полная семантика снимка хранилища |

Читать применимые правила полностью, исторические материалы — адресно.

## 15. Write scope

Разрешённые существующие файлы в собственной изолированной копии:

- `web_alarm/ordinary_provider.py`
- `web_alarm/ultra_chat.py`
- `web_alarm/turn_service.py`
- `test_web_alarm_ultra_chat.py`
- `test_web_alarm_ordinary_application.py`

Изменения выполнять только при доказанной необходимости.

В `test_web_alarm_ultra_chat.py` разрешено добавлять новые тесты, но не ослаблять исходный D7.

Условно разрешён:

- `test_rt002_s2_budget_policy.py` — точечная актуализация подтверждённых AST-отпечатков с сохранением защитных инвариантов.

Общий код `context_storage.py`, `run_store.py`, механизмы блокировок, `standard_live.py`, `chat_sidebar.py`, `server.py` первоначально входят только в READ scope.

Если первопричина требует их изменения, представить координатору точное обоснование и запросить расширение write scope.

Допустимы новые task-local диагностические скрипты, тесты и evidence в пределах данной TASK.

## 16. Запрещённые действия

- Отключать D7.
- Исключать служебные каталоги из проверяемого снимка ради PASS.
- Игнорировать изменение времени модификации.
- Переводить тест в SKIP или expected failure.
- Ослаблять безопасность общего хранилища.
- Удалять действующие блокировки без доказательства безопасной альтернативы.
- Вызывать реальные API.
- Использовать API-ключи владельца.
- Расходовать денежные средства.
- Запускать реальную генерацию.
- Перезапускать рабочую Studio.
- Изменять пользовательскую историю и контекст.
- Изменять репозиторий local_LLM.
- Изменять Client Bridge.
- Реализовывать новые Blueprint-блоки.
- Реализовывать транспорт Cloud.ru.
- Снимать LIVE HOLD.
- Выполнять самостоятельные Git-операции, commit, push или merge.

Штатная регистрация результата и finish разрешены и обязательны.

## 17. Отчётность

Основной отчёт:

`reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/report.md`

Временный пакет передачи:

`reports/_transfer/Codex/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/`

Предоставить:

- Точные исходные SHA и хеши снимков.
- Сравнение №713 и №714.
- Воспроизводимый сценарий FAIL.
- Дифф снимков хранилища.
- Точную первопричину с цепочкой вызовов.
- Обоснование выбранного исправления.
- Адресный patch исправления относительно №714.
- Полный manifest SHA-256.
- Результаты D7-01–D7-20.
- Результаты негативных контролей.
- Результаты 10 повторов D7.
- Регрессионные тесты и exit codes.
- TEST-REGISTRY DELTA.
- SHARED DOC DELTA для №05/06/34/36.4/40.
- Остаточные риски, FAIL, BLOCKED и NOT RUN.
- Подтверждение сохранности исходных снимков и рабочей среды.

Общие документы и исторические отчёты самостоятельно не переписывать.

## 18. Критерии RESULT READY

Успешный технический результат:

1. Первопричина D7 доказана.
2. Исправление устраняет именно первопричину.
3. Исходный неизменённый D7 проходит.
4. Повторные GET не изменяют хранилище.
5. Статистика и история работают корректно.
6. Безопасность конкурентного доступа сохранена.
7. Оснастка внешних API не повреждена.
8. S1 STATIC, S2 FULL и применимые регрессии проходят.
9. Негативные контроли подтверждают качество тестов.
10. Подготовлен полный проверяемый пакет.

Раздельно указать:

- ROOT CAUSE.
- BASELINE 713.
- BASELINE 714.
- AUTHOR VERDICT.
- D7 GATE.
- REGRESSION VERDICT.
- MERGE READINESS.
- LIVE HOLD.

После завершения доступного объёма и готовности пакета выполнить штатный `finish` при любом документированном исходе.

Не удерживать БЛОК 1 в ожидании независимой приёмки.

## 19. NEXT

После сдачи координатор WEB40:

1. Независимо проверяет отчёт и исправление.
2. Воспроизводит D7 на исправленном кандидате.
3. Проверяет сохранность H54 и качество тестов.
4. Актуализирует накопительную документацию.
5. При успешной проверке формирует следующий атомарный коммит GPT — ожидаемый №715, номер повторно сверяется перед публикацией.
6. Запускает Windows CI на точном итоговом SHA.
7. Выдаёт владельцу MERGE-SIGNAL-01.

Следующий функциональный этап после успешного объединения — пользовательская проверка кнопки «Добавить API», затем отдельная реализация каталога и транспорта Cloud.ru.

**MERGE HOLD. LIVE HOLD.**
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

**WEB40 / 30.11.2026 / H54:** #713; original WEB40 staged independent FAIL, Codex patch independent bounded OFFLINE PASS (3/3 probes, S1 STATIC 16/16, S2 FULL 73/73; source 401/401, transfer 60/60). Historical S2 FAIL due exact AST pin drift since #708/#711, repaired; hosted CI on final SHA pending. Cloud.ru configuration-only; catalogue/transport, UI18, S1 FULL and LIVE HOLD remain OPEN. H53 recovery FAIL unchanged. [Review](../reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/review_web40.md). H53 diagnostic PARTIAL (2/2 reproduced, PRODUCT RECOVERY FAIL). B1/B1.1 unchanged.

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
