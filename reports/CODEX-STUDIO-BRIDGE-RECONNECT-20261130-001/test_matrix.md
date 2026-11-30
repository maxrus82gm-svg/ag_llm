# Матрица T01–T25

Статус относится к требуемому автоматическому восстановлению, а не только к защитным инвариантам. `PASS (safety)` означает, что отказ безопасен, но доступность может оставаться неудовлетворительной.

| ID | Сценарий | Метод | Фактический результат | Вердикт |
|---|---|---|---|---|
| T01 | Client раньше Studio | OFFLINE + существующий restart-test | Binding восстанавливается только как метаданные; каталог пуст, `refresh_required`, автоматического GET нет. | FAIL recovery / PASS safety |
| T02 | Studio раньше Client | READ_ONLY HOME + OFFLINE | Наблюдалось буквально: Studio запущена раньше Client; после появления Client состояние осталось `UNAVAILABLE/identity_mismatch`, local=0. | FAIL |
| T03 | Перезапуск Studio | Existing OFFLINE restart-test | Binding сохраняется, но каталог после старта пуст до явного action. | FAIL recovery |
| T04 | Перезапуск Client | READ_ONLY HOME | Стабильный Bridge ID сохранён, origin и launch identity сменились; Studio не перепривязалась. | FAIL |
| T05 | Перезапуск Bridge | Static + OFFLINE equivalent | Новый launch identity является ожидаемым поведением Client, но Studio считает его mismatch без continuity transition. | FAIL recovery |
| T06 | Временная потеря связи | Static + existing transport tests | Ошибка закрывается безопасно, периодического retry/backoff нет. | FAIL recovery / PASS safety |
| T07 | Stale Discovery | Static Client + Studio tests | Client безопасно перепубликует Discovery; Studio отвергает старый launch, но не осваивает новый автоматически. | FAIL recovery / PASS safety |
| T08 | Конфликтующий Discovery | Existing OFFLINE negative tests | Иная identity/слабая метаинформация не принимается. | PASS safety |
| T09 | Один Manager недоступен | OFFLINE lock repro | Manager I/O выполняется под `catalog_lock`; health блокируется медленным snapshot. Независимая доступность нарушена. | FAIL |
| T10 | Все Manager недоступны | Static + OFFLINE | Есть safe unavailable/degraded contract, но durable last-known local catalog после Studio restart отсутствует. | PARTIAL / FAIL durability |
| T11 | Manager восстановился | Static | Нет scheduler/event retry, поэтому восстановление требует последующего явного refresh/read path. | FAIL automatic |
| T12 | Состав моделей изменился | Existing OFFLINE | Явный refresh обновляет каталог; автоматической актуализации нет. | FAIL automatic |
| T13 | Перезапуск всех компонентов | Existing restart behavior | Persistent intent смешан с ephemeral lease; после перезапуска требуется ручная перепривязка/refresh. | FAIL |
| T14 | Favorites/selected models | 106-test OFFLINE regression | Сохранение карточек/selection и workspace isolation остаются зелёными; live mutation не выполнялась. | PASS OFFLINE |
| T15 | Одновременный API + local | READ_ONLY HOME | API=6, local=0 при работающем Client listener. | FAIL |
| T16 | Многократные recovery attempts | Static | State machine, single-flight scheduler, bounded exponential backoff и jitter отсутствуют. | NOT IMPLEMENTED |
| T17 | Явный disconnect | Existing OFFLINE | Binding/intent очищается; автоматического самоподключения после disconnect нет. | PASS safety |
| T18 | Trusted identity change | READ_ONLY + existing negatives | Неизвестная identity отвергается правильно; безопасная continuity-политика для того же persistent Bridge ID отсутствует. | FAIL recovery / PASS safety |
| T19 | Повреждённый config | Existing OFFLINE | Fail closed, без implicit bind и без generation capability. | PASS safety |
| T20 | Concurrent auto/manual | Static | Auto path отсутствует; полный race проверить невозможно. Store/CAS/locks есть только для действующих явных действий. | NOT RUN / NOT IMPLEMENTED |
| T21 | Несколько Studio | Static + OFFLINE store tests | Межпроцессные блокировки/CAS защищают запись; live multi-instance не создавался. | PASS safety / NOT RUN live |
| T22 | Неверная auth | Existing OFFLINE + unauth HOME GET | Неавторизованный health получает 401; invalid auth не принимается. | PASS |
| T23 | Нет generation permission | READ_ONLY HOME + 160-test regression | Studio local connection остаётся READ_ONLY; generation/process actions не выполнялись. | PASS |
| T24 | Согласованность EVM/Chat catalog | Static + READ_ONLY HOME | Сейчас оба пусты, но EVM использует ManagedClient cache, а STANDARD Chat создаёт отдельный direct transport/snapshot. Единой ревизии нет. | FAIL invariant |
| T25 | Agent mode | 11 AgentChat tests в составе 106 Python | ACL/grant/replay/restart/tool-isolation tests PASS; REAL generation не запускалась. | PASS OFFLINE |

Итого по продуктовой цели: автоматическое восстановление не реализовано; безопасность fail-closed сохранена. Live restart/mutation сценарии сознательно не выполнялись по READ_ONLY/LIVE HOLD.
