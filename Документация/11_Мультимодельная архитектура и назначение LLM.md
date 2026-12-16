# Мультимодельная архитектура и назначение LLM

## Статус документа

**16.12.2026 · Студия Нейрополис.** В EVM есть профили API, каталог и отдельные назначения. Модель сохраняется для каждого чата. Нативный GigaChat, Cloud.ru и локальный Client используют общий маршрут обычного чата. Текущие возможности — №46 PR-204, PR-301–303. Источники — H-CODEX-000036, H-CODEX-000063, H-CODEX-000076, №06.1. Общее описание ролей ниже также относится к исходной Ultra.

**Связанная тема:** `44_Заморожен.md` — только пауза интеграции ChatGPT Desktop ↔ MCP; мультимодельная архитектура и Model Registry не заморожены. Ссылка дана текстом, без дополнительного ребра в графе Obsidian.

### OWNER DIRECTION 08.11.2026 — роли локального исполнения (FUTURE, NOT VERIFIED)

**Web Alarm Ultra** — единый server-owned orchestrator: Task/Turn/RUN, контекст и память, промпты, MCP-tool policy, checkpoint, verification и Blueprint routing. **Ultra LLM** отдельно обслуживает модели и вычислительные узлы; **Colibrì** — подключаемый backend для инференса. Не дублировать роли и хранилища в движке. Будущий Codex adapter и локальные модели используют общие Role/Model Registry, контракты инструментов, ограничения и журналы.

Фактическая база: KAT-Coder V2.5 и Qwen3.6 отвечали локально; Qwen3.6 завершила базовую проверенную задачу C++17, KAT потеряла отклик на длинном запросе. Agent tool calling, контроль долгих reasoning-сессий, recovery и параллельная работа двух моделей НЕ ПРОВЕРЕНЫ. Будущий watchdog учитывает поток токенов/API/процесс и ожидание инструментов, а не только истечение времени, хранит прогресс между короткими этапами и не выполняет слепых повторов.

Исследовательская конфигурация: сервер 48 ГБ RAM и RTX 3070 8 ГБ, игровые службы DayZ/Valheim; одна LLM CPU/RAM (например KAT), вторая CUDA/RAM (Qwen), отдельные экземпляры и порты, учёт CPU/GPU/RAM/VRAM/KV-cache, планировщик и очередь. Наличие моделей в RAM и одновременная активная генерация — разные требования; жизнеспособность ещё НЕ ДОКАЗАНА. Приоритет после завершения №37/Ultra Chat: локальные LLM → Codex adapter → Blueprint multi-agent по №43. ChatGPT Desktop MCP №39/44 остаётся FROZEN; любые реализации отдельно по USER GO.

### Назначения в исходной Ultra

- Model Registry и GigaChat multi-model transport реализованы;
- MAIN CHAT, COMPRESSOR, PLANNER и VERIFIER имеют отдельные model assignments; Verifier default — `gigachat_3_pro`, Planner default — `gigachat_ultra`;
- Compressor выполняет отдельный model call; Chat хранит Working Representation, а normal Planner-enabled Executor после TASK 139 получает task-scoped role context вместо автоматической полной Chat history;
- универсальный адаптер для всех ролей, Agent Profiles / Context Policy и Coordinator остаются самостоятельными направлениями.

MM.0–MM.4 реализованы в коде и покрыты tests. Будущие роли и провайдеры ниже помечены как целевая архитектура.

V.6 V1 использует отдельную tool-free роль Planner в `planner_runtime.py`: одна bounded local Planning Session на TASK/RUN обслуживает INITIAL / READINESS / REPLAN и при каждом stateless API-вызове передаёт полную локальную историю Planner Session. `planner_model_id` независимо разрешается через Model Registry; selector Planner уже доступен в UI. Planner получает RAW TASK один раз, Role Context, permissions/scopes/capabilities и server-owned stage/replan facts по мере lifecycle. Project Context, Working Chat Context, Executor conversation и hidden Final Audit reasoning ему не передаются. После первой validation error Server добавляет точный feedback, после второй отдельный one-shot Dredd на `verifier_model_id` проверяет разговор и рекомендует исправление; третья попытка последняя. Dredd не исполняет TASK и не устанавливает Plan: authority остаётся у Server. После TASK 139 normal Planner-enabled Executor получает task-scoped seed из текущей RAW TASK вместо полной старой истории Chat, затем current stage и bounded completed results; Global Ultra Context и Project Context остаются подключёнными. Final Audit получает план и authoritative evidence. Lifecycle и persistence принадлежат `13`, storage/context compilation — `03`. Automated tests и UI smoke пройдены; live token regression TASK 139 ещё требуется.

### CURRENT ROLE ISOLATION

Основные logical runtime roles сейчас:

```text
Planner
Executor / Main
Dredd / Verifier
```

Server является orchestrator / authority, а не LLM role. CURRENT provider для этих путей — GigaChat. Изоляция является server-assembled logical context architecture даже при stateless provider API:

- Planner не получает Project Context, Working Chat Context, Executor conversation, hidden Dredd prompt или Audit Thread;
- Executor не получает Planner/Dredd conversation как свою model history; normal Planner-enabled Executor также не получает автоматически полную историю предыдущих Chat TASK — его seed task-scoped, а прошлые факты должны подключаться отдельной bounded policy;
- Dredd получает bounded evidence/facts без hidden Planner/Executor reasoning;
- смена model/provider не передаёт роли physical authority, permissions, scopes или state.

### FUTURE — CODEX CLI AS PLANNER BACKEND

Planner provider/backend в будущем может быть заменён через adapter:

```text
Ultra Runtime
↓
Planner Adapter
↓
local Codex CLI
↓
selected Codex model
↓
structured Planner result
↓
same deterministic Server validation
↓
TaskLifecycle
```

Замена Planner LLM не заменяет TaskLifecycle, Server validation, Persistence Contract, permissions, scopes, Dredd или Verification Gate. Целевая UI-модель: `Planner backend: GigaChat / Codex / Off`; при Codex adapter может показывать model и reasoning/effort, если установленная версия CLI это поддерживает. Конкретные Codex model IDs не являются стабильным contract: нужен discovery/config layer.

Этот раздел владеет ролью и Model Assignment. Transport, subprocess lifecycle и отдельное направление внешнего ChatGPT → Ultra принадлежат `19_Архитектура внешних AI-интеграций - Codex CLI и ChatGPT MCP.md`. ChatGPT plugin/MCP не является Model Assignment.

### FUTURE — ChatGPT MCP и независимые сетевые профили (решение пользователя 2026-10-20)

Web Alarm Ultra проектируется как переносимая мультимодельная система: каждый пользователь подключает собственные поддерживаемые облачные API, локальные inference-runtime, CLI/агентов и MCP-инструменты через разные типизированные адаптеры. **LLM Provider / Model Assignment** (Ultra обращается к модели) и **внешний ChatGPT → Ultra через MCP/plugin** (ChatGPT вызывает ограниченные инструменты Ultra) — разные направления: MCP tool server не создаёт автоматически LLM-провайдера и не открывает API к подписке пользователя ChatGPT.

Для внешней интеграции ChatGPT сетевой профиль выбирается независимо от MCP-адаптера: явный прямой доступ, согласованный корпоративный/другой прокси либо строгий изолированный маршрут через выделенный V2Ray-брокер. Последний — **обязательное локальное требование текущего прототипа WUA/Codex**, но **не универсальная зависимость MCP**. Поддержка режимов, авторизации и конкретных ChatGPT Web/Desktop путей остаётся FUTURE и должна быть отдельно доказана; транспорт, безопасность и мастер настройки описаны в документе 19. Запрещён скрытый fallback со строгого маршрута на DIRECT.

### FUTURE — терминология мультимодельности и мультимодальности (архитектурная сверка 2026-10-20)

**Мультимодельность** — подключение нескольких LLM/провайдеров и назначение их ролям/этапам; **мультимодальность** — приём, обработка или выдача разных типов данных (текст, изображение, звук, видео). Это независимые оси: наличие нескольких LLM, MCP-соединения или флага `images` в описании capabilities **не доказывает** работающий мультимодальный pipeline. CURRENT определяется только отдельно подтверждёнными функциями; голосовое ASR `audio → text` пока FUTURE и принадлежит документу `12_Архитектура голосового ввода и распознавания речи.md`.

Для будущих адаптеров и Model/Agent Registry capability discovery должно различать **входные/выходные модальности**, операции (`text generation`, `image understanding`, `speech-to-text` и т. п.), ограничения конкретной модели/версии, способ передачи вложений и проверяемый статус `SUPPORTED / UNSUPPORTED / UNVERIFIED`. Маршрутизатор не должен направлять неподдерживаемый формат модели или автоматически преобразовывать медиа в текст без явной policy, согласия и provenance; бюджет, размер данных, хранение, приватность и последствия для контекста оцениваются отдельно. Это контрактное направление FUTURE, **не новая реализованная подсистема и не разрешение расширить текущие TASK**.

Для перспективного Blueprint LLM типы данных и capability constraints потенциально относятся к портам блоков; изменение самой концепции Blueprint или утверждение конкретной схемы портов потребует отдельного согласования пользователя.


Этот документ фиксирует работающий выбор модели через Registry и Assignment, а также следующие расширения проекта `ag_llm / GigaChat Ultra Local Agent`.

На текущем этапе существующий рабочий runtime, инструменты, Workspace, Chat, Project Context, RAW HISTORY, SAFE Mode, Backup, Verification, Trace и другие уже реализованные механизмы сохраняются.

Изменяется не сам принцип работы агента, а способ выбора его «мозга».

---

# 1. Исходное состояние

На текущем этапе основная схема системы выглядит приблизительно так:

    Ultra UI
        ↓
    server.py
        ↓
    GigaChat API
        ↓
    MODEL = "GigaChat-3-Ultra"
        ↓
    Agent Runtime / Tools
        ↓
    Workspace

GigaChat Ultra является основной моделью, выполняющей пользовательские задачи.

При этом вокруг модели уже существует значительный независимый runtime:

- Workspace;
- Chat;
- PROJECT CONTEXT;
- RAW HISTORY;
- Active Chat Context;
- file tools;
- READ / WRITE / DELETE scopes;
- SAFE Mode;
- Backup;
- Verification Gate;
- GUARD;
- Trace;
- Server Facts;
- UI;
- persistent storage.

Следовательно, большая часть агентской системы уже не обязана быть логически привязана именно к GigaChat Ultra.

---

# 2. Главный архитектурный переход

LLM должна перестать быть жёстко встроенным центром системы.

Вместо этого модель становится подключаемым вычислительным ресурсом, который можно назначить конкретной роли, операции, Chat или будущему Agent.

Целевая каноническая цепочка:

    AGENT RUNTIME
        ↓
    MODEL ASSIGNMENT
        ↓
    MODEL REGISTRY
        ↓
    PROVIDER ADAPTER
        ↓
    MODEL

MODEL ASSIGNMENT выбирает модель для роли / операции / Chat. MODEL REGISTRY разрешает это назначение в конкретную запись модели, а Provider Adapter выполняет обращение к внешнему API или локальному inference runtime.

Основной принцип:

    LLM ≠ Agent Runtime

LLM является «мозгом».

Agent Runtime предоставляет:

- контекст;
- инструменты;
- ограничения;
- состояние;
- Workspace;
- Chat;
- безопасность;
- проверку;
- логирование;
- управление жизненным циклом задачи.

---

# 3. MODEL REGISTRY — единый справочник LLM

В системе должен появиться единый справочник доступных моделей.

Предварительное рабочее имя:

    MODEL REGISTRY

или в UI:

    СПРАВОЧНИК LLM

Он является единым источником информации обо всех моделях, которыми умеет пользоваться программа.

Примеры:

    GigaChat Ultra
    GigaChat Pro
    GigaChat Lite
    другие доступные модели GigaChat

    DeepSeek R1 8B Local
    другие локальные модели

В будущем:

    другие облачные API
    другие локальные runtime
    специализированные модели
    собственные модели

MODEL REGISTRY не должен быть привязан к одному поставщику.

---

# 4. PROVIDER и MODEL — разные сущности

Необходимо различать поставщика / runtime и конкретную модель.

Пример:

    PROVIDER:
        GigaChat

    MODEL:
        GigaChat Ultra

или:

    PROVIDER:
        Ollama

    MODEL:
        DeepSeek R1 8B

Это позволит одной интеграции Provider обслуживать сразу несколько моделей.

Например, существующая интеграция GigaChat API должна позволить использовать разные модели GigaChat без создания отдельной реализации API для каждой из них.

Сначала система должна научиться работать по схеме:

    один Provider
    +
    несколько моделей

и только после этого расширяться до:

    несколько Providers
    +
    множество моделей

---

# 5. Первый Provider — GigaChat

Первый этап реализации должен использовать уже работающую интеграцию GigaChat.

Причина:

- API уже подключён;
- credentials уже настроены;
- запросы работают;
- GigaChat Ultra уже выполняет задачи;
- работает tool calling;
- работает обработка контекста;
- работают server-side механизмы.

Поэтому первым экспериментом является не подключение совершенно новой инфраструктуры, а возможность изменить конкретную используемую модель внутри уже существующего GigaChat Provider.

Например:

    MAIN CHAT MODEL:

    GigaChat Ultra
        ↓
    GigaChat Pro

При этом всё остальное должно сохраниться:

    Workspace
    Chat
    Project Context
    история
    tools
    permissions
    backup
    verification
    trace

Меняется только модель, выполняющая следующий RUN.

---

# 6. MODEL ASSIGNMENT — назначение модели

Сам факт наличия модели в MODEL REGISTRY ещё не определяет, где она используется.

Для этого нужен отдельный слой:

    MODEL ASSIGNMENT

MODEL ASSIGNMENT отвечает на вопрос:

    Какую модель использовать для конкретной функции?

На первом этапе нужны минимум два назначения:

    MAIN CHAT MODEL

    COMPRESSION MODEL

Дополнительно уже реализованы:

    VERIFICATION MODEL

    PLANNER MODEL

Позже могут появиться:

    FINALIZATION MODEL

    CODE AGENT MODEL

    DOCUMENT AGENT MODEL

    SUPERVISOR MODEL

    RESEARCH MODEL

    COORDINATOR MODEL

и другие.

### FUTURE — назначение моделей на этапы длительной программы

В будущей многоэтапной orchestration-модели одна родительская TASK/Program может состоять из переменного числа persistent stages (например 10 или 20), а MODEL ASSIGNMENT может работать на уровне отдельного этапа. Это позволит одному stage назначить ChatGPT/основной Executor, другому — Claude/Opus, Codex или специализированную модель, не превращая ни одну LLM в владельца общего lifecycle.

Канонические требования к самой Program/Stage persistence, verification gates, resume и UI масштабирования принадлежат архитектуре Web Alarm (`23_Архитектура Web Alarm Workspace.md`). Этот документ владеет только **выбором исполнителя/модели для stage**. Coordinator в будущем может рекомендовать/назначать исполнителя и replan remaining stages в пределах принятой policy, но Server остаётся authority по state, scopes, ownership, activation и verification.

### FUTURE — команда моделей, интеллектуальная маршрутизация и профили способностей (концепция, 2026-10-09)

**Статус: CONCEPT / NOT IMPLEMENTED.** Развивает существующий MODEL REGISTRY / MODEL ASSIGNMENT и не меняет текущую дорожную карту RC-5 / RC-6 / WA4-E. Архитектурные правила Program/Stage, безопасность, persistent lifecycle и параллелизм остаются во владении документа 23.

**Состав команды до запуска большой TASK.** Пользователь в интерфейсе выбирает, какие доступные LLM/агенты участвуют (например Ultra, Ultra Pro, ChatGPT, Claude, Codex, локальные модели), а также модель-планировщик и поддерживаемый провайдером режим рассуждения (например High / Extra High, если доступен). Выбор фиксируется как persistent team configuration с версией, доступными инструментами, допусками, бюджетом и участием человека. Недоступный режим нельзя имитировать или молча подменять.

**Подключения команды (API / MCP / CLI / Remote).** До допуска участника в команду система должна обнаружить реальный поддерживаемый канал подключения и доступные capabilities, проверить авторизацию/связь, разрешённые инструменты, scopes и права, конфигурацию моделей и reasoning effort, таймауты, квоты и бюджет. Секреты и API keys хранятся вне TASK/context; отсутствие или недоступность канала отображается явно и исключает фиктивный запуск. API моделей, MCP-инструменты, локальный CLI и ChatGPT Web / Desktop Commander Remote — разные механизмы: их нельзя считать взаимозаменяемыми или обещать автоматическое управление веб-чатом без поддерживаемого интеграционного канала. Канонический владелец внешних транспортов/адаптеров — `19_Архитектура внешних AI-интеграций - Codex CLI и ChatGPT MCP`, правила Web Alarm gateway — документ 23.

**Подключаемый реестр вместо списка моделей в коде.** Выбор состава команды должен работать с динамическим Model/Agent Registry: внешний adapter/plugin или конфигурация универсального адаптера регистрирует новые модели через discovery и проверку подключения, без изменений production-кода; затем пользователь видит их в интерфейсе и может включить в конкретную TASK. Порядок добавления провайдеров, MCP/API/CLI/Remote, работа «Проводника», безопасность расширений и хранение секретов определены в `19_Архитектура внешних AI-интеграций - Codex CLI и ChatGPT MCP` (FUTURE — переносимый onboarding). Это не реализация в текущем runtime.

**Интеллектуальное предварительное планирование.** Назначенный Planner оценивает общую задачу, предлагает декомпозицию в заданном пользователем бюджете этапов (например 10, 20, 100), зависимости и критерии приёмки. Для каждого независимого этапа он рекомендует исполнителя из выбранной команды с объяснением выбора и ожидаемых ограничений. Независимые этапы допускают параллельное выполнение; зависимые — только после соответствующих verified gates. Пользователь или согласованная policy утверждает план/изменения; Planner не получает authority на прямые мутации, обход verification или произвольное изменение уже VERIFIED history.

**Два режима ChatGPT Web как участника команды.** Режим `ANALYSIS`: разбор, планирование, независимая оценка, отчёт — без изменений Workspace. Режим `CONTROLLED_EXECUTION`: чтение/изменение локальных файлов через Desktop Commander Remote и Web Alarm gateway с operation identity, scope/claims, restore points, проверками, replay protection и recovery после обрыва. Адаптер ChatGPT Web соблюдает поддерживаемую модель активации: стартовый импульс в чате может быть ручным; система не должна обещать автоматического пробуждения ChatGPT без реального inbound-механизма. Выдача задания сама по себе не даёт разрешения на мутацию.

**Model Capability Profiler — отдельная будущая функция.** При подключении новой, в том числе слабой модели пользователь выбирает набор тестов по навыкам: логика, программирование, планирование, инструменты, соблюдение инструкций, качество и надёжность. Профиль сохраняет версии модели и тестов, параметры запуска, ограничения, доказательства, повторяемость, стоимость/скорость и результаты независимой проверки. Это эмпирическая оценка в указанных условиях, а не абсолютный «уровень интеллекта». Planner использует профили как рекомендации, а не как замену проверкам каждой реальной задачи; при недостатке данных предлагает ограниченный тестовый этап.

**Совместные решения и контроль.** Для сложных или спорных развилок можно запускать существующий «Круглый стол» (документы 28–33): независимые мнения, перекрёстная проверка, синтез, фиксация разногласий и человеческое утверждение при необходимости. Исполнитель и проверяющий должны быть логически разделены; при конфликте интересов или слабых доказательствах решение не считается VERIFIED автоматически. Отчёты этапов включают компактный человеческий summary и машинный context/evidence handoff.

**Связь с Ultra и Web Alarm.** Перспективная цель — интегрировать способности Ultra (Planner/Executor/Dredd, выбор моделей, внутренние проверки и «Круглый стол») с orchestration, проверками состояния и безопасным recovery Web Alarm, **сохраняя Ultra модульной и самостоятельной**. Не создавать два конкурирующих источника истины для общего TASK lifecycle: центральный Server владеет authoritative состоянием и mutation gates, Ultra остаётся самостоятельным исполнителем/локальным runtime с адаптером. Конкретный integration design принимается отдельно после стабилизации Web Alarm; это не команда начать интеграцию сейчас.

**Долгосрочный ориентир:** масштабируются и *глубина плана* (число этапов), и *ширина работы* (число независимых одновременных исполнителей), при bounded контексте, явных правах, защите общих файлов от конфликтов и наблюдаемом прогрессе. Подробная безопасность параллелизма, stage dependencies и программные лимиты — в документе 23. Никаких новых CURRENT-задач, смен статусов, запусков агентов или реализации из этой записи не следует.

---

# 7. MAIN CHAT MODEL

MAIN CHAT MODEL — модель, являющаяся основным «мозгом» существующего Chat Agent.

На первом этапе выбор может быть глобальным для текущего runtime / интерфейса.

В UI в области текущего Chat должен появиться понятный selector, например:

    Модель чата:
    [ GigaChat Ultra ▼ ]

или эквивалентное управление.

Переключение модели НЕ должно:

- создавать новый Workspace;
- уничтожать Chat;
- уничтожать RAW HISTORY;
- менять Project Context;
- менять tool permissions;
- менять SAFE scopes;
- очищать существующую историю.

Изменяется исполнитель следующего RUN.

---

# 8. Модель по умолчанию и модель конкретного Chat

На первом этапе допустима простая глобальная настройка:

    DEFAULT MAIN CHAT MODEL

Все Chat используют выбранную модель.

Однако архитектура должна сразу допускать следующий этап:

    Workspace default model
            ↓
        Chat override

То есть новый Chat может унаследовать модель по умолчанию, но позже получить собственное назначение.

Пример:

    Chat A
        GigaChat Ultra

    Chat B
        GigaChat Pro

    Chat C
        Local Model

При этом Chat сохраняет свою собственную историю и собственный контекст независимо от используемой модели.

---

# 9. Контекст принадлежит роли, а не модели

Это один из фундаментальных принципов новой архитектуры.

Нельзя считать, что определённая LLM сама по себе является «компрессором», «верификатором» или «главным агентом».

Одна и та же модель может использоваться в нескольких разных ролях.

Например:

    MODEL:
        GigaChat Lite

может одновременно быть назначена:

    COMPRESSION
    VERIFY

Но эти процессы должны иметь разный контекст.

Следовательно:

    MODEL
        ≠
    ROLE CONTEXT

Контекст принадлежит конкретной операции / роли / Agent.

Пример:

    ROLE:
        Context Compressor

    MODEL:
        GigaChat Lite

    ROLE CONTEXT:
        инструкция по сжатию
        правила сохранения фактов
        формат результата

И отдельно:

    ROLE:
        Context Verifier

    MODEL:
        GigaChat Lite

    ROLE CONTEXT:
        инструкция по сравнению RAW и SUMMARY
        правила поиска потерь
        формат замечаний

Физически используется одна модель.

Логически это два разных процесса.

Их контекст не должен смешиваться.

MODEL является только вычислительным «мозгом». Сама по себе она не владеет Chat history, PROJECT CONTEXT, Global Context, ROLE CONTEXT, RUN CONTEXT, Workspace state, tools, permissions, состоянием прошлых Agent/RUN или provider-side session memory. MODEL получает только данные и возможности, которые Agent Runtime явно передал ей в конкретном вызове.

## 9.1. CONTEXT POLICY

CONTEXT POLICY принадлежит роли / Agent Profile и определяет:

- разрешённые и запрещённые источники контекста;
- допустимый shared context;
- динамический RUN CONTEXT;
- доступ к Chat history и PROJECT CONTEXT;
- допустимость результатов других Agent;
- данные, которые нельзя наследовать;
- источники истины и reference / orientation context.

CONTEXT POLICY является принятым архитектурным решением и пока **НЕ РЕАЛИЗОВАНА** в runtime.

## 9.2. Три класса контекста

**ROLE CONTEXT** — относительно постоянные инструкции конкретной роли: цель, правила, ограничения и формат результата. ROLE CONTEXT не является Chat history.

**ALLOWED SHARED CONTEXT** — общие данные Workspace, явно разрешённые CONTEXT POLICY данной роли: например PROJECT CONTEXT, Workspace facts, будущий glossary или PROJECT ORIENTATION. Эти данные не подключаются автоматически ко всем ролям.

**RUN CONTEXT** — динамический payload конкретного вызова. Для Main Chat это может быть текущий Chat context, сообщение пользователя и task state; для COMPRESS — selected RAW; для VERIFY — ORIGINAL + DRAFT; для FINALIZE — ORIGINAL + DRAFT + VERIFICATION.

Каноническая сборка вызова:

    MODEL CALL
        =
    ROLE CONTEXT
        +
    ALLOWED SHARED CONTEXT
        +
    RUN CONTEXT
        +
    EXPLICIT TOOL SET

Никакой дополнительный контекст не должен появляться из самой MODEL автоматически.

## 9.3. Context isolation не равна слепоте

CONTEXT ISOLATION означает, что роль получает только явно разрешённые источники, а не то, что роль ничего не знает о проекте.

Например, Context Compressor может получить PROJECT CONTEXT как ALLOWED SHARED CONTEXT и понимать термины, TASK ID и архитектурные сущности. При этом он не получает автоматически весь Main Chat, другой Chat, прошлые Compression RUN, скрытую историю Main Agent или состояние других Agent.

Если Provider поддерживает conversation, session, thread, cached history или server-side continuation state, это состояние также не должно автоматически объединять независимые роли, Chat и RUN. По умолчанию новый Role/RUN является логически новым изолированным вызовом. Повторное использование provider session допустимо только как явное решение Agent Runtime в рамках CONTEXT POLICY роли.

## 9.4. MODEL, CONTEXT POLICY и TOOL POLICY

Это три независимые сущности:

    MODEL
    = какой мозг думает

    CONTEXT POLICY
    = что этому мозгу разрешено знать в данной роли

    TOOL / PERMISSION POLICY
    = что этому мозгу разрешено делать в данной роли

Смена MODEL сама по себе не меняет ROLE CONTEXT, CONTEXT POLICY, TOOL SET, permissions, Chat, Workspace, RAW HISTORY, PROJECT CONTEXT или Agent state.

Tools принадлежат роли / Agent Runtime, а не MODEL REGISTRY или MODEL ASSIGNMENT. Действует принцип **DEFAULT DENY**: если роли tools не нужны, она не получает никаких tools. Например, Main Chat Agent может иметь разрешённый runtime tool set, а Context Compressor и Context Verifier — `TOOLS: NONE`.

## 9.5. PROJECT ORIENTATION — будущая оптимизация

Если PROJECT CONTEXT станет слишком большим, специализированной роли в будущем можно передавать сокращённый PROJECT ORIENTATION с назначением проекта, основными сущностями, терминами, решениями и структурой.

PROJECT ORIENTATION пока **НЕ РЕАЛИЗОВАН**, не является отдельным этапом Roadmap и не создаёт зависимость MM.1–MM.4. На текущем архитектурном этапе используется обычный PROJECT CONTEXT, только когда он явно разрешён CONTEXT POLICY роли.

---

# 10. COMPRESSION MODEL

Второе первоначальное назначение:

    COMPRESSION MODEL

Оно используется системой управляемого сжатия контекста.

Пользователь должен иметь возможность выбрать модель, выполняющую сжатие, независимо от MAIN CHAT MODEL.

Например:

    MAIN CHAT MODEL
        GigaChat Ultra

    COMPRESSION MODEL
        GigaChat Lite

или:

    MAIN CHAT MODEL
        GigaChat Ultra

    COMPRESSION MODEL
        DeepSeek R1 8B Local

Система сжатия не должна быть жёстко привязана ни к DeepSeek, ни к Ollama, ни к GigaChat.

Она обращается к выбранному MODEL ASSIGNMENT.

---

# 11. Связь с Compress → Verify → Finalize

Три независимых model calls остаются целевой архитектурой управляемого сжатия:

    COMPRESS
        ↓
    VERIFY
        ↓
    FINALIZE

Это отдельные операции.

В будущем каждая операция потенциально может иметь собственное MODEL ASSIGNMENT.

Например:

    COMPRESS
        GigaChat Lite

    VERIFY
        GigaChat Pro

    FINALIZE
        GigaChat Ultra

или:

    COMPRESS
        Local DeepSeek

    VERIFY
        Local DeepSeek

    FINALIZE
        GigaChat Lite

Сейчас реализовано одно назначение:

    COMPRESSION MODEL

для одного Compressor call. Optional Final Check находится внутри prompt; отдельные VERIFY и FINALIZE calls пока не реализованы.

Архитектура при этом не должна препятствовать будущему разделению.

---

# 12. Локальные LLM

Следующим Provider после GigaChat планируется поддержка локальных моделей.

Первоначально практическим runtime может быть:

    Ollama Server

Схема:

    ag_llm
        ↓
    Local Provider Adapter
        ↓
    Ollama HTTP Server
        ↓
    Local LLM

Например:

    DeepSeek R1 8B

DeepSeek R1 8B через Ollama уже использовался как экспериментальный local backend для исследования сжатия. Это не production-компонент и не обязательная зависимость Context Compressor.

Отдельной проверки и реализации всё ещё требуют effective context window Ollama, runtime context configuration, wake-up, model loading, `keep_alive` и warm-up перед рабочими проходами. Теоретический context limit нельзя считать гарантированным runtime limit без такой проверки.

Однако Ollama не должна становиться обязательной частью архитектуры.

Ollama является только одним из возможных runtime.

В будущем Provider может использовать:

- Ollama;
- llama.cpp;
- vLLM;
- OpenAI-compatible local server;
- собственный inference runtime;
- другой локальный движок.

Следовательно, код верхнего уровня не должен знать, каким именно способом физически запускается локальная модель.

---

# 13. Provider Adapter

Каждый внешний или локальный источник моделей должен подключаться через отдельный Provider Adapter.

Логически:

    Agent Runtime
        ↓
    Model Assignment
        ↓
    Model Registry
        ↓
    Provider Adapter
        ↓
    конкретный API / runtime

Примеры:

    GigaChatProvider

    OllamaProvider

    FutureProvider

Provider Adapter должен скрывать от остальной системы конкретные особенности API.

Верхний уровень должен по возможности работать с унифицированной моделью вызова.

---

# 14. Предварительная структура записи модели

Точный формат будет определён при реализации.

Но архитектурно MODEL REGISTRY должен иметь возможность хранить минимум:

    internal model ID

    display name

    provider

    provider model identifier

    enabled / disabled

    cloud / local

    endpoint, если требуется

    capabilities

В будущем могут добавляться:

    context window

    tool calling support

    multimodal support

    structured output support

    approximate cost

    latency class

    recommended roles

    custom parameters

Это не означает, что все поля нужно реализовать сразу.

Структура должна лишь позволять расширение без полного переписывания системы.

---

# 15. Credentials и безопасность

Credentials не являются частью переносимой модели проекта.

API keys, authorization data и другие секреты не должны сохраняться в:

    PROJECT CONTEXT

    RAW HISTORY

    Git

    обычной документации

    переносимом Workspace state в открытом виде

MODEL REGISTRY может содержать логическую информацию о Provider, но секреты должны храниться отдельно через существующий или будущий механизм безопасной локальной конфигурации.

---

# 16. MODEL AVAILABILITY

MODEL REGISTRY должен отличать:

    модель зарегистрирована

и:

    модель реально доступна сейчас

Например:

    GigaChat Ultra
        AVAILABLE

    DeepSeek Local
        UNAVAILABLE
        Ollama server not running

Это особенно важно для переносимых Workspace.

Workspace может содержать назначение:

    COMPRESSION MODEL = DeepSeek Local

но на другом компьютере такой модели может не существовать.

Система не должна молча подменять модель другой.

Она должна показать понятное состояние и предложить пользователю выбрать доступную модель.

---

# 17. Capabilities

Не все LLM обладают одинаковыми возможностями.

Поэтому в будущем Model Router должен учитывать capabilities.

Например:

    text
    tools
    structured output
    images
    large context
    local inference

Если роль требует tool calling, а выбранная модель его не поддерживает, система должна уметь обнаружить несовместимость до начала RUN.

На первом этапе можно не строить сложную автоматическую маршрутизацию.

Достаточно заложить соответствующую модель данных.

---

# 18. Агент и модель — разные сущности

Будущая архитектура должна явно различать:

    MODEL

и:

    AGENT

MODEL:

    вычислительная LLM

AGENT:

    роль
    +
    назначенная модель
    +
    ROLE CONTEXT
    +
    CONTEXT POLICY
    +
    TOOL SET
    +
    PERMISSION POLICY
    +
    состояние
    +
    правила выполнения

Пример:

    AGENT:
        Main Workspace Agent

    MODEL:
        GigaChat Ultra

    CONTEXT:
        Project Context
        Chat Working Context

    TOOLS:
        file tools
        verification
        git tools

Другой Agent:

    AGENT:
        Context Compressor

    MODEL:
        GigaChat Lite

    CONTEXT:
        Compression Context

    TOOLS:
        none

Одна и та же MODEL может одновременно использоваться несколькими Agent.

---

# 19. Подключение моделей к новым Agent

MODEL REGISTRY должен стать общей инфраструктурой для всех будущих Agent.

При создании новой роли не нужно реализовывать новое подключение к API.

Новый Agent должен просто получить:

    role
    model_assignment
    role_context
    context_policy
    tool_set
    permission_policy
    state
    execution_rules

Каноническая структура:

    AGENT PROFILE

    role
    +
    model_assignment
    +
    role_context
    +
    context_policy
    +
    tool_set
    +
    permission_policy
    +
    state
    +
    execution_rules

Пример:

    AGENT PROFILE

    Name:
        Document Agent

    Model:
        GigaChat Pro

    Context:
        Document Agent Context

    Tools:
        read_file
        write_file

Или:

    Name:
        Local Summarizer

    Model:
        DeepSeek R1 8B

    Context:
        Compression Context

    Tools:
        none

---

# 20. Будущее взаимодействие между Agent

После появления MODEL REGISTRY и MODEL ASSIGNMENTS становится возможен следующий архитектурный этап:

    MULTI-AGENT COORDINATION

Несколько Agent могут выполнять разные части одной задачи.

Предварительно:

    USER TASK
        ↓
    COORDINATOR
        ↓
    AGENT A
        ↓
    RESULT
        ↓
    COORDINATOR
        ↓
    AGENT B
        ↓
    RESULT
        ↓
    VERIFY / FINAL RESULT

При этом модели не должны обязательно напрямую «разговаривать друг с другом» как два открытых Chat.

Более контролируемая схема:

    Agent A
        ↓
    RESULT
        ↓
    Agent Runtime / Coordinator
        ↓
    явно выбранные данные добавляются
    в RUN CONTEXT Agent B
        ↓
    Agent B

Agent B получает только те данные, которые Runtime явно решил передать. Будущая multi-agent система не должна использовать случайно общую память физических моделей как канал обмена.

Такой подход позволяет контролировать:

- расход контекста;
- роли;
- права;
- инструменты;
- факты;
- последовательность выполнения;
- логирование;
- безопасность.

Точный протокол общения между Agent является отдельным будущим архитектурным этапом.

---

# 21. Возможный будущий Coordinator

В дальнейшем может появиться специальная сущность:

    COORDINATOR

Coordinator не обязательно является отдельной уникальной LLM.

Это роль Agent Runtime.

Для неё также можно назначить любую подходящую MODEL через MODEL REGISTRY.

Coordinator сможет:

- принять большую задачу;
- определить необходимые роли;
- передать подзадачи другим Agent;
- собрать результаты;
- запросить проверку;
- вернуть итог пользователю.

### FUTURE — Execution Planner / Task Orchestrator после Круглого стола

Отдельный сценарий Coordinator — уровень исполнения утверждённого решения Круглого стола. Он находится **выше** текущего Task Planner одной TASK/RUN из `13_Архитектура оперативной верификации и контроля выполнения задач.md`.

Целевая цепочка:

```text
ROUND TABLE
↓
FINAL VERDICT
↓
USER APPROVAL
↓
EXECUTION PLANNER / COORDINATOR
↓
декомпозиция утверждённого решения
↓
TASK A → Agent / LLM A
TASK B → Agent / LLM B
TASK C → Agent / LLM C
...
↓
verification каждой TASK
↓
reconciliation / сборка
↓
каноническая документация / код
```

Фиксируемые инварианты:

- Execution Planner получает только утверждённый пользователем verdict и не имеет права сам менять принятое решение;
- он превращает утверждённые пункты в одну или несколько исполнимых TASK со scope, зависимостями и критериями приёмки;
- разные TASK могут назначаться разным Agent / LLM; назначение должно учитывать Role, Model, Connection Adapter, возможности модели и доступные инструменты;
- независимые TASK могут выполняться параллельно, зависимые — в определённом порядке;
- каждая созданная TASK проходит обычный TaskLifecycle, Planner / Executor / Verification / Final Audit независимо;
- после выполнения пакета нужен reconciliation-слой, который проверяет, что совокупность результатов действительно реализует утверждённый verdict;
- только после reconciliation решение может считаться реализованным и отражаться в канонической документации / профильных журналах.

**Открытые вопросы — FUTURE, сейчас не решать:**

- какая сущность владеет состоянием multi-TASK orchestration;
- как выбираются Agent / LLM для отдельных TASK: автоматически, вручную или смешанно;
- как задаются зависимости, параллельность и порядок выполнения;
- что происходит при BLOCKED / FAIL одной из TASK и можно ли продолжать независимые ветки;
- кто выполняет reconciliation и нужен ли отдельный multi-TASK Final Audit;
- может ли пользователь переопределять назначение исполнителя и порядок;
- как обрабатывается drift проекта между несколькими TASK одного утверждённого verdict.

Таким образом будущая multi-agent система также строится поверх MODEL ASSIGNMENT, а не вокруг жёстко заданных моделей.

---

# 22. UI — первый этап

В существующем UI необходимо предусмотреть как минимум два места выбора модели.

Первое:

    МОДЕЛЬ ЧАТА
    [ GigaChat Ultra ▼ ]

Это MAIN CHAT MODEL.

Второе:

    МОДЕЛЬ СЖАТИЯ
    [ GigaChat Lite ▼ ]

Это COMPRESSION MODEL.

Оба selector должны использовать один MODEL REGISTRY.

Общий механизм Model Selector может быть встроен в разные функциональные места: MAIN CHAT SLOT, COMPRESSION SLOT, будущие VERIFY / FINALIZE / CODE AGENT SLOT. Selector выбирает только MODEL и не переносит вместе с ней context, Chat history, ROLE CONTEXT, tools, permissions или state.

Контекст и возможности определяет роль / slot. Поэтому одна физическая GigaChat Ultra может работать и в MAIN CHAT SLOT с Current Chat и разрешёнными tools, и в COMPRESSION SLOT с Selected RAW и `TOOLS: NONE`; это два независимых логических процесса с разными CONTEXT POLICY.

Также должна существовать точка входа в управление справочником, например:

    [ Справочник LLM ]

или:

    [ ⚙ Модели ]

Точное расположение и дизайн определяются отдельно.

---

# 23. Не создавать отдельные интеграции для каждой функции

Нельзя делать:

    отдельный GigaChat вызов для Chat
    отдельный GigaChat вызов для Compression
    отдельный DeepSeek код для Compression
    отдельный Ollama код для будущего Agent

Это приведёт к быстрому дублированию архитектуры.

Правильнее:

    MODEL ASSIGNMENT
        ↓
    MODEL REGISTRY
        ↓
    PROVIDER ADAPTER
        ↓
    MODEL

А функции используют единый слой.

---

# 24. Текущий минимальный этап реализации

Первый практический этап MM.1–MM.4 выполнен.

Цель:

    доказать, что существующий Agent Runtime
    способен менять модель без смены всей системы

Минимально необходимо:

1. создать базовый MODEL REGISTRY;

2. создать GigaChat Provider с возможностью выбора конкретной модели;

3. вынести существующий GigaChat Ultra из жёсткой конфигурации в MODEL ASSIGNMENT;

4. добавить:

       MAIN CHAT MODEL

5. проверить переключение нескольких доступных GigaChat моделей;

6. убедиться, что при смене модели сохраняются:

       Chat
       RAW HISTORY
       Project Context
       tools
       permissions
       trace
       verification

7. добавить:

       COMPRESSION MODEL

8. использовать его как источник модели работающего Context Compressor.

---

# 25. Следующий этап

После реализованного GigaChat multi-model будущим этапом остаётся:

    MODEL REGISTRY
        ↓
    GigaChat Provider
        ↓
    несколько GigaChat моделей

добавляется второй Provider:

    Ollama / Local Provider

После этого схема получит второй Provider:

    MODEL REGISTRY
        │
        ├── GigaChat Provider
        │       ├── Ultra
        │       ├── Pro
        │       └── другие
        │
        └── Local Provider
                ├── DeepSeek
                └── другие модели

---

# 26. Что не требуется делать сейчас

На текущем этапе НЕ требуется сразу реализовывать:

- полноценный Coordinator;
- автономную команду из множества Agent;
- автоматический выбор лучшей модели;
- сложную оценку стоимости;
- распределённое выполнение;
- прямое общение десятков моделей;
- полный marketplace Provider;
- сложную систему capabilities;
- Web UI для мультимодельности.

Сначала необходимо создать маленькое устойчивое ядро:

    MODEL REGISTRY
    +
    PROVIDER
    +
    MODEL ASSIGNMENT

---

# 27. Связь с существующей системой контекста

Мультимодельная архитектура не заменяет существующую архитектуру контекста.

**Фактически реализованы сейчас:**

    RAW HISTORY

    PROJECT CONTEXT

    текущий Active Chat Context из RAW / SUMMARY Working Representation выбранного Chat

    MODEL REGISTRY и назначения MAIN CHAT / COMPRESSOR / PLANNER / VERIFIER

    Context Variants и управляемый Compressor Proposal

**Приняты архитектурно, но ещё НЕ РЕАЛИЗОВАНЫ:**

    RUN MICROCONTEXT

    Provider Adapter abstraction

    CONTEXT POLICY / Agent Profiles

Управляемый ACTIVE CONTEXT уже собирается Agent Runtime из активных представлений и передаётся назначенной модели. Универсальный Context Policy framework остаётся будущим.

Контекст должен собираться системой и передаваться назначенной модели.

Модель не должна становиться единственным владельцем памяти.

Это позволяет сменить:

    GigaChat Ultra
        ↓
    GigaChat Pro

или:

    GigaChat
        ↓
    Local LLM

без потери собственной памяти Agent Runtime.

---

# 28. Главный принцип мультимодельной архитектуры

Не:

    приложение построено вокруг одной LLM

а:

    приложение владеет агентской средой,
    памятью,
    инструментами,
    ограничениями,
    состоянием
    и назначает LLM для конкретной работы.

Кратко:

    МОДЕЛЬ — СМЕННЫЙ МОЗГ.

    КОНТЕКСТ — ПАМЯТЬ РОЛИ / AGENT.

    TOOLS — РУКИ AGENT.

    SERVER FACTS / TRACE — ОБЪЕКТИВНАЯ ИСТОРИЯ ДЕЙСТВИЙ.

    PERMISSIONS / GUARD / VERIFICATION — СИСТЕМА КОНТРОЛЯ.

    MODEL REGISTRY — СПРАВОЧНИК ДОСТУПНЫХ МОЗГОВ.

    MODEL ASSIGNMENT — РЕШЕНИЕ, КАКОЙ МОЗГ ВЫПОЛНЯЕТ КОНКРЕТНУЮ РАБОТУ.

---

# 29. Архитектурное направление проекта

Исторически проект называется:

    GigaChat Ultra Local Agent

На текущем этапе переименование проекта не требуется.

Однако новая архитектура должна перестать зависеть от GigaChat Ultra как от обязательного центрального компонента.

GigaChat Ultra остаётся:

- первой основной моделью;
- проверенным рабочим исполнителем;
- одной из доступных моделей.

GigaChat API при этом остаётся первым работающим Provider.

Но архитектурно система начинает развиваться в сторону:

    Local Agent Runtime
    +
    pluggable LLM
    +
    multiple Agents
    +
    controlled contexts
    +
    future coordination

---

# 30. Ближайшая последовательность развития

MM.1–MM.4 выполнены. Дальнейший порядок развития:

    MM.1
    MODEL REGISTRY

        ↓

    MM.2
    GIGACHAT MULTI-MODEL

        ↓

    MM.3
    MAIN CHAT MODEL ASSIGNMENT

        ↓

    MM.4
    COMPRESSION MODEL ASSIGNMENT

        ↓

    06.5
    CONTEXT COMPRESSOR — базовый lifecycle работает;
    три независимых вызова Compress → Verify → Finalize остаются целью

        ↓

    MM.5
    LOCAL PROVIDER
    Ollama / другой runtime

        ↓

    MM.6
    PER-CHAT MODEL ASSIGNMENT

        ↓

    MM.7
    AGENT PROFILES

        ↓

    MM.8
    MULTI-AGENT COMMUNICATION / COORDINATOR

Это направление не является обязательством реализовать все этапы сразу.

Каждый слой должен вводиться постепенно и проверяться отдельно.

---

# 31. Необходимая синхронизация документации

После реализации MM.1–MM.4 документация синхронизирована с текущим состоянием; дальнейшие изменения проходят Documentation Workflow из `08_Старт.md`.

В частности, новая ветка должна быть отражена там, где фиксируются:

- архитектура проекта;
- текущее состояние;
- Roadmap;
- реестр задач;
- система Chat и Context;
- ближайшие этапы разработки;
- точка входа для нового чата / агента;
- связанные архитектурные решения.

Этот документ владеет подробностями мультимодельной подсистемы; `01` хранит краткий статус, `04` и `05` — план и статусы задач.

---

# 32. Главная идея

Проект переходит от схемы:

    ОДНА ПРОГРАММА
        ↓
    ОДНА LLM

к схеме:

    ОДНА АГЕНТСКАЯ СРЕДА
        ↓
    MODEL REGISTRY
        ↓
    МНОЖЕСТВО LLM
        ↓
    НАЗНАЧЕНИЕ МОДЕЛИ КОНКРЕТНОЙ РОЛИ
        ↓
    НЕЗАВИСИМЫЕ КОНТЕКСТЫ
        ↓
    БУДУЩИЕ AGENT
        ↓
    БУДУЩАЯ КООРДИНАЦИЯ

Это является фундаментом для дальнейшего развития `ag_llm` из GigaChat-ориентированного локального агента в универсальную локальную агентскую среду с подключаемыми моделями.
