# Оперативная память проекта — №34

**04.12.2026 — OWNER-DEC-TEMP-BLOCK-20261204-001 / TEMP-BLOCK-01:** канон №000, BLOCK-READ at entry/TASK/finish/merge, no new artificial block without explicit consent. Обновление 17.12. LEGACY-LIVE-01 OPEN по №13. LEGACY-CAPACITY-01, LEGACY-H62-DIALOG-01 и LEGACY-WAPI-01 проверены и перенесены в №06. General LIVE HOLD revoked; CAPACITY telemetry-only; auth/identity/idempotency/atomic Manager admission/TEST isolation retained. Full audit OPEN; historical H62 OFFLINE PASS not current gate. See №05/06 and Блокировка.md.

**WEB_57 · 20.12.2026 · STANDARD.** H89/H90 REVISE, H91/H92 PARTIAL. SOL-WUA-UI-SPLIT-20261220-001 сдана как H-CODEX-000093. [проверка H93](../reports/SOL-WUA-UI-SPLIT-20261220-001/review_web57.md) · UI подтверждён в проверенных границах, PARTIAL. [Stage3 Windows](../reports/SOL-WUA-UI-SPLIT-20261220-001/issues/CI-ENV-01/evidence.md) в GPT №961 PASS. По FOLLOWUP-WUA-H93-CI-001 нужна независимая проверка двух шагов окружения. Отдельный smoke на №961 NOT RUN. Повторного назначения Солу нет. По решению Сильвера после приёмки UI — [разбор CI и архивов](../reports/CHATGPT-WUA-CI-ARCHIVE-PLAN-20261220-001/report.md), FOLLOWUP-WUA-CI-ARCHIVE-001 · UNASSIGNED. 6 205 дублей исключены с сохранением на HOME, 13 078 ещё отслеживаются. №02/CASE-04 (HDD) и №15/CASE-10 (запись модели) отложены. Общий этап MVP1 не меняется.

**WEB_56 · 17.12.2026 · STANDARD.** main [№888](https://github.com/maxrus82gm-svg/ag_llm/commit/44da3c23d1ede3e6950995bc0b1a8c15fc606dde), [H89](../reports/ASTRA-WUA-CHAT-EVM-CONTEXT-20261217-001/review_web56.md) и [H90](../reports/ASTRA-WUA-CHAT-HDD-LATENCY-20261217-001/review_web56.md) · REVISE. Windows OFFLINE успешно на GPT №934 и №936, полный WA4-A пропущен. Ведущий №06.1 — WEB_56 в GPT. Авторские 30/31 не закрывают замечания журнала. Сначала №13 (неизвестное окно) и №15 (сохранение и отправка), затем повторные замеры HDD и остатки по №01–31. Новый №32 для всех моделей и подключений — каждый новый успешный ответ начинает 30 суток, подтверждение изменившихся условий доступно из чата. Обнаружены пробелы в локальном маршруте и индикации EVM. №05 хранит продолжения без назначения. Слияние GPT → main и выпуск остаются на ожидании.

**Предыдущая сводка.** Дальнейшие действия ниже относятся к дате соответствующей записи.

**WEB_54 · 16.12.2026 · E1 STANDARD · приёмка открыта.** [Общая версия](https://github.com/maxrus82gm-svg/ag_llm/commit/a29ee5a0b81987fa7988ddb5c4fef8d2739ff969) `a29ee5a0b81987fa7988ddb5c4fef8d2739ff969` · [запуски CI](../reports/CHATGPT-WUA-CHAT-REVIEW-20261216-001/evidence/ci.json) 3/3, один job smoke пропущен. Ведущий №06.1 — WEB_54 в GPT. H-CHATGPT-000040 · `CHATGPT-WUA-CHAT-REVIEW-20261216-001` · [отчёт WEB_54](../reports/CHATGPT-WUA-CHAT-REVIEW-20261216-001/report.md).

- H-CODEX-000084 · `ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001` · [PARTIAL](../reports/ASTRA-WUA-CHAT-LOOKUP-NETWORK-20261215-001/review_web54.md). Сбой H83 при обрыве чтения статуса после F5 оставлял 0/50. На H84 в данных Edge видны 50, затем 100. На общей версии прошли Node 06/08/09. В Chrome на H86 сверка ID опережала обновление списка. Пункт 09 повторить в двух окнах Chrome и Edge. FOLLOWUP-WUA-H83-LOOKUP-NETWORK-001. Причина всех старых 10053 в пункте 07 не установлена.
- H-CODEX-000085 · `ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001` · [PARTIAL](../reports/ASTRA-WUA-CHAT-FIRST-TEXT-STREAM-20261215-001/review_web54.md). На трёх маршрутах начало видно раньше, полный длинный ответ на имитаторе завершается позже. Открыты FOLLOWUP-WUA-H81-PROGRESS-SIZE-001, проверка 429 после F5, смена модели и реальные задержки.
- H-CODEX-000086 · `ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001` · [REVISE](../reports/ASTRA-WUA-CHAT-RAM-RECOVERY-20261215-001/review_web54.md). При повторном открытии 2 000 RAW p95 на S 1 627 → 115 мс, M 1 762 → 136 мс. Первое открытие медленное. На M p95 первого текста в спокойной серии вырос до 5,32 с. FOLLOWUP-WUA-H86-HISTORY-PERF-001.

**Ближайшее действие WEB.** Пункт 10, FOLLOWUP-WUA-H86-FINAL-001 — воспроизвести на изолированной копии остановку при записи RAW и проверить согласование статуса без новой генерации. Затем пункт 11, FOLLOWUP-WUA-H86-BUFFER-001 — проверить защиту неподтверждённого остатка на границе 16/17 записей. Исправления UNASSIGNED. Сильвер продолжает STANDARD в Chrome. Для EVM начать с выделения тайм-аута в «Дополнительно» и отпускания мыши за пределами формы. Для чата сверить длинную ленту, «Лимиты», Stop, F5 и черновик. Платная отправка для воспроизведения не нужна.

**Клиент Нейрополис.** №37 §5 · FOLLOWUP-WUA-CLIENT-HISTORY-001 — обсудить проверку длинной ленты в local_LLM. Решения о реализации и назначения пока нет. [Предыдущий срез и ссылки H81–H84](https://github.com/maxrus82gm-svg/ag_llm/blob/5ff9f2c9d38b90fafff8faa1953082acf8be31e1/Документация/34_TACTICAL_CONTEXT.md).

**WEB_51 · 13.12.2026 · E1, диагностика.** №795 `e56167eb1341a88b80f4506d610b1469bfe21e82` · H-CODEX-000080 · `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001` · [проверка H80](../reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/review_web51.md) · VERIFIED PASS OFFLINE. При задержке записи A более поздний исход Б сохранён 15/15. Гонка H79 закрыта, регрессии H77/H78 прошли. [Windows CI](../reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/evidence/web51/ci.json) 3/3. Отдельно [Windows и Edge](../reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/evidence/web51/windows.json) 38/38 и 15/15. Единственная авторская проба Cloud.ru GigaChat 4 708B в H78 дала «Принято». H79–80 только OFFLINE.

**Предыдущая проверка E1.** H-CODEX-000081 · [проверка H81](../reports/ASTRA-WUA-CHAT-ECHO-CLOUD-STREAM-20261213-001/review_web52.md) · REVISE, №801 `52f0532` Windows CI 3/3. Выявленный сбой подгрузки воспроизведён и устранён в H82. Профили и доступ проверять по №36.5 и №45 §5. В №05 остаются охват Windows CI, FOLLOWUP-WUA-H80-LEDGER-SCALE-001, LEGACY-WAPI-01 и совместный MVP1.

**Перед следующей технической TASK · 13.12.2026.** По №000 и №36.1 проверить отпечатки AST в S1/S2 на исходном SHA. В БЛОКЕ 1 по №07 сразу указать затронутые ключи и допустимые изменения либо причину отсутствия пересечений. H-CHATGPT-000036 · `CHATGPT-WUA-TASK-AST-PINS-20261213-001`.

**Порядок работы · 15.12.2026.** WEB сам ведёт документацию. Астра работает локально. С 20.12.2026 при каждой задаче действуют DOC-WORK-EFFICIENCY-01 и «Сдача результатов проверок» (общий №000, все роли) и [правила Астры](000_Задачи%20Codex.md#правила). Уточнение до сдачи передаётся в чат с тем же ID. После публикации владельцем WEB проверяет результат и сам исправляет установленный дефект в границах задачи через GPT. Локальную работу при необходимости выполняет Астра. Свою правку WEB передаёт на независимую проверку. Слияние выполняет владелец. Ведение №06.1 не переходит к Codex из прошлой задачи. См. №18, H-CHATGPT-000035 · `CHATGPT-WUA-ACCEPTANCE-LOCAL-WEB-20261213-001` и [H-CHATGPT-000037 · CHATGPT-WUA-DOC-ROLES-20261215-001](../reports/CHATGPT-WUA-DOC-ROLES-20261215-001/report.md). Открыт FOLLOWUP-WUA-HISTORY-TITLE-001.

**Что уже видел владелец.** Пустой выбор, «Личный», дерево Cloud.ru, каталог из двух моделей до сохранения, одна сохранённая GigaChat 4, избранное, ▶, F5 и автообновление локальных моделей. Два ответа с сохранением истории, цифры обоих есть. Без повторной оплаты. Задержка своего сообщения, вывод ответа по частям и скрытие модели — №05, FOLLOWUP-WUA-CHAT-LOCAL-ECHO-001, FOLLOWUP-WUA-H66-CLOUD-STREAM-001, FOLLOWUP-WUA-CHAT-VISIBILITY-001. Причина реальной задержки неизвестна. В Edge OFFLINE своя реплика через 3,8–7,7 мс, текст выводится по частям, скрытая модель отмечена. Обрыв control79 и объём чтения длинных ответов открыты в №05. Постоянная запись — №06, EVT-WUA-WEB52-EVM-20261213.

**WEB_52 · 13.12.2026 · Идеи Blueprint.** BP-I004, §4.1 в «Blueprint LLM — тактический контекст» — как перенести подготовленный план на другой компьютер и продолжить работу с малыми LLM без сети. BP-I004–BP-I008 остаются предложениями. H-CHATGPT-000034 · `CHATGPT-WUA-BLUEPRINT-OFFLINE-IDEAS-20261213-001`. Приоритет E1 и план №43 сохранены.

**Предыдущий срез WEB50.** [приёмка H76](../reports/ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001/review_web50.md) · `ASTRA-WUA-API-CONSTRUCTOR-INTEGRATION-20261212-001`, №784 `6ac53329afffe58b7189a401ab2393cd56b9198d`. E1/H33/H74 OFFLINE PASS, Windows CI 3/3. STANDARD UX по проекту №45 (H-CHATGPT-000031, CHATGPT-WUA-DESIGN-GUIDE-20261212-001). Проверка черновика реализована в H77. Дополнительные модели Cloud.ru рассматриваются отдельно. Таймаут отмены, symlink, охват CI и старые хеши OPEN в №05. [H-CHATGPT-000030 · предыдущая сверка](../reports/CHATGPT-WUA-DOC-HANDOFF-20261212-001/report.md), H-CODEX-000075 остаётся авторским PARTIAL.

**WEB49 / 11.12.2026 — предыдущий срез.** Owner main merge e886224a9001d5c60269e3133a9bbacdad861a0d; H72 #774 chronology scoped VERIFIED; H73 #776 original PARTIAL/authority RED confirmed by H74; H74 supplement #777 e3a9be06 scoped independent 125/125 PASS, source closure unchanged. [WEB49 review](../reports/H74-publication-authority-fix/review_web49.md). Этап 7 №37 функционально достигнут, формальные 6–7/MVP1 PARTIAL. Context fixture/loopback/TEST mkdir/coverage, hosted/full release на дату среза OPEN. [Прежний срез](https://github.com/maxrus82gm-svg/ag_llm/blob/222b78fd5e071b251d26bdb254862a592080864c/Документация/34_TACTICAL_CONTEXT.md).

### Цель и ближайший приоритет

Студия Нейрополис (ag_llm) — единая инженерная среда: Личные чаты и необязательные Workspace, общий Python Core, независимый от модели Chat/RAW/Turn/Run, сохранённая история, EVM, облачные и локальные LLM. Клиент/Manager Нейрополис (local_LLM) — распределённые вычислительные узлы. Не создавать второе ядро, sender, Manager или отдельную историю. Первый реальный чат работает. Текущая цель — единый EVM, API-конструктор, локальный каталог/индикация и критерии MVP1. [№37 — актуальная карта](37_Старт%20перехода%20-%20Web%20Alarm%20Ultra.md#актуальная-карта-прогресса). Редизайн оболочки, общий Workspace budget, Blueprint №43 — будущие самостоятельные направления, не закрытые и не блокирующие MVP1.

### Текущая задача / разделение ответственности

WEB ведёт документы и независимую проверку. Астра сдала H86 через finish. Не повторять назначение для регистрации. Локальный результат уже опубликован. Отдельное решение о принятии GPT → main остаётся за Сильвером. H72 и исправление H74 подтверждены в ограниченной области, сохраняются замечания к полному охвату. [Исходные проверки H73](../reports/CODEX-WUA-RAW-COLD-TURN-LOCK-20261210-001/report.md) · [проверка WEB49](../reports/H74-publication-authority-fix/review_web49.md) · [старые итоги H70–H74](https://github.com/maxrus82gm-svg/ag_llm/blob/a29ee5a0b81987fa7988ddb5c4fef8d2739ff969/Документация/34_TACTICAL_CONTEXT.md#L33).

### Colibri / WUA-COLIBRI-BRIDGE-001

Текущая последовательность согласована H-CHATGPT-000029 (Astra ANALYSIS ONLY; product recovery FAIL, CI/GUI/LIVE NOT RUN): Colibri B2/B3 → Studio E2/E3 и B1 + target-specific admission после joint OFFLINE evidence → E1 unified external API constructor. [Review WEB42](../reports/ASTRA-WUA-COLIBRI-EVM-ARCH-20261201-001/review_web42.md). Каждый Manager независим: недоступные исключаются из активного каталога, профили сохраняются, периодические разнесённые проверки и автоматический возврат; DEGRADED не постоянный запрет конкретной READY-цели при соблюдении fresh grant и atomic admission/BUSY. Studio использует только Client, без browser/Manager direct fallback, без копирования credentials. Контракт v1.0.0 не менялся.

Colibri #187 127c9bef3f4d4bf5176a025059b1becd204de9f6: bounded SOURCE/ARTIFACT review и HOSTED CI SUCCESS наблюдались (Manager 471 PASS/1 SKIP, Client 115 PASS/1 SKIP, Chrome success; skips loaded AST и optional full JSON schema). [Evidence](https://github.com/maxrus82gm-svg/local_LLM/tree/127c9bef3f4d4bf5176a025059b1becd204de9f6/_transfer/ChatGPT/CHATGPT-UL-BRIDGE-INDEPENDENT-MANAGERS-20261201-001), [CI](https://github.com/maxrus82gm-svg/local_LLM/actions/runs/46672817048). Физическая/loaded-build/полная продуктовая приёмка не доказаны; фактический новый независимый запуск NOT RUN. OPEN: worker saturation при >16 configured nodes, нет приоритета/резервного admission при полном пуле; проверять перед масштабированием. Не менять Manager/producer без согласованного scope.

M1-10 READ_ONLY — ограниченно принят владельцем H49/#703: GUI reconnect/catalog refresh, bounded HOME 9/9 disk pins, 3 Manager/11 targets, exact Qwen slot2 0/0/1, same target/instance, journal 0, neighbor projections unchanged, coherent post-refresh revision. Loaded source attestation NOT AVAILABLE, independent automated GUI trace NOT RUN, не считать их PASS. [H49 evidence](../reports/CODEX-WUA-COLIBRI-M1-10-FINAL-20261129-002/home_web39_20261129.md). Не повторять уже принятый ручной сценарий без причины; новые recovery races и оба порядка запуска — другой scope. M1-09 (broad CI/package), M1-11 (real inference), M1-12 (joint) OPEN; usage M1-05 PARTIAL. Матрица: reports/CHATGPT-WUA-COLIBRI-MVP1-MATRIX-20261123-001/. FULL S1 RAW hosted, general smoke checkout и packaging не объявлять PASS.

OWNER GUI WEB44 historical bounded PASS: both startup orders, 7 local +7 API, 2 READY, manual/auto recovery as recorded [GUI report](../reports/WEB44-GUI-20261203-001/report.md). WEB46 OWNER bounded CPU/CUDA KAT REAL, history restart/category/archive, per-chat selection and switch during generation PASS; actual decode metrics missing, choppy stream, parallel overlap/stop/reconnect/loaded source/full physical acceptance OPEN. Observations not independent loaded-build proof. Earlier H62 general LIVE HOLD revoked by OWNER 04.12; remaining gates separate. OWNER 11.12: 3 Manager (HOME/Server77 online, WORK VPN offline), 7 слотов; Server77 Qwen CPU slot2 и KAT CUDA slot3 active. После ручного refresh Qwen CPU REAL ответ в том же чате сохранён (16,10 с, TTFT8,85, usage65+31=96, decode tok/s нет). EVM «Только каталог»/«Генерация пока недоступна», индикаторы расходятся; auto-refresh и metrics OPEN. `EVT-WUA-WEB49-OWNER-EVM-ROADMAP-20261211` в №06.

### Облачный чат / H44 и H45

Общие EVM-индикаторы: GREEN <20 дней, YELLOW 20–26, ORANGE 27–29, RED_CLOCK >=30 (давность, не отказ), RED_CROSS установленная ошибка, GRAY disabled, UNKNOWN неизвестно. Общие строго возрастающие положительные пороги, сохраняемые настройки/сброс, одна серверная проекция EVM/избранное/pin/external/chat/counter. Подтверждённый ответ обновляет только дату своей модели, в списке чатов — дата последней RAW. Давность не блокирует отправку. Сохранённое ALLOWED не истекает через 24h; 86400 — runtime grant, истечение → RESTORE_REQUIRED → обычный явный Send восстанавливает session/OAuth при необходимости. F5/launch не делают платных проверок, повтор Turn не повторяет inference. Отзыв, смена credentials/host/policy, TLS, scope, ledger/UNKNOWN, идемпотентность и provider caps действуют; технический TTL не удалять. H44 owner restart bounded real PASS, H45 owner GUI зелёные 6 карточек и сохранённые пороги; новый live H45 NOT RUN, полный TEST write и независимые технические проверки OPEN. Адреса: reports/CODEX-WUA-EVM-PERSISTENT-CONNECTION-001/, reports/CODEX-WUA-EVM-GLOBAL-INDICATORS-001/.

External API E1: H66 shared editor/template CRUD, protected DPAPI/native OAuth, registered routes, grouped selector; H76 — несколько профилей и моделей. H78 расширила допуск совместимых текстовых моделей Cloud.ru, дополнительные модели проверены только OFFLINE. Произвольные адаптеры не реализованы. OWNER basic answer PASS; stale status/ChatGPT parity, loaded SHA, technical REAL, migration/GUI, progressive stream/reasoning/deployment ID OPEN. [H66 review](../reports/WUA-UNIFIED-API-REAL-20261205-001/review_web46.md); FOLLOWUP-WUA-EXTERNAL-API-CONFIG-001 / TRANSPORT-001, H66-CLOUD-STREAM-001 / DEPLOYMENT-ID-001. H69 D7, H70 External API bounded PASS, history/evidence №05/06. H53–55/ACL and generation-selection parity OPEN; no new REAL GO. OWNER 11.12: 2 Max, 3 Ultra, GigaChat 4 Cloud.ru отвечают и сохраняются; native зелёные «Сегодня», Cloud.ru «Не проверена». Одна существующая карточка/конструктор, расширять по capability; имя GigaChat 4 без Ultra, технические ID сохранять. `EVT-WUA-WEB49-OWNER-EVM-ROADMAP-20261211` в №06.

### Новые требования владельца 26.11 — EVM и статистика

Профильный документ: Документация/Локальные LLM — подключение и статистика.md. Client вручную привязывается, автоматически каталог всех Manager/LLM; сохранение, refresh/disconnect, понятный UI/инструкция без ручной правки кода. Manager — источник накопительных CPU/CUDA AVG и текущей скорости, series model/config/host; Client — realtime projection; Studio показывает LIVE tok/s при генерации, AVG при idle/stop, честный stale/unknown. Не смешивать AVG CPU/CUDA и не дублировать Manager. SQLite — предложение, не утверждённая реализация. Будущие capability-aware EVM/Chat/Blueprint API/Client/MCP, группировка Manager, скрытие stopped с фильтром, разрешённый control/presets; возможная standalone Client + Studio со встроенным общим Client core, отдельный Manager; коммерческое разделение — гипотеза. Не изменять v1 без согласования, не блокировать M1-11. Архитектура Blueprint №43/43.3, BP-0003 (узел ожидания/пробуждения, polling/event, продолжение сохранённого RUN и Workspace) PLANNED, не новый LIVE GO.

### Shared local plan / coordination gate

34.1_Общий план развития WUA и Colibri — единственный физический канон HOME. PLAN_READ HOME 16.12.2026 00:44 +05 SHA e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954, both MVP1 IN_PROGRESS unchanged. LOCAL-PLAN-01 before TASK/значимый результат/closeout, helper lock/CAS only own row; archive after both ACCEPTED. №34.1/34.1.1 local-only, no publish/copy/force add. GitHub-first GPT/GPT_2_local, owner merge main; no stash/reset/clean on dirty overlap. №08/18.

### Открытые продолжения, которые нельзя потерять

- H59/H60 historical FAIL, H61 successor PASS; M1-09/11/12 OPEN; FOLLOWUP-WUA-M1-10-CATALOG-COHERENCE-001 residual refresh/reconnect/loaded-build; FOLLOWUP-WUA-LOCAL-LIVE-TURN-001 occupancy proof OPEN/separate GO. H62 selection race UNKNOWN; H70 External API scoped PASS and H72 order scoped PASS. FOLLOWUP-WUA-RAW-COLD-TURN-LOCK-001, FOLLOWUP-WUA-CONTEXT-ADMISSION-FIXTURE-001, FOLLOWUP-WUA-EXTERNAL-ORIGIN-LOOPBACK-001, FOLLOWUP-WUA-M16-LOOPBACK-ABORT-001, FOLLOWUP-WUA-TEST-FIXTURE-GET-MKDIR-001, FOLLOWUP-WUA-RAW-SYMLINK-COVERAGE-001 OPEN; tracked runtime locks and H66/H53/H54 — №05.
- FOLLOWUP-WUA-EVM-UNIFIED-CONTROL-001, FOLLOWUP-WUA-CLIENT-PRODUCT-INTEGRATION-001, FOLLOWUP-WUA-MANAGER-ONBOARDING-001, FOLLOWUP-WUA-LOCAL-PORTABLE-CONFIG-001 — будущие профильные требования, scope/assignment отдельно.
- FOLLOWUP-WUA-H44-EVM-INDICATORS-001 → H45 owner GUI bounded; FOLLOWUP-WUA-H44-VERIFY-001 — expiry/negative/Windows CI/TEST guard OPEN. FOLLOWUP-WUA-H44-EVIDENCE-HYGIENE-001 — overwritten cmd.stdout.txt, restore only expected SHA256 d7a488d104855196ca95e4023060e5d082e4836de18f3c3cad5b33916dec9347 from #568 78a8f5f0277f35228c66d4f199dc2024562fc1a9; сохранить повреждённую копию; provenance трёх tracked .ultra #674 и Чат_pro_02/привет.txt #675, только по решению владельца, не удалять историю/данные. FOLLOWUP-WUA-H45-UI-COPY-001 — obsolete подпись web_alarm/ui.py:723, UNASSIGNED, не включать в preflight.
- H44/H45 permanent TEST write blocked существующим guard .ultra внутри repo; fixture PASS и CMD launch/exit не закрывают. H41/H42 S2/Tcl independent, multi-monitor/topmost/Snipping Tool causal link UNKNOWN, H42 stale settings-version race hypothesis; H43 second ACTIVE/instance GUI, GigaChat registered Workspace independent/owner multi-Workspace REAL OPEN, damaged/unknown ledger refused; H36 historical source SHA drift, task_history render WinError5 и Windows EOL mismatch; P9/Run Store audit path/single writer, Tk readers P1–P6; clean Windows portability, S3b/S3c/S9/S13a/B2/WA4-R, freeze MCP/V2Ray/WFP №39. №05 — полный канон очереди, не закрывать по отсутствию в кратком срезе, искать затронутые ID/статусы адресно.
- UI shell redesign common left nav/four sections/existing graph geometry, Blueprint, usage/cost, Manager control и broader integration — отдельные будущие scope.
- Codex · №37 §5 · H-CHATGPT-000038 (`CHATGPT-WUA-CODEX-MCP-20261215-001`, App Server на имитаторе) и H-CHATGPT-000039 (справочник Orca (§13 документа «Интеграция MCP Codex»)). У узла свой Workspace, контекст и права. На Windows проверить чат и доступ сессий. Реализация не назначена.

### Operating rules / project continuity

OWNER GO 12.12.2026: одна рабочая версия, STANDARD — основной режим разработки и пользовательской проверки; технические изолированные автотесты, independent review и backup/rollback сохраняются. Отдельная TEST-инсталляция не обязательный этап. Два постоянных запуска сохраняются: Start_WebAlarm_Standard.cmd (штатные persistent data) и Start_WebAlarm_Test.cmd (дополнительный isolated OFFLINE, fail-closed при использовании), отдельный Start_Ultra.cmd не трогать; old BAT empty, не создавать третью точку. Per-chat preference/history/draft независимы от доступности; EVM off блокирует отправку, не стирает чат; no artificial trial quotas, provider/budget/storage safety сохраняются. Правила назначений/finish, коммитов, independent review, test selection, безопасности — №08/000/18/36.1/36.4/36.5. WORKSPACE-ISOLATION-01: материалы внутри M:\GitHub\ag_llm, не в корне M:\GitHub; #673 14 objects/129 files verified, _ultra_agent_test/Start_WebAlarm_UI_TEST_651.cmd, reports/_local и Backups; [map](../reports/CHATGPT-WUA-WORKSPACE-ISOLATION-20261124-001/report.md). Не трогать live storage, не удалять/чистить автоматически.

### Current evidence locators and next

1. H73/H74: исходные RED сохранены, исправление #777 e3a9be06 independent PASS 125/125, owner main merge подтверждён; контроль AST и N08 пройдены. Остаточные context fixture, loopback M16/Origin, TEST GET mkdir, symlink/POSIX и полная приёмка по №05/36.5. CI №784 пройден. Old RAW не мигрировать; не повторять идентичные тесты без причины. [WEB49 review](../reports/H74-publication-authority-fix/review_web49.md).
2. Сверить E1 в STANDARD (общий конструктор, карточки, имя GigaChat 4, статусы), отдельно local EVM: auto-refresh, Manager/slot/admission и metrics. Basic OWNER cloud/local answers PASS, не повторять ради ответа. Residual identity/terminal/history/usage/status, paid отдельно (H66 2/2 used), UNKNOWN no retry, atomic Manager admission. Stream/reasoning/deployment-ID, queue/stop/reconnect, telemetry — отдельные FOLLOWUP. Затем совместный MVP1; далее №37 §5 и №43.
3. №08/18/000 — один раз получить 30 задач и дать стартовый доклад по №37/34.1/34. H-CHATGPT-000032 · CHATGPT-WUA-START-TEST-REGISTRY-20261212-001 — в докладе указать строку «Тесты» по №36.4. Вход нового чата, автопополнение и аудит архитектуры OPEN. Число зарегистрированных пар ID сверять в полном реестре №05. Документация №08/40/18/000 обновлена №737–739, №36.1 сокращается без изменения норм, независимая приёмка открыта. Технический PASS по редактуре не присваивать. OWNER 12.12 — STANDARD и тесты (CHATGPT-STANDARD-TEST-POLICY-20261212-001), затем проверка интеграции #781 e2f9db7, итог №784 выше. Лимиты расходов и итераций платных многошаговых задач PLANNED в №20/43.3, простой запрос от них не зависит. Общие локальные правила WUA/Colibri согласуются отдельно.

**Обслуживание №34:** после значимого результата заменять состояние, завершённое оставлять лишь как зависимость NEXT. Перед вытеснением проверить адрес сохранения уникального факта, активного OPEN и правила; history №05/06/reports по ID, архитектура — профиль. Цель 15–25 тыс. символов, абсолютный предел 50 тыс.; измерить при входе/обновлении/closeout по №18, зафиксировать DOC SIZE HOLD/OPEN при превышении. История: 30 кратких TASK один раз при входе в новый WEB-чат через выборку №08/18; затем только адресно, не читать архивы целиком.

## Сохранённые адреса прежней редакции

WEB44 prior full snapshot: [#754 / №34](https://github.com/maxrus82gm-svg/ag_llm/blob/a097a8511f42f64a9b34fd49415f7c0d1312e2ee/Документация/34_TACTICAL_CONTEXT.md), blob b1455fc9cc4ed02b6aeeb068d0af44d3b8141c55. Historical facts and links retained; prior CURRENT not current gate.

Срез WEB43/H60 до WEB44: [main@6256a901](https://github.com/maxrus82gm-svg/ag_llm/blob/6256a90113471a734cdd55bdaffa23c037c03d1c/Документация/34_TACTICAL_CONTEXT.md), все вытесненные факты доступны; H60/H61 review и №05/06/36.4 — текущие адреса.

Полный неизменённый №34 до уплотнения: [GPT@bbb08e3b](https://github.com/maxrus82gm-svg/ag_llm/blob/bbb08e3b9fdb3720c5e051219a628be95edfd39c/Документация/34_TACTICAL_CONTEXT.md), blob a825f6ffca2efe5d14da716f9807b42f507a1145. Все прежние факты, даты, исходные ссылки и формулировки доступны по точной ревизии; не считать их текущими. 10 явных FOLLOWUP-ID проверены по постоянному №05 и сохранены выше. Более ранний снимок 74 051 символ: reports/CHATGPT-WUA-DOC-CONTINUITY-20261117-001/preservation/34_TACTICAL_CONTEXT_before.md, main@70870380fc2828087f785357eeb70c0ac343da9f (#641). Ниже сохранённые прежние адреса для совместимости; обычный вход заканчивается до этого раздела.

Ниже только адреса прежних заголовков; они **не являются текущими указаниями**. Полная неизменённая редакция: [исходный документ](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md), Git blob `f98eef2f0aa649896db6417e7f7e480e2aa66d47`. История и исходные свидетельства остаются доступными по точной ревизии, №05/06 и TASK ID.

## CURRENT 26.11.2026 — H44 / #674 OWNER LIVE RESTART BOUNDED PASS
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L3).

## CURRENT 24.11.2026 — WORKSPACE-ISOLATION-01 / #673 (LOCAL MIGRATION)
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L7).

## CURRENT 24.11.2026 — WUA #671 M1-10 PREPARED / NOT LIVE
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L11).

## CURRENT 24.11.2026 — WUA #670 verified scoped GitHub Actions SUCCESS
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L15).

## CURRENT 24.11.2026 — WUA #669 S2 SHA-pinned guard file in CI sparse checkout
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L19).

## CURRENT 24.11.2026 — WUA #668 hosted CI SDK mcp 2.2.0 requirement
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L23).

## CURRENT 24.11.2026 — WUA #667 hosted CI Windows checkout long-path fix
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L27).

## CURRENT 24.11.2026 — WUA #666 S1/S2/D8 offline closure; hosted CI awaiting result
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L31).

## CURRENT 23.11.2026 — Colibri MVP1 independent acceptance matrix / #665
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L35).

## CURRENT 23.11.2026 — Colibri MVP1 interrupted Run Store / manual review
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L39).

## CURRENT 23.11.2026 — Colibri MVP1 OS owner lease and recovery
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L43).

## CURRENT 23.11.2026 — Colibri MVP1 Windows safety PRE-LIVE
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L47).

## CURRENT 23.11.2026 — Colibri MVP1 readiness / 2 fake Manager / stream batching
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L51).

## CURRENT 22.11.2026 — Colibri MVP1 dynamic EVM + ordinary Chrome
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L55).

## CURRENT 22.11.2026 — Colibri MVP1 unified Turn backend
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L59).

## CURRENT 22.11.2026 — Colibri MVP1 transport baseline
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L63).

## CURRENT 22.11.2026 — нижние раскрыватели
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L71).

## CURRENT 22.11.2026 — sidebar inline / disclosure
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L75).

## CURRENT 22.11.2026 — OWNER TEST GUI PASS
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L79).

## CURRENT 22.11.2026 — компактный sidebar
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L83).

## OWNER GO 22.11.2026 — межпроектная работа
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L88).

## CURRENT / 18.11.2026 — REGISTERED WORKSPACE GIGACHAT REPAIR IMPLEMENTED; OWNER GUI / CI OPEN
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L94).

## CURRENT / 17.11.2026 — STANDARD OWNER GUI WORKS FOR PERSONAL GIGACHAT; WORKSPACE FAIL; DOC №18
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L102).

## CURRENT / 17.11.2026 — H43 PERSONAL ACCOUNT RECOVERED / OWNER GO / REAL MODEL HOLD
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L110).

## PREVIOUS / 17.11.2026 — H43 LEGACY RECOVERY: LOCAL REPAIR PARTIAL / REAL HOLD
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L116).

## CURRENT / 17.11.2026 — H42 SOURCE REVIEW / БЛОК 1 WAITING
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L126).

## Цель и фактическая точка
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L138).

## Последние пять задач и доказательная граница
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L144).

## Наблюдения владельца 17.11 — не выдавать за инженерную независимую приёмку
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L155).

## Что открыто и критерии
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L163).

## Ближайшее продолжение
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L175).

## Навигация и архив
[Исторический фрагмент](https://github.com/maxrus82gm-svg/ag_llm/blob/861c7df4f48704eb9874a0bdaa0f30f6547ce21d/%D0%94%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%B0%D1%86%D0%B8%D1%8F/34_TACTICAL_CONTEXT.md#L181).
