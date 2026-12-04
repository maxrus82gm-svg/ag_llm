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
7. Для каждой технической TASK проверить два неизменных launcher: Start_WebAlarm_Standard.cmd (штатный STANDARD) и Start_WebAlarm_Test.cmd (разрешённый изолированный TEST с TASK ID/целью). Проверить target/root, fail-closed и отсутствие влияния на STANDARD; при недоказанном восстановлении RESTORE_BLOCKED, без ложного зелёного. Не ослаблять backup/rollback или безопасность данных. №18 → DOC-WUA-LAUNCH-01.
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
БЛОК 1 — ПОСТАНОВКА ЗАДАЧИ CODEX
NEUROPOLIS / STUDIO | WEB_45 | 04.12.2026

TASK ID: `CODEX-WUA-CHAT-STORAGE-REGRESSION-20261204-001`

ID предложен WEB_45; перед назначением сверить с действующим реестром.
Статус: NEXT / к исполнению после штатного назначения.
Основание: независимая приёмка H64 (H-CODEX-000064).
Предыдущая задача: CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001 — PARTIAL.

1. ЦЕЛЬ
Устранить два независимо воспроизведённых регрессионных дефекта выбора папки хранения чатов. Сохранить существующую архитектуру хранилища, историю и результаты H64. Не повторять разработку стабилизации чата с нуля.

2. ДЕФЕКТЫ
D1. После смены папки хранения ранее созданные личные чаты ошибочно отображаются в Workspace. Файлы остаются на прежнем месте, но логическая категория нарушается.
D2. После смены папки прежний контейнер личных чатов теряет защиту: становится возможным архивировать контейнер целиком, хотя ранее операция была запрещена.
Оба дефекта обнаружены независимыми тестами WEB_45. Общий источник предполагается; подтвердить по коду. Не считать гипотезу доказанной первопричиной.

3. ВХОДНЫЕ МАТЕРИАЛЫ
Репозиторий Studio по последней приёмке: maxrus82gm-svg/ag_llm (M:\GitHub\ag_llm). Рабочая ветка WEB_45: GPT; main — эталон. Перед началом сверить актуальные HEAD, назначение ветки и карточку задачи. Не использовать старое указание local_LLM/GPT_2_local из передачи контекста как адрес Studio без сверки.
Кандидат H64: 56a00d4cdafb2a68408008d2dcb7f428575ac769.
Независимые тесты WEB_45, коммит №749:
https://github.com/maxrus82gm-svg/ag_llm/commit/a63daa99e8e2dbfb38223f0dfd2f872cbf85be16
Отчёт и актуализация реестра, коммит №751:
https://github.com/maxrus82gm-svg/ag_llm/blob/600fe1dea599c98c423be86bab9e988da077eca8/reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/review_web45.md
Windows CI: https://github.com/maxrus82gm-svg/ag_llm/actions/runs/47395384027
По итоговому сообщению WEB_45: 171 PASS, два выявленных дефекта, отрицательный контроль сетевой изоляции PASS; пакет 49/49, исходники и зависимости 43/43. Использовать готовые тесты, сверить конкретные селекторы и evidence по указанным материалам. Не загружать весь архив отчётов.

4. ТРЕБОВАНИЯ К ИСПРАВЛЕНИЮ
- Личные чаты из прежних папок остаются личными; настоящие Workspace сохраняют свою категорию. Классификация не должна зависеть исключительно от совпадения пути с текущей выбранной папкой.
- Защита прежних контейнеров личных чатов от архивирования целиком сохраняется после смены пути, включая серверную проверку там, где выполняется операция. Не ограничиваться скрытием кнопки в UI.
- Новые чаты сохраняются в выбранной папке. Старые доступны по прежним путям, без скрытого переноса, удаления, дублирования или перезаписи истории. Проверить повторный запуск Studio и повторную смену папки.
- Сохранить штатные операции с отдельными чатами и Workspace в пределах существующих правил. Не вводить новые искусственные ограничения.
- Использовать существующий реестр хранилищ, не создавать второе хранилище, отдельное ядро чата или альтернативную историю. Не менять боевой профиль, binding, ярлыки и посторонние настройки.

5. ТЕСТИРОВАНИЕ И КРИТЕРИИ СДАЧИ
- Найти два постоянных регрессионных теста WEB_45 из №749. Зафиксировать исходный FAIL на соответствующем коде либо сослаться на достаточное существующее evidence с SHA; после исправления получить адресный PASS обоих тестов.
- Проверить старую и новую папки, повторный запуск, сохранение категорий личных чатов и Workspace, защиту старых личных контейнеров и сохранность истории. Доработать действующие тесты при выявленном пробеле, не ослабляя проверки ради PASS.
- Запустить затронутые регрессионные наборы. Не повторять механически все дорогостоящие REAL/CI-испытания H64: использовать пригодные доказательства согласно №36.1 и №36.4, п. 2–3. Фактически не выполненные проверки обозначить NOT RUN; независимую приёмку не подменять авторской.
- Использовать изолированное тестовое окружение; не запускать/останавливать боевые модели и не выполнять внешние генерации без требуемого разрешения.
- Накопительные тесты сохранять, дополнять, исправлять. Удалять только при доказанной ненужности и с обоснованием. Временные отчёты, логи и необходимые доказательства передать через reports/_transfer по регламенту; исключить боевые секреты и лишние приватные данные. Не удалять пакет до завершения обработки независимым проверяющим и фиксации результатов, SHA и ссылок.

6. ГРАНИЦЫ И СДАЧА
Физическая остановка генерации, первопричина исходного обрыва на 257-м SSE-событии, фактическая скорость токенов/с и REAL-отправка GigaChat 4 остаются отдельными открытыми направлениями H64. Не включать их в текущую узкую задачу без необходимости для исправления D1/D2 и согласования расширения объёма. Не объявлять их закрытыми.
Перед работой прочитать действующий старт и обязательные ссылки, включая №36.4, п. 2–3; проверить реестр и ограничения. GitHub First, рабочая ветка по действующему регламенту, merge выполняет владелец. Desktop Commander со стороны WEB — только по прямому разрешению. Новых блокировок не вводить.
Сдать компактный отчёт: причина дефектов, изменённые файлы, Test ID/селекторы, Source/Test SHA, команды, результаты и exit codes, ссылки на evidence, оставшиеся риски и статус. Обновить действующий реестр тестов. Штатный finish — с readback HISTORY ID, переносом в БЛОК 1.1 и освобождением БЛОКА 1; вручную не закрывать. Передать на независимую адресную приёмку WEB.

КРИТЕРИЙ РЕЗУЛЬТАТА: D1 и D2 исправлены, оба регрессионных теста PASS, существующая история и штатные операции сохранены, результаты доступны для проверки. До независимой приёмки существующий статус ожидания merge не считать снятым.

Примечание WEB_45: это проект постановки по итогам текущего диалога, а не подтверждение назначения задачи. Полные отчёты заново не загружались, актуальный регламент и свободность ID не перепроверялись; указанные результаты и ссылки взяты из уже озвученной приёмки. Репозиторий не изменялся.
###### ▲ КОНЕЦ ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:END

---

# БЛОК 1.1 — ПОСЛЕДНЯЯ СДАННАЯ ЗАДАЧА

###### ▼ НАЧАЛО КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:BEGIN
**SUBMITTED / REVIEW PENDING** · TASK ID `CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001` · перенесено 2026-12-04 · SHA-256 копии `2c23657cea77424baf07c97884b71d9fd0c8282ceb9a9e5b61d680ed77cae72a` · CHAT-ONLY AMENDMENT: нет · снимок `reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/handoff_task.md` · отчёт `reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/report.md` · HISTORY ID `H-CODEX-000064` · запись `reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/task_record.json`

**TASK ID:** `CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001`

**Название:** Стабилизация обычного чата
Neuropolis Studio по результатам REAL UX.

Версия: 1.0.
Дата: 04.12.2026.
Исполнитель: Codex 007.
Координатор: WEB44.
Репозиторий: M:\GitHub\ag_llm.
PRIMARY PROFILE: №36.2.
Integration ID: WUA-COLIBRI-BRIDGE-001/MVP1.

## 1. Основание

Реальные пользовательские испытания владельца
и диагностика WEB44 от 04.12.2026.

Предыдущая задача:
CODEX-WUA-LIVE-TRANSPORT-20261204-001

HISTORY ID: H-CODEX-000063.

Действующие решения владельца:

OWNER-DEC-WUA-LIVE-TRANSPORT-20261204-001
OWNER-DEC-TEMP-BLOCK-20261204-001

TEMP-BLOCK-01 — ACTIVE / PERMANENT.

## 2. Предварительные проверки

Studio main:
871c3fe5dc0487c4fe8c6cd836233e2a060334aa

Studio GPT №748:
f21b2b1ee2d30350ca7d1d7733f6dda52c22f99a

BLOCK-READ: PASS.

Блокировка.md blob SHA:
e1e605030e52d30ea808e48356fa2f074d6a2d6f

Записи опубликованного реестра:
LEGACY-LIVE-01 — REMOVE PENDING.
LEGACY-CAPACITY-01 — REMOVE PENDING.
LEGACY-H62-DIALOG-01 — REVIEW / REMOVE PENDING.
LEGACY-WAPI-01 — REVIEW OPEN.

По проверке H63 первые три ограничения
в штатном локальном Send устранены.
Документальная актуализация ещё OPEN.

TASK-PREP-READ:
№08/000/07 и карточка Codex проверены.

Опубликованный БЛОК 1: WAITING.

LOCAL-PLAN-01: PASS.
PLAN_READ: 04.12.2026 22:14:50 +05:00.
Exit code: 0.

PLAN_SHA256:
bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0

Оба направления MVP1 — IN_PROGRESS.

Повторить BLOCK-READ перед исполнением
и при сдаче.

## 3. Исходные результаты REAL

H63: два успешных ответа локальной CPU LLM.

Владелец дополнительно проверил CUDA:
Qwen3.6-35B-A3B, Server77, slot 1.

Два коротких запроса — SUCCEEDED.

Третий длинный запрос — UNKNOWN.

Client Bridge journal:

request_id:
3fca66e93d368efcc3db6b24883ec1b9

created_at: 2026-12-04T17:07:12.395Z
terminal_at: 2026-12-04T17:07:36.295Z
last_sequence: 257
cancel_intent: 1
error: cancel_not_confirmed
upstream_code: stream_cancelled

Длительность: около 23,9 секунды.

Причина отмены пока UNKNOWN.
Не считать тайм-аут доказанной причиной.

Данные получены WEB44 через
read-only диагностику Desktop Commander.

## 4. UX-01 — название чата

После переименования чата в LLM
и подтверждения Enter его название
в боковой панели заменяется статусом
«Нет сообщений» или датой «Сегодня».

Исправить разделение:

- Название чата.
- Время последнего сообщения.
- Состояние диалога.

Название сохраняется при обновлении,
отправке сообщения и переключении чатов.

Проверить ручное и автоматическое
именование без взаимной перезаписи.

## 5. UX-02 — поле ввода

После принятия сообщения оно остаётся
в поле ввода, хотя уже появилось в истории.

После подтверждённого принятия запроса
очищать соответствующий отправленный текст.

Не стирать новый текст, который пользователь
начал вводить во время генерации.

При отказе до принятия сохранять черновик.

При UNKNOWN не дублировать отправку.

## 6. UX-03 — прокрутка

Исправить неработающую прокрутку
области сообщений.

При поступлении текста автоматически
прокручивать вниз, если пользователь
находится в конце переписки.

Если пользователь читает старые сообщения,
не возвращать его принудительно вниз.

Проверить длинные ответы, изменение размеров
окна и переключение диалогов.

## 7. STREAM-01 — потоковая генерация

Обеспечить настоящую потоковую выдачу
в обычном чате Studio.

Bridge уже передаёт SSE-события.
Studio имеет on_event, durable batches
и механизм опроса прогресса.

REUSE CHECK:
проверить существующую цепочку целиком.

Client -> Bridge -> Studio transport ->
Turn journal -> progress API -> UI.

Не создавать второй транспорт.

Не имитировать поток постепенным
появлением уже готового ответа.

Раздельно отображать:
- Рассуждения модели, если они передаются.
- Основной ответ.
- Текущее состояние генерации.

Первый полученный фрагмент должен
отображаться до завершения Turn.

## 8. STREAM-02 — прерывание длинного ответа

Воспроизвести обнаруженный REAL дефект.

Исследовать:
- Инициатора cancel_intent.
- Тайм-ауты.
- Ограничения количества событий.
- Размеры пакетов и журнала.
- Обработку durable batches.
- Прерывание транспортного соединения.
- Подтверждение завершения и отмены.

Особое внимание:
257 событий и 23,9 секунды
в зафиксированном запросе.

Это диагностические признаки,
а не установленная первопричина.

Устранять именно найденную причину.

Не вводить искусственные ограничения
длины генерации ради прохождения тестов.

Сохранить реальные протокольные
и ресурсные ограничения.

При пользовательской отмене отображать
фактически подтверждённый результат.

## 9. STORAGE-01 — сохранение ответов

После переключения на другой чат
и возвращения длинный незавершённый
ответ исчезает.

Остаётся «Ответ не сохранён».

Использовать существующие:
Turn / RAW / Run Store / chat storage.

Автоматически сохранять поступающие
фрагменты в существующем хранилище.

Восстанавливать полученный текст при:
- Переключении чатов.
- Обновлении страницы.
- Повторном открытии диалога.
- Перезапуске Studio.

Незавершённый ответ сохранять
с его фактическим статусом.

Не выдавать UNKNOWN или частичный ответ
за успешно завершённую генерацию.

Не включать неподтверждённый ответ
в контекст следующего запроса без
согласованной штатной семантики.

Переключение чатов не должно само
инициировать отмену генерации.

Не создавать второе хранилище.

## 10. STATS-01 — статистика генерации

Отображать доступные фактические данные:

- Название модели.
- Manager / slot.
- CPU или CUDA.
- Время до первого токена.
- Продолжительность генерации.
- Количество токенов.
- Скорость генерации, ток/с.

Переиспользовать telemetry Client.

Не подменять отсутствующие значения
выдуманными числами или нулями.

Не смешивать среднюю скорость модели
и скорость отдельного запроса.

Отсутствие статистики не должно
блокировать генерацию.

## 11. MODE-01 — ошибочная маркировка TEST

В реальном обычном чате ответы
локальной модели маркируются TEST.

Проверить соответствие фактического
режима и отображаемой маркировки.

STANDARD с реальной LLM — REAL.

Изолированные синтетические ответы —
TEST / OFFLINE по фактическому режиму.

Не переименовывать тестовые результаты
в REAL без подтверждённого происхождения.

Не изменять историческое происхождение
уже сохранённых ответов.

## 12. SETTINGS-01 — папка хранения чатов

Прямое требование владельца:
пользователь самостоятельно выбирает
местоположение хранения чатов.

В общих настройках Studio добавить:

«Папка хранения чатов»

- Текущий путь.
- Кнопка «Выбрать папку».
- Сохранение выбранного пути.

По умолчанию сохранить действующий путь:

%LOCALAPPDATA%\WebAlarmWorkspace

Использовать существующие механизмы
personal_chats, chat_workspaces,
WorkspaceRegistry и storage.

Добавить только необходимый параметр
расположения хранилища переписки.

Не переносить вместе с чатами credentials,
профили Client и остальные настройки.

Проверить доступность выбранной папки,
запись и восстановление после перезапуска.

Старые чаты не удалять и не переносить
автоматически.

Не добавлять экспорт, облачное хранение
или новую архитектуру резервного копирования.

Не менять реальное пользовательское
расположение в ходе программных тестов.

## 13. API-01 — серверный допуск GigaChat

В ходе REAL UX владелец обнаружил
повторное ограничение GigaChat
серверным допуском.

Исследовать:
ordinary_real_hold
_connection_state
_prepare_standard_turn
_open_standard_session
require_real
providerReason

Получить точный reason code.

Определить, является ли отказ:
- Старым искусственным ограничением.
- Ошибкой состояния подключения.
- Ошибкой восстановления разрешения.
- Действительной ошибкой авторизации.

Устранить искусственные ограничения
штатного обмена данными.

Не требовать лишнего отдельного
разрешения на каждый обычный Send.

Сохранить подлинную авторизацию,
credentials, TLS и учёт расходов.

Проверить REAL отправку через уже
настроенные рабочие GigaChat API.

Не восстанавливать удалённую владельцем
специальную карточку GigaChat 4.

Добавление GigaChat 4 через универсальную
карточку API — отдельная будущая TASK.

## 14. REUSE CHECK

Использовать существующие:

web_alarm/colibri_bridge_transport.py
web_alarm/colibri_turn.py
web_alarm/turn_service.py
web_alarm/ordinary_provider.py
web_alarm/ordinary_chat_bridge.py
web_alarm/chat_sidebar.py
web_alarm/ultra_chat.py
web_alarm/ui.py
web_alarm/standard_live.py
web_alarm/workspace_registry.py
web_alarm/storage_policy.py

Также существующие:
context_storage.py
run_store.py
единый реестр моделей и provider adapters.

Не переписывать архитектуру проекта.

## 15. READ SCOPE

№08/000/07.
№18 — применимые регламенты.
№34/40 — актуальная координация.
№36/36.1/36.2.
№36.4 — особенно пункты 2 и 3.
№36.5 — открытые проверки.
Блокировка.md — полностью.
H63 — отчёт, manifest и REAL evidence.

## 16. WRITE SCOPE

Файлы из REUSE CHECK, а также:

web_alarm/server.py
web_alarm/model_cards.py
web_alarm/launcher.py

Изменять только необходимые участки.

Разрешены затронутые тесты,
новые адресные регрессионные тесты,
отчёт и безопасный evidence.

Расширение scope обосновать отдельно.

Документация общего назначения READ_ONLY.
DOC IMPACT и дельты передать WEB44.

## 17. Обязательные испытания

OFFLINE RED/GREEN для каждого
подтверждённого дефекта.

REAL через обычный STANDARD:

1. Создание и переименование чата.
2. Короткий запрос к локальной LLM.
3. Длинный потоковый ответ.
4. Поток свыше 257 событий.
5. Переключение чата во время генерации.
6. Возвращение к генерирующему чату.
7. Восстановление частичного ответа.
8. Прокрутка длинной переписки.
9. Подтверждённая пользовательская отмена.
10. Повторное открытие истории.
11. Проверка статистики CPU/CUDA.
12. Проверка правильной маркировки REAL.
13. Проверка существующего GigaChat API.

Выбор папки проверить на изолированном
тестовом каталоге с пробелами и кириллицей.

Фактические результаты разделять:
OFFLINE / REAL / NOT RUN.

Испытания реальных моделей разрешены
владельцем. Не восстанавливать LIVE HOLD.

Не запускать и не перезапускать
боевые Manager без отдельных полномочий.

## 18. TEMP-BLOCK-01

Не вводить новые искусственные запреты
без предварительного синего запроса
и явного согласия владельца.

Не маскировать ограничения
под тестовые переключатели.

Найденные ограничения регистрировать.

Удаление подтверждать доказательствами.

Штатная безопасность сохраняется.

Не выполнять Git/GitHub, commit,
push и merge самостоятельно.

Не включать тестовый runtime,
credentials или пользовательскую
переписку в пакет публикации.

## 19. Отчёт и сдача

reports/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/report.md

Пакет:
reports/_transfer/Codex/CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001/

Включить результаты отдельно
по всем десяти направлениям.

Указать первопричины, изменения,
RED/GREEN, REAL evidence, команды,
exit codes и manifest SHA256.

Дельты:
№36.4
Блокировка.md
DOC IMPACT
OPEN / NEXT

Повторный BLOCK-READ при сдаче.

Самостоятельно выполнить штатный
finish после завершения доступного объёма.

python -B tools/task_slot_rotate.py finish --card "Документация/000_Задачи Codex.md" --task-id CODEX-WUA-CHAT-LIVE-STABILITY-20261204-001 --no-chat-amendment --apply

Проверить HISTORY ID, readback,
перенос в БЛОК 1.1 и освобождение БЛОКА 1.

Ручной перенос запрещён.
Независимой приёмки для finish не ждать.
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

**WEB44 / 03.12.2026 / H62:** H62 / #745: grant issue/revoke via native Windows owner confirmation; synthetic complete Turn; 210 independent OFFLINE executions PASS (65 Python +145 UI), manifest 52/52. [H62 review](../reports/CODEX-WUA-COLIBRI-M1-11-CHAT-ADMISSION-20261203-001/review_web44.md). Real capacity gate intentionally fail-closed; Colibri v1 lacks exact-instance occupancy/unresolved proof. M1-11 PARTIAL, LIVE HOLD. Adjacent RT002 S1 STATIC FAIL, not caused by H62 diff, separate OPEN. B1/B1.1 unchanged; no new assignment.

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
