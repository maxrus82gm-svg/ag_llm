# Снимок постановки `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001` — перенос БЛОК 1 → БЛОК 1.1

| Поле | Значение |
|---|---|
| TASK ID | `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001` |
| Карточка | `Документация/000_Задачи Codex.md` |
| Дата переноса | 2026-12-13 |
| Статус | `SUBMITTED / REVIEW PENDING` — сдано исполнителем; независимая приёмка не выполнена |
| SHA-256 постановки (UTF-8, концы строк LF) | `0d74f97eedd92148f0573f943e610dff113c88ea5cdb0c0683aa39591408d323` |
| Строк постановки | 23 |
| CHAT-ONLY AMENDMENT | нет (заявлено исполнителем) |
| Отчёт | `reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/report.md` |
| Инструмент | `tools/task_slot_rotate.py` — побайтовое копирование без пересказа |

Текст между строками-маркерами ниже — побайтовая копия содержимого БЛОКА 1 (концы строк приведены к LF).

<!-- TASK-SNAPSHOT:BEGIN -->
**TASK ID:** `ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001`
Порядок записи результатов диагностики EVM · 13.12.2026 · v1.0
Предложение WEB_51 по H-CODEX-000079 · назначает Сильвер
Astra / Codex 007 · M:/GitHub/ag_llm · Документация/000_Задачи Codex.md
FOLLOWUP-WUA-H79-DIAGNOSTIC-ORDER-001 · REVISE
Код №793 9e4cab7029fd0832018bff4b2548b09a503caf3c
TASK_PREP_READ: GPT №794, HEAD ниже. №08/000/07/18, №05/34/37/40/45, №36–36.5. GitHub и HOME — БЛОК 1 WAITING, 1.1 H-CODEX-000079.
PLAN_READ: HOME 13.12.2026 19:41:14 +05, e153cd3519b6f52619485fb08d354f328903baf399337b25b64a22844ccb8954. WUA-COLIBRI-BRIDGE-001/MVP1 обе стороны IN_PROGRESS.
BLOCK-READ: HEAD dc7855aeff0ce6ba21c9f49be32be75ef1668245 / blob SHA Блокировка.md e1e605030e52d30ea808e48356fa2f074d6a2d6f / LEGACY-LIVE-01 и LEGACY-CAPACITY-01 REMOVE PENDING, LEGACY-H62-DIALOG-01 REVIEW / REMOVE PENDING, LEGACY-WAPI-01 REVIEW OPEN.

Перед стартом перечитать №000 «Сигналы владельцу» и Блокировка.md, №34.1 через tools/shared_integration_plan.py read. №08/18 — вход и сдача, №05/34/40 — открытые задачи. PRIMARY №37 этап 4 E1, SECONDARY этапы 6–7. №45 §5 — интерфейс, №36–36.5 — проверки, №22 §4.0 — сбои среды.

Прочитать reports/ASTRA-WUA-H78-CHECK-RESULT-20261213-001/review_web51.md и evidence/web51/{control79.py,ordering79.py,projection79.py,reopen79.cjs}.txt в этом отчёте.

Для одной модели, профиля и версии настроек задержать A после завершения TurnService.submit до record_chat_*. Завершить B с другим request_id, прочитать B и отпустить A. Сейчас A вытесняет B. Учитывать порядок завершения проверок. Время записи карточки ненадёжно.

После отказа B (401) или тайм-аута UNKNOWN успех A виден только как предыдущий. После успеха B последний успех тоже B. Сверить результат, время и индикатор в api_checks.json, GET, двух окнах, после F5 и перезапуска. Сохранить историю, разделение профилей и версий. Повтор обоих ID оставляет ровно две отправки MockTransport и две попытки BudgetLedger на пару.

Переиспользовать web_alarm/ordinary_provider.py и web_alarm/model_cards.py (_record, record_chat_*, _mark_chat_turn). Изменения только там, в test_web_alarm_api_model_diagnostics.py, при необходимости test_web_alarm_evm_ui.js и пакете сдачи. Сохранить обычный чат и выбор моделей. Не менять TurnService, контрольные AST, CI, Client/Manager. Без запрета параллельных проверок.

Только OFFLINE, loopback, временные данные. Без REAL, рабочих ключей, рабочей Студии и Git/GitHub. Постоянный тест с управляемой задержкой. До правки RED, после GREEN 5×3, контроль без задержки 3/3. Проверить H77/H78, READ_ONLY 409 без транспорта, профили, конструктор, диагностику, EVM JS, Ordinary, H46 и launcher, S1 STATIC/S2/D7/D8. Windows с pywin32. Указать FAIL/SKIP.

Сдать reports/ASTRA-WUA-H79-DIAGNOSTIC-ORDER-20261213-001/report.md, manifest и безопасные логи RED/GREEN. DOC IMPACT №05/06/34/36.4/36.5/37/40/45 для WEB. Пакет reports/_transfer/Codex/<ID>/, finish и readback по №18. При выполнении критериев RESULT READY / REVIEW PENDING. Далее независимая проверка WEB_51 и Windows CI точного SHA.
<!-- TASK-SNAPSHOT:END -->
