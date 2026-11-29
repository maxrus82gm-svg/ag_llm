# CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001

**RESULT: PARTIAL / WAITING GATE**  
**Этап:** A завершён; M1-10 остаётся открытым, M1-11 не начат.  
**Дата:** 29.11.2026, Asia/Yekaterinburg.  
**Координатор / независимый verifier:** ChatGPT WEB38.

## Результат

Выполнены предусмотренные постановкой действия, не зависящие от допуска: адресный source review, синтетический preflight, определение точного read-only producer-источника occupancy, подготовка M1-10 evidence checklist, карта последующей реализации и обязательная OFFLINE-регрессия. Производственный `READ_ONLY` не изменён.

Продолжение M1-11 сейчас запрещено пунктами 2.A/2.B постановки: нет отдельного точного OWNER GO на реальные HOME-проверки и нет независимого подтверждения M1-10 координатором. Поэтому производственные файлы не изменялись, реальные HTTP/LLM/cloud вызовы не выполнялись, рабочие STANDARD/Client/Manager/модели и пользовательские данные не затронуты.

После подготовки этого PARTIAL-пакета владелец отдельным указанием потребовал выполнить штатную сдачу слота сейчас: перенести постановку в БЛОК 1.1 и освободить БЛОК 1, а возможные корректировки назначать новой задачей. Точный текст сохранён в `chat_amendment_01.md` и передаётся неизменённому `task_slot_rotate.py finish`. Это административная сдача законченной offline-итерации, а не принятие M1-10/M1-11. Фактические HISTORY ID и readback создаёт только штатный скрипт после запечатывания отчёта.

## Установленные факты

1. Canonical Bridge v1 допускает в READ_ONLY только `GET /health` и `GET /models`. Строгие схемы Health/Catalog не содержат `active`, `queued` или их аналогов; добавление таких полей отклоняется как protocol error. `READY` поэтому не доказывает свободный producer.
2. Точный уже существующий producer-source найден в Colibri Manager: авторизованный `GET /v1/snapshot` возвращает для разрешённого слота `scheduler.active`, `scheduler.queued`, `scheduler.capacity`. Manager выводит `ready_unreserved` только при `capacity > active` и `queued == 0`; отсутствие/невалидность scheduler даёт `unknown`, занятость — `busy`, неразрешённый principal не получает scheduler/PID/model details.
3. Existing Client использует этот источник через `bridge_runtime._manager_snapshot(profile)` и `chat_client.manager_open(profile, "/v1/snapshot")`: TLS не ниже 1.2, bearer-аутентификация, proxy отключён, redirect запрещён. Проверяются schema/source/manager/viewer и обязательные `admission_enabled=false`, `reservation_granted=false`.
4. Client преобразует producer occupancy в Bridge target status `READY/BUSY/UNKNOWN`, но сырые счётчики из canonical Target удаляет. Следовательно, M1-10 требует отдельного producer-side evidence через существующий Client/Manager read path; Studio не должен выполнять прямой Manager-вызов или расширять Bridge в одностороннем порядке.
5. `ready_unreserved` — моментальный read-only снимок, не reservation и не lease. Перед будущим dispatch всё равно требуется повторная проверка identity/target/instance/admission и fail-closed отказ при stale/busy/unknown/unauthorised.
6. В Studio уже есть необходимая единая цепочка, которую следует расширять после gate: per-chat `ordinary_chat_model`, утверждённый selector `chatModelPick`, `OrdinaryProvider.submit_turn`, общий `TurnService` и `ColibriTurnAdapter`, EVM/model cards. `UltraConnections.enabled_local_targets()` по-прежнему возвращает пустое множество в `READ_ONLY`; это правильная текущая защита.

Source identity Colibri зафиксирована только SHA-256 файлов рабочего дерева. Она **не объявляется** подтверждением baseline commit `cdc98...`: Git запрещён, а installed/served runtime identity должна быть доказана в M1-10 отдельно.

## Изменения

- Production source: **без изменений**.
- Colibri repo, Client, Manager, модели: **без изменений**.
- Рабочее хранилище и пользовательские данные: **без изменений**.
- Добавлен только изолированный тест подготовки M1-10: `_ultra_agent_test/CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001/test_m1_10_preflight.py`.
- Сохранён собственный отчётный пакет в этой директории; сырые локальные логи — в `reports/_local/CODEX-WUA-COLIBRI-STANDARD-CHAT-20261129-001/`.

## Проверки

| Набор | Результат |
| --- | --- |
| Новый M1-10 preflight | 8 PASS, 11 subtests |
| Выборочные producer occupancy tests Colibri | 5 PASS, 33 deselected |
| Все указанные в постановке Python root tests | 169 PASS, 275 subtests |
| EVM + Ultra Chat JavaScript | 134 PASS |
| S1 FULL / 36.1 | 69 PASS, gate PASS, 0 isolation/evidence problems |
| S2 FULL / 36.3 | 73 PASS, gate PASS, 0 isolation problems |
| Изолированный launcher smoke | STANDARD PASS, TEST PASS, provider calls 0 |

Python tests работали с отдельными TEMP/TMP/APPDATA/LOCALAPPDATA, очищенными provider credentials, запретом внешних socket/DNS и Git/gh. S1 HTTP-сценарии использовали штатный MockTransport; реальной сети не было. Подробности и команды — в `tests.md`, хеши — в `evidence.json` и `manifest.json`.

## Открытый gate и риски

- Требуется точный OWNER GO на перечисленные в `m1_10_checklist.md` read-only HOME-действия и временное окно.
- Требуется installed/served identity, ACL/owner/launch identity/read grant и согласованная пара Bridge health/catalog.
- Требуется отдельное producer-side доказательство `active=0`, `queued=0`, `capacity>0` для выбранных manager/slot/instance непосредственно до и после проверки; оно не является lease.
- Требуется независимое решение WEB38: `M1-10 ACCEPTED`. Без него local targets остаются только catalogued и не chat-admitted.
- После gate остаётся реализация и полный набор требований M1-11; первый LIVE request всё равно потребует нового OWNER GO и не входит в executor run.

## NOT RUN

- Любые реальные Bridge/Manager HTTP-запросы и чтение рабочего токена.
- Реальная inference, SSE, cancel/status, paid API, fallback или retry.
- Disconnect/restart Client, Manager или модели; recovery simulation.
- Физическая браузерная/HOME-приёмка, реальные refresh/reconnect evidence.
- Git/GitHub и независимый GitHub CI WEB38.
- M1-11 production wiring и первый LIVE request.

## DOC IMPACT

Новых пользовательских документов и изменений действующей документации нет. Создан только обязательный task report/evidence package.

## NEXT

WEB38/OWNER выполняют и принимают `m1_10_checklist.md`. После явного подтверждения `M1-10 ACCEPTED` продолжение M1-11 назначается новой задачей в освобождённый БЛОК 1 и выполняется в существующей архитектуре. Штатная сдача текущей PARTIAL-итерации не снимает gate и не разрешает LIVE.
