# Снимок постановки `CODEX-WUA-RT002-S2-RECOVERY-20261208-001` — перенос БЛОК 1 → БЛОК 1.1

| Поле | Значение |
|---|---|
| TASK ID | `CODEX-WUA-RT002-S2-RECOVERY-20261208-001` |
| Карточка | `Документация/000_Задачи Codex.md` |
| Дата переноса | 2026-12-08 |
| Статус | `SUBMITTED / REVIEW PENDING` — сдано исполнителем; независимая приёмка не выполнена |
| SHA-256 постановки (UTF-8, концы строк LF) | `8bbd05ed84674f7d89ce92169d2485832530e5805d8d4e0085bc5e6f271ee1c5` |
| Строк постановки | 174 |
| CHAT-ONLY AMENDMENT | нет (заявлено исполнителем) |
| Отчёт | `reports/CODEX-WUA-RT002-S2-RECOVERY-20261208-001/report.md` |
| Инструмент | `tools/task_slot_rotate.py` — побайтовое копирование без пересказа |

Текст между строками-маркерами ниже — побайтовая копия содержимого БЛОКА 1 (концы строк приведены к LF).

<!-- TASK-SNAPSHOT:BEGIN -->
**TASK ID:** `CODEX-WUA-RT002-S2-RECOVERY-20261208-001`

**Версия:** 1.0.

**Название:** Восстановление RT002 S2 FULL и отрицательных контрольных проверок.

**Исполнитель:** ChatGPT WEB47 в роли Codex, по распоряжению владельца.

**Предшественник:** H-CODEX-000067.

**Исходная версия:** main №761 — `160c5579acb132214428452ba6ea5b3c49b64594`.

**FOLLOWUP:**
- FOLLOWUP-WUA-H62-RT002-S1-STATIC-001.
- FOLLOWUP-WUA-H41-S2-TCL-001.

**PRIMARY PROFILE:** RT-GATE / WUA.

**TASK_PREP_READ:** №08, №000, №07 — сверены на HEAD №761. БЛОК 1 WAITING.

**PLAN_READ:** HOME, 08.12.2026, 22:14 +05; SHA256 `bb90a6ee765a42c598c82a1fec92d3f8cbf7afc8d746aa6d964ba72b0ec77df0`. MVP1 IN_PROGRESS. Общий план не изменять.

**BLOCK-READ:** HEAD №761; blob `e1e605030e52d30ea808e48356fa2f074d6a2d6f`.
- LEGACY-LIVE-01 — REMOVE PENDING.
- LEGACY-CAPACITY-01 — REMOVE PENDING.
- LEGACY-H62-DIALOG-01 — REVIEW / REMOVE PENDING.
- LEGACY-WAPI-01 — REVIEW OPEN.

Перед исполнением и сдачей перечитать Блокировка.md и №000 «Сигналы владельцу».

### 1. Цель

Восстановить накопительную систему S2 и связанных проверок без ослабления существующих тестовых гарантий и без нарушения работающей функциональности Neuropolis Studio.

### 2. Подтверждённое исходное состояние

GitHub Windows CI №760:

- Run 48114943344, job 147649701038.
- S1 STATIC — 18/18 PASS.
- S2 FULL — 72/73, один FAIL.
- D8 и последующие этапы — NOT RUN.

STANDARD OFFLINE, run 48114943287:

- Python — 134/134 PASS.
- JavaScript — 151/151 PASS.

Авторские результаты H67:

- Пять устаревших AST-pins.
- 31 путь PRODUCTION_REACHES_POLICY.
- Negative gates — 3/5.
- D8 — 1/1.

Первичные отрицательные результаты сохранить.

### 3. REUSE CHECK

Использовать существующие:

- policy_import_audit;
- policy_isolation_sources;
- OFFLINE_POLICY_CAPSULES;
- OFFLINE_ADMISSION_GATES;
- существующую точную инвентаризацию HTTPX из восстановленного S1;
- штатные runners, fixtures и OFFLINE guard.

Не создавать параллельные анализаторы, дублирующие реестры и альтернативные механизмы бюджетной политики.

### 4. Матрица чтения

| Документ | Раздел и назначение |
|---|---|
| №08 | Вход и обязательные gates |
| №000 | Сигналы владельцу и полномочия |
| Блокировка.md | Целиком |
| №18 | Сдача, сохранность, WORKSPACE-ISOLATION-01 |
| №22 | GitHub Actions Windows, §3 и §4.0 |
| №36.1 | TEST-FULL-CYCLE, TEST-EVID, TEST-SCOPE |
| №36.2 | Профиль RT002 |
| №36.4 | Как пользоваться, п. 2–5 |
| №36.5 | Актуальные открытые проверки |
| reports/CODEX-WUA-RT002-S1-STATIC-20261208-001/report.md | Причины оставшихся FAIL |
| reports/_transfer/Codex/CODEX-WUA-RT002-S1-STATIC-20261208-001/evidence/ | Адресно первичные журналы S2 и negative gates |

### 5. Read scope

- test_rt002_s2_budget_policy.py
- test_wua_666_gates.py
- test_rt002_s1_routes.py
- rt002_multimodel_reconciliation.json
- ultra_budget_policy.py
- web_alarm/ordinary_chat_bridge.py
- web_alarm/ordinary_provider.py
- web_alarm/standard_live.py
- web_alarm/turn_service.py
- web_alarm/ultra_chat.py
- web_alarm/cloudru_transport.py
- Транзитивные зависимости выявленных путей импорта.
- .github/workflows/gpt-wua-666-safety-gates.yml
- .github/workflows/wua-standard-live-offline.yml

### 6. Write scope

- test_rt002_s2_budget_policy.py
- test_wua_666_gates.py
- rt002_multimodel_reconciliation.json — только при обоснованной необходимости.
- reports/CODEX-WUA-RT002-S2-RECOVERY-20261208-001/
- Штатные артефакты finish.

Продуктивный код изменять только после доказательства конкретного дефекта и отдельного согласования точного write-scope.

### 7. Порядок выполнения

1. Воспроизвести исходный FAIL S2 и два FAIL отрицательных проверок.
2. Проверить окружение CI согласно №22 §4.0.
3. Разобрать изменения пяти AST-pins: ordinary_chat_bridge, ordinary_provider, standard_live, turn_service, ultra_chat.
4. Классифицировать все 31 путь PRODUCTION_REACHES_POLICY. Отдельно исследовать новый путь Cloud.ru ledger.
5. Установить, какие пути являются допустимыми, какие относятся к устаревшему тестовому oracle, а какие являются реальными нарушениями.
6. Исправить существующую проверку S2 адресно, без автоматического переподписания AST.
7. Устранить устаревшую дублирующую инвентаризацию HTTPX в test_wua_666_gates.py, используя точные относительные пути и существующий канон S1.
8. Проверить отрицательные сценарии: прямой и транзитивный недопустимый импорт, неизвестный динамический импорт, изменение проверяемого gate, неизвестный внешний модуль, дополнительный HTTPX importer.
9. Выполнить обязательные OFFLINE проверки на итоговых исходниках.

### 8. Критерии приёмки

- S1 STATIC — все 18 существующих тестов проходят.
- S2 FULL — все 73 существующих теста проходят.
- Negative gates — все пять существующих тестов проходят.
- D8 — PASS.
- Новые негативные проверки обнаруживают реальные внесённые нарушения.
- Все разрешённые пути к бюджетной политике имеют точное обоснование.
- Ноль неожиданных нарушений OFFLINE-изоляции.
- Первичные FAIL сохранены.
- Последующие регрессии выполнены; оставшиеся ошибки классифицированы отдельно.

Не считать исторический полный S1 выполненным без необходимых RAW.

### 9. Инструменты и ограничения

GitHub-first.

ChatGPT вправе создавать и дорабатывать тесты в согласованном scope, использовать GitHub Actions Windows и при необходимости адаптировать существующие workflows после согласования дополнительного scope.

Для запуска использовать штатный push trigger либо безопасный fast-forward GPT согласно №22 §3. Проверять фактический run ID и SHA.

Desktop Commander использовать только для LOCAL-PLAN-01 и действительно незаменимых локальных операций, включая штатный finish.

Не выполнять REAL/OAuth/paid запросы. Не перезапускать работающую Studio, Client или Manager. Не изменять пользовательское хранилище, ключи, историю и настройки.

Не вводить искусственных ограничений штатной генерации.

Сохранить авторизацию, identity, idempotency, атомарный admission Manager и TEST-изоляцию.

Main не изменять. Самостоятельный merge запрещён.

### 10. Сдача

Сохранить report.md, manifest, source/dependency hashes, RED/GREEN, команды, версии окружения, результаты CI, run/job ID и безопасные evidence.

Обновить сведения для реестров №36.4/36.5, указать остаточные OPEN и DOC IMPACT.

Самостоятельно выполнить штатный finish своей задачи при любом фактическом результате. Сохранить HISTORY ID и освободить БЛОК 1.

Собственные исправления и тесты не выдавать за независимую приёмку.

### 11. NEXT

После восстановления S2 перейти к адресному исследованию D7 и оставшихся регрессий External API.

Унификация карточек EVM, потоковые ответы, reasoning и deployment identity остаются последующими этапами существующего плана.

Не назначать следующую TASK автоматически.
<!-- TASK-SNAPSHOT:END -->
