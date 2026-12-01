# Оперативная карточка ChatGPT

**USER GO 04.11.2026 / история по ID:** порядок общего №000 и нового №18 имеет приоритет над старыми указаниями о полном №001. После итогового пакета исполнитель или пользователь запускает штатный `finish`: сохранение источников и HISTORY ID → проверка → перенос БЛОК 1 в 1.1. Номер и адрес записи видны в 1.1/протоколе; повтор не создаёт новый номер. Веб-координатор проверяет запись по этому ID и ведёт короткие индексы №001/05. Полные постановки в №001 больше не вставлять; последние десять строк не заменяют очередь всех OPEN. Для старой 1.1 без H-номера использовать точный TASK ID и протокол, не переписывать постановку.

**Роль:** назначенный пользователем ChatGPT планирует, независимо проверяет чужую работу и закрывает принятые TASK документально. Выбор релизной модели/режима остаётся у пользователя; процедура привязана к роли и доказательствам. Дата актуализации Правил: 27.10.2026. Технические БЛОКИ 1–4 ниже сохранены без изменения и относятся к своим TASK/датам, а не ко всем направлениям проекта.

## Рабочий порядок

1. Новый обычный чат начинает с актуального №08 «Обычный вход веб-планировщика» и выполняет его в полном обязательном объёме, включая общий №000 и LOCAL-PLAN-01; эта персональная карточка не заменяет маршрут. Перед новой TASK — TASK-PREP-READ по общему №000 → DOC-OWNER-TASK-ASSIGN-01. Сданную TASK искать также в БЛОКЕ 1.1. INDEPENDENT_PLAN сохраняет отдельный BLIND-START до обычного маршрута.
2. Новые инженерные задачи готовить только тремя видимыми блоками в чате по общему №000 → DOC-OWNER-TASK-ASSIGN-01 и форме №07. Назначение и запуск выполняет владелец штатным assign, не координатор. Прямое адресное поручение пользователем выполнить работу в текущем чате разрешает её в указанном scope, но не даёт права менять слот исполнителя. Действующую постановку не подменять новой TASK.
3. При сдаче установить TASK/digest/source, доступный пакет и публикацию; проверить scope, evidence и тестовые оракулы. Авторские результаты не выдавать за собственный независимый прогон. Недоступное назвать точно; LOCAL ONLY не назвать GitHub-верификацией.
4. Выдать независимый verdict с ревизией, объёмом и OPEN/NOT RUN. При собственной инженерной правке нужна отдельная независимая приёмка. Safe scratch-tests допустимы; постоянные code/tests/CI — только по прямому USER GO по DOC-ENGINEERING-ROLES-01@2.
5. При технической сдаче проверять дословную постановку в БЛОКЕ 1.1 (или в БЛОКЕ 1 при NO ROTATE) и published snapshot, а затем независимо выполнять OPS-REVIEW/OPS-CLOSE: №05/FOLLOWUP, №001/№06 с readback, №34/№40, БЛОКИ 2–4. БЛОК 1 может уже ждать новой задачи; 1.1 не стирать до следующего защищённого переноса. Документально закрывать и PARTIAL/REVISE/FAIL/BLOCKED с реальным verdict, не присваивая продуктовый PASS; при недоказанном архиве — DOC CLOSEOUT BLOCKED.
6. Риск описывать по форме №07 и правилу OPS-RISK; различать дефект, гипотезу и verification gap. У каждого риска owner/verifier/action/closure evidence. Не снимать gates по возрасту и не выдумывать вероятности.
7. Не накапливать истории в №34/08/40. Бюджет и loss-check — OPS-BUDGET; устойчивая текстовая навигация — OPS-LOCATOR. Архивы читать адресно; предыдущие записи не переписывать. При конфликте/неоднозначном адресе остановить зависимую часть.
8. Git-права проверяются отдельно: координатор работает в GPT в разрешённом scope, принятие GPT → main пользователем; локальным исполнителям эти права не передаются. Исторические записанные SHA/CI не проверяют нынешний HEAD. Безопасность живых данных, B2/WA4-R/EVM/paid/MCP freeze и режим launcher сохраняются.

**Формы:** №07 → TASK / REPORT / независимый verdict / closeout / риск / №34 / №40. **Нормативные владельцы:** №18 → DOC-CONTEXT-OPS-01, DOC-TASK-CLOSEOUT-OWNER-01, DOC-HISTORY-ACCESS-01, DOC-GIT-01, DOC-WUA-LAUNCH-01; №36.1 и профиль — тесты. Полные определения получать с requires, ссылка не заменяет прочитанный контракт.

**Предел этой редакции:** Правила исправлены по прямому поручению пользователя Astra/Codex; независимый PASS этой правке не присвоен. Исторические постановки и БЛОК 4 ниже не являются разрешением на самостоятельный новый этап.

# Задачи ChatGPT

Действующие общие правила — раздел «Рабочий порядок» выше и №18 → DOC-CONTEXT-OPS-01.

## Правила

Действующие общие правила — раздел «Рабочий порядок» выше и №18 → DOC-CONTEXT-OPS-01.

### Порядок ChatGPT: GitHub-first review и Remote Alarm

Действующие общие правила — раздел «Рабочий порядок» выше и №18 → DOC-CONTEXT-OPS-01.

[[000_Задачи для агента]]

# БЛОК 1 — ТЕКУЩАЯ ЗАДАЧА
---

###### ▼ НАЧАЛО ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:BEGIN
**TASK ID:** `ASTRA-WUA-COLIBRI-EVM-ARCH-20261201-001`
**Название:** Независимая архитектурная экспертиза подключения Neuropolis Studio — Client Bridge и унификации внешних API.
**Исполнитель:** Astra (персональный слот ChatGPT, `Документация/000_Задачи ChatGPT.md`).
**Источник:** распоряжение владельца от 01.12.2026; согласованная постановка WEB42. Прямое разрешение владельца на разовую запись именно этой задачи через штатный assign; запуск отдельно владельцем.
**Режим:** ANALYSIS ONLY. Чтение исходников, архитектурный анализ, план; без реализации.

### 1. Исходные материалы

- Studio: `maxrus82gm-svg/ag_llm`, GPT №722, `9e8c7df9fa87fed41fe39fb72fdeca72bf7e9347`.
- Colibri: `maxrus82gm-svg/local_LLM`, диагностированный №185, `1e416ec2020091e29e2d06f1558be3c376e62633`. Учесть изменения №186 в части BUSY и допуска генерации.
- Основной источник: документ Studio №36.5, §3.7–3.8, [точная опубликованная редакция №722](https://github.com/maxrus82gm-svg/ag_llm/blob/9e8c7df9fa87fed41fe39fb72fdeca72bf7e9347/Документация/36.5_Тактический%20регламент%20и%20чек-лист%20тестирования.md). Локальная копия может быть ещё на №721; получить именно опубликованную редакцию. Здесь собраны результаты обеих диагностик, измерения и точные адреса исходников.
- PRIMARY: WUA/Colibri Bridge и EVM; SECONDARY: общий селектор/Turn, безопасность и тесты. TASK_PREP_READ: №08/000/07 по GPT №722, LOCAL-PLAN-01 SHA256 `5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`; M1-11 LIVE HOLD. Старые незакрытые результаты и Codex TASK не подменять.

Не повторять проведённые проверки без инженерной необходимости. При противоречии самостоятельно исследовать соответствующий участок. Расширение чтения разрешено по обоснованной необходимости.

### 2. Проблемы и предлагаемые решения

**B1. Автоматическое переподключение Studio.** После перезапуска Client постоянный bridge_id сохраняется, origin и launch_identity меняются. Studio отклоняет сохранённую привязку. Предложение: разделить постоянное доверие и временную идентичность запуска. Безопасное автоматическое восстановление без ослабления ACL, авторизации и защиты активных запросов.
Исходники: `web_alarm/colibri_binding.py:115–217`, `web_alarm/colibri_bridge_transport.py:327–469`.

**B2. Блокирование каталога Client.** Сетевые запросы Manager выполняются под общей catalog_lock. Недоступный WORK Manager задерживает ответ на 15 секунд, Studio ожидает 3 секунды. Блокирование health воспроизведено. Предложение: сетевой сбор вне блокировки, атомарная публикация immutable snapshot, single-flight, частичная доступность Manager, контроль актуальности статусов. Источник: `Client_Ultra_LLM/bridge_runtime.py:357–409`.

**B3. Возможная стартовая гонка Discovery.** Discovery публикуется до начала обработки HTTP-запросов. Проверить необходимость изменения порядка запуска; причинная связь с первоначальным сбоем не подтверждена.

**E1. Дублирование настроек внешних API.** Cloud.ru использует отдельный конструктор и одиночную запись external_api. В результате блокируется добавление подключения, интерфейсы отличаются.
Решение владельца: развивать существующий штатный конструктор провайдеров, моделей и профилей. Перенести туда необходимые функции Cloud.ru с сохранением DPAPI, настроек и истории. После подтверждения эквивалентности удалить избыточную реализацию. Справочник шаблонов — отдельный инструмент управления данными, а не второй конструктор подключения.

**E2. Отключённые модели остаются в селекторе.** Необходимо согласовать enabled, availability и authorization между EVM и общим чатом.

**E3. Возможная потеря внешних моделей при восстановлении Bridge.** `ModelRegistryView(targets)` создаётся без внешних API-моделей. Найдено в коде, runtime NOT RUN.

Исходники E1–E3: `web_alarm/ui.py`, `web_alarm/model_cards.py`, `web_alarm/ordinary_provider.py`, `model_registry.py`. Точные диапазоны — №36.5 §3.8.

### 3. Требуемый результат

1. Оценить предложенные решения: принять, скорректировать либо предложить более надёжную альтернативу.
2. Определить зависимости, риски, возможные гонки и архитектурные противоречия.
3. Подготовить последовательный план реализации с разделением ответственности Studio и Colibri.
4. Определить необходимые адресные регрессионные тесты и критерии совместной приёмки.

REUSE CHECK: приоритет — переиспользование существующего кода, общего реестра моделей, провайдеров, профилей и механизма Turn/RAW/Run Store. Назвать конкретные сохраняемые механизмы, границы миграции, избыточные компоненты и обоснование изменений.
По возможности сохранить контракт Bridge v1.0.0, атомарный допуск Manager, BUSY, защиту секретов и отсутствие автоматического повтора отправленной генерации.

### 4. Ограничения

Read scope: адресные исходники и доказательства из №36.5 §3.7–3.8; дополнительные участки только при необходимости. Матрица чтения: №36.5 §3.7–3.8 — факты и решения владельца; указанные функции — проверка архитектуры; №36.1, №36.4 и Colibri №25 — адресный выбор действующих тестов и регрессий. Не повторять всю историю проекта.
Write scope: только итоговый пакет отчёта, указанный ниже; никаких программных правок.
Не изменять программный код, тесты, контракты, рабочие настройки, карточки других исполнителей и процессы. Не выполнять реальные генерации или платные API-запросы. Не проводить полный аудит нерелевантных подсистем. Не запускать повторные live-пробы или менять LOCAL-PLAN. GitHub First; Desktop Commander только при необходимом локальном сохранении отчёта. Не commit/push/merge самостоятельно.

### 5. Обязательное сохранение результата

Сохранить итоговый аналитический отчёт в репозитории Studio:
`M:\GitHub\ag_llm\reports\ASTRA-WUA-COLIBRI-EVM-ARCH-20261201-001\report.md`
Рядом сохранить `manifest.json` с версиями источников, перечнем исследованных файлов и статусом работы.

Отчёт должен быть компактным, но достаточным для постановки последующих задач исполнителям. Предпочтительный формат: выводы по B1–B3 и E1–E3, рекомендуемая архитектура, этапы реализации, риски и тестовая матрица. Явно различить подтверждённое, гипотезы и NOT RUN.
Текст в чате не заменяет файл отчёта. Подтвердить его фактическое сохранение и сообщить точный путь. WEB42 обеспечит последующую публикацию отчёта в GitHub по штатному регламенту.
DOC IMPACT: аналитический пакет, дальнейшие изменения №05/06/34/40/36.4–36.5 и общего плана — только по результату и соответствующим полномочиям координаторов.
RESULT READY: отчет и manifest действительно сохранены, решения и зависимости адресны, критерии регрессий понятны. Независимая приёмка и разрешение реализации остаются у владельца/координаторов.
**NEXT:** рассмотрение заключения владельцем и координаторами. Реализация только после отдельного согласования.
###### ▲ КОНЕЦ ЗАДАЧИ — строку-маркер не удалять · TASK-SLOT:BLOCK-1:END

---
# БЛОК 1.1 — ПОСЛЕДНЯЯ СДАННАЯ ЗАДАЧА

###### ▼ НАЧАЛО КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:BEGIN
**SUBMITTED / REVIEW PENDING** · TASK ID `CHATGPT-DOC-RT-20261010-001` · перенесено 2026-12-01 · SHA-256 копии `3e6adbfcb65989bef2220a558b6e6a692e6534d698099d0b5a5872c917d30235` · CHAT-ONLY AMENDMENT: нет · снимок `reports/CHATGPT-DOC-RT-20261010-001/handoff_task.md` · отчёт `reports/CHATGPT-DOC-RT-20261010-001/report.md` · HISTORY ID `H-CHATGPT-000028` · запись `reports/CHATGPT-DOC-RT-20261010-001/task_record.json`

**TASK ID:** `CHATGPT-DOC-RT-20261010-001`
**Название:** Внедрение утверждённой архитектуры Круглого стола по 28.1 v2.1
**TASK:** CHATGPT-DOC-RT-20261010-001 — Внедрение утверждённой архитектуры Круглого стола по 28.1 v2.1.
**Статус:** RESULT READY / AWAITING INDEPENDENT VERIFICATION — пользователь поручил ChatGPT 2026-10-10; документное исполнение закончено, independent PASS отсутствует. НЕ DONE/VERIFIED.
**ARCH CLASS:** Documentation Governance / Round Table / Planning Protocol.
**PRIMARY PROFILE:** 28_Круглый стол - протокол и текущий вопрос.md; **SECONDARY:** 18_Регламент сопровождения документации.md, 08_Старт.md, 33_Круглый стол - план исполнения.md.
**Источник утверждённой работы:** предложение Astra 28.1, редакция 2.1, опубликовано пользовательским коммитом 199 (HEAD перед стартом `74805da3f376fb4730b16b66d841cc29c9567985`). Принята архитектурная основа с четырьмя оговорками координатора: защита blind-route до 34/000, устранение противоречий Git, честная граница автоматизированного resolver, сохранение всех исходных артефактов.

## Scope / обязательный порядок

1. Проверить источник 28.1, 08/18/28/31/32/33/34/35 и персональные инструкции; зафиксировать исходную версию 33 до изменения. 31 и утверждённый Decision Record 32 — неизменны.
2. Внедрить `DOC-GIT-01`, `DOC-READ-01`, `DOC-VERSION-01`, `DOC-CHANGE-01` в 18, включая точный алгоритм записи G, impact, архив и report. Устранить старые разрешения локальным Claude/Codex на самостоятельный Git/GitHub в действующих постоянных инструкциях и новых TASK; исторические factual отчёты не переписывать.
3. В 08 добавить ранний спецмаршрут независимого планирования, владельцев Rule-ID, короткий нормативный routing/оглавления и зарегистрировать 28.1/33.1/33.2; действующие маршруты другого назначения сохранить.
4. В 28 оформить `RT-INDEPENDENCE-01`, `RT-INPUT-01`, `RT-ATTEST-01`, `RT-CLEANUP-01`; компактный Planning Input Manifest без чужих планов; сохранить историю аттестации и прежний 31.
5. В 33 оформить `PLAN-MODES-01`, `PLAN-SEAL-01`, `PLAN-RECONCILE-01`, `PLAN-APPROVAL-01`; создать ровно две постоянные модельно-нейтральные оболочки 33.1/33.2 в NOT_REQUESTED, без назначения участников. Итоговый 33 остаётся DRAFT, PLAN APPROVAL PENDING.
6. Исправить устаревшие CURRENT-указатели 32/35, не изменив ни одного утверждённого V-пункта; актуализировать 34 только адресной дельтой. Обеспечить сохранность версий и только разрешённые Obsidian links (33—33.1, 33—33.2), проверив прочие рёбра.
7. Проверить документные RULE refs/версии/оглавления/Graph/old-new drift механически где возможно; не выдавать planned resolver за implemented. Документация — не разрешение на runtime execution, Ultra/WA4 или независимую новую MODEL TASK.
8. Обновить только затронутые владельцы документации; сдать фактический отчёт, список commit SHA/файлов, рисков и NEXT. Старые БЛОКИ 2–3 текущей карточки сохранять без изменений; не выполнять ротацию с перезаписью незакрытого исторического результата.

**Границы:** только direct GitHub изменения согласованной документации, без Remote, локальных агентских запусков, изменений кода Ultra/Web Alarm, аудита платных моделей, удаления/очистки архивов. Если возникают неоднозначные права, несовпадение HEAD, недоступность доказательств или неполный архив — адресно фиксировать blocker. Документационный протокол — разрешён; PLAN APPROVAL и эксплуатационные TASK не разрешены.

## Factual result / handoff — 2026-10-10 (не независимая проверка)

- **GitHub baseline:** пользовательский №199 `74805da3f376fb4730b16b66d841cc29c9567985`; последовательная публикация документационного пакета **№200–215** в main. Полный диапазон сверять по GitHub, не предполагать неизменный HEAD при следующем входе.
- **Итог:** 4 общих правила `DOC-*` в 18, 4 `RT-*` в 28, 4 `PLAN-*` в 33; ранний BLIND-START в 08; RT-002 Planning Input Manifest без оперативного плана; два созданных A/B слота 33.1/33.2 в NOT_REQUESTED, без назначений. Синхронизированы CURRENT 32/35, 05/000/34, постоянные инструкции Claude/Codex. Исходная редакция 33 сохранена по commit 199 + blob/полный SHA-256 в 28 и 35.
- **Сохранность:** blob аттестованного 31 в исходном и новом HEAD совпал (`490a8fd06574731c2241375f929c796a17470995`); утверждённый Decision Record 32 не изменён; оперативная часть исходного 33 осталась байтово неизменной после добавления нормативной части; предшествующие БЛОКИ 2–3 моей карточки сохранены без изменений. Не выполнялись любые runtime/paid/model/agent/Remote действия.
- **Механические checks:** 12 Rule-ID — 12 единственных определений, contract 1, все `requires` разрешимы без циклов; обе оболочки в NOT_REQUESTED; штатные связи Graph 33↔33.1 и 33↔33.2, у 34 по-прежнему только уникальный сосед 05; проверены контрольные GitHub версии. Визуальный PASS окна Obsidian Graph **не проводился**; новый permission-aware resolver/validator **не написан** и не выдаётся за реализованный.
- **Нерешённое / риски:** для удаления архивов RT-002 не подтверждены retention/restore всех untracked `.ultra/audit`; нельзя гарантировать техническую слепоту при общей папке и истории чатов — ручной режим организационный; заявленный Rule-ID selector требует фактической адресной выдачи. PLAN APPROVAL 33 не получен, будущие планировщики не назначены, runtime/code untouched.
- **DOC IMPACT:** UPDATED — 18, 08, 28, 33, 33.1, 33.2, 32, 35, 34, 05, глобальный 000, постоянные указатели в персональных карточках Codex/Claude, настоящая карточка. NO CHANGE — 31 (заморожен), 29/29.1/30/30.1/31.1/31.2 (исторические evidence), 28.1 (экспертный источник), 01/11/13/19 (runtime/модельная архитектура не менялась), 20/21, 23/24/25, 04, 06, 14–16 (нет independently verified runtime result/нового контекста), код и тесты.
- **NEXT:** пользователь или назначенный независимый verifier проверяет GitHub diff и нормативную полноту, отсутствие утечек blind input и конфликтов статусов. При findings — correction по новой TASK/адресной согласованной правке. Только после принятой проверки фиксировать DONE/VERIFIED и безопасно ротировать БЛОКИ, **не стирая прежние БЛОКИ 2–3 с RC-6 Repair #1**. Отдельно можно вернуться к CODEX-ULTRA-151C и CLAUDE-WA-018 для независимой приёмки; их статус не менялся нашим нормативным PASS.

## Входная историческая пометка (сохранена из прежнего БЛОКА 1)

RC-6 Repair #1 ранее выполнен и перенесён в БЛОКИ 2–3; старый оперативный БЛОК 1 содержал ожидание re-verification RC-6 и запрет начинать WA4-E до его PASS. Эта запись — **историческая**, не актуальное состояние WA4-E по состоянию на 2026-10-10; текущие состояния проверяются по карточке Claude и профильным владельцам. Исторические БЛОКИ 2–3 не перезаписываются.
###### ▲ КОНЕЦ КОПИИ СДАННОЙ ЗАДАЧИ — заполняет только скрипт · TASK-SLOT:BLOCK-1.1:END

---
# БЛОК 2 — ПОСЛЕДНЯЯ ВЫПОЛНЕННАЯ ЗАДАЧА — ПОСТАНОВКА
---

**Статус постановки:** выполнена ChatGPT 2026-10-06; ожидает независимой re-verification.
**TASK:** CHATGPT-WA-008 / RC-6 — REPAIR #1.
**Baseline:** commit 159 / 26111c9e39f8b9de90f1b91b6a75b74bd0412e6d.
**Report:** Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6_REPAIR1/rc6_repair1_report.md.

# CHATGPT-WA-008 / RC-6 — REPAIR #1

**Status:** RESULT READY / AWAITING RE-VERIFICATION
**Executor:** ChatGPT / GPT-5.6 Sol
**Baseline at start:** commit 159 `26111c9e39f8b9de90f1b91b6a75b74bd0412e6d` (GitHub == local, clean tree).
**Independent verifier:** Claude Opus 5.5.
**Verdict entering repair:** VERIFICATION FAILED / REPAIR REQUIRED.
**WA4-E:** NOT STARTED / forbidden until fresh independent PASS.

## Scope

Repair only RC-6 defects B1–B5 found by the independent verifier, plus make F1/F2 semantics truthful without inventing a new global state machine or changing accepted RC-4 destructive semantics.

### B1 — settlement steals recovery focus forever
- Settlement must distinguish pending administrative work from historical completed fact.
- After ADOPT settlement is administratively complete and its microtask advances to VERIFIED, it remains history but must not capture top-level NEXT.
- ADOPT m1 VERIFIED + m2 ACTIVE => recover must target m2 and return truthful READY if all READY invariants hold.
- All microtasks VERIFIED => TASK_READY_TO_CLOSE, not FINISH_SETTLEMENT on historical m1.

### B2 — false READY after foreign claim appears
- READY proof for resolution-driven execution must inspect authoritative global RC-3 claim state for the resolution affected-target set, not task-local projection ownership only.
- Foreign owner present during final readiness proof => RECOVERY_BLOCKED.
- Same for primary and secondary affected targets.
- RC-6 remains read-only for readiness claim proof; WA4-E must later acquire/recheck authority before physical mutation.

### B3 — operation microtask != project current microtask
- Recovery decisions operate on the lifecycle state of `operation.microtask_id`, never substitute `position.current_status` from another microtask.
- Before any persistent settlement write, preflight that the operation microtask transition/interpretation is legal.
- No half-settlement: if lifecycle action is illegal, fail closed before mutation.
- Historical operation in an already VERIFIED microtask must not become executable because a later microtask is ACTIVE.

### B4 — own RC-4 effects incorrectly become stale
- Projection must align with `RollbackService._session_basis()` semantics.
- Before any own rollback effect, stale Resolver evidence may classify rollback as stale.
- After persistent own effects/touched target state (RC-4 statuses treated as touched, including RESTORED/APPLYING/FAILED), raw Resolver freshness alone must not classify the tracked session stale.
- Surface current persistent rollback state and let RC-4 `apply()` reconcile/resume from receipts/current bytes.
- Do not auto-close an interrupted rollback merely because its original evidence fingerprint changed due to its own effects.

### B5 — false READY with invalid restore point
- READY_FOR_EXECUTION requires a verified restore point for the actual execution microtask when it may mutate Workspace.
- `restore_point.status = NOT_VERIFIED` => never READY.
- If NOT_APPLICABLE is ever allowed, it must be mechanically limited to a genuinely non-mutating stage; do not assume it here.

## F1 policy — ABORT / RECOVERY_REQUIRED
- Do not invent a new global lifecycle transition in this repair.
- After ABORT, RECOVERY_REQUIRED is a truthful MANUAL PROJECT DECISION boundary.
- NEXT must not claim a mechanically unsupported 'new operation' path.
- If correctness requires a new global status/transition: STOP / DECISION REQUIRED.

## F2 policy — partial/failed rollback close
- If rollback has physical own effects and safe terminal correctness is not proved, do not auto-close/release claims.
- Return MANUAL_DECISION_REQUIRED or RECOVERY_BLOCKED and preserve ownership.
- Automatic close is allowed only for pre-effect stale/superseded/aborted cleanup with no in-flight fate and no destructive rollback effect begun.
- ABORT + in-flight may use RC-4 apply only to reconcile the already-started target effect; must not blindly continue untouched destructive targets after authority revocation.

## Truthful READY contract
Before any READY_FOR_EXECUTION prove at least:
- active TASK;
- no projection blocker;
- exact execution microtask;
- executable lifecycle status for that microtask;
- valid restore point for that microtask;
- recovery resolution (if any) remains current/fresh;
- operation belongs to that microtask;
- no unsafe/open rollback;
- no incompatible foreign ownership across affected targets;
- no pending settlement administrative work.

## Settlement ordering
PRE-PROVE -> WRITE SETTLEMENT -> WRITE MICRO LIFECYCLE -> RELEASE OWN CLAIM -> REBUILD PROJECTION.
Crash points must be replay-safe:
- before settlement: nothing written;
- after settlement before micro update: fresh process finishes once;
- after micro update before claim release: release-only;
- after release: settlement historical, not operational focus.

## Mandatory regression matrix
- B1-A ADOPT -> DONE -> VERIFIED -> next ACTIVE -> READY next micro.
- B1-B ADOPT -> all VERIFIED -> TASK_READY_TO_CLOSE.
- B2 primary foreign claim after RETRY re-arm -> second recover != READY.
- B2 secondary foreign claim same.
- B3-A old operation belongs VERIFIED m1 + m2 ACTIVE + RETRY -> never READY old op.
- B3-B same + ABORT -> no half-settlement write.
- B4 crash after first RESTORED before next target -> fresh recover resumes RC-4.
- B4 T_APPLYING write landed -> reconcile/no double write/continue.
- B4 T_APPLYING write not landed -> reconcile/single restore/continue.
- B4 VERIFIED + claims_released=false -> finish release only.
- B5 ACTIVE + corrupt restore point -> never READY.
- ADOPT crash after settlement before micro update -> fresh process finishes once.
- ABORT crash after settlement before RECOVERY_REQUIRED -> fresh process completes administrative closure, remains manual.
- settled + own claim active -> release-only.
- multiprocess RETRY readiness vs foreign acquire on primary and secondary target.

## Verification
Run at minimum:
- Repair #1 focused tests;
- existing RC-6 focused/concurrency/adversarial;
- Projection + concurrency;
- Resolver + concurrency;
- RC-3;
- RC-4 + concurrency;
- Server/CLI;
- full explicit `test_web_alarm_*.py`;
- `python -B -m compileall -q web_alarm`;
- `git diff --check`;
- independent adversarial pass.

All mutation/crash/concurrency tests use isolated temp storage. Live WEB-02 is read-only only, with before/after deterministic tree evidence.

## Out of scope / STOP
Do not implement WA4-E, WA4-A, WA4-O, WA4-R, Program scheduler, lease/heartbeat, OS transaction, or a new global microtask state machine.
If correctness requires a new global status/transition, fundamental RC-4 destructive lifecycle change, or Resolver ABORT semantic change: STOP / DECISION REQUIRED.

## Report / rotation
Create `rc6_repair1_report.md` in this task session.
After factual completion: Repair #1 task -> ChatGPT Block 2; factual result -> Block 3; Block 1 waiting; status only `RESULT READY / AWAITING RE-VERIFICATION`.
Do not write DONE/VERIFIED. Do not commit/push. WA4-E not started.

---
### СОХРАНЁННЫЙ ПРЕДЫДУЩИЙ RC-6 RECORD
Ниже сохранён предыдущий executor record до Repair #1. Он исторический и не подменяет текущий Repair result.

## PRIOR RC-6 EXECUTOR RECORD — PRE-REPAIR BLOCK 2 — ПОСЛЕДНЯЯ ВЫПОЛНЕННАЯ ЗАДАЧА — ПОСТАНОВКА
---

**Статус постановки:** выполнена ChatGPT 2026-10-06; ожидает независимой проверки.
**Связь:** полный factual result — БЛОК 3; детальный report — `Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6/rc6_report.md`.

TASK: CHATGPT-WA-008 — RC-6
Project-level Recovery Closure: bounded one-command recovery / resume orchestration

Статус: ACTIVE / IN PROGRESS
Исполнитель: ChatGPT / GPT-5.6 Sol

Baseline: фактический HEAD проверяется перед работой. На старте RC-6 локальный/GitHub HEAD = commit 156 `897d724b74843740ce2b936fcb6671106bb2dee0`.

0. Место в маршруте
RC-0→RC-1→RC-2→RC-3→RC-4→RC-5→RC-6→WA4-E→WA4-A→WA4-O→WA4-R.
RC-6 — последний Recovery Closure перед authoritative Executor.

1. Решение о scope
Старый план описывал RC-6 как minimal read-only project-level resume. Утверждённая в Chat TASK расширяет этот scope до bounded Recovery Coordinator, сохраняя исходную one-command resume цель как обязательное подмножество.
RC-6 может выполнять только уже разрешённые административные/recovery действия и доводить TASK до READY_FOR_EXECUTION. Он не выполняет normal Workspace mutation следующей operation — это WA4-E.

2. Главная цель
Один canonical entry `recover(task_id)` / `resume(task_id)` должен:
- прочитать authoritative state через RC-5 Projection;
- классифицировать recovery;
- выполнить максимум один механически безопасный recovery-step за итерацию;
- reread fresh Projection;
- повторять bounded loop;
- остановиться на READY_FOR_EXECUTION / MANUAL_DECISION_REQUIRED / BLOCKED / COMPLETED / FAIL_CLOSED;
- вернуть один authoritative NEXT SAFE ACTION и bounded trace.

3. Authority
Coordinator не создаёт новую competing truth. После каждого mutation fresh Projection заново определяет final state/NEXT. Checkpoint и Recovery Report — только derived/history.

4. Граница RC-6 / WA4-E
RC-6 разрешено: inspect/reconcile; применять уже accepted Resolver recovery lifecycle; использовать RC-4 rollback; безопасно закрывать recovery sessions; rebuild derived projection/checkpoint; administrative transitions, необходимые для durable ADOPT/ABORT semantics.
RC-6 запрещено: выполнять physical normal RETRY/next operation, normal target write Executor'ом, STARTED-before-write WA4-E transaction, lost normal-executor response injection.

5. Result classes
Минимум различать: READY_FOR_EXECUTION, MANUAL_DECISION_REQUIRED, RECOVERY_IN_PROGRESS, RECOVERY_BLOCKED, TASK_COMPLETED, NO_ACTION_REQUIRED, FAIL_CLOSED. Точные names допустимо уточнить, semantics должны быть тестируемыми.

6. Bounded loop / replay
Нужен max_recovery_steps. Exhaustion → fail-closed. Повтор recover после process restart, lost response или repeated button press не создаёт duplicate effect/session/release и не перескакивает execution boundary.

7. Clean task
Clean non-recovery task → READY_FOR_EXECUTION/NO_ACTION_REQUIRED, zero Workspace writes.

8. Unresolved operation
STARTED/UNKNOWN_AFTER_DISCONNECT без accepted resolution → pure reconciliation + MANUAL_DECISION_REQUIRED. Server сам не выбирает RETRY/ADOPT/ABORT/ROLLBACK.

9. RETRY
Fresh accepted RETRY → validate freshness/claims/open rollback cleanup → READY_FOR_EXECUTION. Никакого physical retry в RC-6.

10. ADOPT
Определить durable lifecycle: physical post-state уже существует; effect не повторяется; Operation/Microtask/verification/projection/claims/closeout получают однозначную semantics. ADOPT не может быть просто снятием warning.

11. ABORT
Определить durable safe closure без стирания evidence. Учесть open/in-flight rollback и unknown physical fate. Не переводить microtask в VERIFIED искусственно.

12. ROLLBACK
Fresh accepted ROLLBACK → reuse existing RC-4 prepare/apply/close lifecycle, no second rollback engine. После verified rollback pre-state восстановлен, но normal operation ещё не выполнена; NEXT обычно ведёт к WA4-E retry/другому решению.

13. RC-5 Repair #1 states
Обработать ROLLBACK_ABORTED_OPEN, ROLLBACK_ABORTED_IN_FLIGHT, ROLLBACK_SUPERSEDED_BY_*, ROLLBACK_SUPERSEDED_IN_FLIGHT, ROLLBACK_STALE_OPEN, ROLLBACK_STALE_IN_FLIGHT, ROLLBACK_MULTIPLE_OPEN.
Safe automatic close только когда physical fate доказан. Superseded/stale + in-flight и multiple-open fail-closed/manual, если механически безопасный порядок не доказан.

14. Interrupted target fate proposal
Исследовать narrow RC-4 inspect-only reconcile primitive для T_APPLYING без destructive continuation. Допустим только если это узкий pure/fail-closed helper. Если требуется фундаментально менять RC-4 lifecycle → STOP / DECISION REQUIRED.

15. Ownership / serialization
Использовать RC-3 claims и existing task-level serialization. Не удалять claim по возрасту. Перед READY_FOR_EXECUTION не должно оставаться неожиданного recovery ownership.
Два concurrent recover(task) не могут расходиться по branch или делать double effect.

16. Races
Обязательны multiprocess: recover vs recover; recover vs Resolver new action; recover vs new operation. Revision/freshness recheck под serialization. No global server lock.

17. Restart / lost coordinator response
После meaningful phase fresh process должен продолжать из persistent facts. Lost response самого recover call → повтор safe. Lost response normal Executor mutation остаётся WA4-A.

18. Public entry
Минимум service `recover(task_id)`. Желательно CLI `task recover` и server `POST /tasks/{id}/recover`. Пользователь не оркестрирует RC-слои вручную.

19. Trace
Result включает initial/final projection fingerprint, performed/replayed/no-op steps, authority facts, stop reason, final state/NEXT. Bounded summary, не полный event dump.

20. False READY forbidden
Нельзя READY при projection contradiction, unresolved operation/ownership, stale accepted action, unsafe/open rollback, unknown interrupted fate, multiple open rollback sessions, task lifecycle contradiction.

21. Closeout
READY_FOR_EXECUTION != TASK COMPLETED. Coordinator не auto-complete TASK. CloseoutService остаётся отдельным explicit gate.

22. Projection/checkpoint/report
После authoritative recovery mutation → fresh Projection. Checkpoint optional derived write; его failure не отменяет recovery fact. Recovery Report не диктует current NEXT.

23. Future UI contract
Возвращать machine-readable state/reason/performed_steps/blocked_by/requires_human/allowed_actions/next_safe_action/ready_for_execution/projection_fingerprint. UI сейчас не делать.

24. Tests A–Z — минимум
A clean task; B unresolved/no auto-choice; C accepted RETRY no physical write; D durable ADOPT; E durable ABORT; F accepted ROLLBACK via RC-4; G open rollback+ABORT; H open rollback+RETRY; I open rollback+ADOPT; J stale open rollback; K in-flight+ABORT; L superseded/stale+in-flight fail-closed unless narrow helper proven; M multiple open rollback no silent selection; N repeated recover idempotent; O restart after each step; P lost recover response replay; Q concurrent recover; R recover vs new Resolver action; S recover vs new operation; T corrupt/stale checkpoint irrelevant; U stale Recovery Report irrelevant; V claim conflict blocked; W projection contradiction fail-closed; X completed task no mutation; Y closeout-eligible not silently completed; Z bounded-loop exhaustion no infinite loop.

25. Adversarial pass
Обязательно самостоятельно ломать: crash boundaries, rollback VERIFIED→claim release, Resolver revision mid-loop, stale RETRY, multiple ops/sessions, ADOPT drift, ABORT partial rollback, false READY, corrupted store, legacy live storage, loop off-by-one, replay after response loss. В-scope fix+regression; WA4-E/WA4-A findings не реализовывать.

26. Не делать
Не реализовывать normal authoritative Executor physical mutation, WA4-E STARTED-before-write, automatic physical RETRY, WA4-A fault injection, UI/HTML, multi-model orchestration, 10/20-stage scheduler, lease/heartbeat, OS transaction, strict rollout.

27. Acceptance
Один canonical recover entry; fresh Projection authority; deterministic clean READY; unresolved→human; RETRY prepared not executed; durable ADOPT/ABORT; ROLLBACK uses RC-4; open/stale rollback not lost; idempotent/restart/concurrency safe; Resolver race safe; claim safe; false READY impossible; full Web Alarm regression PASS; WA4-E NOT STARTED.

28. Workflow
Создать `Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6/`, safety copies, baseline hashes/status/regression; live storage read-only; mutation/race tests only isolated temp storage; minimal diff; no commit/push.

29. Report
`Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6/rc6_report.md`: baseline, state matrix, coordinator architecture, ADOPT/ABORT/ROLLBACK/RETRY semantics, concurrency/restart/replay/bounded loop, changed files, tests, live storage read-only evidence, adversarial findings, explicit WA4-E NOT STARTED.

30. Card rotation
После выполнения: полная постановка→БЛОК 2 `000_Задачи ChatGPT.md`; factual result→БЛОК 3; затем БЛОК 1 ожидание. Global 000 только router/status. Не уничтожать deferred 151C. RESULT READY / AWAITING INDEPENDENT VERIFICATION. Не писать DONE/VERIFIED, не commit/push, WA4-E не начинать.

---

---
# БЛОК 3 — ОПЕРАЦИОННЫЙ РЕЗУЛЬТАТ
---

**Статус:** RESULT READY / AWAITING RE-VERIFICATION.
**Дата:** 2026-10-06.
**TASK:** CHATGPT-WA-008 / RC-6 — REPAIR #1.
**Baseline:** commit 159 / 26111c9e39f8b9de90f1b91b6a75b74bd0412e6d.
**WA4-E:** NOT STARTED.

### Исправлено

- B1: completed settlement больше не захватывает top-level recovery focus; ADOPT history не мешает следующей microtask/closeout.
- B2: final READY proof читает authoritative global RC-3 ownership по affected target set; foreign primary/secondary owner блокирует READY.
- B3: recovery управляет lifecycle только operation.microtask_id; settlement preflight выполняется до persistent settlement write; half-settlement устранён.
- B4: Projection выровнена с RC-4 restart semantics; own effects / in-flight / persisted DRIFTED-before-finalize / release-pending идут через RC-4, а не stale cleanup.
- B5: ACTIVE без VERIFIED restore point никогда не READY.
- F1: ABORT остаётся truthful MANUAL boundary в RECOVERY_REQUIRED; новый global transition не изобретён.
- F2: PARTIAL/FAILED rollback не auto-close и не release; ownership сохраняется до explicit disposition.

### Дополнительный adversarial finding исполнителя

Найден и исправлен соседний crash window:
T_APPLYING -> T_DRIFTED persisted -> crash before RC-4 finalize.

Он теперь:
- не превращается в ROLLBACK_STALE_OPEN;
- дозавершается через RC-4;
- при later ABORT финализирует только already-persisted outcome;
- не продолжает untouched restore;
- после FAILED/PARTIAL сохраняет claims и возвращает RECOVERY_BLOCKED.

### Проверки

- Repair #1 permanent regressions: **21/21 PASS**.
- Core RC-3/4/5/6 focused: **176/176 PASS**.
- Public Server/CLI + Coordinator/Repair: **55/55 PASS**.
- Original Claude verifier probes без изменения скриптов: **exit 0 / exit 0**.
- Full explicit test_web_alarm_*.py: **439 tests OK, skipped=1**.
- compileall: PASS.
- git diff --check: PASS.
- Live storage before/after: **136 files / 41 dirs / SHA-256 a9cf87815774d5abdfb8a433af8aca13002d292a2866aa2b27a8901f24c9bff3 unchanged**.

### Evidence

- Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6_REPAIR1/rc6_repair1_report.md
- Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6_REPAIR1/final_verification_v3.md
- Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6_REPAIR1/claude_probes_replay.txt
- Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6_REPAIR1/safety_copies/

### Scope

Не реализованы и не начаты:
- WA4-E;
- WA4-A;
- WA4-O;
- WA4-R;
- Program/Stage scheduler;
- новый global Microtask lifecycle.

Known in-scope correctness blocker после executor adversarial pass: **none**.

**NEXT SAFE ACTION:** пользователь commit/push текущего Repair #1 worktree, затем независимый verifier повторно проверяет freshest GitHub commit. До PASS — RC-6 не DONE/VERIFIED и WA4-E не запускать.

---
### СОХРАНЁННЫЙ ПРЕДЫДУЩИЙ RC-6 RECORD
Ниже сохранён предыдущий executor result до Repair #1. Независимая проверка обнаружила в нём B1–B5; текущий Repair result выше является актуальным executor result.

## PRIOR RC-6 EXECUTOR RECORD — PRE-REPAIR BLOCK 3 — ОПЕРАЦИОННЫЙ РЕЗУЛЬТАТ
---

**Статус:** RESULT READY / AWAITING INDEPENDENT VERIFICATION.
**Дата:** 2026-10-06.
**TASK:** CHATGPT-WA-008 / RC-6 — Project-level Recovery Closure.
**Стартовый baseline:** commit 156 `897d724b74843740ce2b936fcb6671106bb2dee0`.
**Промежуточный user commit:** commit 157 `6042033180e26235234389dcf81e4068cdfd440b` — M1 settlement/projection + activation docs.
**Текущий M2/M3:** незакоммиченный worktree поверх commit 157; commit/push делает пользователь.

### Фактический результат

- добавлен bounded `RecoveryCoordinator.recover(task_id)`;
- один coordinator использует fresh RC-5 Projection как canonical read model и не создаёт competing truth;
- normal physical execution не выполняется: `RETRY` только re-arm → `READY_FOR_EXECUTION`; WA4-E не начат;
- ADOPT получил durable settlement: full affected-target locking, fresh-authority recheck, exact server-observed post-state receipt, Operation VERIFIED, Microtask DONE, own claim cleanup, затем `READY_FOR_VERIFICATION`;
- ABORT получил durable settlement без стирания forensic execution status; Microtask → RECOVERY_REQUIRED;
- ROLLBACK использует существующий RC-4 prepare/apply/reconcile/release и затем durable ROLLBACK settlement;
- open/stale/superseded rollback cleanup не скрывается; superseded/stale in-flight и multiple-open fail-closed/manual;
- RETRY/ADOPT блокируются чужим RC-3 claim на любом target из Resolver basis, включая secondary target;
- найден и закрыт race `old RETRY -> newer ABORT`: перед действием и под target locks exact resolution_id повторно доказывается как текущая Resolver authority;
- Server `POST /tasks/{id}/recover` переведён с advisory stub на RC-6 coordinator;
- CLI: `task recover`;
- TASK completion остаётся отдельным Closeout gate.

### Concurrency / restart

Доказано отдельными процессами:

- recover vs recover (RETRY) → единый READY, без physical write;
- recover vs recover (ROLLBACK) → одна tracked rollback session, no duplicate restore;
- recover vs newer Resolver ABORT → старый RETRY fail-closed;
- recover vs new operation → новый claim CONFLICT / authority=false, старый owner не потерян;
- fresh process после ADOPT settlement до Microtask/claim cleanup дозавершает administrative closure без повторного effect;
- bounded step interruption → последующий recover безопасно продолжает persistent lifecycle.

### Adversarial

Проверены:

- ABORT/open rollback;
- RETRY/ADOPT superseding open rollback;
- stale open rollback;
- ABORT + T_APPLYING;
- superseded in-flight rollback;
- multiple open rollback sessions;
- corrupt checkpoint;
- stale Recovery Report;
- foreign primary/secondary target claims;
- projection contradiction;
- completed TASK;
- closeout-eligible TASK;
- false READY;
- step-budget exhaustion/replay.

### Проверки

- baseline full Web Alarm: **379/379 PASS**;
- RC-6 integration/concurrency/adversarial final focused: **35/35 PASS**;
- финальный full Web Alarm: **416 tests, OK, skipped=1, 0 failures/errors**;
- `python -B -m compileall -q web_alarm`: PASS;
- `git diff --check`: PASS;
- live WEB-02 storage before/after: **136 files / 41 dirs, SHA-256 `b22a803d9f9405cc1b8a99f567fb8c26a708f131ff6aa0a8803e48294068aa14` unchanged**.

### Evidence

- Report: `Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6/rc6_report.md`
- Task: `Alarm/ALARM_TASK_SESSION/TASK_CHATGPT-WA-008_RC6/task.md`
- Full final regression: `final_regression_v2.txt`
- Safety: `safety_copies/baseline/`, `safety_copies/m2_pre/`, `safety_copies/pre_closeout/`

### Findings / deferred

Known in-scope RC-6 correctness blocker after adversarial/full regression: **none**.

Deferred exactly by scope:
- WA4-E authoritative physical Executor;
- STARTED-before-write integration;
- WA4-A normal-executor lost-response injection;
- UI/HTML WA4-O;
- scheduler/multi-model Program;
- strict rollout WA4-R.

Existing P2 remains future WA4-E/UX input: legitimate rollback target locks can make a normal writer wait/timeout.

**WA4-E:** NOT STARTED.

**NEXT SAFE ACTION:** пользователь commit/push текущего RC-6 worktree → другой agent/model независимо проверяет freshest commit. До independent PASS не писать DONE/VERIFIED и не начинать WA4-E.

---
# БЛОК 4 — НЕЗАВИСИМАЯ ПРИЁМКА / VERIFIER
---

**Автор:** назначенный независимый verifier, не исполнитель проверяемой ChatGPT TASK. Для исторических исполнительских отчётов выше новый независимый verdict **NOT VERIFIED**, подтверждённого отдельного заключения для размещения здесь нет. Текущий БЛОК 1 и прежние БЛОКИ 2–3 сохранены. При проверке — окно 1+2, постоянный архив в `Документация/06_Журнал выполнения и отчёты.md` (`DOC-VERIFIER-BLOCK4-01@1`).
