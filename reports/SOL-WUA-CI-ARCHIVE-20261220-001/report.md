# SOL-WUA-CI-ARCHIVE-20261220-001 · Сдача Сола Макса

**PARTIAL · PARTIAL Windows OFFLINE.** Исходная версия по постановке — №962 `18b21a2f758d3686aae9763f36eeb61ae0f1a57f`.

## Три контрольные точки

1. **Инвентаризация PASS.** Разобраны 30 workflow и 42 шага checkout. Все 13 078 путей воспроизведены и классифицированы до правок. 13 069 находятся в `reports/`, 9 в корневом `evidence/`. Контрольная SHA-256 списка `64295ad035ba112972673f82d675022a02da0518babe4788fc2c5a61bcdc9a63` совпала.
2. **Перенос PARTIAL.** Пять инструментов подключены из `tools/ci/`. Четыре совпадают с оригиналами побайтово. В S1 заменена глубина вычисления корня от `__file__`. Проверки запущены на изолированной копии, где отсутствуют пять старых путей. Из workflow изменён только `gpt-wua-666-safety-gates.yml`.
3. **Доказательная подготовка PASS.** Проверены все 13 078 записей, 286,746,621 байт локальных файлов. Подтверждено 15 кандидатов, 151,049 байт. На испытательном снимке этих путей нет. Из сохранённых файлов восстановлено 15/15 с совпадением SHA-256. Фактическое снятие с учёта в индексе остаётся за WEB_57 после приёмки.

## Workflow и источники

Для незакреплённых шагов источник задаёт событие workflow. Фиксированные SHA ниже сохранены. Колонка «Пакеты» отражает обращения к архивам и границы sparse-checkout, включая широкие включения.

| Workflow | Checkout | Пакеты |
|---|---|---:|
| `gpt-evidence-sanitizer-independent.yml` | ревизия события | 0 |
| `gpt-ft1-archive-retry-independent.yml` | ревизия события | 0 |
| `gpt-ft1-ci-repair-independent.yml` | ревизия события | 0 |
| `gpt-runstore-s3-independent.yml` | ревизия события | 0 |
| `gpt-s3-independent-windows.yml` | ревизия события | 0 |
| `gpt-s3-js-independent.yml` | ревизия события | 0 |
| `gpt-s4-deadline-independent.yml` | ревизия события | 2 |
| `gpt-s4b-offline-independent.yml` | ревизия события | 2 |
| `gpt-stage3-writer-lock-targeted.yml` | ревизия события | 0 |
| `gpt-web24-h19-cancel-independent.yml` | ревизия события | 2 |
| `gpt-web24-s5-independent.yml` | ревизия события | 2 |
| `gpt-web26-rt002-s3a-independent.yml` | ревизия события | 2 |
| `gpt-web28-h30-independent.yml` | ревизия события | 3 |
| `gpt-web28-h32-http-negative-independent.yml` | ревизия события | 3 |
| `gpt-web28-h32-independent.yml` | ревизия события | 6 |
| `gpt-web29-h31-f01-independent.yml` | ревизия события | 4 |
| `gpt-web29-h33-independent.yml` | ревизия события | 7 |
| `gpt-web29-h34-independent.yml` | ревизия события | 8 |
| `gpt-web29-h35-independent.yml` | ревизия события | 9 |
| `gpt-web29-h36-independent.yml` | `9dd93ba09408217781c9b8f423a9cecf5bd264aa` | 10 |
| `gpt-web43-h59-independent.yml` | `abda2e1b6c20b7e4a33507a503b079c808bbc040` | 1 |
| `gpt-web43-h60-independent.yml` | `021254e9ac190ff6eae87790df969876241a5be7` | 2 |
| `gpt-web44-h61-independent.yml` | `ce717339daa66272c3ccdaad6a7b941ed40feb44` | 5 |
| `gpt-web44-h62-independent.yml` | `67c4eb4195b14076dd2121a43f1b9379fb8e7177` | 5 |
| `gpt-web45-h64-independent.yml` | `56a00d4cdafb2a68408008d2dcb7f428575ac769` | 4 |
| `gpt-web46-h65-independent.yml` | `c6c9e8ee901738e7f63e37be26de5cb51768d2d3` | 5 |
| `gpt-wua-666-safety-gates.yml` | ревизия события | 3 |
| `wa4-astra-pilot.yml` | ревизия события | 0 |
| `web-alarm-tests.yml` | ревизия события | 0 |
| `wua-standard-live-offline.yml` | ревизия события | 0 |

Карта сохраняет условия запуска, working-directory, переменные путей, sparse-checkout, фильтры, селекторы тестов, транзитивные импорты и входы из манифестов. Для H32–H36 найдены 30 имён результатов с командой-производителем. Эти файлы создаются во время проверки. Исходные манифесты, guard и отрицательные контроли выделены как входы.

H36 сверяется по семи исходным отпечаткам и закреплённому RED-эталону UI. H59 использует свой отчётный runner. H60, H61, H62, H64 и H65 сверяют соответственно 45, 32, 52, 92 и 50 записей манифестов в закреплённых деревьях. В H65 байты локального guard H64 подтвердили LF blob из проверки. Текущие версии исходников местами отличаются от старых отпечатков. Присутствие transfer manifest H62 в закреплённом источнике подтверждено WEB_57. [Детали](issues/ARCHIVE-PINS-01/evidence.md).

## Переиспользованные инструменты

| Старый путь | Новый путь |
|---|---|
| `reports/CHATGPT-WUA-COLIBRI-MVP1-CI-S1S2D8-20261123-001/ci_s1_source.py` | `tools/ci/safety/ci_s1_source.py` |
| `reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/offline_runner.py` | `tools/ci/offline/offline_runner.py` |
| `reports/CODEX-WUA-EXTERNAL-API-REVIEW-20261130-001/test_independent_external_api.py` | `tools/ci/offline/test_independent_external_api.py` |
| `reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/test_readonly_recovery.py` | `tools/ci/recovery/test_readonly_recovery.py` |
| `reports/CODEX-WUA-D7-READONLY-RECOVERY-20261130-001/test_d7_negative_controls.py` | `tools/ci/recovery/test_d7_negative_controls.py` |

В текущем workflow меняются пути исполнения, один триггер `tools/ci/**`, три архивных включения sparse-checkout и путь импортов D7. Проверка одного изменённого файла прошла для всех пяти инструментов. Условия шагов, селекторы, порядок, actions и permissions совпали со старой конфигурацией. Остальные 29 workflow совпали побайтово.

В исходных папках остаются guard `reports/CODEX-WUA-CHAT-ORDINARY-CORE-BRIDGE-001/guard/sitecustomize.py` и `reports/CODEX-WUA-CHAT-S5-OFFLINE-FULL-CHAT-001/review_fixture.py`. От второго зависит его соседний `guard/sitecustomize.py`. Legacy-профиль использует `reports/CLAUDE-WUA-CHAT-S1-READONLY-UI-001/tools/demo_ultra_chat.py`. Все четыре файла присутствовали в испытательной копии. Закреплённые AST-эталоны и продуктовый код совпадают по байтам.

## Локальные проверки

Windows, Python 3.12.10, Node.js 22.20.0, pywin32 312, httpx 0.28.1 и MCP 2.2.0. Локально доступны pytest 9.1.1 и jsonschema 4.26.0. В Safety CI сохранены его закреплённые версии pytest 8.4.2 и jsonschema 4.23.0. Синтетические данные и изолированные хранилища. Наборы выполнены командами из локального `run_ci.py` и штатных инструментов. Перекрывающиеся наборы не суммируются.

| Проверка | Статус | Tests | PASS | FAIL | ERROR | SKIP | Exit |
|---|---|---:|---:|---:|---:|---:|---:|
| `base-s1` | PASS | 18 | 18 | 0 | 0 | 0 | 0 |
| `base-d7` | PASS | 13 | 13 | 0 | 0 | 0 | 0 |
| `base-api` | PASS | 15 | 15 | 0 | 0 | 0 | 0 |
| `base-dns` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `s1-other-cwd` | PASS | 18 | 18 | 0 | 0 | 0 | 0 |
| `s2-full` | PASS | 73 | 73 | 0 | 0 | 0 | 0 |
| `s1-s2-negative` | PASS | 7 | 7 | 0 | 0 | 0 | 0 |
| `d7` | PASS | 13 | 13 | 0 | 0 | 0 | 0 |
| `d8` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `canonical-dns` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `external-api` | PASS | 89 | 89 | 0 | 0 | 0 | 0 |
| `http-ordinary` | PASS | 91 | 91 | 0 | 0 | 0 | 0 |
| `recovery` | PASS | 86 | 86 | 0 | 0 | 0 | 0 |
| `client-launcher` | FAIL | 61 | 60 | 0 | 1 | 0 | 1 |
| `node` | PASS | 355 | 355 | 0 | 0 | 0 | 0 |
| `run-store` | PASS | 53 | 53 | 0 | 0 | 0 | 0 |
| `standard-sparse` | FAIL | 179 | 178 | 0 | 1 | 0 | 1 |
| `standard-js-sparse` | PASS | 278 | 278 | 0 | 0 | 0 | 0 |
| `wa4e-smoke` | PASS | 5 | 5 | 0 | 0 | 0 | 0 |
| `wa4o-focused` | FAIL | 0 | 0 | 0 | 0 | 0 | 1 |
| `missing-tool` | EXPECTED RED | 1 | 0 | 1 | 0 | 0 | 2 |
| `corrupt-fixture` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `bad-guard-hash` | EXPECTED RED | 1 | 0 | 1 | 0 | 0 | 1 |
| `managed-old` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `managed-new` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `client-launcher-repeat` | PASS | 61 | 61 | 0 | 0 | 0 | 0 |
| `standard-sparse-case` | PASS | 1 | 1 | 0 | 0 | 0 | 0 |
| `wa4o-focused-repeat` | FAIL | 29 | 28 | 1 | 0 | 0 | 1 |
| `wa4o-title-old` | FAIL | 1 | 0 | 1 | 0 | 0 | 1 |
| `wa4o-title-new` | FAIL | 1 | 0 | 1 | 0 | 0 | 1 |

У исходных и новых S1, D7 и Independent External API сверены идентификаторы 18, 13 и 15 тестов. Исходный и перенесённый runner одинаково разрешили loopback и отклонили внешний DNS. При выходе за временный корень оба завершились до создания каталога. S1 загружает исходники при запуске из другой рабочей папки. Негативные проверки охватывают отсутствующий инструмент, повреждённую конфигурацию TEST и несовпадающий SHA закреплённого guard.

Работа ниже уровня hosted CI проверена на проекциях Safety, STANDARD sparse и Smoke. В Smoke выполнены применимые WA4-E и WA4-O. Несвязанные WA4-A full, полные повторные WA4-R серии, браузерные и дисковые замеры не запускались. Исторический S1 с приватными RAW, Git checkout, hosted Windows CI, пользовательская STANDARD и LIVE — NOT RUN.

### MANUAL ENGINEERING REVIEW

- Проверены вызовы в обеих режимах runner, поиск соседних тестов и порядок установки OFFLINE guard до импорта. D7 оставил прежние имена модулей через PYTHONPATH.
- Проекция Safety разворачивает `tools/` в cone mode. Прежние пакеты пяти инструментов из неё исключены. Проекция STANDARD сохраняет собственную схему sparse-checkout. Запуск из соседнего каталога подтвердил привязку S1 к своим исходникам и прежний контракт cwd для offline_runner.
- Проверены условия отказа при пропущенном файле, неверном хеше и испорченной конфигурации, а также gate-отрицательные контроли. Защита и исходные pins сохранены.
- При моделировании очистки доказаны отсутствие кандидатов в снимке, сохранность адресных входов и хеши известных канонических копий. Отчётный манифест сам по себе использовался как архивная ведомость. Когда его читает workflow, пути имеют защиту входов из конкретной ревизии.

## Классификация и восстановление

| Решение | Файлов | Байт |
|---|---:|---:|
| KEEP | 11,617 | 273,762,074 |
| MIGRATED | 0 | 0 |
| LOCAL_ONLY | 15 | 151,049 |
| DUPLICATE | 23 | 239,153 |
| HOLD | 1,423 | 12,594,345 |

Пять старых рабочих путей перенесённых инструментов лежат вне исходной выборки, поэтому число MIGRATED в таблице не отражает число переносов. Ссылки, входы CI и приложений, открытые H89–H92, манифесты, уникальные сценарии, первичные ошибки и закреплённые материалы защищены. Список кандидатов содержит только подтверждённые положительные тестовые журналы без известных действующих ссылок. Сопоставление делает различие между опубликованной ссылкой и исторической ведомостью локальных файлов.

Для 23 побайтных дублей transfer требуется сверка канонических путей и прежней группы из 253. Их адреса отложены отдельно. Остальные неразрешённые пути остаются HOLD. [Пределы доказательства](issues/TRANSFER-CENSUS-01/evidence.md).

Проекция после исключения кандидатов содержит 13,063 исходных путей. Сверены 12,929 сохраняемых адресных входов и 321 файлов испытательного снимка. Восстановление проверено в пустом отдельном каталоге из исходников HOME с повторной сверкой размера и SHA-256.

- Выборка, 13,078 записей — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/paths.txt` · SHA-256 `64295ad035ba112972673f82d675022a02da0518babe4788fc2c5a61bcdc9a63`.
- Полный манифест очистки, 13,078 записей — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/cleanup_manifest.json` · SHA-256 `e1c099477999b8c618cc4bc0b65f24066d78c7966a6535280cf39159b3359fc8`.
- Подтверждённые кандидаты, 15 путей — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/cleanup_candidates.txt` · SHA-256 `b1a2b515c546255cb0d8a99561e11bd5d974a6b3543389fb255ae2681370fa50`.
- Отложенные transfer-дубли, 23 записей — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/transfer-duplicates-pending.json` · SHA-256 `b95634181ac2048d4a028240106ce0d6146da658f7f921f94ae449313787a02c`.
- Моделирование и проверяемое восстановление — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/cleanup-simulation.json` · SHA-256 `196b82c93e813c7908d0e668e2b56673c276bd2a98cae790c7a366ca5509377e`.
- Карта CI до и после — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/workflow-inventory-before.json` · SHA-256 `4dc25852f74f914fbdbff7f9eda19ee60c33f2218fdc40ca46440e74f2f811d1`, `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/workflow-inventory-after.json` · SHA-256 `98593e7c51f901c88d80b810718316a16dfc175e949846b00f2108feaea96c08`.
- Команды, коды и хеши журналов — `reports/_local/SOL-WUA-CI-ARCHIVE-20261220-001/test-receipts.json` · SHA-256 `b011c33d74d789ee83aa2ba470dda5c2736193f65fe2f8b56d411c6e9f8cb5a5`.

## Отказы, откат и следующий шаг

Локально остаются открыты — `wa4o-focused`.

- [CI-SUMMARY-01](issues/CI-SUMMARY-01/evidence.md). Ошибка первого парсера S1 исправлена с повторной обработкой тех же журналов.
- [CI-LOOPBACK-01](issues/CI-LOOPBACK-01/evidence.md). Первый транспортный WinError 10053 сохранён. Адресная сверка сценария прошла на обеих версиях.
- [CI-WA4O-01](issues/CI-WA4O-01/evidence.md). После исправления пути TEMP полный WA4-O дал 28 PASS и 1 FAIL. Оба снимка воспроизводят исходную проверку старого заголовка страницы.
- [ARCHIVE-PINS-01](issues/ARCHIVE-PINS-01/evidence.md). Проверка полного закреплённого источника остаётся за WEB_57.
- [TRANSFER-CENSUS-01](issues/TRANSFER-CENSUS-01/evidence.md). Адресная сверка прежней группы transfer и канонического индекса остаётся открытой.

Откат миграции использует сохранённый YAML из локального `before/` и перечень пяти новых файлов из манифеста. Исходные скрипты и фикстуры сохранены. Исходный проверочный набор S1, D7 и External API прошёл в отдельном макете.

**DOC IMPACT.** После приёмки указать постоянные точки входа в №01/36, итоги в №05/06 и результаты проверки в №06.1, сверить тактическую запись №34. **NEXT.** WEB_57 сверяет точный опубликованный SHA, чистый sparse-checkout, Windows CI, манифест и перечень кандидатов. Фактическая операция с индексом требует отдельного решения владельца.

**DOC-WORK-EFFICIENCY-01.** 55.6 мин от входной сверки. Один основной пакет из 23 запусков и 7 адресных повторов для сетевой диагностики, исправления пути TEMP и проверки исходного отказа WA4-O. Отдельно выполнены структурная сверка и два контроля границы временного каталога. Размер, хеш, входящие зависимости и статус каждого пути обработаны скриптами. Первые журналы сохранены. Ошибка оценивания S1 устранена переобработкой. Для будущей сверки полезен точный список прежней группы transfer. Счётчик токенов отсутствует.

**BLOCK-READ** · HEAD UNKNOWN · blob LF `7a56ed9328ce54e931336ae12140600d4f61f7d4` · LEGACY-LIVE-01 REMOVE PENDING.

## 🔴 В ОЖИДАНИИ — НЕ МЕРЖИТЬ

Ожидаются публикация, проверка точного SHA в Windows CI и независимая приёмка WEB_57.

## 🟡 БЛОКИРОВКИ: ПРОВЕРКА / СНЯТИЕ НЕ ЗАВЕРШЕНЫ

LEGACY-LIVE-01 остаётся REMOVE PENDING. Ведущий WEB_56, исполнитель продолжения ещё не назначен. [Реестр](../../Документация/Блокировка.md).
