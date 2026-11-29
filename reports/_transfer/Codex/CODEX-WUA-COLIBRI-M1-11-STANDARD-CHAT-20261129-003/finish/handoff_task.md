# Снимок постановки `CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003` — перенос БЛОК 1 → БЛОК 1.1

| Поле | Значение |
|---|---|
| TASK ID | `CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003` |
| Карточка | `Документация/000_Задачи Codex.md` |
| Дата переноса | 2026-11-29 |
| Статус | `SUBMITTED / REVIEW PENDING` — сдано исполнителем; независимая приёмка не выполнена |
| SHA-256 постановки (UTF-8, концы строк LF) | `e71462ebaa86a6708fc123bcf7752f578497a54a23275ca0ba3c752752ec4154` |
| Строк постановки | 22 |
| CHAT-ONLY AMENDMENT | нет (заявлено исполнителем) |
| Отчёт | `reports/CODEX-WUA-COLIBRI-M1-11-STANDARD-CHAT-20261129-003/report.md` |
| Инструмент | `tools/task_slot_rotate.py` — побайтовое копирование без пересказа |

Текст между строками-маркерами ниже — побайтовая копия содержимого БЛОКА 1 (концы строк приведены к LF).

<!-- TASK-SNAPSHOT:BEGIN -->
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
<!-- TASK-SNAPSHOT:END -->
