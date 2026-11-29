# CODEX-WUA-AGENT-A1E-20261130-001 — AG-0006

30.11.2026 · Codex 007 · координатор WEB40.

## Фактический итог

RESULT READY / AUTHOR PASS в ограниченном OFFLINE scope. Эксплуатационный доступ и LIVE остаются HOLD; независимая приёмка NOT VERIFIED. Объединены оба направления; сквозной HTTP Chat → единый Turn/Run/RAW → AgentLoop → синтетическая модель → четыре настоящие legacy READ операции над временным Workspace → коррелированные результаты → окончательный ответ работает. Ни одного обращения к реальной LLM/Client/Manager, платного API, развёртывания, управления моделью или изменения пользовательской истории не выполнено. Строки HTTP в логах принадлежат httpx MockTransport, а не реальному API.

## Источники, объединение и локальная доставка

- Исходное назначение подтверждено штатным check; карточка SHA-256 `ef87cb6ebdb1803afdca930bafd38b10dba727db1ace5451b382c1086fefcf9c`.
- Main `fa76646416a6ae9aed8dec92344c951ca71ec5ce`; WEB40 `0bd7236260af76d45def09a75dba8872f910b456`; общий предок `06c5fde44484251cffbf0cfb782b826964068f34`. Fetch двух явно разрешённых веток подтвердил точные SHA. Ни reset/stash/force/delete branch, ни push, ни merge в main не выполнялись.
- Локальная ветка `integration/agent-chat-ag0006`; merge-коммит `934fc44d9e37858171067af1addabb0ec3864ce5`, родители — exact main и WEB40. Объединение ort без конфликтов, все 34 файла WEB40 и прежние evidence сохранены; импортированный graph-color-proposal не применялся к Obsidian.
- Собственные изменения поверх merge оставлены локальным diff для владельца; нового публикующего коммита нет. Полный diff относительно main, отдельная дельта относительно merge, новый тест и снимок исходников включены в пакет. SOURCE manifest указывает SHA-256 фактических байтов и Git blob; historical PASS не перенесён на новый source автоматически.
- Root checkout main оставлен на исходном SHA; существовавшие изменения `.obsidian/workspace.json` и назначенной карточки не перезаписывались. Карточку меняет только штатный finish. Интеграция находится в отдельном worktree под `_ultra_agent_test/AG0006_INTEGRATION`; новый общий план не копируется и не публикуется.
- LOCAL-PLAN-01 фактически прочитан штатным helper: SHA-256 `5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`, MVP1 IN_PROGRESS; этап и общий план не изменены.

Перенос: platform create_worktree первоначально вернул внешний управляемый путь; git worktree move отказал Windows Permission denied. Исходник сохранён, выполнено copytree, **12 773 файла / 364 842 094 байта сверены побайтово**, штатный git worktree repair нового адреса, старый .git pointer переименован без удаления данных. Ветка и HEAD повторно проверены, новый worktree прикреплён к чату. Прежняя внешняя копия сохранена как резервная до приёмки; её автоматическое удаление не выполнялось. После переноса сквозной HTTP/read/history/restart smoke **1 PASS**, exit 0, 9.131 s. Полный локальный manifest переноса остаётся local-only; публикуется summary без приватного профиля.

## REUSE CHECK / изменения

Использованы ровно подготовленные WEB40 AgentLoop, ReadOnlyToolSession, LegacyReadAdapter и OpenAIReadStep. В agent_loop добавлены интеграционная server-owned OFFLINE binding и glue к Turn; второй цикл/планировщик не создавался. Код чтения файлов остаётся в существующем `server.py`, вызывается через LegacyReadAdapter. Полный legacy server module импортирован под OFFLINE guard, MCP-регистрация доступна, backup directory не создаётся; старый GigaChat-only run_agent_task и WRITE/DELETE/VERIFY не вызываются.

TurnService использует schema 4 для отдельной provenance `AGENT_READ_OFFLINE`, общие deterministic identities, workspace writer, OS owner lease, Run Store checksummed SERVER journal, RAW commit и восстановление. Снимок содержит model/context/read scope/grant revision; call/result принадлежат одному attempt/run/chat/Workspace. Модель получает системный/подтверждённый диалоговый контекст существующего чата. Контекст фиксируется при acceptance под тем же writer, не пересчитывается для принятого ключа. Usage остаётся UNKNOWN, не выдумывается нулевой расход или стоимость.

OrdinaryApplicationChatService обрабатывает только явное `agent_mode: READ`, с текущей поддержкой exact server-attested model и действующим server grant. Browser extra fields, grant forgery, отсутствие write-token, чужой chat/Workspace, EVM off, просрочка и отзыв не дают исполнения. Default factory не имеет agent binding; отсутствующая или неподтверждённая Tool Calling capability получает отказ. Bridge v1 не помечен совместимым с инструментами. Допуск выдаётся только trusted server fixture на одноразовый TEMP Workspace; браузер не выдаёт и не расширяет права. Нет нового production config или owner grant UI.

В существующем Chat добавлен отдельный переключатель «Обычный чат» / «Агент · READ», по умолчанию обычный чат; предпочтение изолировано по Workspace/chat. Режим сохраняется в pending retry и не меняется на активном запросе. Видны инструмент, статус, результат/отказ и terminal state; результаты отображаются textContent. Переключение чата очищает чужой tool panel. История остаётся одной общей парой user/assistant RAW; промежуточные calls/results находятся в journal этого же Run, отдельного чата или истории нет.

## Проверки и TEST-REGISTRY-01

- Обязательный объединённый affected selector: **224 collected, 223 PASS, 0 FAIL/ERROR, 1 POSIX-only SKIP**, exit 0, 236.677 s. Включает накопительные 94 agent tests (93 PASS + 1 предусмотренный skip), 11 новых HTTP/интеграционных тестов и 119 затронутых M1-11/Bridge/ordinary/Turn/connections/launcher. Это один пересекающийся набор, counts не суммируются с повторными прогонами.
- После финального усиления fixture fingerprint выполнен отдельный `AgentChatTests`: **11/11 PASS**, exit 0, 53.127 s. Production delta к предыдущему affected run касается только bounded перечисления целевого read scope с защитой служебных путей; остальные затронутые файлы не менялись.
- Финальный Node UI: **214/214 PASS**, 0 FAIL/SKIP, exit 0; исходные 212 + 2 адресных теста agent-mode/denial, включая scope очистку UI. Физический браузер/GUI NOT RUN.
- Два in-memory negative controls: grant-check bypass приводит к 200 вместо обязательного 403; duplicate JSON key guard bypass приводит к DENIED/tool_attempts 1 вместо INVALID_RESPONSE/0. Оба oracle дали ожидаемый RED; wrapper exit 0. Исходники при контролях не модифицировались.
- py_compile изменённых Python и нового теста PASS; git diff --check PASS. Штатные launcher self-tests в affected suite использовали disposable data, реальный child launcher корректно завершён. Рабочие STANDARD/TEST приложения не переключались.
- Проверены четыре READ команды и реальные байты результатов; immutable input, изоляция двух Workspace и двух чатов, право read/scope, traversal/служебные пути, write/delete отказ, EVM/провайдерная capability, hardlink, Windows ACL deny/restore, Windows junction из baseline, отзыв до и во время dispatch, изменение файла внутри backend, TTL, лимиты, invalid/duplicate protocol, cancellation, replay/reopen, normal-chat continuation, невозможность обычным запросом унаследовать active agent executor.
- Реальная потеря дочернего процесса после одного сохранённого READ result: exit 77; новый сервер без agent binding возвращает UNKNOWN, один tool-start/result в durable journal, нет повторной модели/операции/assistant RAW. Повтор key остаётся UNKNOWN. Это process-crash injection над fixture, не доказательство power-loss.
- Python 3.12.10 из существующей .venv, Node 22.20.0, Windows NT 10.0.26300.0. TEMP/TMP/APPDATA/LOCALAPPDATA заданы только процессам тестов в task-local runtime. Runner запрещает внешние socket.connect, Git/GH из tests; HTTP модели внедрены synthetic callbacks/MockTransport. Полный source manifest, selectors/команды и фактические логи приложены.
- NOT RUN: GitHub Actions/независимый CI, физический GUI, реальные provider tool protocols, production rollout, реальные models/Client/Manager, широкие неизменённые RT002 S1/S2/WA4-R наборы. Последние не повторялись по TEST-REGISTRY-01: их policy/runtime source и gates не изменены; author affected tests не заменяют independent verification.

## Первые FAIL и исправления

1. Первый новый suite: 6 collected, 5 PASS / 1 FAIL — Windows write_text создал CRLF; fixture заменён точными bytes, product не нормализует чужой файл.
2. Следующий прогон 100: 97 PASS / 1 FAIL / 1 ERROR / 1 SKIP. Oracle ошибочно не учёл существующий system context; скорректирован на 9 non-system сообщений. Временный owner marker имел turns=None, поэтому GET latest падал; marker заменён действительным reader и затем активным TurnService.
3. Следующий 8-test run: 7 PASS / 1 ERROR — существующая строгая TEST history projection не принимала schema4 agent RAW. Добавлена точная проверка agent provenance и подтверждённого Turn, без ослабления обычных TEST проверок. После исправления 102 collected: 101 PASS / 1 SKIP.
4. UI initial 212 PASS; после добавления новых oracle и устранения stale tool-panel — финальные 214 PASS. Первые FAIL-логи сохранены.

## MANUAL ENGINEERING REVIEW

Просмотрены existing ordinary body/auth routing, factory exact types, Workspace writer/identity, Turn deterministic IDs, freeze→ACCEPTING→RAW→READY→owner lease→ATTEMPTING→start, agent checkpoints, dispatcher policy, post-dispatch permission/fingerprint, durable tool correlation, terminal→assistant RAW→summary, cancellation и restart. Связь с обычным чатом сохранена через тот же Run Store; отдельный mini-chat, копия dispatcher или бесконтрольное подключение legacy run_agent_task отвергнуты. Незавершённый journal, повреждённые RAW, чужая identity и idempotency mismatch не открывают новый dispatch. Новый accepted run проверяет наличие других незавершённых Turn того же chat под writer; process-local owner map закрывает смешение обычного и агентского executor. OS lease препятствует двум worker выполнять один принятый Run.

Фиксация неизменности read scope до/после операции, запрет reparse/hardlink и bounded scan улучшают диагностику, но path-check + последующее legacy open не атомарны. Враждебная конкурентная замена file/root между lstat/open и мгновенный revoke в точке I/O не доказаны безопасными OS handle sandbox. Поэтому реализация допускает только одноразовые доверенные OFFLINE fixtures; обычные рабочие Workspace не могут быть зарегистрированы в этой binding. Полноценная эксплуатация требует отдельного согласованного OS/no-follow/handle и revocation contract. Синхронный backend/model callback отменяется кооперативно между шагами; blocked I/O мгновенно не прерывается. Эти пределы не скрыты и не разрешают LIVE.

## DOC IMPACT / OPEN / NEXT

Обновлены существующие три документа: основной документ агентской системы (текущая точка), план исполнения (AG-0006 и зависимость), краткий реестр AG-ID (данная TASK). Исторические AG-0001..0005 результаты и evidence сохранены; новых узлов Obsidian нет. Адресные дельты №34/05/36.4 даны координатору отдельным файлом, общие регламенты и чужие задачи не переписаны. №43.3, №08/000/07/18/34/40/36..36.4 прочитаны в применимой части; противоречащие старые NEXT считаются историей, текущий scope определяется назначением владельца.

NEXT WEB40: проверить exact parents, source/evidence/diff, независимо выполнить scoped Windows CI; затем ограниченная GUI проверка на отдельном TEST и решение по unresolved OS race/provider capability. Публикация/merge main остаются владельцу. Никакого automatic retry, WRITE/DELETE/VERIFY, shell, Bridge Tool Calling, снятия occupancy gate или LIVE GO этим результатом не добавлено.

Пакет: reports/_transfer/Codex/CODEX-WUA-AGENT-A1E-20261130-001/. Сдача штатным finish обязательна после готовности пакета; её фактический HISTORY ID и readback — в finish_receipt.md. Локальные оригиналы логов остаются reports/_local; публикуемые копии санитизированы и связаны source SHA-256.
