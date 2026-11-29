# CODEX-WUA-COLIBRI-M1-11-STANDARD-WIRING-20261129-004

29.11.2026 · Codex 007 · исходная версия по постановке №705 `35feece47e87b884d38462ed28e1e0a21b82269d` · H50 предшественник · координатор WEB39.

## Фактический итог

**PARTIAL / integrated STANDARD source candidate / LIVE HOLD.** Реализован и проверен настоящий HTTP-маршрут STANDARD Chat → штатный Turn/RAW/Run → синтетический Client Bridge v1 → ответ и история. Один успешный запрос дал один POST `/bridge/v1/chat/stream`, один SSE поток, один SUCCEEDED Turn, одну пару RAW и одну RUN запись; повтор ключа и повторное открытие чата не отправили запрос заново. Ни одного обращения к работающим Client/Manager/API, генерации, развёртывания или изменения рабочих данных не было.

Полной технической готовности и разрешения LIVE нет. Bridge v1 не предоставляет занятость слота в health/models: `READY` не доказывает `active=0/queued=0`. Синтетический `slot_busy` был отказом producer без inference, однако для его получения потребовался **один POST**, тогда как постановка требует ноль POST для запрещённого сценария. Контракт менять запрещено. Кроме того, механизм одноразового серверного grant реализован с TTL/отзывом, но путь выдачи владельцем для реального запроса намеренно не активирован в OFFLINE задаче. Нужны решение владельца/координатора по occupancy gate и отдельный точный OWNER GO для будущего LIVE.

## Изменения

- Обычный `create_server` при наличии сохранённой managed Client binding лениво создаёт `StandardColibriTransport` через существующий STANDARD Chat service. Нет отдельного чата/хранилища и нет прямого обращения к Manager. READ_ONLY EVM и OFFLINE transport не заменены.
- `OrdinaryApplicationChatService` принимает локальный target в per-chat `ordinary_chat_model`, показывает текущий Client catalog и собирает STANDARD Turn через существующие `ColibriTurnAdapter`/`TurnService`. Браузер не передаёт grant, Client identity или instance как полномочие; лишние поля запроса отклоняются.
- `StandardColibriGrants` хранит в памяти server-owned одноразовое разрешение для точных Workspace/chat/bridge/launch/target/instance с TTL и отзывом. Отсутствие, просрочка, отзыв и mismatch отказывают до POST; перед dispatch проверка повторяется. После перезапуска разрешение исчезает.
- `StandardColibriScope` проверяет регистрацию Workspace, его identity, существующий audit и сохранённую Client binding. Транспорт перед POST повторно сверяет разрешение `chat`, launch и точный target/Manager/slot/instance после models→health.
- STANDARD Turn сохраняет отдельную provenance `COLIBRI_STANDARD` и `ordinary_chat_provider`, но использует тот же durable journal, RAW, RUN, usage, partial/UNKNOWN, cancel и восстановление. Порядок контекста из подтверждённых успешных сообщений сохранён.
- В едином селекторе чата группы «API» и «Локальные LLM» отображаются без изменения поведения клавиатуры и порядка кнопок. Локальный пункт и закрытый выбор различают Manager/slot/CPU/CUDA; неизвестная скорость остаётся «—». При исчезновении сохранённой цели не выбирается новая автоматически. Активный Turn сохраняет замороженный target при смене будущего выбора.

## Проверки и реестр №36.4

- Изолированный affected Python selector: **116 PASS**, 0 FAIL/ERROR/SKIP, exit 0, 173.452 s. Содержит 8 ранних STANDARD-тестов и затронутые Bridge, ordinary application/core, TurnService, connections, launcher. После этого в новый test file добавлены три адресных сценария; production source не менялся.
- Финальный `StandardWiringTests`: **11 PASS**, 0 FAIL/ERROR/SKIP, exit 0. Текущий тестовый файл и source SHA перечислены в `source_manifest.json`.
- Node UI selectors `test_web_alarm_ultra_chat_ui.js`, `test_web_alarm_evm_ui.js`, `test_web_alarm_operator_ui.js`: **212 PASS**, 0 FAIL/SKIP, exit 0. Первые 80 UI-тестов после исправления группировки прошли; итоговый объединённый прогон содержит новый grouped-picker oracle.
- Негативный контроль: при in-memory обходе `StandardColibriGrants.check` тест `test_one_standard_turn_one_post_one_history_and_reopen` даёт ожидаемый RED: вместо требуемого 403 проходит 200. Wrapper exit 0, один ожидаемый FAIL.
- Отдельный busy oracle: `slot_busy` → FAILED, один producer POST, ноль assistant RAW, повтор ключа не шлёт второй запрос. Именно этот наблюдаемый результат является ограничением задачи, а не PASS условия нулевого POST.
- `py_compile` изменённых Python файлов PASS. REAL, независимый Windows CI, физический GUI, S1/S2 неизменённых RT002 модулей — NOT RUN. H50 75 PASS и более ранние №701 проверки остаются историческими, не повышены до нового независимого PASS. WEB39 должен выполнить scoped Windows CI после публикации.

Проверены exact target/instance, одинаковое имя на двух Manager, отсутствие/просрочка/отзыв/mismatch grant, stale instance, запрет браузерной подмены, ordered context, SSE success/truncated/duplicate, cancel, UNKNOWN, неизменность активного Turn при выборе модели, per-chat сохранение, replay/reopen без повторной отправки, secret isolation. В тестах Client HTTP целиком подменён `httpx.MockTransport`, сервер только loopback в task-local TEMP. Runner блокирует внешние сокеты и Git subprocess. `source_manifest.json`, `commands.md` и полные логи в пакете. Git/GitHub не запускались; Git blob нового кандидата сможет определить только координатор после публикации.

## Первые сбои и исправления

1. UI-проверка после первого варианта заголовков групп: 70/80 PASS, 10 FAIL. Заголовки изменили индексы кнопок. Группы перенесены в `data-group-start`/`aria-label` на существующих кнопках; итог 80/80 и 212/212 PASS.
2. Новый per-chat тест сначала получил 400 из-за невалидного fixture `initialize_workspace:false`; исправлено на штатное создание второго чата без этого поля, тест PASS.
3. Диагностический negative-control script сначала не нашёл `web_alarm` из своего каталога; добавлен точный project root в `sys.path`, затем ожидаемый RED подтверждён.

## OPEN / NEXT / DOC IMPACT

1. **Блокирующий контрактный пробел:** health/models не имеют authoritative occupancy. Не выдавать READY за свободный слот. Нужны согласованный путь предварительной проверки busy через Client и доказательство его согласованности с atomic producer admission; контракт v1 здесь не изменён. Пока требования нулевого POST для busy не выполнить.
2. Одноразовый grant сейчас существует только внутри server process и не имеет активного owner issuance UI/console. Отдельный безопасный способ выдачи после будущего точного OWNER GO и review должен быть согласован; текущий runtime создаёт пустой grant store. Запуск настоящего запроса в этой задаче запрещён.
3. WEB39: независимая source/evidence проверка и scoped Windows CI на опубликованной версии; затем отдельный owner preflight точного Client/Manager/target/instance/occupancy и отдельное решение на один LIVE запрос. Автоматических retry, fallback, запуска модели и EVM test inference нет.
4. DOC IMPACT: общие №08/18/34/36.4/40 и LOCAL-PLAN-01 прочитаны адресно, не изменены; дельта реестра приложена для координатора. Исходная постановка и H50 история не переписаны. Integration MVP1 остаётся IN_PROGRESS.
