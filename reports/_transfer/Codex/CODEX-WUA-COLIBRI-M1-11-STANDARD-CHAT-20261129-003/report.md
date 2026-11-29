# CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003

29.11.2026 · агент 007 · координатор WEB39 · исходная постановка #704.

## Итог

**PARTIAL / SOURCE CANDIDATE ONLY / M1-11 NOT READY.** Полный STANDARD local chat не реализован и не принят. M1-11 LIVE HOLD. Ни один реальный Client/Manager запрос и ни одна генерация не выполнялись.

M1-10 принят владельцем с ограничениями согласно событию WEB39. Точная аттестация загруженной сборки остаётся NOT AVAILABLE, независимый автоматизированный GUI trace NOT RUN. Эти ограничения сохранены.

## Выполнено

- Проведён адресный аудит source/contract/test inventory. Точка готовности: `OfflineColibriTransport` уже реализует pinned Bridge v1 prepare/run/status/cancel/SSE и journal semantics. `ReadOnlyColibriTransport` выполняет только GET. `TurnService` и `OrdinaryCoreChatService` допускают локальный execution adapter только внутри временного Workspace, а STANDARD capability не предлагает local target.
- В `web_alarm/colibri_bridge_transport.py` добавлен отдельный `StandardColibriTransport`, который повторно использует существующий v1 execution protocol и защищённое discovery/ACL/identity из READ_ONLY пути. Конструктор требует точную пару origin/launch identity, READY и `chat` permission. Исходный READ_ONLY класс не получает методы исполнения; временный transport сохраняет своё ограничение на disposable profile.
- В `test_web_alarm_colibri_bridge_transport.py` добавлен адресный тест: неверный launch, отсутствие chat permission, отсутствие server-side enabled target, неверный instance и ослабленный ACL отказывают до POST. Негативный контроль с удалённой проверкой launch identity делает тест RED по ожидаемой причине.
- Изолированная регрессия затронутых Bridge/registry/Ordinary/launcher: **75 PASS**, 0 FAIL/ERROR/SKIP. Это авторский результат, не независимая приёмка.

## Почему задача не закрыта технически

Текущий executable Turn остаётся привязан к `colibri-offline:v1` и временным Workspace. В STANDARD отсутствуют отдельный server-owned per-chat execution scope, его durable owner consent и точная проверка target/instance перед физическим dispatch. Переход без этих gates открыл бы отправку через каталог или смешал бы TEMP и STANDARD; такой путь не включён. Реализация также должна корректно помечать durable local provenance, связать selector с per-chat сохранением, проверить контекст и отсутствие повторной отправки после UNKNOWN. Эти изменения и их тесты не сделаны. Это неполнота авторской реализации, а не доказанный дефект producer/contract.

## TEST-REGISTRY-01 / №36.4

Selector: `test_web_alarm_colibri_bridge_transport`, `test_web_alarm_ultra_connections`, `test_web_alarm_ordinary_application`, `test_web_alarm_launcher`. Проверяемый source SHA-256 `web_alarm/colibri_bridge_transport.py`: `811e2ead530fe1ff2480775c8a8e62b37a84a3cbc2727fe90797cc1d61e6e929`; test SHA-256 `test_web_alarm_colibri_bridge_transport.py`: `fa9a8c2d700c6cbd40376b70c65dcd07496bc560ad6e302c9c8e2c6fdd574168`. Contract `openapi.yaml` SHA-256 `84e082cd3f5e4eacf384bd48f52b4c229381e68948aecbe43663399fe40895f4`. Python 3.12.10, Node 22.20.0, Windows, existing `.venv`, task-local isolated TEMP/APPDATA and audit guard. Exit 0, 75 collected. Negative control intentionally RED, wrapper exit 0. Полные команды/логи и dependency hashes в пакете. Git blob нового source/test будет зафиксирован координатором после публикации; локальный исполнитель Git не запускал.

Предыдущие H48/H49/#701 scoped результаты не объявлены новым PASS и не перенесены автоматически на новый source hash. Остальные неизменённые наборы не повторялись из-за адресного diff; все новые STANDARD local send gates **NOT RUN**, поскольку путь не подключён. Обязательный Windows scoped CI — NOT RUN, выполняется координатором только после публикации владельцем и завершения реализации.

## Initial failures и исправление

1. Новый тест сначала остановился `unsafe_discovery`: fixture discovery file не имел защищённого ACL. Fixture исправлен штатным `protect(path)`; production guard не ослаблен.
2. При адресном переносе строки `protect(path)` тест временно получил `NameError`; исправлена область видимости, затем новый тест и 75 affected tests PASS.
3. Первоначальный negative control дал RED из-за неинициализированного `Contract`, то есть слабый oracle мутации. Контроль уточнён: сохраняет инициализацию, удаляет только проверку pinned launch; теперь RED именно `BridgeFault not raised`.

## Ограничения / NEXT

Нужна новая корректирующая TASK с новым TASK ID со ссылкой на этот отчёт: завершить scoped STANDARD grant, per-chat selector, Turn/RAW/Run integration и требуемую матрицу OFFLINE, затем независимый Windows CI WEB39. Отдельный будущий OWNER GO потребуется для одного LIVE-запроса после свежего preflight; кандидат HOME Qwen slot2 только при повторно подтверждённых identity/occupancy. Никакого автоматического запуска, retry или API fallback.

DOC IMPACT: основные регламенты, реестр №36.4 и исторические результаты не изменены; coordinator должен добавить дельту после независимого review. Общий LOCAL-PLAN-01 прочитан, integration MVP1 остаётся IN_PROGRESS, запись плана не менялась.
