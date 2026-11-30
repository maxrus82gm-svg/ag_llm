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
**ОЖИДАНИЕ НОВОЙ ЗАДАЧИ.**
###### ▲ КОНЕЦ ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:END

---

# БЛОК 1.1 — ПОСЛЕДНЯЯ СДАННАЯ ЗАДАЧА

###### ▼ НАЧАЛО КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:BEGIN
**SUBMITTED / REVIEW PENDING** · TASK ID `CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001` · перенесено 2026-11-30 · SHA-256 копии `162892bd31df5c543f59d7f1b65d5882ac3d8ce5dc651be8c632caad73527586` · CHAT-ONLY AMENDMENT: нет · снимок `reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/handoff_task.md` · отчёт `reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/report.md` · HISTORY ID `H-CODEX-000054` · запись `reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/task_record.json`

**TASK ID:** `CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001`

# Независимая инженерная проверка оснастки внешних API и восстановление тестового барьера S2

**Источник:** прямое поручение владельца от 30.11.2026.

**Координатор:** Сервер WEB40.

**Исполнитель:** Codex 007.

**Репозиторий:** `maxrus82gm-svg/ag_llm`

**Основной каталог:** `M:\GitHub\ag_llm`

**Приоритет:** высокий, блокирующий дальнейшую интеграцию внешних API.

**PRIMARY PROFILE:** Web Alarm Workspace / EVM / Neuropolis Studio.

**SECONDARY PROFILE:** RT-002 / S2 / безопасность облачных подключений.

**Режим:** независимый инженерный анализ, адресное OFFLINE-тестирование, ограниченное исправление подтверждённых дефектов.

**Статус до назначения владельцем:** DRAFT / UNASSIGNED.

## 1. Исходное состояние и TASK_PREP_READ

Опубликованный main:

- Коммит №712.
- SHA: `33244ba6a2322c8094d7a690777a8c5793b4a1b2`

Опубликованная ветка GPT:

`05496e32c5f18c80290240f080cddb6363f8cf1d`

Локальная интеграционная ветка:

`web40/external-api-ui-20261130`

Существующий рабочий каталог кандидата:

`M:\GitHub\ag_llm_external_api_web40`

Данный каталог создан ранее. Не создавать дополнительные рабочие каталоги непосредственно в M:\GitHub.

На момент подготовки задачи:

- HEAD кандидата соответствует №712.
- В Git index подготовлено 16 изменённых и новых файлов.
- 615 добавлений, 5 удалений.
- Незастейдженных изменений не обнаружено.
- `git diff --cached --check` — PASS.
- Коммит кандидата ещё не создан.
- Независимая приёмка оснастки не завершена.

Карточка Codex:

- БЛОК 1 — WAITING, подтверждено локально и на GitHub.
- БЛОК 1.1 — H-CODEX-000053.
- SHA-256 локальной карточки до назначения:

`439cf9a1f4c1908412652933e9f3a4d29552d4f9672634f241b0fca879d51ec4`

LOCAL-PLAN-01 прочитан:

`5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`

WUA-COLIBRI-BRIDGE-001/MVP1 — IN_PROGRESS.

Общий интеграционный план не изменять.

Перед выполнением обязательно повторить штатный preflight назначенной TASK.

## 2. Основание

Координатор WEB40 реализовал первый этап подключения внешних API непосредственно в существующем интерфейсе EVM.

Реализованы:

- Кнопка «+ Добавить API».
- Оснастка подключения Cloud.ru.
- Защищённое хранение API-ключа через Windows DPAPI.
- Сохранение и восстановление настроек.
- Замена ключа.
- Удаление подключения.
- Добавление конфигурационной карточки GigaChat 4 Ultra.
- Запрет генерации до реализации транспорта и выдачи отдельного допуска.

Авторские проверки:

- Совместный прогон Python: 110/110 PASS.
- Совместный прогон JavaScript: 215/215 PASS.
- Дополнительная адресная проверка: 7/7 PASS, включая три новых теста.
- Хеши восьми файлов оснастки подтверждены.
- Хеши четырёх комплектов локальных доказательств подтверждены.

Не складывать повторно исполненные тесты с основным прогоном.

Авторский результат не является независимой технической приёмкой.

## 3. Цель задачи

Независимо установить:

1. Корректность реализации новой оснастки.
2. Безопасность сохранения и использования API-ключей.
3. Качество и достаточность существующих тестов.
4. Отсутствие регрессий существующих подсистем.
5. Причину ранее возникшего FAIL в тестовом барьере RT-002/S2.
6. Возможность безопасной подготовки объединённого результата к публикации.

Codex должен самостоятельно оценить архитектуру, а не формально подтвердить выводы WEB40.

При обнаружении дефектов определить первопричину, воспроизвести её и выполнить адресное исправление в разрешённом scope.

## 4. Исходные материалы

Кандидат:

`M:\GitHub\ag_llm_external_api_web40`

Отчёт автора:

`reports/CHATGPT-WUA-EXTERNAL-API-UI-20261130-001/report.md`

Манифест:

`reports/CHATGPT-WUA-EXTERNAL-API-UI-20261130-001/manifest.json`

Локальные доказательства:

`M:\GitHub\ag_llm\_ultra_agent_test\WEB40_API_BUTTON_20261130`

В частности:

- combined-python.log
- combined-ui.log
- coverage-audit.log
- H53_review.md
- source.zip

Предыдущая диагностика Codex:

`reports/CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001/`

HISTORY ID: `H-CODEX-000053`.

Не изменять исходный отчёт H53 и его исторические доказательства.

## 5. WORKSPACE-ISOLATION-01

Существующий кандидат WEB40 считать неизменяемым входным источником проверки.

Перед началом:

- Снять точный staged diff.
- Зафиксировать HEAD, Git index, рабочее дерево и хеши входных файлов.
- Проверить манифест автора.
- Зафиксировать отсутствие незастейдженных изменений либо описать обнаруженное.

Для исполнения создать изолированную копию внутри:

`M:\GitHub\ag_llm\_ultra_agent_test\CODEX_EXTERNAL_API_REVIEW_20261130`

Не переключать ветки основного рабочего каталога.

Не изменять напрямую staged-кандидат WEB40.

Все исправления выполнять в собственной изолированной копии, возвращая проверяемый patch/diff координатору.

Разделить TEMP, APPDATA, LOCALAPPDATA, тестовые настройки и хранилища.

Не использовать действующие пользовательские API-ключи.

## 6. REUSE CHECK

Проверить существующие механизмы:

| Модуль | Назначение |
|---|---|
| `model_registry.py` | Единый реестр моделей |
| `web_alarm/model_cards.py` | Карточки, профили, настройки и статусы |
| `web_alarm/ui.py` | Интерфейс EVM |
| `web_alarm/server.py` | HTTP-маршруты и права доступа |
| `web_alarm/ultra_connections.py` | Общий каталог подключений |
| `web_alarm/external_api_secrets.py` | Windows DPAPI |
| `web_alarm/ordinary_provider.py` | Маршрутизация обычного чата |
| `web_alarm/standard_live.py` | Действующие разрешения GigaChat |
| `gigachat_runtime.py` | Provider runtime |
| `gigachat_transport.py` | Действующий транспорт |
| `ultra_budget_policy.py` | Политика ограничений бюджета |
| `provider_accounting.py` | Учёт использования |
| `test_rt002_s2_budget_policy.py` | Контракт и барьер S2 |

Установить отсутствие дублирования реестров, параллельного чата, обходных механизмов допуска и независимых источников статусов.

Выявленные архитектурные проблемы описать с точными адресами и обоснованием.

Не создавать новый транспорт Cloud.ru в рамках этой проверки.

## 7. Независимая проверка интерфейса

Проверить следующие сценарии:

| ID | Проверка |
|---|---|
| UI01 | Кнопка «Добавить API» доступна в существующей колонке API |
| UI02 | Открытие формы без изменения настроек |
| UI03 | Закрытие формы без сохранения |
| UI04 | Маскированный ввод ключа |
| UI05 | Очистка поля ключа после сохранения и отмены |
| UI06 | Корректная обработка отказов сервера |
| UI07 | Блокировка повторной отправки формы |
| UI08 | Сохранение подключения |
| UI09 | Появление седьмой карточки |
| UI10 | Восстановление формы после перезапуска |
| UI11 | Замена ключа |
| UI12 | Удаление с подтверждением |
| UI13 | Сохранение существующих шести моделей |
| UI14 | Избранное и порядок карточек |
| UI15 | Отсутствие ложного статуса готовности к генерации |
| UI16 | Отображение ошибок повреждённого профиля |
| UI17 | Поведение в STANDARD и TEST |
| UI18 | Компактность и доступность формы в реальном браузере |

Физический GUI действующей Studio не использовать без отдельного разрешения.

Допустима автоматизация изолированного Chromium/браузерного стенда с синтетическим ключом.

Если браузерная проверка недоступна, указать NOT RUN и точные ограничения.

## 8. Безопасность секретных данных

Провести adversarial analysis.

Обязательно проверить:

- Отсутствие ключа в открытых JSON-файлах.
- Отсутствие ключа в ответах HTTP.
- Отсутствие ключа в RAW, истории, логах и диагностике.
- Отсутствие ключа в localStorage/sessionStorage.
- Маскирование поля ввода.
- Отсутствие API-маршрута получения сохранённого секрета.
- Защиту Windows DPAPI с привязкой к пользователю.
- Обработку повреждённого зашифрованного файла.
- Отсутствие plaintext fallback при отказе DPAPI.
- Безопасность временных и осиротевших защищённых файлов.
- Поведение при прерванной записи и аварийном завершении процесса.
- Права доступа к каталогу хранения.
- Junction/reparse-point и подмену путей в рамках применимой threat model.
- Поведение при повреждённых credential_id и schema.
- Сохранность старого ключа при неуспешной ротации.
- Корректность удаления ключа и сообщения о неудачной очистке.

Не объявлять DPAPI защитой от любого процесса, работающего под той же Windows-учётной записью.

Проверить границы реально обеспечиваемой защиты.

Использовать исключительно синтетические ключи.

## 9. HTTP и разграничение полномочий

Проверить существующий маршрут:

`/ultra/model-cards/external-api`

Проверить:

- Origin.
- Host.
- Sec-Fetch-Site.
- Локальную write-capability.
- Неверный и отсутствующий токен разрешения.
- Недопустимые методы.
- Повреждённые JSON-запросы.
- Неизвестные поля.
- Ограничения размеров входных данных.
- Подмену URL провайдера.
- Конфликт ревизий.
- Одновременное изменение профиля из разных окон.

Особое требование: сохранение конфигурации не должно автоматически выдавать право на генерацию, даже при прямом обращении к серверу в обход интерфейса.

## 10. Независимая проверка общего каталога

Проверить, что:

- Cloud.ru не подменяет встроенный Sber GigaChat.
- Новый provider_model_id сохраняет точную идентичность.
- Карточка не допускается к отправке сообщения.
- Попытка включить генерацию через существующий EVM API отклоняется.
- Попытка диагностической генерации отклоняется.
- Общий чат не получает новый доступный исполнительный маршрут.
- Агентская система не получает дополнительные полномочия.
- Client Bridge продолжает использовать прежние механизмы.
- Сохранённые локальные карточки, избранное и настройки не повреждаются.

Не считать отсутствие новой модели в рабочем селекторе чата дефектом этого конфигурационного этапа: реальный транспорт пока не реализован.

## 11. Диагностика RT-002/S2

На предыдущей ревизии:

`05496e32c5f18c80290240f080cddb6363f8cf1d`

Зафиксирован FAIL GitHub Actions:

- Run ID: `46305856800`
- Job ID: `141480896018`
- Job: windows-offline.
- Step: S2 FULL 73-case guarded offline gate.
- Результат: 72 PASS / 1 FAIL.

Упавший тест:

`IsolationTests.test_no_production_module_imports_the_policy_yet`

Файл:

`test_rt002_s2_budget_policy.py`

Ошибка связана с обнаружением цепочек импортов production-модулей, включая compressor_runtime.

Официальный источник:

https://github.com/maxrus82gm-svg/ag_llm/actions/runs/46305856800

Связанный прежний открытый вопрос:

`FOLLOWUP-WUA-H41-S2-TCL-001`

Не считать ошибку автоматически новым дефектом оснастки внешних API.

## 12. Порядок устранения S2

1. Воспроизвести точный FAIL на исходной опубликованной ревизии.

2. Воспроизвести S2 на кандидате внешних API.

3. Вывести полный структурированный список `policy_import_audit()["issues"]`.

4. Установить первое изменение production import graph, приведшее к нарушению.

5. Сопоставить результат с актуальными решениями RT-002, H41/H42, H32 и предыдущими исправлениями.

6. Определить класс проблемы:

   - Реальное нарушение изоляции.
   - Изменение допустимой архитектуры.
   - Устаревший тестовый oracle.
   - Ошибка инвентаризации импортов.
   - Недостаточность evidence.

7. Исправить только доказанную первопричину.

8. Подтвердить исправление полным S2 FULL.

Запрещено:

- Отключать упавший тест.
- Переводить его в SKIP или expected failure ради зелёного CI.
- Удалять проверяемые импорты из инвентаризации без доказательства.
- Добавлять широкие исключения или безусловные allowlist.
- Ослаблять бюджетные ограничения.
- Подменять pinned guards.
- Обходить действующие разрешения на платные запросы.

Если необходима архитектурная правка production-модулей за пределами разрешённого scope, остановиться и представить координатору точный diff-проект и обоснование.

## 13. Обязательные негативные контроли

В отдельной одноразовой копии проверить способность тестов обнаруживать искусственно внесённые нарушения:

| ID | Мутация |
|---|---|
| N01 | Обход write-capability |
| N02 | Сохранение секрета открытым текстом |
| N03 | Возврат секрета в HTTP-ответе |
| N04 | Игнорирование конфликта ревизий |
| N05 | Потеря старого ключа при сбое ротации |
| N06 | Автоматическое разрешение генерации |
| N07 | Подмена адреса провайдера |
| N08 | Искусственное нарушение S2 import boundary |

Каждый контроль должен воспроизвести ожидаемый RED по соответствующему oracle.

После проверки восстановить исходное состояние одноразовой копии либо сохранить её отдельно как evidence.

Не применять мутации в рабочем кандидате WEB40.

## 14. Обязательные тестовые группы

TEST-REGISTRY-01 обязателен.

Основные проверки:

- `test_web_alarm_external_api`
- `test_web_alarm_model_cards`
- `test_web_alarm_ultra_connections`
- `test_web_alarm_evm_ui.js`
- `test_web_alarm_ultra_chat_ui.js`
- `test_web_alarm_operator_ui.js`
- `test_web_alarm_colibri_bridge_transport.ReadOnlyCatalogTests`
- `test_web_alarm_colibri_standard_wiring.StandardWiringTests`
- `test_web_alarm_ordinary_application`
- `test_web_alarm_agent_chat.AgentChatTests`

Исторические системные барьеры:

- S1 — предусмотренный профилем обязательный объём.
- S2 FULL — 73 случая исходного манифеста.
- D8 и соответствующие safety negatives.
- STANDARD OFFLINE.
- Применимые проверки изоляции STANDARD/TEST.

Проверить действующие CI-селекторы и соответствие фактическому набору тестов.

Не повторять неизменённые ранее независимо подтверждённые проверки без основания.

Однако результаты WEB40 являются авторскими и не заменяют независимую проверку нового кода.

Для S1 FULL при отсутствии pinned RAW честно фиксировать NOT RUN; source-only не выдавать за FULL.

Сохранять отдельные counts для каждого запуска, исключая двойной учёт.

## 15. Матрица обязательного чтения

| Документ / источник | Раздел | Цель и объём |
|---|---|---|
| №08 Старт | Маршрут Codex | Обязательный вход |
| Персональный №000 Codex | БЛОК 1, полномочия | Текущая TASK и ограничения |
| Общий №000 | DOC-OWNER-TASK-ASSIGN-01 | Назначение и сдача |
| №07 | Форма сдачи и independent verdict | Полностью применимые формы |
| №18 | WORKSPACE-ISOLATION-01, LOCAL-PLAN-01, finish | Полностью указанные правила |
| №34 | Актуальное состояние | Текущая часть |
| №40 | Пересечения направлений | Актуальные записи |
| №05 | OPEN/FOLLOWUP | Связанные API, S2, Bridge, RT-002 |
| №36 | Архитектура тестирования | Применимые инварианты |
| №36.1 | TEST-COLLAB-01, TEST-SCOPE-01, TEST-REGISTRY-01 | Обязательные требования |
| №36.2 | Web Alarm Workspace | Соответствующие группы тестов |
| №36.4 | Реестр тестов | Затронутые записи и зависимости |
| Отчёт WEB40 | External API | Полностью, включая manifest |
| H41/H42, H32 | S2 и import isolation | Адресные отчёты и решения |
| H53 | Bridge recovery | Сохранить результат и границы |
| CI 46305856800 | S2 FAIL | Полный релевантный журнал |

## 16. Write scope

Все изменения — только в собственной изолированной копии.

Разрешённые файлы для адресного исправления дефектов оснастки:

- `model_registry.py`
- `web_alarm/model_cards.py`
- `web_alarm/external_api_secrets.py`
- `web_alarm/server.py`
- `web_alarm/ui.py`
- `web_alarm/ultra_connections.py`
- `test_web_alarm_external_api.py`
- `test_web_alarm_evm_ui.js`

Для S2:

- `test_rt002_s2_budget_policy.py` — только доказанное исправление oracle, сохраняющее исходные safety-инварианты.

При необходимости изменения production-модулей бюджетной системы — представить отдельный согласуемый scope.

Допустимы новые task-local тесты и scripts внутри отчётного пакета.

Не создавать новый самостоятельный документ в пользовательской документации или новые узлы Obsidian.

Не изменять общие документы №05/06/34/36.4/40 самостоятельно: подготовить точные SHARED DOC DELTA для координатора.

Штатная авторская регистрация и finish выполняются по действующему регламенту.

## 17. Запрещённые действия

- Реальные запросы к Cloud.ru.
- Реальные запросы к Sber GigaChat.
- Использование ключей владельца.
- Расход денежных средств.
- Запуск генерации реальными моделями.
- Запуск, остановка или перезапуск действующей Studio, Client и Manager.
- Изменение рабочих настроек или истории.
- Изменение репозитория local_LLM.
- Изменение контракта Bridge v1.
- Реализация восстановления Bridge в рамках этой TASK.
- Снятие LIVE HOLD агентской системы.
- Самостоятельный commit, push, merge, rebase или force-push.
- Изменение staged-кандидата WEB40.
- Очистка чужих рабочих каталогов.

## 18. Отчётность и evidence

Основной отчёт:

`reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/report.md`

Временный пакет передачи:

`reports/_transfer/Codex/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/`

Предоставить:

- Исходные HEAD и хеши проверенного кандидата.
- Подтверждение неизменности входного staged diff.
- Независимый инженерный verdict по исходной оснастке.
- Таблицу UI01–UI18.
- Результаты проверки секретов и серверных разрешений.
- Полную диагностику S2.
- Адресный patch при обнаружении дефектов.
- Отдельную авторскую оценку собственных исправлений.
- Матрицу негативных контролей N01–N08.
- Команды, среду, exit codes, PASS/FAIL/SKIP/ERROR/NOT RUN.
- Manifest SHA-256.
- Registry delta для №36.4.
- DOC IMPACT для №05/06/34/40.
- Остаточные риски и необходимые разрешения.
- Рекомендацию о готовности кандидата к публикации.

Не включать секреты, содержимое рабочих чатов или данные действующих пользователей.

## 19. Критерии RESULT READY

Для успешного технического результата необходимо:

1. Независимо проверить исходную оснастку WEB40.
2. Подтвердить безопасность конфигурационного этапа.
3. Воспроизвести и объяснить существующую ошибку S2.
4. Устранить доказанный дефект в разрешённых границах либо обосновать BLOCKED.
5. Получить требуемые результаты адресных регрессионных тестов.
6. Подтвердить качество тестов негативными контролями.
7. Подготовить проверяемый итоговый пакет.

Раздельно указать:

- INDEPENDENT REVIEW OF WEB40 CANDIDATE.
- AUTHOR VERDICT OF CODEX FIXES.
- S2 GATE.
- MERGE READINESS.
- LIVE HOLD.

Собственные исправления Codex требуют последующей независимой проверки WEB40.

После готовности полного доступного пакета выполнить штатный finish при любом документированном исходе.

Не удерживать БЛОК 1 в ожидании внешней приёмки.

## 20. NEXT

После сдачи:

1. WEB40 проверяет выводы Codex и предложенные исправления.
2. Формируется единый итоговый кандидат.
3. Выполняется адресный GitHub Windows CI.
4. Актуализируются документация и накопительный реестр тестов.
5. Координатор оформляет согласованную атомарную публикацию в GPT.
6. Владелец получает точный SHA и сигнал MERGE-SIGNAL-01.

Следующий функциональный этап — получение каталога Cloud.ru и подключение полноценного OpenAI-совместимого транспорта к общему Chat/Turn.

Реальное подключение и генерация — исключительно после отдельного OWNER GO.

LIVE HOLD сохраняется.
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
