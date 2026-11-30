# CODEX-STUDIO-BRIDGE-RECONNECT-20261130-001 — фактический отчёт

## Результат

**RESULT READY / AUTHOR PASS для диагностического scope. PRODUCT RECOVERY FAIL. INDEPENDENT NOT VERIFIED. LIVE HOLD сохраняется.**

Первопричина повторяющейся потери локальных LLM установлена и воспроизведена без изменения production-кода и работающей системы. Основной дефект — смешение устойчивого доверенного намерения подключения и эфемерной аренды конкретного запуска Client. Второй подтверждённый дефект — блокировка Bridge health медленным обновлением Manager catalog. Реализация исправления этой задачей не разрешена и не выполнялась.

## Исходная версия и границы

- Studio source: `05496e32c5f18c80290240f080cddb6363f8cf1d`, ветка `main` на момент начала; исходный SHA-256 карточки `4a369ee1530ea4a8050628e11b3bde92dedadf05997d2c2087ece1123e43aaec`.
- LOCAL-PLAN-01: `5f90d40eec346f6d1483b4434997c141ff7ff9502716d04a7d0b32bca4780948`, WUA MVP1 `IN_PROGRESS`; не изменялся.
- Client disk source: `bridge_runtime.py` SHA-256 `fb6ef95d4a069d8aec24419d27bdb9fb9d2b5286b36df6196a8ec01fb0cfcf82`; `web_client.py` SHA-256 `1194bd46f3c1b513fb8b21fa6d74a3d75d28b6e7ca6943df8ceb95d53deb5aea`. Exact loaded bytes работающего Client недоступны, поэтому disk hash не объявляется runtime attestation.
- HOME-проверка была только READ_ONLY: loopback GET, protected metadata, identity/ACL и process/listener inspection. Ни одного POST, generation, restart, settings/model action или binding mutation.
- Production Studio/Client/Manager/Bridge/contract код не изменялся. Рабочие STANDARD chats, модели и настройки не изменялись.

## Диагностика полной цепочки

| Уровень | Факт | Вывод |
|---|---|---|
| Studio instance | Один логический Studio instance: parent/child и один listener. Все шесть диагностических Studio GET вернули 200. | Ошибка не вызвана выбором другой Studio instance. |
| Saved binding | Binding существует, но `UNAVAILABLE`, reason=`identity_mismatch`, успешного current catalog нет. | Persisted metadata читается, соединение не восстановлено. |
| Client/Discovery | Один Client listener. Protected Discovery имеет тот же stable Bridge ID и ожидаемый credential ref/protocol, но новый origin и новый launch identity. | Это новый запуск того же доверенного Bridge, а не неизвестный Bridge. |
| Startup ordering | Studio стартовала в 11:23:19+05:00; Client — в 12:27:04; Discovery обновлён в 12:27:07. | Реально воспроизведён T02: Studio раньше Client. |
| Old/new origins | Current Discovery origin слушает; сохранённый origin не слушает. | Saved endpoint объективно stale. |
| EVM | API entries=6, local entries=0; local column `UNAVAILABLE/READ_ONLY/identity_mismatch`. | Работающий Client не возвращается в EVM автоматически. |
| Model cards | Всего 6, local=0. | Local catalog не перенесён/не обновлён. |
| STANDARD Chat | Standard transport не создаётся из-за launch mismatch, local models=0. | Неполадка сквозная, не только визуальная. |
| Client routes | Unauthenticated config=200, unauthenticated health=401 быстро; authenticated health timeout 3s, catalog timeout 20s. | Listener/auth boundary живы; authenticated catalog path может быть заблокирован Manager refresh. |
| Immutability | Hash/mtime/size binding, Discovery и credential metadata до/после совпали. | Диагностика не изменила систему. |

Полный обезличенный снимок: `evidence/live_readonly_result.json`.

## Установленная первопричина

### RC-1 — persistent binding хранит ephemeral lease

`ClientBridge` сохраняет устойчивый Bridge ID/token, но при каждом процессе создаёт новый `launch_id` и публикует новый ephemeral loopback origin (`Client_Ultra_LLM/bridge_runtime.py:281-321`). Это правильная защита от stale process/port reuse.

Studio сохраняет в `ClientBinding` одновременно stable Bridge ID и текущие `origin + launch_identity`. `ManagedClient._restore()` (`web_alarm/colibri_binding.py:129`) лишь создаёт transport, привязанный к старой паре, и устанавливает пустой catalog с `refresh_required`. Она не читает Discovery/health/catalog. `status()` (`:151`) проверяет локальную согласованность metadata, а не появление нового Client. Явный `refresh` (`:198`) также требует прежний launch и при смене корректно закрывается с `identity_mismatch`; принять новый launch может только явный connect/rebind.

В `UltraConnections.registry_snapshot()` (`web_alarm/ultra_connections.py:141`) автоматический catalog read выполняется только когда managed binding отсутствует. При наличии binding EVM получает сохранённый пустой cache. UI `loadEvm()` и 8-секундный polling (`web_alarm/ui.py:2101,3648`) выполняют GET; кнопка F5/refresh (`:2299`) снова только читает metadata и не запускает Client action.

Следствие: после любого законного нового launch того же Client Studio безопасно отвергает stale lease, но не имеет state machine, watcher/event, startup reconcile, periodic retry, single-flight/backoff или trusted continuity transition. Это и есть точная причина наблюдаемого повторяющегося отказа.

### RC-2 — Manager network I/O удерживает catalog lock

`ClientBridge.refresh()` (`bridge_runtime.py:364`) удерживает `catalog_lock` во время параллельных Manager `/v1/snapshot` calls с длительными timeout. `health()` (`:357`) требует тот же lock. Синтетический OFFLINE test доказал, что медленный/недоступный Manager блокирует health. Это согласуется с HOME: unauthenticated route отвечал быстро, а authenticated health/catalog зависли. Exact live thread stack не снимался, поэтому связь с конкретным текущим timeout имеет высокую, но не абсолютную runtime уверенность; дефект исходника подтверждён независимо.

## Подтверждённые дефекты и риски

1. Нет автоматического reconcile после delayed Client, restart, transient loss или нового trusted launch.
2. Persistent intent и ephemeral endpoint/launch хранятся как единая неизменяемая trust tuple.
3. Restore гарантированно создаёт empty catalog; durable last-known local catalog отсутствует.
4. UI refresh выглядит как обновление подключения, но является metadata-only GET.
5. Manager network I/O блокирует Bridge health и может превращать частичную Manager-недоступность в полную Client-недоступность.
6. Studio catalog timeout короче Manager snapshot timeout, а timed-out requester не отменяет server work; повторные reads могут накапливаться.
7. EVM использует ManagedClient cache, STANDARD Chat (`ordinary_provider.py:278-288`) создаёт отдельный direct catalog path. Единой revision/authoritative snapshot нет, возможна рассинхронизация.
8. Действующие тесты закрепляют старое поведение: restart-test требует явный refresh, UI-test буквально утверждает `F5 reads metadata only`. Lifecycle target T01–T20 поэтому оставался непокрытым.

## Существующий и требуемый recovery

Сейчас сохранены важные safety-механизмы: protected Discovery/token files, persistent Bridge ID, per-launch identity, loopback-only listener, exclusive listener/profile mutex, protocol/auth/identity validation, fail-closed mismatch, READ_ONLY capability, explicit disconnect и CAS/locks. Их нельзя ослаблять.

Требуемая модель:

1. Persisted **intent**: profile, stable Bridge identity/principal, owner-approved auto-reconnect flag; explicit disconnect ставит intent=false/tombstone.
2. Observed **lease**: origin, launch identity, verified-at, catalog revision; lease заменяем после полной повторной проверки.
3. State machine: `DISCONNECTED → WAITING → VERIFYING → AVAILABLE`, с `STALE`, `IDENTITY_REVIEW`, `ERROR`.
4. Bounded single-flight reconcile на startup и по timer/event, exponential backoff+jitter; неизвестный Bridge/ACL/protocol остаётся fail-closed и требует review.
5. Continuity того же Bridge принимается только через protected Discovery + same persistent Bridge identity/principal + credential challenge + current listener/health. Совпадения одного ID недостаточно.
6. Один immutable catalog snapshot с revision/time/stale reason для EVM, cards и Chat. Stale snapshot не даёт generation permission.
7. Client refresh делает Manager I/O вне catalog lock и атомарно публикует результат; health всегда отвечает bounded cached state, partial Manager outage даёт `DEGRADED`, а не блокировку.

## Предлагаемые изменения по файлам и функциям

Изменения ниже **не применялись**.

- `web_alarm/colibri_binding.py`: schema v2 intent/lease; расширить `ManagedClient._restore/status/act`; добавить single-flight reconcile worker, bounded retry/backoff, continuity verification, CAS и explicit-disconnect stop invariant.
- `web_alarm/ultra_connections.py`: сделать authoritative versioned catalog snapshot, last-known `STALE` и единый source для EVM/cards/Chat; не выдавать allowed ops для stale/unknown.
- `web_alarm/ordinary_provider.py`: удалить независимую catalog projection в `_standard_catalog/_ensure_standard_transport`, потреблять общий snapshot/revision.
- `web_alarm/server.py`: read-only поля recovery state/next retry/last verified/revision; manual actions должны координироваться с тем же single-flight механизмом.
- `web_alarm/ui.py`: показывать `WAITING/VERIFYING/STALE/IDENTITY_REVIEW`, next retry и revision; не выдавать metadata GET за reconnect. Browser polling остаётся observation, не trust authority.
- `test_web_alarm_colibri_bridge_transport.py` и новые recovery tests: T01–T23, fake clock, delayed publisher, transient faults, same/foreign identity, explicit disconnect, concurrency, backoff и cancellation.
- `test_web_alarm_evm_ui.js`/Chat tests: T24 shared revision и stale rendering, отсутствие generation controls.
- `Client_Ultra_LLM/bridge_runtime.py`: вынести `_snapshot` I/O из `catalog_lock`, single-flight refresh, atomic snapshot swap, bounded per-Manager deadline, nonblocking cached health, partial target errors.
- Bridge contract — только после совместного решения: при необходимости добавить backward-compatible `catalog_revision`, `observed_at`, `stale`, per-target reason и continuity metadata; unilateral v1 change запрещён.

## Разделение ответственности и порядок реализации

**Studio:** persisted intent/lease migration, reconcile state machine, trust continuity, backoff, shared snapshot, UI/status, explicit disconnect invariant, T01–T25 harness.

**Colibri Client/Bridge:** nonblocking health, Manager isolation, bounded refresh, atomic catalog revision, degraded/stale semantics. **Manager:** стабильный bounded `/v1/snapshot`; недоступность одного Manager не блокирует остальные. **Владелец/координатор:** утвердить continuity policy и contract delta до реализации.

Последовательность: (1) independent root-cause review; (2) trust/state-machine ADR; (3) OFFLINE fake Client/Manager harness и expected-red T01–T25; (4) Studio intent/reconcile/shared snapshot; (5) Colibri lock/health fix отдельной задачей; (6) compatibility regression; (7) ограниченная READ_ONLY HOME проверка; (8) отдельный OWNER GO на LIVE generation/rollout.

## Проверки

- Current behavior reproducer: **2/2 PASS**.
- Desired-invariant negative control: **2/2 expected FAIL** — дефект доказан до реализации.
- Bounded affected Python: **106/106 PASS**.
- EVM UI Node: **54/54 PASS**.
- Task-local scripts: `py_compile` PASS.
- Полная честная T01–T25: `test_matrix.md`. Live restarts/mutations, concurrency нескольких реальных Studio и generation — NOT RUN по scope.

Предыдущий AG-0006 реестр переиспользован адресно: agent core и 9 ключевых tests совпадали, но 6 shared dependencies изменились, поэтому выполнен только нужный `AgentChatTests`; unrelated RT002 gates не повторялись.

## DOC IMPACT, пакет и ограничения

Адресные дельты №05/34/36.4/40 находятся в `shared_doc_delta.md`; сами общие документы не изменялись. `source_manifest.json` фиксирует проверенные bytes/SHA-256. Полные команды и логи — `commands.md`, `evidence/`; transfer copy предназначена для временной независимой проверки.

Не выполнялись: production changes, binding repair, restart/stop/start, settings/model control, REAL API/generation, actual multi-Studio race, Bridge v1/agent changes, Git publication/commit/push/merge/reset. Текущие Manager/model counts остаются UNKNOWN из-за authenticated timeout; это не мешает установленной lifecycle первопричине.

Штатная сдача, HISTORY ID и readback фиксируются в `finish_receipt.md`. AUTHOR PASS не является независимой приёмкой и не снимает LIVE HOLD.
