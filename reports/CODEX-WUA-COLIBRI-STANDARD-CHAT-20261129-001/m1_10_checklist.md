# M1-10 — точный evidence checklist

Этот checklist не является разрешением на выполнение. Все реальные действия допустимы только после отдельного точного OWNER GO; WEB38 независимо принимает результат. Секреты, полный SID, токен, request/conversation IDs и приватные пути в публичный пакет не помещаются.

## 1. OWNER GO и границы

- Названы точные HOME checkout и уже запущенные Client/Bridge; активация, запуск или перезапуск не разрешаются неявно.
- Названы временное окно, один проверяемый Bridge и конкретные target/manager/slot/instance, но публичный отчёт использует редактированные идентификаторы.
- Разрешены только Bridge `GET /health`, `GET /models` и отдельное producer-side чтение существующего Manager `GET /v1/snapshot` через штатный Client transport.
- Явно запрещены POST, inference, request/status/cancel, start/stop/restart/settings, scan, fallback, retry и прямой вызов Manager из Studio.

## 2. Installed/served identity и защита

- Зафиксированы версия/протокол фактически обслуживающего Client/Bridge, процесс и загруженный source; одного хеша файла на диске недостаточно.
- Они сопоставлены с утверждённым baseline и canonical Bridge v1 pins. Любое расхождение — STOP.
- Проверены owner/ACL защищённого profile directory и discovery/token files: ожидаемый owner, только разрешённые principals, fixed local disk, отсутствие reparse point/hardlink и unsafe inheritance.
- Проверены loopback origin, bridge_id, launch_identity и фактически выданный read grant. Токен не выводится, не копируется в отчёт и не передаётся Studio вне штатного transport.
- Proxy/redirect не используются; смена identity/origin/certificate/instance — STOP.

## 3. Bridge read-only evidence

- Один аутентифицированный `GET /health`: ожидаемые `bridge_id`, protocol, `status=READY`, `permissions` с read и catalog revision. Никаких выводов об occupancy из READY.
- Один аутентифицированный `GET /models`: та же identity/revision; точный выбранный target содержит ожидаемые manager/slot/model/instance, status/capabilities и chat grant, если он предусмотрен producer contract.
- Дубликаты имён различаются по стабильному target identity и manager/slot; выбор по display name запрещён.
- Между health/models нет identity или revision drift. Stale/UNKNOWN/mismatch/неполная схема — STOP.

## 4. Producer occupancy — обязательное отдельное доказательство

- Источник: существующий `Client_Ultra_LLM.bridge_runtime._manager_snapshot(profile)`, который выполняет аутентифицированный TLS `GET /v1/snapshot` через `chat_client.manager_open`; Studio не вызывает Manager напрямую.
- Для точного выбранного manager/slot/instance снимок имеет schema `ultra.manager.live.v1`, source `LIVE_HOST`, совпадающие manager/viewer identities, разрешённый principal и неотредактированный scheduler только в защищённом локальном evidence.
- Непосредственно перед read-only Bridge-проверкой и сразу после неё: `active=0`, `queued=0`, `capacity>0`, availability `ready_unreserved`.
- `admission_enabled=false`, `reservation_granted=false` зафиксированы явно. Снимок признаётся моментальным состоянием, а не reservation/lease.
- Missing/invalid scheduler, `active>=capacity`, `queued>0`, denied principal или изменившийся instance — STOP.
- Координатор отдельно подтверждает, что этот producer evidence свежий, относится к тому же target/instance и достаточен для M1-10.

## 5. Отсутствие незавершённой работы

- В доступном owner/client journal нет собственного non-terminal request для выбранного target; неизвестный чужой request не исследуется и вызывает STOP.
- Не создаются новые request IDs. Никакой `GET /requests/{id}` без отдельно известного собственного ID и отдельного разрешения.
- PID/slot/settings/history других моделей не менялись; snapshot до/после это подтверждает в санитизированном виде.

## 6. Refresh/reconnect и unchanged state

- Разрешён только browser refresh/F5 и повтор штатных read-only GET в том же уже работающем экземпляре.
- Никакой остановки, disconnect/reconnect процесса, рестарта Client/Manager/model или recovery simulation без отдельного буквального разрешения.
- После refresh: та же identity/revision/target/instance, каталог не породил inference/request, producer counts снова `0/0`, соседние слоты и история неизменны.
- Нестабильность, stale evidence или любое изменение состояния — STOP и M1-10 остаётся PARTIAL.

## 7. Пакет для WEB38

- Санитизированные времена, команды/методы, status codes, schema/protocol, file/runtime hashes, ACL verdicts и до/после occupancy verdict.
- Отдельный список NOT RUN и всех STOP/отклонений; отсутствие секрета и приватных ID подтверждено.
- Решение координатора записывается явно как `M1-10 ACCEPTED` либо `M1-10 PARTIAL`. Только первое открывает M1-11; оно не разрешает первый LIVE request.
