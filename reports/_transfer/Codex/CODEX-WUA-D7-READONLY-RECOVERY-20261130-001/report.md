# D7 — неизменность хранилища при чтении Neuropolis Chat

**CODEX-WUA-D7-READONLY-RECOVERY-20261130-001 · 30.11.2026 · RESULT READY**

| Поле | Фактический результат |
|---|---|
| ROOT CAUSE | Первый GET capability вызывает `ManagedClient.status()` и создаёт файловую блокировку Studio. Отдельный путь чтения статистики входит в writer Workspace. |
| BASELINE 713 | **FAIL**, 0/1. Неизменённый D7 и per-request trace. |
| BASELINE 714 | **FAIL**, 0/1. Тот же механизм и тот же тип изменения снимка. |
| AUTHOR VERDICT | **PASS для D7/Chat GET в разрешённом scope**. Отдельный GET статуса Client в `server.py` остаётся OPEN за его пределами. |
| D7 GATE | **PASS**, 10/10 последовательных изолированных повторов; повторная HTTP трасса показала 0 попыток записи. |
| REGRESSION VERDICT | **PASS** в проверенном Windows OFFLINE scope; четыре skip дополнительной pytest группы учтены отдельно. |
| MERGE READINESS | **HOLD** до независимой проверки WEB40 и Windows CI итогового SHA. |
| LIVE HOLD | Действует. |

## Исходники

Штатный preflight подтвердил TASK ID, прошлый H-CODEX-000054 и SHA-256 карточки `db3b98f0d6767be045ef9dc0260e499715e2fe8398a783d248c2be8c84c9c08c`. LOCAL-PLAN-01 прочитан штатным helper, SHA-256 `5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`, WUA MVP1 IN_PROGRESS. Прочитаны применимые условия №08, №000, №07, №18, №34/40/05, профили №36/36.1/36.2/36.4, инварианты агентской архитектуры №43.3 и H54, включая `review_web40.md` из №714.

| ZIP | SHA ревизии | Размер | SHA-256 |
|---|---|---:|---|
| 713.zip | `8ad09d0ef4fa50627ef6f9722fc493ee7dc00a23` | 2 004 906 | `95bd3ef08ab14936fd2e646eb70a5ad6e6c3b2981ebec5d8e6766dad595c550b` |
| 714.zip | `bfb143b661dc4d9e44b6acd17f58608b252e79d9` | 2 020 316 | `9c2b2864648d4a5a6bf2880160c62f6ad5f051ecdcd7c7dc0a5724b177c7b666` |

Архивы и распакованные baseline сверены по байтам. Исходный `test_web_alarm_ultra_chat.py` одинаков в №713, №714 и кандидате. SHA-256 `f22d7f343af40b518e628d601ec49044ac7b61697a9b149b1422ed8222c6d3fc`. `ordinary_provider.py`, `ultra_chat.py`, `turn_service.py`, `colibri_binding.py`, `context_storage.py` и `run_store.py` одинаковы между baseline. Список отличий и хеши всего scoped snapshot находятся в `source_manifest.json`. H54 и изменения оснастки внешних API сохранены пофайлово. Все изменения внесены в отдельный кандидат из №714. Unified patch воспроизведён на baseline byte-exact без Git.

## Диагноз

Для обеих ревизий один и тот же D7 на одинаковых Windows/Python и фикстурах упал на `snapshot(self.base) == before`. Исторический hosted run **46468278335**, job **142022890623**, по постановке дал **35/36**. Полный удалённый журнал недоступен в предоставленных архивах. Независимое локальное воспроизведение и трасса устанавливают, что механизм уже присутствовал в №713. Раннюю точную ревизию его появления между другими историческими версиями эта задача не определяла.

1. Первый меняющий запрос — `GET /ui/ultra-chat/capability` с HTTP 200. `_JsonHandler._ultra_chat_request → OrdinaryApplicationChatService.capability → _ensure_standard_transport → ManagedClient.status → InterProcessLock.acquire` вызывает `mkdir` и открывает файл с правом записи. Добавляются `storage/locks`, `storage/locks/ultra`, `storage/locks/ultra/colibri_binding.lock`. Меняется mtime `storage`. Трасса ловит и второе обращение через `_standard_catalog` в том же capability.
2. GET своей RAW-истории и чтение страницы чужого Chat через synthetic junction входили в `messages → _project_message_usage → chat_usage → TurnService._session → context_storage._existing_workspace_writer → _workspace_writer_lock`. В сценарии D7 writer lock уже создан подготовкой Workspace. Диск может визуально совпадать по SHA и mtime, хотя писательский handle открывается. Дополнительный fixture без lock проверяет, что его больше не создаёт GET.
3. У GET `settings`, `model` и `turns` есть тот же переход к writer. В STANDARD чтение enrollment через `BudgetLedger.recover()` тоже берёт writer Run Store. Список Workspace, список Chat и bare Workspace в основной трассе не инициировали запись. Снимки и полные стеки с путями/HTTP status/size/hash/mtime в `evidence/trace-713.json`, `trace-714.json` и `trace-fixed.json`. Идентификаторы относятся к временным синтетическим данным.

## Исправление и строгость чтения

- `ordinary_provider.py`. Capability проверяет тот же bounded BindingStore и соответствие in-memory binding сохранённой записи под существующим catalog RLock. Запись binding остаётся атомарной под прежним CAS и постоянной lock. Read path открывает только сохранённые метаданные. Конфликт или повреждение по-прежнему закрывает маршрут. GET модели проверяет существующий ledger marker и индекс через его проверенный read helper; POST сохраняет штатный writer и явное enrollment.
- `turn_service.py`. Read path использует те же Workspace identity, file handle checks, bounded Chat metadata и существующий OS byte lock. На Windows проверено, что lock можно удерживать на handle, открытом с `rb`. Отсутствующий writer lock не создаётся. Такой read проверяет, что lock оставался отсутствующим и Chat/Workspace сохранили идентичность, с отказом при появлении первого writer. Существующий lock проверяется по типу, inode, hard-link count и final path, удерживается на время чтения. Вложенный read при уже удерживаемом writer использует существующую thread-local проверку. Пересечение с write проверено реальным ожидающим writer. POST/retry/cancel/reconcile сохраняют `_session`, guards допуска и Run Store.
- `ultra_chat.py`. Preferences, TEST model, usage и latest Turn читают через read-only путь. Использован существующий bounded index selector с проверкой schema и формы. Отсутствие или повреждение индекса исключает публикацию выдуманных нулевых счётчиков. Читаемая RAW-история сохраняется при недоступной статистике. Сверки durable events и RAW, связывание Chat/Workspace/Turn и UNKNOWN сохраняются.
- `test_rt002_s2_budget_policy.py`. Изменены три точных full-module AST fingerprint вследствие перечисленных изменений. Старые/новые значения даны в `evidence/ast-pins.json`. Граф добавил зависимость TurnService от существующего `workspace_registry` для проверки read scope. Прямая зависимость Ultra Chat от `run_store` удалена при переходе к существующему bounded индексу. Новых входов в исполнение или budget policy не появилось. Оба graph audit имеют issues=[]; 73/73 с прежним guarded manifest и пять штатных safety negatives (включая обнаружение нового policy import). Пинованные guards, H54 DPAPI, HTTP authorization и разрешения генерации сохранены.

## Проверки и остаточные границы

- Основной HTTP набор с исходным D7 и D8 — **36/36**. DPAPI/ModelCards/connections/Bridge/launcher — **107/107**. Turn/usage/Agent — **47/47**. STANDARD OFFLINE — **57/57**. Node — **217/217**. S1 STATIC — **16/16**, S2 FULL — **73/73**, штатные S1/S2 negatives — **5/5**.
- Task-local тесты дополнительно дали **8/8**. N01–N05 дали **5 ожидаемых RED** на disposable source copy с отдельными фикстурами. Run Store и Context Storage — **118 PASS, 4 SKIP, 161 подтверждённый subtest**. Группы и повторы учитываются отдельно. Матрица D7-01–D7-20, команды, коды выхода и свидетельства приложены.
- `GET /ui/colibri` с включённой STANDARD capability, проверенный отдельным синтетическим сценарием, по-прежнему идёт напрямую через `server._colibri_request → ManagedClient.status` и открывает writer lock. Это отдельная ручка вне D7 и разрешённого write scope. Для завершения общего GET-инварианта нужен отдельный scope для `web_alarm/colibri_binding.py` (read-only status под тем же catalog lock, CAS в act), затем тест прямого маршрута. Подтверждение в `evidence/outside-colibri.json`. Изолированный профиль без capability этот маршрут обслуживает без записи.
- S1 FULL с pinned historical RAW, точный удалённый журнал, hosted CI итогового SHA, пользовательский GUI и реальные вызовы — NOT RUN. Рабочие Workspace, реальные ключи, запущенные процессы и исходные снимки оставались вне теста. Git-команды не применялись. S1/S2 и H54 исторические свидетельства сохранены.

Пакет содержит проверяемый `d7-readonly.patch`, `source_manifest.json`, `manifest.json`, полные логи, `registry_delta.json` и `shared_doc_delta.md`. WEB40 получает авторский патч для независимой проверки и атомарной публикации в разрешённом ему порядке.
